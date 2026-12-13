"""Frozen examples, including cases where changing the policy should have no effect."""

import csv
from pathlib import Path

from community_policy import community_prompt


def trials():
    with Path(__file__).with_name("community_pairs.tsv").open(encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        next(reader)
        for area, scene, axis, shared, a, left, b, right in reader:
            if axis not in {"history", "reply", "policy"} or (a == b) != (area == "invariant"):
                raise ValueError(scene)
            for index, (label, side) in enumerate(((a, left), (b, right))):
                if axis == "policy":
                    messages = community_prompt("", shared, side)
                elif axis == "history":
                    messages = community_prompt(side, shared)
                else:
                    messages = community_prompt(shared, side)
                yield area, scene, index, label, messages
