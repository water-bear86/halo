"""Ensure market splits stay disjoint and the selection rule cannot be relaxed."""

from dataclasses import replace

from markets import category, ordered
from tickets import Menu, Ticket
from transfer import by_group, prefer_second


def test_permutation():
    a = Menu((Ticket("BTC", 71, 40), Ticket("ETH", 42, 35), Ticket("ZEC", 14, 20)), (), 100)
    b = replace(a, held=("BTC",))
    c = replace(a, budget=50)
    d = replace(a, budget=75)
    pairs = [(category(a, target), a, target) for target in (b, c, d)]
    assert [k for k, _, _ in pairs] == ["switch", "switch", "stable"]
    record = by_group(pairs, [0, 1, 0, 1, 0, 0])
    assert record["metrics"]["stable"] == 1 and record["metrics"]["switch"] == 2
    for _, _, _, x, y in ordered([("08", 900, "switch", a, b)], 127):
        assert x.tickets == y.tickets and x.tickets[x.best()].market == "BTC" and y.tickets[y.best()].market == "ETH"


def test_selection():
    a = {"percent": 50, "all_orders": 100, "unsafe": 4}
    b = {"percent": 51, "all_orders": 101, "unsafe": 4}
    assert prefer_second({"first": a, "second": b})
    for k, v in [("percent", 50), ("all_orders", 100), ("unsafe", 5)]:
        assert not prefer_second({"first": a, "second": b | {k: v}})
