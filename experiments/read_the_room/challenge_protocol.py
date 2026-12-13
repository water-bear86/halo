"""Fresh contrasts. Score full groups, then test response-key and context dependence."""

from collections import Counter

from action_key import STANDARD, decode, instructions
from challenge_cases import cases
from metrics import score

ROTATIONS = ("BCDA", "CDAB", "DABC")
CONDITIONS = (STANDARD, *ROTATIONS, "hide_history", "hide_reply")
SEEDS = (127, 271, 419)
ARMS = ("stock", "pilot", "challenger")


def make_inputs(condition):
    """A hidden control uses one shared input per group on the axis being hidden."""
    if condition not in CONDITIONS:
        raise ValueError(condition)
    hide = condition.startswith("hide_")
    key = STANDARD if hide else condition
    for case in cases():
        if hide and condition != "hide_" + case.axis:
            continue
        history = "" if condition == "hide_history" else case.history
        latest = "" if condition == "hide_reply" else case.latest
        yield case, instructions(history, latest, key)


def summarize(predictions, condition):
    keys = [(r["scene"], r["gold"]) for r in predictions]
    if Counter(keys) != Counter((c.scene, c.gold) for c, _ in make_inputs(condition)):
        raise ValueError("Decision inventory mismatch")
    key = STANDARD if condition.startswith("hide_") else condition
    for r in predictions:
        if r["prediction"] != decode(key, r["letter"]):
            raise ValueError("Mapping error")
    by_axis = {}
    for axis in ("history", "reply"):
        rows = [r for r in predictions if r["scene"].startswith(axis + "-")]
        if rows:
            by_axis[axis] = score(rows)
    return {"all": score(predictions), **by_axis}
