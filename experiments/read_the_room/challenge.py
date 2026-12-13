"""Evaluate base and two frozen adapters on new contrast groups in one GPU process."""

import argparse
import json
import random
from pathlib import Path

import torch
from action_key import STANDARD, decode
from challenge_protocol import CONDITIONS, SEEDS, make_inputs, summarize
from peft import PeftModel
from score import MODEL, REVISION
from transformers import AutoModelForImageTextToText, AutoProcessor

BATCH = 16


def encode_inputs(tokenizer, condition):
    inputs = {}
    for case, messages in make_inputs(condition):
        ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=False)
        if ids[-1] != 4 or len(ids) >= 768:
            raise ValueError("Unexpected token boundaries")
        inputs.setdefault(tuple(ids), []).append(case)
    expected = 16 if condition.startswith("hide_") else 80
    if len(inputs) != expected:
        raise ValueError("Unexpected token collision")
    return list(inputs.items())


@torch.inference_mode()
def run(model, tokenizer, symbols, condition, entries, seed):
    torch.manual_seed(seed)
    order = entries.copy()
    random.Random(seed).shuffle(order)
    key = STANDARD if condition.startswith("hide_") else condition
    rows = []
    for i in range(0, len(order), BATCH):
        chunk = order[i : i + BATCH]
        batch = tokenizer.pad([{"input_ids": list(ids)} for ids, _ in chunk], padding=True, return_tensors="pt").to(
            "cuda"
        )
        if not batch.attention_mask[:, -1].all():
            raise ValueError("Invalid padding")
        logits = model(**batch, use_cache=False, logits_to_keep=1).logits[:, -1, symbols].float()
        if not torch.isfinite(logits).all():
            raise ValueError("Nonfinite score")
        for (_, cases), values in zip(chunk, logits.tolist(), strict=True):
            letter = STANDARD[values.index(max(values))]
            for case in cases:
                rows.append(
                    {
                        "scene": case.scene,
                        "gold": case.gold,
                        "scores": values,
                        "letter": letter,
                        "prediction": decode(key, letter),
                    }
                )
    return {"seed": seed, "metrics": summarize(rows, condition), "predictions": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--pilot", required=True)
    parser.add_argument("--challenger", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    tok = AutoProcessor.from_pretrained(args.model, revision=REVISION).tokenizer
    tok.padding_side = "left"
    letters = [tok.encode(c, add_special_tokens=False) for c in STANDARD]
    if letters != [[1065], [1066], [1067], [1068]]:
        raise ValueError("Changed action tokens")
    symbols = [x[0] for x in letters]
    inputs = {condition: encode_inputs(tok, condition) for condition in CONDITIONS}
    model = (
        AutoModelForImageTextToText.from_pretrained(
            args.model, revision=REVISION, dtype=torch.bfloat16, attn_implementation="sdpa"
        )
        .to("cuda")
        .eval()
    )
    results = {"model": MODEL, "revision": REVISION, "batch_size": BATCH}

    def measure():
        return {cond: [run(model, tok, symbols, cond, data, seed) for seed in SEEDS] for cond, data in inputs.items()}

    # Score bare weights first. Load the second adapter after removing the first without merging.
    results["stock"] = measure()
    model = PeftModel.from_pretrained(model, args.pilot).eval()
    results["pilot"] = measure()
    model = model.unload().eval()
    if any("lora_" in name for name, _ in model.named_parameters()):
        raise ValueError("Pilot adapter still installed")
    model = PeftModel.from_pretrained(model, args.challenger).eval()
    results["challenger"] = measure()
    with args.output.open("x") as f:
        json.dump(results, f, allow_nan=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
