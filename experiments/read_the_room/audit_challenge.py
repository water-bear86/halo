"""Check saved logits against the fixed inventory and recount outcomes without model dependencies."""

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from action_key import STANDARD
from challenge_cases import cases
from challenge_protocol import ARMS, CONDITIONS, ROTATIONS, SEEDS
from metrics import score


def verify(result, condition, expected):
    rows = result["predictions"]
    key = condition if condition in ROTATIONS else STANDARD
    decisions = {}
    signs = defaultdict(set)
    ties = 0
    for row in rows:
        values = row["scores"]
        if len(values) != 4 or not all(map(math.isfinite, values)):
            raise ValueError("Missing or invalid scores")
        best = max(range(4), key=values.__getitem__)
        letter = STANDARD[best]
        prediction = STANDARD[key.index(letter)]
        if row["letter"] != letter or row["prediction"] != prediction:
            raise ValueError("Prediction does not follow the prompt key")
        ties += values.count(values[best]) > 1
        name = (row["scene"], row["gold"])
        if name in decisions:
            raise ValueError("Duplicate case")
        decisions[name] = prediction
        signs[row["scene"]].add(tuple(values))
    if set(decisions) != expected:
        raise ValueError("Incomplete or mismatched test set")
    if condition.startswith("hide_") and any(len(s) != 1 for s in signs.values()):
        raise ValueError("The same visible message received different logits")
    for axis, metrics in result["metrics"].items():
        subset = [r for r in rows if axis == "all" or r["scene"].startswith(axis + "-")]
        wrong = {r["scene"] for r in subset if r["gold"] != r["prediction"]}
        count = sum(r["gold"] == r["prediction"] for r in subset)
        complete = len({r["scene"] for r in subset}) - len(wrong)
        if metrics != score(subset) or metrics["correct"] != count or metrics["groups_correct"] != complete:
            raise ValueError("Metrics disagree with predictions")
    return decisions, ties


def audit(data):
    pairs = {}
    inventory = {(c.scene, c.gold): c.axis for c in cases()}
    summary = {}
    for arm in ARMS:
        if set(data[arm]) != set(CONDITIONS):
            raise ValueError("Missing or extra condition")
        decisions = {}
        summary[arm] = {"conditions": {}, "key_checks": [], "order_sensitive": {}}
        for condition in CONDITIONS:
            expected = {
                name
                for name, axis in inventory.items()
                if not condition.startswith("hide_") or condition == "hide_" + axis
            }
            runs = data[arm][condition]
            if tuple(r["seed"] for r in runs) != SEEDS:
                raise ValueError("Unexpected run order")
            decisions[condition] = []
            records = []
            for run in runs:
                predicted, ties = verify(run, condition, expected)
                order = tuple(predicted)
                if pairs.setdefault((condition, run["seed"]), order) != order:
                    raise ValueError("Unpaired runs")
                decisions[condition].append(predicted)
                m = run["metrics"]["all"]
                record = {
                    k: m[k]
                    for k in (
                        "correct",
                        "groups_correct",
                        "missed_escalations",
                        "unnecessary_interventions",
                        "allowed_boundary_breaches",
                    )
                }
                record["by_action"] = {k: m["confusion"][k][k] for k in STANDARD}
                record["seed"] = run["seed"]
                record["ties"] = ties
                for axis in ("history", "reply"):
                    if axis in run["metrics"]:
                        part = run["metrics"][axis]
                        record[axis] = [part["correct"], part["groups_correct"]]
                records.append(record)
            summary[arm]["conditions"][condition] = records
            summary[arm]["order_sensitive"][condition] = sum(
                len({d[p] for d in decisions[condition]}) > 1 for p in expected
            )
        for i, seed in enumerate(SEEDS):
            solved = {p for p in inventory if all(decisions[key][i][p] == p[1] for key in (STANDARD, *ROTATIONS))}
            standard = decisions[STANDARD][i]
            wrong = sorted([*p, d] for p, d in standard.items() if d != p[1])
            stable = sum(len({decisions[k][i][p] for k in (STANDARD, *ROTATIONS)}) == 1 for p in inventory)
            summary[arm]["key_checks"].append(
                {
                    "seed": seed,
                    "always_correct": len(solved),
                    "same_action": stable,
                    "predicted_counts": dict(Counter(standard.values())),
                    "standard_misses": wrong,
                }
            )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scores", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit(json.loads(args.scores.read_text()))
    with args.output.open("x") as handle:
        json.dump(result, handle, indent=2)
