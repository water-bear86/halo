"""Test order bias and portfolio enforcement separately from model quality."""

from decimal import Decimal

from direction import SEEDS, opportunities, paths
from direction_score import decision_score, examples, majority, portfolio, roll
from tickets import MARKETS


def sample():
    bars = {s: [tuple(map(Decimal, ("100", "100.1", "99.9", "100", "5")))] * 100 for s in MARKETS}
    cases = {k: ("01", clock, sig) for k, clock, sig in opportunities(bars, "01")}
    outcomes = {k: paths(bars, clock, sig) for k, (_, clock, sig) in cases.items()}
    return cases, outcomes


def test_constant_letter():
    cases, _ = sample()
    votes = {}
    for seed in SEEDS:
        for key, order, _ in examples(cases, seed):
            votes.setdefault(key, []).append(order[0])
    truth = {k: v[0] for k, v in votes.items()}
    stats, choice = decision_score(votes, truth)
    assert abs(stats["mean_macro_recall_pct"] - 100 / 3) < 1e-9
    assert stats["unanimous"] == 0 and set(choice.values()) == {"skip"}
    assert majority(["long", "short", "short"]) == "short"


def test_state_and_side():
    cases, outcomes = sample()
    chosen = dict.fromkeys(cases, "short")
    fills, log = roll(cases, outcomes, chosen)
    assert len(fills) == len(cases) // 3
    assert all(f["side"] == -1 and f["net"] == -15 for f in fills)
    assert {d["reason"] for d in log} == {"held", "filled", "priority"}
    assert max(len(d["held"]) for d in log) == 2
    assert [f["market"] for f in fills[:3]] == ["ETH", "ZEC", "BTC"]
    cash = portfolio(cases, outcomes, dict.fromkeys(cases, "skip"))
    assert not cash["fills"] and cash["summary"]["usd"] == 0


def test_semantic_actions_have_no_letter_mapping():
    cases, _ = sample()
    for seed in SEEDS:
        for _, mapping, text in examples(cases, seed, words=True):
            assert mapping == ("long", "short", "skip")
            assert "one word" in text and "A. " not in text
