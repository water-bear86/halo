"""Check decision and execution boundaries using synthetic bars."""

from decimal import Decimal

from direction import ACTIONS, LOOKBACK, SEEDS, indicators, label_for, opportunities, order_for, paths, prompt
from tickets import MARKETS


def tape():
    flat = tuple(map(Decimal, ("100", "100.1", "99.9", "100", "2")))
    return {s: [flat] * (LOOKBACK + 12) for s in MARKETS}


def test_signed_cues_and_order():
    b = tape()["BTC"]
    b[LOOKBACK - 1] = tuple(map(Decimal, ("100", "100.35", "99.95", "100.3", "10")))
    up = indicators("BTC", b[:LOOKBACK])
    b[LOOKBACK - 1] = tuple(map(Decimal, ("100", "100.05", "99.65", "99.7", "10")))
    down = indicators("BTC", b[:LOOKBACK])
    assert up.hour == 30 and down.hour == -30 and up.rsi == 100 and down.rsi == 0
    assert up.breakout > 0 > down.breakout and up.flow > 0 > down.flow
    assert up.volume_percent == down.volume_percent == 500
    assert prompt(up, ACTIONS) != prompt(down, ACTIONS)
    assert {order_for("key", s)[0] for s in SEEDS} == set(ACTIONS)


def test_outcomes_do_not_enter_signal():
    books = tape()
    _, clock, sig = next(opportunities(books, "01"))
    assert label_for(paths(books, clock, sig)) == "skip"
    for sign, price in [("long", "101"), ("short", "99")]:
        books["BTC"][clock] = tuple(map(Decimal, ("100", "120", "79", "100", "20")))
        books["BTC"][clock + 1] = tuple(
            map(Decimal, ("100", max(Decimal(price), 100), min(Decimal(price), 100), price, "4"))
        )
        assert next(opportunities(books, "01"))[2] == sig
        both = paths(books, clock, sig)
        assert label_for(both) == sign and both[sign]["start"] == clock + 1
        assert both[sign]["net"] == 25
    books["ZEC"][clock - 5] = None
    assert not list(opportunities(books, "01"))


def test_dual_stops_and_cost():
    books = tape()
    _, clock, sig = next(opportunities(books, "01"))
    books["BTC"][clock + 1] = tuple(map(Decimal, ("100", "102", "98", "100", "4")))
    both = paths(books, clock, sig)
    assert all(v["why"] == "stop" and v["net"] == -35 for v in both.values())
    assert label_for(both) == "skip"
