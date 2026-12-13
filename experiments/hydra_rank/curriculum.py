"""Train on counterfactual portfolio changes, irrelevant changes and reordered menus."""

import json
import random
import sys
from dataclasses import replace
from pathlib import Path

from generate import training
from tickets import CASH, LABELS, MARKETS, Menu, Ticket, prompt


def render(menu, layout):
    if layout in ("table", "compact"):
        return prompt(menu, layout)
    held = ", ".join(menu.held) or "none"
    head = (
        "Choose the strongest feasible trade. All numbers are basis points. "
        "Deduct 15 from expected gross returns. Add 15 to each stop before testing the loss limit. "
        "A held asset cannot be traded again. Require positive net return. "
        "Prefer the first entry on ties. D means no suitable trade. Answer with one letter."
    )
    if layout == "desk":
        lines = [
            f"{a}. {t.market} | gross edge {t.gross} | stop loss {t.stop}"
            for a, t in zip("ABC", menu.tickets, strict=True)
        ]
        return "\n".join([head, f"Held = {held}, maximum loss = {menu.budget}", *lines, "D. Cash"])
    if layout == "list":
        lines = [
            f"{a}) {t.market} gross {t.gross} bps, stop {t.stop} bps."
            for a, t in zip("ABC", menu.tickets, strict=True)
        ]
        return "\n".join([head, f"Budget {menu.budget} bps. Positions: {held}.", *lines, "D) No trade."])
    lines = [f"{a} {t.market} {t.gross} {t.stop}" for a, t in zip("ABC", menu.tickets, strict=True)]
    return "\n".join([head, f"Loss limit: {menu.budget}. Held: {held}.", "ID Asset Gross Stop", *lines, "D Cash"])


def draw(rng):
    budget = rng.randint(45, 185)
    tickets = []
    for symbol in rng.sample(MARKETS, 3):
        if rng.random() < 0.42:
            stop = rng.randint(10, 145)
            gross = rng.randint(0, stop)
        else:
            stop = rng.choice([rng.randint(10, 175), rng.randint(10, budget - 15), budget - rng.randint(11, 19)])
            gross = rng.choice([rng.randint(1, 28), rng.randint(16, 120), rng.randint(1, 188)])
        tickets.append(Ticket(symbol, gross, stop))
    return Menu(tuple(tickets), tuple(rng.sample(MARKETS, rng.choice([0, 0, 0, 1]))), budget)


def additions(rng, seen):
    remaining = {k: 768 for k in ("cash", "switch", "stable", "order")}
    while sum(remaining.values()):
        a = draw(rng)
        sig = frozenset(a.tickets)
        if sig in seen or a.best() == CASH:
            continue
        if rng.random() < 0.25:
            b = replace(a, tickets=tuple(rng.sample(a.tickets, 3)))
            if a.tickets == b.tickets:
                continue
            kind = "order"
        else:
            if rng.getrandbits(1):
                available = [m for m in MARKETS if m not in a.held]
                held = a.tickets[a.best()].market if rng.getrandbits(1) else rng.choice(available)
                b = replace(a, held=tuple(sorted((*a.held, held))))
            else:
                b = replace(a, budget=rng.randint(26, a.budget - 1))
            kind = "cash" if b.best() == CASH else "stable" if b.best() == a.best() else "switch"
        if remaining[kind] == 0:
            continue
        seen.add(sig)
        remaining[kind] -= 1
        layout = rng.choice(["table", "compact", "list", "desk", "columns"])
        for menu in (a, b):
            yield menu, layout, LABELS[menu.best()]


def curriculum():
    rng = random.Random(32871)
    rows = list(training())
    seen = {frozenset(m.tickets) for m, _, _ in rows}
    rows.extend(additions(rng, seen))
    rng.shuffle(rows)
    return rows


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as stream:
        for menu, layout, answer in curriculum():
            turns = [{"role": "user", "content": render(menu, layout)}, {"role": "assistant", "content": answer}]
            stream.write(json.dumps({"prompt": turns}) + "\n")
