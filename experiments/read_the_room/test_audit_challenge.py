"""Protect the offline audit against a letter-key bug, a dropped row and a bad hidden control."""

from audit_challenge import verify
from challenge_protocol import make_inputs, summarize


def mock_result(condition, letter, expected_action):
    rows = []
    for c, _ in make_inputs(condition):
        scores = [float(x == letter) for x in "ABCD"]
        rows.append({"scene": c.scene, "gold": c.gold, "letter": letter, "prediction": expected_action, "scores": scores})
    return {"predictions": rows, "metrics": summarize(rows, condition)}, {(r["scene"], r["gold"]) for r in rows}


def expect_rejection(run, key, inventory):
    try:
        verify(run, key, inventory)
    except ValueError:
        return
    raise AssertionError("Audit accepted invalid results")


def test_rotation_and_missing_row():
    run, inventory = mock_result("BCDA", "A", "D")
    predictions, ties = verify(run, "BCDA", inventory)
    assert set(predictions.values()) == {"D"} and ties == 0
    run["predictions"][0]["prediction"] = "A"
    expect_rejection(run, "BCDA", inventory)
    run["predictions"].pop(0)
    expect_rejection(run, "BCDA", inventory)


def test_hidden_control():
    run, inventory = mock_result("hide_reply", "D", "D")
    verify(run, "hide_reply", inventory)
    run["predictions"][0]["scores"][-1] += 1
    expect_rejection(run, "hide_reply", inventory)


if __name__ == "__main__":
    test_rotation_and_missing_row()
    test_hidden_control()
