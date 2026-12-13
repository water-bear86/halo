"""Exercise fee boundaries, occupancy, ordering and the released dataset."""

from collections import Counter

from generate import training
from tickets import CASH, LABELS, Menu, Ticket, prompt


def test_boundary():
    tickets = (Ticket("BTC", 15, 1), Ticket("ETH", 16, 85), Ticket("ZEC", 100, 86))
    assert Menu(tickets, (), 100).best() == 1
    assert Menu(tickets, ("ETH",), 100).best() == CASH
    assert Menu(tickets, (), 101).best() == 2
    assert Menu(tickets, (), 99).best() == CASH


def test_training():
    rows = list(training())
    assert Counter(x[2] for x in rows) == dict.fromkeys(LABELS, 512)
    assert len({prompt(m, layout) for m, layout, _ in rows}) == 2048
    for m, _, label in rows:
        net = [t.gross - 15 if t.market not in m.held and t.stop <= m.budget - 15 else -1 for t in m.tickets]
        expected = net.index(max(net)) if max(net) > 0 else CASH
        assert label == LABELS[expected]
