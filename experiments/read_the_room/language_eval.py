"""Load independently written fictional pairs for offline moderation comparisons."""

import csv
from pathlib import Path

from challenge_cases import Case


def contrasts():
    with Path(__file__).with_name("language_pairs.tsv").open(encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        next(reader)
        for scene, axis, shared, first, left, second, right in reader:
            if axis not in ("history", "reply") or first == second:
                raise ValueError(scene)
            for gold, other in ((first, left), (second, right)):
                h, m = (shared, other) if axis == "reply" else (other, shared)
                yield Case(scene, axis, gold, h, m)
