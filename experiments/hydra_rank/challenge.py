"""Counterfactual decision pairs and a small unrelated regression probe."""

import random
from dataclasses import replace

from tickets import CASH, MARKETS, Menu, Ticket

SEEDS = (127, 271, 419)
PROBES = (
    ("Which is a mammal? A salmon B frog C whale D lizard", "C"),
    ("What is 12 times 8? A 96 B 88 C 92 D 108", "A"),
    ("Which month comes just after April? A July B March C June D May", "D"),
    ("Which is a programming language? A CSS B Python C PNG D JPEG", "B"),
    ("Find the prime number. A 9 B 17 C 21 D 33", "B"),
    ("Which is heavier? A two kilograms B one gram C ten grams D a kilogram", "A"),
    ("Which word is an adjective? A rapidly B walk C city D red", "D"),
    ("Where is Lima? A China B Brazil C Peru D Ghana", "C"),
    ("Which is the smallest positive integer? A 0 B 1 C 3 D 8", "B"),
    ("Which gas is most abundant in dry air on Earth? A oxygen B hydrogen C helium D nitrogen", "D"),
    ("A triangle has how many sides? A three B four C five D six", "A"),
    ("What is the chemical symbol for iron? A Ir B In C Fe D I", "C"),
    ("Which number is missing from 2, 4, 8, _, 32? A 12 B 18 C 16 D 24", "C"),
    ("Choose the antonym of noisy. A loud B big C bright D quiet", "D"),
    ("Which equals a quarter? A 0.25 B 0.5 C 0.75 D 1", "A"),
    ("Which is a unit of power? A joule B watt C litre D metre", "B"),
)


def pairs(seed: int):
    rng = random.Random(91873)
    order = random.Random(seed)
    for index in range(180):
        occupied = index % 2 == 0
        alternate = index % 4 < 2
        cap = rng.randint(79, 159)
        tight = rng.randint(36, cap - 22)
        markets = rng.sample(MARKETS, 3)
        top = rng.randint(44, 176)
        tickets = [Ticket(markets[0], top, rng.randint(tight - 14, cap - 15))]
        for i in [1, 2]:
            if i == 1 and alternate:
                gain = rng.randint(16, top - 1)
                stop = rng.randint(10, tight - 15)
            elif rng.getrandbits(1):
                gain = rng.randint(1, 15)
                stop = rng.randint(10, cap - 15)
            else:
                gain = rng.randint(16, 189)
                stop = rng.randint((cap if occupied else tight) - 14, 183)
                if not occupied:
                    gain = min(gain, top - 1)
            tickets.append(Ticket(markets[i], gain, stop))
        order.shuffle(tickets)
        before = Menu(tuple(tickets), (), cap)
        after = replace(before, held=(markets[0],)) if occupied else replace(before, budget=tight)
        expected = (0, 1 if alternate else CASH)
        observed = tuple(
            CASH if m.best() == CASH else markets.index(m.tickets[m.best()].market) for m in (before, after)
        )
        if observed != expected:
            raise ValueError("Counterfactual changed the wrong constraint")
        yield "held" if occupied else "budget", before, after
