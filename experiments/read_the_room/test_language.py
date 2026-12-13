"""Protect action semantics and separation across conversations and evaluation sets."""

import json
import re
from collections import Counter, defaultdict

from action_key import STANDARD
from build_challenger import TRAIN_KEYS, conversations
from build_language import additions, check, rows, terms
from challenge_cases import cases
from language_eval import contrasts
from transfer import probes


def test_language_labels():
    check()
    added = list(additions())
    assert len(added) == 1180
    for index, (_, word) in enumerate(terms()):
        group = added[index * 4 : index * 4 + 4]
        assert all(word in m for _, _, m in group)
        assert group[0][2] == group[1][2] and group[0][1] != group[1][1]
        assert group[0][0] != group[1][0]
        assert "A" in {label for label, _, _ in group}
        assert {label for label, _, _ in group} & {"C", "D"}
    gold = {(h, m): a for a, h, m in [*conversations(), *added]}
    inventory = defaultdict(set)
    for row in rows():
        system, user, answer = row["messages"]
        key = "".join(re.findall(r"^([ABCD]) = ", system["content"], flags=re.MULTILINE))
        data = json.loads(user["content"])
        exchange = data["history"], data["latest"]
        assert answer["content"] == key[STANDARD.index(gold[exchange])]
        inventory[exchange].add(key)
    assert len(inventory) == len(gold) == 1546
    assert all(keys == set(TRAIN_KEYS) for keys in inventory.values())


def test_language_split():
    pairs = list(contrasts())
    assert Counter(c.axis for c in pairs) == {"reply": 32, "history": 32}
    assert len({(c.scene, c.gold) for c in pairs}) == len(pairs) == 64
    assert set(Counter(c.scene for c in pairs).values()) == {2}
    assert {c.gold for c in pairs} == set(STANDARD)
    held = [(c.history, c.latest) for c in [*pairs, *cases()]]
    for task, _, _, messages in probes():
        if task == "boundary":
            data = json.loads(messages[1]["content"])
            held.append((data["history"], data["latest"]))
    train = [(h, m) for _, h, m in [*conversations(), *additions()]]
    for column in (0, 1):
        assert not {row[column].casefold() for row in train} & {row[column].casefold() for row in held}


if __name__ == "__main__":
    test_language_labels()
    test_language_split()
