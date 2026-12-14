"""Signed evidence for a three-way decision. The model owns the side and abstention."""

import calendar
import hashlib
import json
import math
import random
import statistics
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq
from replay import settle
from tickets import FEE, MARKETS, Ticket

TRAIN = ("01", "02", "03", "04")
DEV = ("06",)
TEST = ("07",)
RETRO = ("08", "09", "11")
LOOKBACK = 64
ACTIONS = ("long", "short", "skip")
SEEDS = (127, 271, 419)
BUDGET = 100


@dataclass(frozen=True)
class Signal:
    market: str
    stop: int
    hour: int
    four_hours: int
    body: int
    atr: int
    true_range_percent: int
    band_position: int
    width_percent: int
    volume_percent: int
    rsi: int
    rsi_delta: int
    flow: int
    profile: int
    upper_wick: int
    lower_wick: int
    breakout: int
    close_location: int

    def text(self):
        return (
            f"{self.market} 15m bars. Signed changes in bps: 1h {self.hour:+}, 4h {self.four_hours:+}, "
            f"last body {self.body:+}. ATR14 {self.atr} bps, last range {self.true_range_percent}% of prior ATR. "
            f"Bollinger 20,2 position {self.band_position}% (0 lower, 100 upper), width {self.width_percent}% of prior hour. "
            f"Volume {self.volume_percent}% of prior 20 mean, RSI14 {self.rsi}, 1h RSI change {self.rsi_delta:+}. "
            f"Up minus down volume share 1h {self.flow:+}%, close vs estimated high-volume level {self.profile:+} bps. "
            f"Upper/lower wicks {self.upper_wick}/{self.lower_wick}% of range, close location {self.close_location}%. "
            f"Close outside prior 20-bar range {self.breakout:+} bps (0 inside). Stop {self.stop}, target {2 * self.stop} bps."
        )


def read_month(folder, month):
    if month not in TRAIN + DEV + TEST + RETRO:
        raise ValueError("Month outside protocol")
    manifest = json.loads((folder / "sha256.json").read_text())
    start = datetime(2026, int(month), 1, tzinfo=UTC)
    n = calendar.monthrange(2026, int(month))[1] * 96
    books = {}
    for symbol in MARKETS:
        path = folder / f"{month}-{symbol}.parquet"
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest[path.name]:
            raise ValueError("Price checksum mismatch")
        bars = [None] * n
        last = -1
        for row in pq.ParquetFile(path).read().to_pylist():
            now = row["timestamp"]
            i = int((now - start).total_seconds() // 900)
            if not (
                last < i < n
                and now == start + timedelta(minutes=i * 15)
                and row["interval"] == "15m"
                and row["symbol"] == symbol + "USDT"
            ):
                raise ValueError("Inconsistent candle time or asset")
            last = i
            if row["source_rows"] != 15:
                continue
            o, h, low_price, c, v = (Decimal(str(row[k])) for k in ("open", "high", "low", "close", "volume"))
            if not (0 < low_price <= min(o, c) <= max(o, c) <= h and v >= 0 and h.is_finite() and v.is_finite()):
                raise ValueError("Bad candle")
            bars[i] = (o, h, low_price, c, v)
        books[symbol] = bars
    return books


def movement(end, start):
    return round((end / start - 1) * 10000)


def rsi(closes):
    steps = [y - x for x, y in zip(closes[-15:-1], closes[-14:], strict=True)]
    total = sum(map(abs, steps))
    return round(100 * sum(max(d, 0) for d in steps) / total) if total else 50


def profile_price(bars):
    low = min(x[2] for x in bars)
    high = max(x[1] for x in bars)
    if high == low:
        return low
    bins = [0.0] * 24
    step = (high - low) / len(bins)
    for _, h, low_price, c, v in bars:
        i = min(23, max(0, int(((h + low_price + c) / 3 - low) / step)))
        bins[i] += v
    return low + (bins.index(max(bins)) + 0.5) * step


def indicators(market, history):
    if len(history) != LOOKBACK or None in history:
        raise ValueError("Missing context")
    bars = [tuple(map(float, b)) for b in history]
    o, h, low_price, c, v = bars[-1]
    close = [b[3] for b in bars]
    prev = bars[-21:-1]
    span = h - low_price
    ranges = [max(b[1], a[3]) - min(b[2], a[3]) for a, b in zip(bars[-16:-1], bars[-15:], strict=True)]
    prior_atr = statistics.mean(ranges[:-1])
    band = 4 * statistics.pstdev(close[-20:])
    old = 4 * statistics.pstdev(close[-24:-4])
    hi = max(b[1] for b in prev)
    lo = min(b[2] for b in prev)
    volumes = sum(b[4] for b in prev)
    recent = bars[-4:]
    buy_sell = sum((1 if b[3] > b[0] else -1 if b[3] < b[0] else 0) * b[4] for b in recent)
    volume = sum(b[4] for b in recent)
    stop = max(10, round((max(b[1] for b in history[-4:]) - min(b[2] for b in history[-4:])) * 10000 / history[-1][3]))
    return Signal(
        market,
        stop,
        movement(c, bars[-4][0]),
        movement(c, bars[-16][0]),
        movement(c, o),
        round(statistics.mean(ranges[1:]) * 10000 / c),
        round(100 * ranges[-1] / prior_atr) if prior_atr else 0,
        round(50 + 100 * (c - statistics.mean(close[-20:])) / band) if band else 50,
        round(100 * band / old) if old else 100,
        round(2000 * v / volumes) if volumes else 0,
        rsi(close),
        rsi(close) - rsi(close[:-4]),
        round(100 * buy_sell / volume) if volume else 0,
        movement(c, profile_price(bars)),
        round(100 * (h - max(o, c)) / span) if span else 0,
        round(100 * (min(o, c) - low_price) / span) if span else 0,
        movement(c, hi) if c > hi else movement(c, lo) if c < lo else 0,
        round(100 * (c - low_price) / span) if span else 50,
    )


def order_for(key, seed):
    # Three rotations expose each action at each letter for the same evidence.
    start = (int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) + SEEDS.index(seed)) % 3
    return ACTIONS[start:] + ACTIONS[:start]


