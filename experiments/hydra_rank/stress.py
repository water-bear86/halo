"""Supplemental seven-day synthetic paper scenarios with common random numbers."""

import argparse
import json
import math
import random
from decimal import Decimal
from pathlib import Path

import torch
from release import Gemma
from replay import replay
from tickets import MARKETS, Menu, prompt

REGIMES = (("persistent", 0.8), ("uncorrelated", 0.0), ("reversing", -0.8))


def simulate(rho, seed=54107):
    rng = random.Random(seed)
    scale = (21, 32, 54)
    moves = [rng.gauss(0, s) for s in scale]
    prices = [Decimal(100)] * 3
    bars = {m: [] for m in MARKETS}
    for hour in range(7 * 24):
        common = rng.gauss(0, 1)
        for i, m in enumerate(MARKETS):
            sigma = scale[i]
            shock = 0.6 * common + 0.8 * rng.gauss(0, 1)
            if hour:
                moves[i] = rho * moves[i] + math.sqrt(1 - rho * rho) * sigma * shock
            # A Gaussian bridge sets the intrahour path without revealing its endpoint to the policy.
            noise = [rng.gauss(0, sigma / 4) for _ in range(16)]
            drift = (moves[i] - sum(noise)) / 16
            for j in range(0, 16, 4):
                path = [prices[i]]
                for step in noise[j : j + 4]:
                    path.append(path[-1] * Decimal(str(math.exp((step + drift) / 10000))))
                prices[i] = path[-1]
                bars[m].append((path[0], max(path), min(path), path[-1]))
    return bars


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    torch.manual_seed(127)
    paths = {key: simulate(rho) for key, rho in REGIMES}
    model = Gemma()
    results = {}

    def select(menu):
        return model.predict([prompt(menu, "challenge")])[0]

    for arm, policy in [("exact", Menu.best), ("gross", Menu.greedy), ("stock", select), ("tuned", select)]:
        if arm == "tuned":
            model.attach(args.adapter)
        results[arm] = {k: replay(v, policy) for k, v in paths.items()}
    with args.output.open("x") as f:
        json.dump(results, f, allow_nan=False)


if __name__ == "__main__":
    main()
