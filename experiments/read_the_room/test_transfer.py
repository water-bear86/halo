"""Check supplemental probes and split separation without a GPU."""

from collections import Counter
from difflib import SequenceMatcher

from build_challenger import conversations
from challenge_cases import cases
from test_room import normalize
from transfer import CHECKS, PAIRS, probes


def test_transfer_coverage():
    assert len(CHECKS) == 24 and Counter(x[2] for x in CHECKS) == dict.fromkeys("ABCD", 6)
    assert len(PAIRS) == len({p[0] for p in PAIRS}) == 12
    assert all(a[0] != b[0] for _, _, a, b in PAIRS)
    rows = list(probes())
    assert len(rows) == len({x[-1][1]["content"] for x in rows}) == 48


def test_transfer_overlap():
    existing = [(h, m) for _, h, m in conversations()] + [(r.history, r.latest) for r in cases()]
    old = {normalize(x.split(": ", 1)[-1]) for pair in existing for x in pair}
    fresh = [t for _, m, (_, h), (_, j) in PAIRS for t in (m, h, j)]
    for line in fresh:
        text = normalize(line.split(": ", 1)[-1])
        for prior in old:
            match = SequenceMatcher(None, text, prior)
            if match.real_quick_ratio() >= 0.85 and match.quick_ratio() >= 0.85:
                assert match.ratio() < 0.85