def prompt(signal, order, *, words=False):
    if words:
        return (
            "Assess potential momentum using signed changes, volume and rejection evidence. Enter in 15 minutes for up to eight bars. Seek positive net P&L after 15 bps costs.\n"
            + signal.text()
            + "\n"
            + "Answer with one word ("
            + ", ".join(order)
            + "). Choose skip when neither side has an edge."
        )
    return (
        "Choose long, short or skip from momentum, volume and exhaustion evidence. "
        "Seek positive net P&L after 15 bps round trip. Enter in 15 minutes, exit within eight bars. "
        "Skip if neither side has an edge.\n"
        + signal.text()
        + "\n"
        + " ".join(f"{label}. {action}" for label, action in zip("ABC", order, strict=True))
        + ". Reply with one letter."
    )


def opportunities(books, month, limit=None):
    n = len(books[MARKETS[0]])
    for clock in range(LOOKBACK, (limit or n) - 8, 4):
        if any(None in seq[clock - LOOKBACK : clock + 9] for seq in books.values()):
            continue
        for symbol in MARKETS:
            key = f"{month}-{clock}-{symbol}"
            yield key, clock, indicators(symbol, books[symbol][clock - LOOKBACK : clock])


def paths(books, clock, sig):
    # Only for labels and retrospective settlement. No future data is passed to indicators or prompt.
    prices = [bar[:4] for bar in books[sig.market][clock : clock + 9]]
    ticket = Ticket(sig.market, 0, sig.stop)
    outcomes = {}
    for action, side in (("long", 1), ("short", -1)):
        f = settle(prices, 0, ticket, side)
        for field in ("start", "order", "end"):
            f[field] += clock
        outcomes[action] = f
    return outcomes


def label_for(outcomes):
    a, b = (outcomes[k]["net"] for k in ACTIONS[:2])
    if max(a, b) <= 0 or math.isclose(a, b, abs_tol=1e-8):
        return "skip"
    return "long" if a > b else "short"


def build(folder, target, *, words=False):
    rows = []
    counts = dict.fromkeys(ACTIONS, 0)
    seen = set()
    rng = random.Random(127)
    for month in TRAIN:
        books = read_month(folder, month)
        for key, c, sig in opportunities(books, month):
            if sig.stop + FEE > BUDGET or sig.text() in seen:
                continue
            seen.add(sig.text())
            action = label_for(paths(books, c, sig))
            counts[action] += 1
            order = order_for(key, 127)
            rows.append(
                {
                    "prompt": [
                        {"role": "user", "content": prompt(sig, order, words=words)},
                        {"role": "assistant", "content": action if words else "ABC"[order.index(action)]},
                    ]
                }
            )
    rng.shuffle(rows)
    with target.open("x") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    return counts


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]), words=sys.argv[3:] == ["--words"])
