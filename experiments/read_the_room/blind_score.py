"""Encode public examples and score one frozen policy at a time. No human ratings or benchmark labels are loaded here."""

import random

import torch
from task import ACTIONS, prompt

BATCH = 16


def encode(tokenizer, cases):
    inputs = []
    for c in cases:
        if set(c) != {"ref", "history", "latest"}:
            raise ValueError("Unexpected metadata")
        variants = ("visible", "hidden") if c["history"] else ("visible",)
        for kind in variants:
            messages = prompt(c["history"] if kind == "visible" else "", c["latest"])
            ids = tokenizer.apply_chat_template(
                messages, tokenize=True, add_generation_prompt=True, return_dict=False
            )
            if ids[-1] != 4 or len(ids) >= 1536:
                raise ValueError("Unexpected prompt boundary or length")
            inputs.append((c["ref"], kind, list(ids)))
    if len(inputs) != 700 or len({(h, k) for h, k, _ in inputs}) != 700:
        raise ValueError("Wrong input count")
    return inputs


@torch.inference_mode()
def evaluate(model, tokenizer, symbols, rows, seed):
    torch.manual_seed(seed)
    order = list(rows)
    random.Random(seed).shuffle(order)
    output = []
    for start in range(0, len(order), BATCH):
        chunk = order[start : start + BATCH]
        batch = tokenizer.pad(
            [{"input_ids": ids} for _, _, ids in chunk],
            padding=True,
            return_tensors="pt",
        ).to("cuda")
        if not batch.attention_mask[:, -1].all():
            raise ValueError("Bad padding")
        logits = (
            model(**batch, logits_to_keep=1, use_cache=False)
            .logits[:, -1, symbols]
            .float()
        )
        if not torch.isfinite(logits).all():
            raise ValueError("Invalid logit")
        for (ref, kind, _), scores in zip(chunk, logits.tolist(), strict=True):
            output.append([ref, kind, list(ACTIONS)[scores.index(max(scores))], scores])
    return {"seed": seed, "outputs": output}
