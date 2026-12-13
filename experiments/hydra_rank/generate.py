"""Create single decision examples without reading market data."""

import json
import random
import sys
from pathlib import Path

from tickets import FEE, LABELS, MARKETS, Menu, Ticket, prompt


def training():
    rng = random.Random(127)
    counts = dict.fromkeys(LABELS, 0)
    seen = set()
    while sum(counts.values()) < 2048:
        budget = rng.randint(45, 149)
        held = tuple(rng.sample(MARKETS, rng.choice([0, 0, 1, 1, 1, 2])))
        candidates = []
        for market in rng.sample(MARKETS, 3):
            edge = rng.choice([rng.randint(1, 15), rng.randint(16, 99), rng.randint(20, 190), rng.randint(10, 40)])
            stop = rng.choice([rng.randint(10, 136), rng.randint(10, budget - FEE), rng.randint(10, 99)])
            candidates.append(Ticket(market, edge, stop))
        menu = Menu(tuple(candidates), held, budget)
        label = LABELS[menu.best()]
        signature = frozenset(candidates)
        if counts[label] == 512 or signature in seen:
            continue
        seen.add(signature)
        counts[label] += 1
        yield menu, rng.choice(["compact", "table"]), label


def build(path: Path) -> None:
    with path.open("x") as stream:
        for menu, layout, label in training():
            turns = [{"role": "user", "content": prompt(menu, layout)}, {"role": "assistant", "content": label}]
            stream.write(json.dumps({"prompt": turns}) + "\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
