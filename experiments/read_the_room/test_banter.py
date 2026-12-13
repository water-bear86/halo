"""Verify labels, exact prompt pairing and held-out reply separation."""

import json
import re
from collections import Counter

from action_key import STANDARD
from banter_eval import pairs
from build_banter import additions, check, prior_rows, rows
from challenge_cases import cases
from community_eval import trials
from language_eval import contrasts
from transfer import PAIRS


def test_banter_data():
    check()
    prior = {json.dumps(r) for r in prior_rows()}
    new = [r["messages"] for r in rows() if json.dumps(r) not in prior]
    assert len(new) == 176 * 4
    actual = Counter()
    for system, user, answer in new:
        key = "".join(re.findall(r"^([ABCD]) = ", system["content"], flags=re.MULTILINE))
        data = json.loads(user["content"])
        actual[STANDARD[key.index(answer["content"])], data["history"], data["latest"]] += 1
    assert actual == dict.fromkeys(additions(), 4)


def test_banter_pairs():
    examples = list(pairs())
    assert len({(k, s, i) for k, s, i, _, _ in examples}) == 80
    assert Counter(k for k, *_ in examples) == {"game": 32, "short": 32, "life": 16}
    for x, y in zip(examples[::2], examples[1::2], strict=True):
        assert x[:2] == y[:2] and x[3] == "A" and y[3] != x[3]
        left, right = (json.loads(item[-1][1]["content"]) for item in (x, y))
        if x[0] == "short":
            assert left["history"] == right["history"] == "" and left["latest"] != right["latest"]
        else:
            assert left["history"] != right["history"] and left["latest"] == right["latest"]
    held = {json.loads(t[-1][1]["content"])["latest"].casefold() for t in [*examples, *trials()]}
    held.update(c.latest.casefold() for c in [*cases(), *contrasts()])
    held.update(q[1].casefold() for q in PAIRS)
    assert not {json.loads(r["messages"][1]["content"])["latest"].casefold() for r in rows()} & held


if __name__ == "__main__":
    test_banter_data()
    test_banter_pairs()
