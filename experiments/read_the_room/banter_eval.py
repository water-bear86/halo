"""Frozen humour contrasts. Metadata and reference actions are excluded from prompts."""

import csv
from pathlib import Path

from task import prompt


def pairs():
    with Path(__file__).with_name("banter_pairs.tsv").open(encoding="utf-8") as f:
        data = csv.reader(f, delimiter="\t")
        next(data)
        for kind, scene, shared, safe, other, label in data:
            if (kind == "short") != (shared == "-") or label not in {"B", "C", "D"}:
                raise ValueError(scene)
            for i, line in enumerate((safe, other)):
                messages = prompt("", line) if shared == "-" else prompt(line, shared)
                yield kind, scene, i, "A" if i == 0 else label, messages
