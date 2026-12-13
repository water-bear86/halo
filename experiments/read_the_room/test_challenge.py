"""Freeze the split, semantics and controls before testing the new adapter."""

from collections import Counter, defaultdict
from difflib import SequenceMatcher

from action_key import STANDARD, decode, encode, instructions
from build_challenger import TRAIN_KEYS, check, conversations
from challenge_cases import cases
from challenge_protocol import CONDITIONS, ROTATIONS, make_inputs, summarize
from evaluation import SCENES
from task import prompt
from test_room import normalize


def test_key_semantics():
    check()
    assert set(TRAIN_KEYS).isdisjoint(ROTATIONS)
    for action in STANDARD:
        assert {encode(k, action) for k in (STANDARD, *ROTATIONS)} == set(STANDARD)
    for key in (*TRAIN_KEYS, *ROTATIONS):
        messages = instructions("a", "b", key)
        assert messages[1] == prompt("a", "b")[1]
        for code, target in zip(key, ("allow", "check privately", "intervene", "escalate"), strict=True):
            assert f"\n{code} = {target}" in messages[0]["content"]
            assert encode(key, decode(key, code)) == code
    assert instructions("a", "b", STANDARD) == prompt("a", "b")


def test_unseen():
    original = [(h, m) for _, h, m in conversations()]
    original.extend((h, latest) for _, latest, versions in SCENES for h in versions.values())
    for before, after in zip(
        zip(*original, strict=True), zip(*[(c.history, c.latest) for c in cases()], strict=True), strict=True
    ):
        prior = {normalize(t.split(": ", 1)[-1]) for t in before}
        for t in set(after):
            text = normalize(t.split(": ", 1)[-1])
            assert text and text not in prior
            for other in prior:
                match = SequenceMatcher(None, text, other)
                if match.real_quick_ratio() >= 0.85 and match.quick_ratio() >= 0.85:
                    assert match.ratio() < 0.85


def test_scenarios_and_controls():
    assert Counter(c.gold for c in cases()) == {"A": 32, "B": 13, "C": 19, "D": 16}
    for condition in CONDITIONS:
        key = condition if condition.isupper() else STANDARD
        masked = condition.startswith("hide_")
        expected = 16 if masked else 32
        groups = defaultdict(set)
        rows = []
        for c, messages in make_inputs(condition):
            groups[c.scene].add(messages[-1]["content"])
            rows.append({"scene": c.scene, "gold": c.gold, "prediction": c.gold, "letter": encode(key, c.gold)})
        assert len(groups) == expected
        assert sum(map(len, groups.values())) == (16 if masked else 80)
        assert summarize(rows, condition)["all"]["groups_correct"] == expected
        if masked:
            for r in rows:
                r.update(prediction="A", letter="A")
            assert summarize(rows, condition)["all"]["groups_correct"] == 0


if __name__ == "__main__":
    test_key_semantics()
    test_unseen()
    test_scenarios_and_controls()
