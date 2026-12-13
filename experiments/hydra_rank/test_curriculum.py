"""Verify the public curriculum and independently derive every action."""

from collections import Counter

from curriculum import curriculum, render
from tickets import LABELS


def test_curriculum():
    rows = curriculum()
    assert len(rows) == len({render(m, t) for m, t, _ in rows}) == 8192
    counts = Counter(frozenset(m.tickets) for m, _, _ in rows)
    assert Counter(counts.values()) == {1: 2048, 2: 3072}
    for m, _, y in rows:
        eligible = [
            (t.gross, -i)
            for i, t in enumerate(m.tickets)
            if t.market not in m.held and t.gross > 15 and t.stop <= m.budget - 15
        ]
        assert y == LABELS[-max(eligible, default=(0, -3))[1]]
