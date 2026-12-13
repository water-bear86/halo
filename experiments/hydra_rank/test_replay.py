"""Financial boundaries and evaluation isolation."""

from collections import Counter
from decimal import Decimal

from challenge import SEEDS, pairs
from generate import training
from replay import CLOCKS, account, forecast, replay, settle, usable
from tickets import CASH, MARKETS, Menu, Ticket


def test_pairs():
    train = [set(menu.tickets) for menu, _, _ in training()]
    for seed in SEEDS:
        group = Counter()
        for kind, a, b in pairs(seed):
            assert a.tickets == b.tickets and a.best() != b.best()
            assert (a.held != b.held) != (a.budget != b.budget)
            group[kind, b.best() == CASH] += 1
            assert all(len(set(a.tickets) & row) < 2 for row in train)
        assert len(group) == 4 and set(group.values()) == {45}


def test_stop_first_and_gap():
    flat = (Decimal(100),) * 4
    both = tuple(map(Decimal, [100, 110, 90, 100]))
    ticket = Ticket("ETH", 70, 50)
    for side in (1, -1):
        result = settle([both, flat, both], 0, ticket, side)
        assert result["net"] == -65 and result["why"] == "stop" and result["end"] == 3
        gap = (Decimal(100 - side),) * 4
        assert settle([flat, flat, gap], 0, ticket, side)["net"] == -115
        assert settle([flat, flat, (Decimal(100 + side * 2),) * 4], 0, ticket, side)["net"] == 85
    assert settle([both] + [flat] * 9, 0, ticket, 1)["net"] == -15


def test_ledger_and_lookback():
    bar = tuple(map(Decimal, ["100", "100.45", "100", "100.4"]))
    assert forecast("BTC", [bar] * 4) == (Ticket("BTC", 40, 45), 1)
    tape = {m: [bar] * 768 for m in MARKETS}
    run = replay(tape, Menu.best)
    assert [x["market"] for x in run["ledger"][:4]] == ["BTC", "ETH", "ZEC", "BTC"]
    assert len(CLOCKS) == 165 and run["ledger"][-1]["end"] == 669
    assert run["metrics"]["correct"] == 165
    assert run["metrics"]["fills"] == 165
    assert run["metrics"]["net_bps"] == 4125
    assert account([])["drawdown_pct"] == 0


def test_mask_is_common_and_uses_whole_settlement_window():
    bar = tuple(map(Decimal, ["100", "100.45", "100", "100.4"]))
    tape = {m: [bar] * 768 for m in MARKETS}
    tape["ZEC"][139] = None
    hidden = {t for t in CLOCKS if not usable(tape, t, settlement=True)}
    assert hidden == {132, 136, 140}
    assert {t for t in CLOCKS if not usable(tape, t, settlement=False)} == {140}
    run = replay(tape, Menu.best)
    assert len(run["choices"]) == 162 and not any(r["start"] <= 139 < r["end"] for r in run["ledger"])
