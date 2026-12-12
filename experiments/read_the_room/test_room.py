"""Run offline integrity checks before any model sees either split."""

import json
import re
from collections import defaultdict
from difflib import SequenceMatcher

from build import build, groups
from evaluation import SCENES
from task import ACTIONS


def normalize(text):
    return " ".join(re.findall(r"\w+", text.lower()))


def test_groups():
    seen = defaultdict(dict)
    training = build()
    assert training == build()
    assert len(training) == len({json.dumps(row["messages"][:-1]) for row in training})
    for group, label, history, latest in groups():
        assert label in ACTIONS
        assert label not in seen[group]
        seen[group][label] = latest
        assert history and latest
    assert all(len(set(texts.values())) == 1 for texts in seen.values())
    assert set(ACTIONS) == {label for g in seen.values() for label in g}
    assert len({name for name, _, _ in SCENES}) == len(SCENES)
    assert all(len(set(h.values())) == len(h) >= 2 and set(h) <= set(ACTIONS) for _, _, h in SCENES)


def test_novel_scenes():
    targets = {normalize(end.split(": ", 1)[1]) for _, _, _, end in groups()}
    histories = {normalize(hist) for _, _, hist, _ in groups()}
    for _, latest, histories_by_label in SCENES:
        text = normalize(latest.split(": ", 1)[1])
        assert text and text not in targets
        assert max(SequenceMatcher(None, text, t).ratio() for t in targets) < 0.87
        assert all(normalize(h) not in histories for h in histories_by_label.values())


def test_no_real_identifiers():
    for item in [build(), SCENES]:
        assert not re.search(r"https?://|<@!?\d+>|\d{10,}|\b\S+@\S+\.\S+", json.dumps(item))


if __name__ == "__main__":
    test_groups()
    test_novel_scenes()
    test_no_real_identifiers()
