"""Paired H100 scoring of stock and four independently loaded adapters."""

import argparse
import json
from pathlib import Path

import torch
from action_key import STANDARD
from banter_eval import pairs
from blind_score import encode, evaluate
from challenge import BATCH, encode_inputs, run
from challenge_protocol import CONDITIONS, SEEDS
from community_eval import trials
from language_eval import contrasts
from peft import PeftModel
from release import transfer
from score import MODEL, REVISION, predict
from task import prompt
from transformers import AutoModelForImageTextToText, AutoProcessor


def prepare(tok):
    inputs = []
    for c in contrasts():
        messages = prompt(c.history, c.latest)
        tokens = list(tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=False))
        if tokens[-1] != 4 or len(tokens) >= 768 or tokens.count(4) != 1:
            raise ValueError("Invalid contrast prompt")
        inputs.append((c.scene, c.gold, tokens))
    if len(inputs) != 64 or len({tuple(x[2]) for x in inputs}) != len(inputs):
        raise ValueError("Unexpected duplicate or missing prompt")
    return inputs


def prepare_pairs(tok, cases, count):
    entries = []
    for area, scene, index, _, messages in cases:
        ids = list(tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=False))
        if ids[-1] != 4 or ids.count(4) != 1 or len(ids) >= 768:
            raise ValueError("Unexpected paired prompt")
        entries.append((f"{area}-{scene}", index, ids))
    if len(entries) != count or len({tuple(e[2]) for e in entries}) != count:
        raise ValueError("Unexpected paired inventory")
    return entries


def main():
    p = argparse.ArgumentParser()
    p.add_argument("base")
    p.add_argument("blind", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("adapters", nargs="+")
    p.add_argument("--community", action="store_true")
    p.add_argument("--banter", action="store_true")
    args = p.parse_args()
    if args.banter:
        args.community = True
    torch.manual_seed(SEEDS[0])
    tok = AutoProcessor.from_pretrained(args.base, revision=REVISION, local_files_only=True).tokenizer
    tok.padding_side = "left"
    letters = [tok.encode(c, add_special_tokens=False) for c in STANDARD]
    if letters != [[1065], [1066], [1067], [1068]]:
        raise ValueError("Changed action tokens")
    symbols = [s[0] for s in letters]
    local = prepare_pairs(tok, trials(), 112) if args.community else []
    humour = prepare_pairs(tok, pairs(), 80) if args.banter else []
    fresh = prepare(tok)
    original = {c: encode_inputs(tok, c) for c in CONDITIONS}
    public = encode(tok, json.loads(args.blind.read_text()))
    model = AutoModelForImageTextToText.from_pretrained(
        args.base, revision=REVISION, local_files_only=True, dtype=torch.bfloat16, attn_implementation="sdpa"
    ).to("cuda").eval()
    result = {"model": MODEL, "revision": REVISION, "batch_size": BATCH, "arms": {}}
    arms = ("stock", "release", "replica271", "replica419", "expanded")
    if args.community:
        arms = ("stock", "release", "expanded", "community")
    if args.banter:
        arms += ("banter",)
    if len(args.adapters) != len(arms) - 1:
        raise ValueError(f"Provide the adapters in this order {arms[1:]}")
    for name, adapter in zip(arms, [None, *args.adapters], strict=True):
        if adapter:
            model = PeftModel.from_pretrained(model, adapter).eval()
        result["arms"][name] = {
            "fresh": [predict(model, tok, fresh, symbols, seed, BATCH) for seed in SEEDS],
            "original": {
                cond: [run(model, tok, symbols, cond, samples, seed) for seed in SEEDS]
                for cond, samples in original.items()
            },
            "transfer": transfer(model, tok, symbols),
            "external": [evaluate(model, tok, symbols, public, seed) for seed in SEEDS],
        }
        if args.community:
            result["arms"][name]["community"] = [evaluate(model, tok, symbols, local, seed) for seed in SEEDS]
        if args.banter:
            result["arms"][name]["banter"] = [evaluate(model, tok, symbols, humour, seed) for seed in SEEDS]
        if adapter:
            model = model.unload().eval()
            if any("lora_" in n for n, _ in model.named_parameters()):
                raise ValueError("Previous adapter survived unload")
    with args.output.open("x") as f:
        json.dump(result, f, allow_nan=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
