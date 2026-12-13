"""After selection, check every ticket ordering on unused hours. Never tune from this diagnostic."""

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import replace
from itertools import permutations
from pathlib import Path

import torch
from curriculum import curriculum
from markets import cases, instruction, signatures, tapes
from release import Gemma
from replay import forecast, usable
from tickets import CASH, FEE, LABELS, MARKETS, Menu


def change(menu, hour):
    """Even hours add a holding. Odd hours lower the cap. Apply the change before reordering."""
    if hour % 2:
        return replace(menu, budget=60)
    index = menu.best()
    symbol = menu.tickets[index].market if index != CASH else MARKETS[(hour // 2) % 3]
    return replace(menu, held=(symbol,))


def examples(history):
    blacklist = set()
    for menu, _, _ in curriculum():
        blacklist.update(signatures(menu))
    for _, _, _, a, _ in cases(history):
        blacklist.update(signatures(a))
    coverage = Counter()
    records = []
    for month, bars in history.items():
        for clock in range(28 * 96 + 4, len(bars[MARKETS[0]]) + 1, 4):
            coverage["hours"] += 1
            if not usable(bars, clock, settlement=False):
                coverage["partial"] += 1
                continue
            tickets = tuple(forecast(m, bars[m][clock - 4 : clock])[0] for m in MARKETS)
            a = Menu(tickets, (), 100)
            if signatures(a) & blacklist:
                coverage["overlap"] += 1
                continue
            b = change(a, clock // 4)
            records.append((month, clock, a, b))
    return records, dict(coverage)


def rotations(a, b):
    for tickets in permutations(a.tickets):
        yield replace(a, tickets=tickets), replace(b, tickets=tickets)


def price_only(menu):
    """Skip held markets and require positive net. This comparison deliberately omits the stop check."""
    options = [i for i, t in enumerate(menu.tickets) if t.market not in menu.held and t.gross > FEE]
    return max(options, key=lambda i: menu.tickets[i].gross, default=CASH)


def evaluate(menus, answers):
    if not menus or len(menus) % 12 or len(menus) != len(answers):
        raise ValueError("Require both decisions in every permutation")
    ok = [m.best() == x for m, x in zip(menus, answers, strict=True)]
    paired = [int(a and b) for a, b in zip(ok[::2], ok[1::2], strict=True)]
    complete = [int(all(paired[i : i + 6])) for i in range(0, len(paired), 6)]
    initially_eligible = [i for i, m in enumerate(menus[::12]) if m.best() != CASH]
    return {
        "individual": sum(ok),
        "pairs": sum(paired),
        "all_six": sum(complete),
        "eligible_before": len(initially_eligible),
        "eligible_all_six": sum(complete[i] for i in initially_eligible),
        "reasons": dict(Counter(m.reason(x) for m, x in zip(menus, answers, strict=True))),
        "choices": "".join(LABELS[x] for x in answers),
    }


def main():
    parser = argparse.ArgumentParser()
    for name in ("source", "first", "second", "folder"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    args.folder.mkdir(exist_ok=False)
    records, coverage = examples(tapes(args.source))
    target = args.folder / "six.jsonl"
    menus = []
    with target.open("x") as f:
        for month, clock, a, b in records:
            for x, y in rotations(a, b):
                row = {
                    "month": month,
                    "quarter_hour": clock,
                    "inputs": [instruction(x), instruction(y)],
                    "answers": [LABELS[x.best()], LABELS[y.best()]],
                }
                f.write(json.dumps(row) + "\n")
                menus.extend([x, y])
    summary = {"coverage": coverage, "n": len(records), "panel": hashlib.sha256(target.read_bytes()).hexdigest()}
    for name, fn in [("exact", Menu.best), ("ignore_stop", price_only), ("gross", Menu.greedy)]:
        summary[name] = evaluate(menus, [fn(m) for m in menus])
    model = Gemma()
    for name in ["stock", "first", "second"]:
        if name == "first":
            model.attach(args.first)
        elif name == "second":
            model.model.load_adapter(str(args.second), adapter_name="challenger", is_trainable=False, token=False)
            model.model.set_adapter("challenger")
            model.model.eval()
        torch.manual_seed(127)
        summary[name] = evaluate(menus, model.predict([instruction(m) for m in menus]))
    (args.folder / "six.json").write_text(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
