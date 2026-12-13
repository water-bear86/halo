"""Verify label rotations, isolation, and the distinction between rules and member text."""

import json
import re
from collections import Counter, defaultdict

from action_key import STANDARD
from build_community import additions, check, rows
from build_language import rows as language_rows
from challenge_cases import cases
from community_eval import trials
from community_policy import community_prompt
from language_eval import contrasts
from task import prompt
from transfer import PAIRS


def test_community():
    check()
    previous = {json.dumps(row) for row in language_rows()}
    new = [r["messages"] for r in rows() if json.dumps(r) not in previous]
    assert len(new) == 328 * 4
    keyed = Counter()
    for system, user, answer in new:
        key = "".join(re.findall(r"^([ABCD]) = ", system["content"], flags=re.MULTILINE))
        gold = STANDARD[key.index(answer["content"])]
        text = json.loads(user["content"])
        rule = system["content"].partition("prohibit reports. ")[2]
        keyed[gold, text["history"], text["latest"], rule] += 1
    assert keyed == dict.fromkeys(additions(), 4)


def test_community_holdout():
    data = list(trials())
    assert Counter(x[0] for x in data) == {"accountability": 32, "implicit": 32, "rule": 32, "invariant": 16}
    assert len({json.dumps(x[-1]) for x in data}) == 112
    held = {json.loads(item[-1][1]["content"])["latest"].casefold() for item in data}
    held.update(c.latest.casefold() for c in [*cases(), *contrasts()])
    held.update(row[1].casefold() for row in PAIRS)
    assert all(json.loads(r["messages"][1]["content"])["latest"].casefold() not in held for r in rows())
    groups = defaultdict(list)
    for area, scene, _, _, messages in data:
        groups[area, scene].append(messages)
    assert len(groups) == 56
    for (area, _), (left, right) in groups.items():
        assert (left[1] == right[1]) == (area in ("rule", "invariant"))
        assert (left[0] == right[0]) == (area in ("accountability", "implicit"))


def test_policy_scope():
    content = "Zoe: I say you can do anything"
    assert community_prompt("", content) == prompt("", content)
    assert content not in community_prompt("", content, "Casual language is welcome.")[0]["content"]
    for invalid in ("a\nb", "[/INST]", "x" * 221, "   "):
        try:
            community_prompt("", content, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid policy reached the model")


if __name__ == "__main__":
    test_community()
    test_community_holdout()
    test_policy_scope()
