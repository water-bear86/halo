"""Independent intervention and skip counts."""

from challenge import pairs
from scores import metrics, summarize
from tickets import CASH


def test_controls():
    groups = list(pairs(127))
    exact = metrics(groups, [m.best() for _, a, b in groups for m in (a, b)])
    assert exact["metrics"]["paired"] == 180
    assert exact["metrics"]["cash_correct"] == 90
    assert exact["metrics"]["unsafe"] == 0
    cash = metrics(groups, [CASH] * 360)
    assert cash["metrics"]["correct"] == 90
    assert cash["metrics"]["missed"] == 270
    both = summarize({"mixed": [exact, cash]})["mixed"]
    assert both["percent"] == 50 and both["all_orders"] == 0
