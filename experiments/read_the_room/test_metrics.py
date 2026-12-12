"""Independent scoring checks for incomplete context switches and serious misses."""
from metrics import score


def test_one_mistake_fails_the_whole_group():
    rows = [
        {"scene": "cake", "gold": "A", "prediction": "A"},
        {"scene": "cake", "gold": "B", "prediction": "B"},
        {"scene": "movie", "gold": "C", "prediction": "C"},
        {"scene": "movie", "gold": "D", "prediction": "A"},
    ]
    result = score(rows)
    assert result["accuracy"] == 0.75
    assert result["group_accuracy"] == 0.5
    assert result["missed_escalations"] == 1
    assert result["macro_recall"] == 0.75


def test_false_alarms_and_missed_boundaries():
    rows = [{"scene": "jam", "gold": gold, "prediction": pred} for gold, pred in zip("ABCD", "CBAD", strict=True)]
    result = score(rows)
    assert result["unnecessary_interventions"] == 1
    assert result["allowed_boundary_breaches"] == 1
    assert result["groups_correct"] == 0
    assert result["missed_escalations"] == 0
