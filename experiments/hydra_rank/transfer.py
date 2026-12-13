"""Independent price-derived decision panel with exact, gross, prompted and trained controls."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import torch
from challenge import PROBES, SEEDS
from markets import HISTORY, cases, instruction, ordered, tapes
from release import Gemma, acquire
from replay import replay
from scores import metrics, summarize
from tickets import LABELS, Menu

EXAMPLE = (
    "Worked example with a 65 bps cap. A forecast of 71 with stop 60 exceeds the cap because 60 + 15 = 75. "
    "A forecast of 42 with stop 35 fits and leaves 27 net. A forecast of 14 loses 1 after fees. "
    "Take the second forecast unless that symbol is held, in which case keep cash.\n"
)


def view(panel, seed):
    return [(kind, a, b) for _, _, kind, a, b in ordered(panel, seed)]


def save_panel(folder, panel):
    target = folder / "transfer.jsonl"
    with target.open("x") as f:
        for seed in SEEDS:
            for month, clock, kind, a, b in ordered(panel, seed):
                row = {
                    "month": month,
                    "quarter_hour": clock,
                    "kind": kind,
                    "seed": seed,
                    "inputs": [instruction(a), instruction(b)],
                    "answers": [LABELS[a.best()], LABELS[b.best()]],
                }
                f.write(json.dumps(row) + "\n")
    return hashlib.sha256(target.read_bytes()).hexdigest()


def by_group(groups, outputs):
    record = metrics(groups, outputs)
    stats = record["metrics"]
    stats.pop("switch_pair", None)
    stats.pop("cash_pair", None)
    stats["occupied_change"] = 0
    stats["budget_change"] = 0
    for (_, a, b), row in zip(groups, record["answers"], strict=True):
        stats["occupied_change" if a.held != b.held else "budget_change"] += int(all(x == y for x, y in row))
    return record


def score(panel, prices, model, arm):
    policy = {"exact": Menu.best, "gross": Menu.greedy}.get(arm)
    prefix = EXAMPLE if arm == "worked" else ""

    def choose(menu):
        return policy(menu) if policy else model.predict([prefix + instruction(menu)])[0]

    records = []
    for seed in SEEDS:
        torch.manual_seed(seed)
        groups = view(panel, seed)
        menus = [m for _, a, b in groups for m in (a, b)]
        outputs = [policy(m) for m in menus] if policy else model.predict([prefix + instruction(m) for m in menus])
        records.append(by_group(groups, outputs))
    general = []
    if arm in ("stock", "first", "second"):
        labels = model.predict([q + " Answer with one letter." for q, _ in PROBES])
        general = [LABELS[i] == a for i, (_, a) in zip(labels, PROBES, strict=True)]
    book = {} if arm == "worked" else {month: replay(bars, choose) for month, bars in prices.items()}
    return records, general, book


def prefer_second(h):
    return (
        h["second"]["percent"] > h["first"]["percent"]
        and h["second"]["all_orders"] > h["first"]["all_orders"]
        and h["second"]["unsafe"] <= h["first"]["unsafe"]
    )


def run(panel, prices, first, second):
    paired = {}
    probes = {}
    books = {}
    model = None
    for arm in ["exact", "gross", "stock", "worked", "first", "second"]:
        if arm == "stock":
            model = Gemma()
        elif arm == "first":
            model.attach(first)
        elif arm == "second":
            if not second:
                break
            model.model.load_adapter(str(second), adapter_name="challenger", is_trainable=False, token=False)
            model.model.set_adapter("challenger")
            model.model.eval()
        paired[arm], probes[arm], books[arm] = score(panel, prices, model, arm)
    h = summarize(paired)
    return {
        "count": len(panel),
        "headline": h,
        "paired": paired,
        "probes": probes,
        "books": books,
        "prefer_second": prefer_second(h) if second else None,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--first")
    parser.add_argument("--second")
    parser.add_argument("--prepare", action="store_true")
    args = parser.parse_args()
    folder = args.folder or Path(tempfile.mkdtemp(prefix="ticket-panel-"))
    folder.mkdir(exist_ok=True)
    if not args.source:
        for month, _ in HISTORY:
            acquire(folder, month, month + "-")
    prices = tapes(args.source or folder)
    panel = cases(prices)
    digest = save_panel(folder, panel)
    if not args.prepare:
        if not args.first:
            parser.error("Provide the first adapter with --first")
        result = run(panel, prices, args.first, args.second)
        result["sha256"] = digest
        with (folder / "transfer.json").open("x") as out:
            json.dump(result, out, allow_nan=False)


if __name__ == "__main__":
    main()
