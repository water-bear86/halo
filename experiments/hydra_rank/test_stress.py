"""Cross-scenario coupling and bar continuity."""

from replay import replay
from stress import REGIMES, simulate
from tickets import MARKETS, Menu


def test_shocks():
    first, flat, last = (simulate(rho) for _, rho in REGIMES)
    for key in MARKETS:
        assert len(first[key]) == 672
        assert first[key][:4] == flat[key][:4] == last[key][:4]
        assert first[key][7] != last[key][7]
        for ohlc in [first[key], flat[key], last[key]]:
            assert all(a[3] == b[0] for a, b in zip(ohlc[:-1], ohlc[1:], strict=True))
            assert all(0 < lo <= min(o, c) <= max(o, c) <= hi for o, hi, lo, c in ohlc)
    assert replay(flat, Menu.best)["metrics"]["correct"] == 165
