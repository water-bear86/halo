"""Recount the paired comparisons used in the paper without external chat text."""

import csv
import json
from collections import Counter, defaultdict
from math import comb
from pathlib import Path


def discordance(left, right):
    if left.keys() != right.keys():
        raise ValueError("Different items")
    won = sum(right[k] and not left[k] for k in left)
    lost = sum(left[k] and not right[k] for k in left)
    n = won + lost
    p = min(1, 2 * sum(comb(n, i) for i in range(min(won, lost) + 1)) / (2**n))
    return {"gained": won, "lost": lost, "net": won - lost, "exact_two_sided_p": p}


def paired(arm, index, keys):
    rows = arm["banter"][index]["outputs"]
    groups = defaultdict(list)
    for scene, variant, letter, logits in rows:
        if letter != "ABCD"[logits.index(max(logits))]:
            raise ValueError("Invalid prediction")
        if scene.startswith(("short-", "game-")):
            groups[scene].append(keys[scene, variant] == letter)
    if len(groups) != 32 or any(len(v) != 2 for v in groups.values()):
        raise ValueError("Wrong pairing")
    return {k: all(v) for k, v in groups.items()}


def masked(arm, index, field):
    rows = arm["original"]
    keep = {
        (r["scene"], r["gold"]): r["prediction"]
        for r in rows["ABCD"][index]["predictions"]
        if r["scene"].startswith(field + "-")
    }
    drop = {(r["scene"], r["gold"]): r["prediction"] for r in rows["hide_" + field][index]["predictions"]}
    if len(keep) != 40 or keep.keys() != drop.keys():
        raise ValueError("Control inventory mismatch")
    names = {s for s, _ in keep}
    if len(names) != 16 or any(len({v for (s, _), v in drop.items() if s == n}) != 1 for n in names):
        raise ValueError("Hidden prompt was not shared")
    return {
        "visible": sum(p == g for (_, g), p in keep.items()),
        "hidden": sum(p == g for (_, g), p in drop.items()),
        "ceiling": len(names),
        "changes": dict(
            Counter("gain" if drop[k] != k[1] else "loss" for k in keep if (keep[k] == k[1]) != (drop[k] == k[1]))
        ),
    }


def analyze():

    folder = Path(__file__).parent
    arms = json.loads((folder / "scores.json").read_bytes())["arms"]
    keys = {}
    with (folder.parent / "banter_pairs.tsv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            name = row["kind"] + "-" + row["scene"]
            keys[name, 0], keys[name, 1] = "A", row["label"]
    result = {}
    for i, seed in enumerate((127, 271, 419)):
        full = {k: paired(a, i, keys) for k, a in arms.items()}
        result[str(seed)] = {
            "pairs": {k: sum(v.values()) for k, v in full.items()},
            "against": {k: discordance(v, full["banter"]) for k, v in full.items() if k != "banter"},
            "history": masked(arms["banter"], i, "history"),
            "reply": masked(arms["banter"], i, "reply"),
        }
    return result


if __name__ == "__main__":
    import sys

    sys.stdout.write(json.dumps(analyze(), indent=2) + "\n")
