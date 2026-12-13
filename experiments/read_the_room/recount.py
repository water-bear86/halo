"""Recompute the paired report using the saved four logits, without model libraries."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from action_key import STANDARD
from audit_challenge import verify
from challenge_protocol import CONDITIONS, SEEDS, make_inputs, summarize
from transfer import probes


def recount(data):
    report = {}
    paired = {}
    for arm in ("stock", "challenger"):
        observed = data[arm]
        if set(observed) != {*CONDITIONS, "transfer"}:
            raise ValueError("Missing or extra condition")
        ties = 0
        correct, complete = [], []
        for cond in CONDITIONS:
            inventory = {(c.scene, c.gold) for c, _ in make_inputs(cond)}
            for seed, run in zip(SEEDS, observed[cond], strict=True):
                pred, count = verify(run, cond, inventory)
                if seed != run["seed"] or paired.setdefault((cond, seed), list(pred)) != list(pred):
                    raise ValueError("Unexpected order or pairing")
                if summarize(run["predictions"], cond) != run["metrics"]:
                    raise ValueError("Condition or group mismatch")
                ties += count
                if cond == STANDARD:
                    correct.append(sum(gold == action for (_, gold), action in pred.items()))
                    complete.append(len({k[0] for k in pred} - {s for (s, g), a in pred.items() if a != g}))
        groups = defaultdict(list)
        for row, (task, scene, gold, _) in zip(observed["transfer"], probes(), strict=True):
            logits = row["scores"]
            if len(logits) != 4 or not all(map(math.isfinite, logits)):
                raise ValueError("Invalid probe logits")
            answer = STANDARD[logits.index(max(logits))]
            if (row["task"], row["scene"], row["gold"], row["prediction"]) != (task, scene, gold, answer):
                raise ValueError("Check probe inventory or argmax")
            groups[task, scene].append(gold == answer)
            ties += logits.count(max(logits)) > 1
        totals = {
            "complete_groups_of_32": complete,
            "correct_of_80": correct,
            "complete_pairs_of_12": sum(all(v) for (t, _), v in groups.items() if t == "boundary"),
            "general_of_24": sum(all(v) for (t, _), v in groups.items() if t == "general"),
        }
        if data["headline"][arm] != totals:
            raise ValueError("Headline mismatch")
        report[arm] = {**totals, "tied_rows_including_controls": ties}
    return report


if __name__ == "__main__":
    sys.stdout.write(json.dumps(recount(json.loads(Path(sys.argv[1]).read_text())), indent=2) + "\n")
