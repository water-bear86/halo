"""Retain all community examples and add gaming shorthand and humour contrasts."""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

from action_key import STANDARD, encode, instructions
from build_challenger import TRAIN_KEYS
from build_community import check as check_community
from build_community import rows as prior_rows
from build_language import table


def additions():
    for gold, text in table("banter_short.tsv"):
        yield gold, "", text
    for text, welcome, crossed, gold in table("banter_context.tsv"):
        yield "A", welcome, text
        yield gold, crossed, text


def rows():
    data = prior_rows()
    for gold, history, text in additions():
        for key in TRAIN_KEYS:
            answer = {"role": "assistant", "content": encode(key, gold)}
            data.append({"messages": [*instructions(history, text, key), answer]})
    random.Random(127).shuffle(data)
    return data


def check():
    check_community()
    data = rows()
    assert len(data) == 8200
    assert len({tuple(m["content"] for m in r["messages"][:2]) for r in data}) == len(data)
    assert Counter(x["messages"][-1]["content"] for x in data) == dict.fromkeys(STANDARD, 2050)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    destination = parser.parse_args().output
    check()
    with destination.open("x", encoding="utf-8") as writer:
        for example in rows():
            writer.write(json.dumps(example, ensure_ascii=False) + "\n")
