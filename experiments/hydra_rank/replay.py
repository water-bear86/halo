"""Small delayed paper exchange for a frozen spot-price proxy."""

import hashlib
import math
from collections import Counter
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq
from tickets import CASH, FEE, MARKETS, Menu, Ticket

ORIGIN = datetime(2026, 12, 1, tzinfo=UTC)
CLOCKS = range(4, 4 * 166, 4)
SOURCE = "841a927536188d93d0e7d982654d7672d6c850a1"
DIGESTS = (
    "f10099ba7c22502f05319f72c2ed9f7278fb1da518c28728d47eec13b988caf2",
    "423cc62ae11900120cfef39bbecab7201ddb8878fe719a99e79fdd6a5b538b4e",
    "eda9713284b66580b97d96c743ab23952f98d2d46f4deac523713c015322ef4d",
)


def candles(folder: Path, *, origin=ORIGIN, count=768, digests=DIGESTS, prefix="", mask_partial=False):
    result = {}
    for market, digest in zip(MARKETS, digests, strict=True):
        f = folder / f"{prefix}{market}.parquet"
        if hashlib.sha256(f.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Market checksum failed for {market}")
        rows = pq.ParquetFile(f).read().to_pylist()
        if len(rows) != count:
            raise ValueError("Incomplete source")
        prices = []
        for i, row in enumerate(rows):
            if (
                row["timestamp"] != origin + timedelta(minutes=i * 15)
                or row["source_rows"] not in ((14, 15) if mask_partial else (15,))
                or row["symbol"] != market + "USDT"
                or row["interval"] != "15m"
            ):
                raise ValueError(f"Invalid market boundary {market} {i}")
            o, h, lo, c = (Decimal(str(row[x])) for x in ("open", "high", "low", "close"))
            if not all(x.is_finite() and x > 0 for x in (o, h, lo, c)) or not lo <= min(o, c) <= max(o, c) <= h:
                raise ValueError("Invalid OHLC")
            prices.append((o, h, lo, c) if row["source_rows"] == 15 else None)
        result[market] = prices
    return result


def forecast(market, last):
    if len(last) != 4:
        raise ValueError("Need exactly four settled bars")
    close = last[-1][3]
    move = (close / last[0][0] - 1) * 10000
    span = (max(b[1] for b in last) - min(b[2] for b in last)) / close * 10000
    return Ticket(market, round(abs(move)), max(10, round(span))), 1 if move >= 0 else -1


def settle(prices, clock, ticket, side):
    start = clock + 1
    entry = prices[start][0]
    stop = entry * (10000 - side * ticket.stop) / 10000
    target = entry * (10000 + side * 2 * ticket.stop) / 10000
    for i in range(start, start + 8):
        o, high, low, close = prices[i]
        bad, good = (low, high) if side > 0 else (high, low)
        if side * (o - stop) <= 0:
            exit_price, why = o, "stop gap"
            break
        if side * (o - target) >= 0:
            exit_price, why = target, "target gap"
            break
        if side * (bad - stop) <= 0:
            exit_price, why = stop, "stop"
            break
        if side * (good - target) >= 0:
            exit_price, why = target, "target"
            break
    else:
        exit_price, why = close, "time"
    gross = (exit_price / entry - 1) * side * 10000
    return {
        "market": ticket.market,
        "side": side,
        "order": clock,
        "start": start,
        "end": i + 1,
        "entry": str(entry),
        "exit": str(exit_price),
        "why": why,
        "stop": ticket.stop,
        "net": float(gross - FEE),
    }


def account(fills):
    returns = [x["net"] for x in fills]
    peak = equity = 10000
    drawdown = 0
    closed = Counter()
    for x in fills:
        closed[x["end"]] += x["net"] * 0.1
    for clock in sorted(closed):
        equity += closed[clock]
        peak = max(peak, equity)
        drawdown = max(drawdown, 100 * (1 - equity / peak))
    net = math.fsum(returns)
    if not math.isclose(equity - 10000, net * 0.1, abs_tol=1e-7):
        raise ValueError("Cash ledger failed")
    return {
        "fills": len(fills),
        "winners": sum(x > 0 for x in returns),
        "winning_bps": sum(x for x in returns if x > 0),
        "losing_bps": -sum(x for x in returns if x < 0),
        "net_bps": net,
        "usd": net / 10,
        "drawdown_pct": drawdown,
        "without_best_bps": net - max([0, *returns]),
        "loss_over_budget": sum(x < -100 for x in returns),
        "markets": {
            m: {"n": sum(x["market"] == m for x in fills), "net_bps": sum(x["net"] for x in fills if x["market"] == m)}
            for m in MARKETS
        },
    }


def usable(bars, clock, *, settlement):
    stop = clock + 9 if settlement else clock
    return all(len(rows) >= stop and None not in rows[clock - 4 : stop] for rows in bars.values())


def replay(bars, choose):
    fills, decisions = [], []
    for clock in CLOCKS:
        if not usable(bars, clock, settlement=True):
            continue
        held = tuple(sorted(x["market"] for x in fills if x["end"] > clock))
        if len(held) > 2 or len(set(held)) != len(held):
            raise ValueError("Capacity violation")
        forecasts = [forecast(m, bars[m][clock - 4 : clock]) for m in MARKETS]
        menu = Menu(tuple(t[0] for t in forecasts), held, 100)
        choice = choose(menu)
        reason = menu.reason(choice)
        decisions.append({"clock": clock, "held": held, "chosen": choice, "best": menu.best(), "reason": reason})
        if reason == "eligible":
            ticket, side = forecasts[choice]
            fills.append(settle(bars[ticket.market], clock, ticket, side))
    if fills and max(x["end"] for x in fills) > 7 * 96:
        raise ValueError("Unsettled trade")
    result = account(fills)
    result.update(
        reasons=dict(Counter(d["reason"] for d in decisions)),
        correct=sum(d["chosen"] == d["best"] for d in decisions),
        missed=sum(d["chosen"] == CASH and d["best"] != CASH for d in decisions),
    )
    return {"metrics": result, "ledger": fills, "choices": decisions}
