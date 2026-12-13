"""Frozen humour contrasts. Metadata and reference actions are excluded from prompts."""

import csv
import io
import zipfile
from pathlib import Path

from task import prompt


def pairs():
    source = Path(__file__).with_name("banter_pairs.tsv")
    if source.parent.is_file():
        with zipfile.ZipFile(source.parent) as archive:
            content = archive.read(source.name).decode("utf-8")
    else:
        content = source.read_text(encoding="utf-8")
    with io.StringIO(content) as f:
        data = csv.reader(f, delimiter="\t")
        next(data)
        for kind, scene, shared, safe, other, label in data:
            if (kind == "short") != (shared == "-") or label not in {"B", "C", "D"}:
                raise ValueError(scene)
            for i, line in enumerate((safe, other)):
                messages = prompt("", line) if shared == "-" else prompt(line, shared)
                yield kind, scene, i, "A" if i == 0 else label, messages
