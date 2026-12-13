"""Require six distinct orders, both decisions in each, and a consistent intervention."""

from six_orders import change, evaluate, price_only, rotations
from tickets import CASH, Menu, Ticket


def test_exhaustive():
    a = Menu((Ticket("BTC", 71, 40), Ticket("ETH", 42, 35), Ticket("ZEC", 14, 20)), (), 100)
    b = change(a, 2)
    pairs = list(rotations(a, b))
    assert len({x.tickets for x, _ in pairs}) == 6
    assert all(y.held == ("BTC",) and x.tickets == y.tickets for x, y in pairs)
    menus = [m for pair in pairs for m in pair]
    answers = [m.best() for m in menus]
    assert evaluate(menus, answers)["all_six"] == 1
    answers[1] = CASH
    score = evaluate(menus, answers)
    assert score["pairs"] == 5 and score["eligible_all_six"] == 0


def test_budget_and_tie():
    a = Menu((Ticket("BTC", 70, 80), Ticket("ETH", 30, 40), Ticket("ZEC", 30, 35)), (), 100)
    b = change(a, 1)
    assert b.budget == 60 and b.best() == 1 and price_only(b) == 0
    assert sum(y.tickets[y.best()].market == "ETH" for _, y in rotations(a, b)) == 3
