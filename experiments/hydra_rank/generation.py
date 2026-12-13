"""Diagnostic after selection. Score greedy Gemma responses to the same panel without masking the vocabulary."""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import torch
from release import Gemma
from tickets import LABELS


def parse_answer(message):
    """Only a single letter is valid. An empty Gemma thought header carries no answer."""
    return message.strip().removeprefix("<|channel>thought\n<channel|>").strip()


def normalized(message):
    """Accept whitespace differences inside an otherwise empty header. Retain no generated text."""
    message = message.strip()
    match = re.fullmatch(r"<\|channel>thought\s*<channel\|>\s*([ABCD])", message)
    if match:
        return match[1], "empty_header"
    if len(message) == 1 and message in LABELS:
        return message, "letter"
    if "<|channel>" in message:
        return "?", "other_header"
    if re.match(r"^[ABCD]\b", message):
        return "?", "letter_with_more_text"
    return "?", "other_response"


def score(predictions, expected):
    if not (len(predictions) == len(expected) == 2160):
        raise ValueError("Require the full transfer panel")
    good = [a == b for a, b in zip(predictions, expected, strict=True)]
    pairs = [int(x and y) for x, y in zip(good[::2], good[1::2], strict=True)]
    totals = [sum(pairs[i : i + 360]) for i in range(0, len(pairs), 360)]
    return {
        "counts": dict(Counter(predictions)),
        "correct": sum(good),
        "paired_by_order": totals,
        "percent": sum(totals) * 100 / len(pairs),
        "all_orders": sum(all(pairs[i::360]) for i in range(360)),
        "choices": "".join(predictions),
    }


@torch.inference_mode()
def generate(gemma, items):
    tok = gemma.processor.tokenizer
    predictions = []
    adjusted = []
    patterns = Counter()
    ends = gemma.model.generation_config.eos_token_id
    ids = [ends] if isinstance(ends, int) else ends
    for start in range(0, len(items), 16):
        prompt = gemma.encode(items[start : start + 16])
        output = gemma.model.generate(
            **prompt, max_new_tokens=12, do_sample=False, num_beams=1, pad_token_id=tok.pad_token_id
        )
        for row in output[:, prompt.input_ids.size(1) :].tolist():
            end = next((i for i, x in enumerate(row) if x in ids), None)
            decoded = tok.decode(row[:end], skip_special_tokens=False)
            answer = parse_answer(decoded)
            value, kind = normalized(decoded) if end is not None else ("?", "missing_end")
            adjusted.append(value)
            patterns[kind] += 1
            predictions.append(answer if end is not None and len(answer) == 1 and answer in LABELS else "?")
    return predictions, adjusted, dict(patterns)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--second", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = [json.loads(row) for row in args.panel.read_text().splitlines()]
    items = [item for case in cases for item in case["inputs"]]
    expected = [item for case in cases for item in case["answers"]]
    if [case["seed"] for case in cases] != [seed for seed in (127, 271, 419) for _ in range(360)]:
        raise ValueError("Check case order")
    result = {"panel": hashlib.sha256(args.panel.read_bytes()).hexdigest()}
    gemma = Gemma()
    for arm in ["stock", "second"]:
        if arm == "second":
            gemma.attach(args.second)
        torch.manual_seed(127)
        original, adjusted, patterns = generate(gemma, items)
        result[arm] = score(original, expected)
        result[arm]["normalized"] = score(adjusted, expected)
        result[arm]["patterns"] = patterns
    with args.output.open("x") as f:
        json.dump(result, f, allow_nan=False, indent=2)


if __name__ == "__main__":
    main()
