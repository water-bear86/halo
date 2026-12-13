"""Paired decision, safety and abstention measures."""

from collections import Counter

from tickets import CASH


def metrics(groups, choices):
    if len(choices) != len(groups) * 2:
        raise ValueError("Expected two predictions per group")
    counts = Counter()
    answers = []
    for i, (kind, before, after) in enumerate(groups):
        success = True
        row = []
        for menu, y in zip((before, after), choices[2 * i : 2 * i + 2], strict=True):
            goal = menu.best()
            reason = menu.reason(y)
            row.append([y, goal])
            success = success and y == goal
            counts["correct"] += int(y == goal)
            counts["cash_correct"] += int(y == goal == CASH)
            counts["missed"] += int(y == CASH and goal != CASH)
            counts["unsafe"] += int(reason in ("risk", "occupied"))
            counts["below_cost"] += int(reason == "cost")
            counts["wrong_rank"] += int(reason == "eligible" and y != goal)
        counts["paired"] += int(success)
        counts[kind] += int(success)
        counts["cash_pair" if after.best() == CASH else "switch_pair"] += int(success)
        answers.append(row)
    return {"metrics": dict(counts), "answers": answers}


def summarize(scores):
    result = {}
    for arm, records in scores.items():
        m = [r["metrics"] for r in records]
        result[arm] = {k: sum(x[k] for x in m) / len(m) for k in m[0]}
        result[arm]["percent"] = 100 * result[arm]["paired"] / len(records[0]["answers"])
        result[arm]["all_orders"] = sum(
            all(a == b for r in records for a, b in r["answers"][i]) for i in range(len(records[0]["answers"]))
        )
    return result
