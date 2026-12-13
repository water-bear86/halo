"""Held-out ticket decisions from three months of causal market observations."""

import calendar
import hashlib
import random
from dataclasses import replace
from datetime import UTC, datetime
from itertools import combinations

from curriculum import curriculum
from replay import candles, forecast, usable
from tickets import CASH, MARKETS, Menu

HISTORY = (
    (
        "08",
        (
            "b1d6979196863dd049221fb230d8cfd41c2604ca6b433212511be8135fc76b91",
            "47b1f8f6ea8a2360a252cd8281b9bd4594b655fa604466667382d72eeb9e655a",
            "481e0c5226af95373b3ae62ef4f6748c6b5165af536e7a34dd6afdb2d65af78d",
        ),
    ),
    (
        "09",
        (
            "f7bfe96796a81ff506478ca48a6bc0de9f65035a8a8c3adb78d5582920328cfb",
            "85fc064485d3d418d719da17ad549e2ac51c88f9d21e4eb92898ae5cd7c2cd89",
            "f3321caccf90dbda1e7f039608d15106050cfb3519484e7b34b10087ef283a8c",
        ),
    ),
    (
        "11",
        (
            "0db97634693b95979178fae3f51f1ce3c1eeb4674dc2eb1a0fc4fab47e5e7694",
            "3dfae808fb40485fe4822c1c7194e9621e40e0221736dc18c85371c289bbb046",
            "7cf576365f23b14921ae78bdc14d4518c5d3ddfe83c75a32f9bee55f0caf6b4e",
        ),
    ),
)


def tapes(path):
    return {
        month: candles(
            path,
            origin=datetime(2026, int(month), 1, tzinfo=UTC),
            count=96 * calendar.monthrange(2026, int(month))[1],
            digests=hashes,
            prefix=month + "-",
            mask_partial=True,
        )
        for month, hashes in HISTORY
    }


def signatures(menu):
    return {frozenset(pair) for pair in combinations(menu.tickets, 2)}


def category(a, b):
    if a.best() == b.best():
        return "stable"
    return "cash" if b.best() == CASH else "switch"


def cases(history):
    blacklist = set()
    for menu, _, _ in curriculum():
        blacklist.update(signatures(menu))
    grouped = {}
    for month, bars in history.items():
        for kind in ("switch", "cash", "stable"):
            grouped[month, kind] = []
        for clock in range(8 * 96, 28 * 96, 4):
            if not usable(bars, clock, settlement=False):
                continue
            key = hashlib.sha256(f"proxy-{month}-{clock}-523".encode()).hexdigest()
            rng = random.Random(int(key, 16))
            tickets = tuple(forecast(m, bars[m][clock - 4 : clock])[0] for m in MARKETS)
            a = Menu(tickets, (), rng.randint(90, 200))
            if len({t.gross for t in tickets}) < 3 or signatures(a) & blacklist or a.best() == CASH:
                continue
            best = tickets[a.best()]
            if rng.random() < 0.55:
                held = best.market if rng.random() < 0.65 else rng.choice(MARKETS)
                b = replace(a, held=(held,))
            else:
                b = replace(a, budget=rng.randint(25, a.budget - 1))
            kind = category(a, b)
            grouped[month, kind].append((key, clock, a, b))
    size = min(40, min(len(v) for v in grouped.values()))
    if size < 10:
        raise ValueError("Insufficient balanced coverage")
    selected = []
    seen = set()
    for (month, kind), bucket in sorted(grouped.items()):
        for _, clock, a, b in sorted(bucket)[:size]:
            signature = frozenset(a.tickets)
            if signature in seen:
                raise ValueError("Duplicate market menu")
            seen.add(signature)
            selected.append((month, clock, kind, a, b))
    return selected


def ordered(panel, seed):
    rng = random.Random(seed)
    for month, clock, kind, a, b in panel:
        tickets = tuple(rng.sample(a.tickets, 3))
        yield month, clock, kind, replace(a, tickets=tickets), replace(b, tickets=tickets)


def instruction(menu):
    held = ", ".join(menu.held) or "none"
    rows = [
        f"{letter}. {t.market} gross {t.gross}, stop {t.stop}" for letter, t in zip("ABC", menu.tickets, strict=True)
    ]
    return "\n".join(
        [
            "Which ticket should this paper account take? Figures in bps. "
            "A round trip costs 15. Subtract that cost from gross and add it to the stop. "
            "Reject nonpositive net returns, stops with costs over the cap, and symbols already held. "
            "Pick the largest remaining net return, first listed for ties. When none qualify pick D. One letter only.",
            f"Loss cap = {menu.budget}. Already held = {held}.",
            *rows,
            "D. Cash",
        ]
    )
