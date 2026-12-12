"""Score base, adapted or both on the frozen, fictional contrast set."""
import argparse
import json
import random
from contextlib import nullcontext
from pathlib import Path

import torch
from evaluation import SCENES
from metrics import score
from peft import PeftModel
from task import ACTIONS, prompt
from transformers import AutoModelForImageTextToText, AutoProcessor

MODEL = "mistralai/Ministral-3-3B-Instruct-2512-BF16"
REVISION = "ef287ce8b4b5f858eaf679e9d6402265beb8624f"


def items(tokenizer):
    rows = []
    symbols = [tokenizer.encode(c, add_special_tokens=False) for c in ACTIONS]
    if any(len(t) != 1 for t in symbols) or len({t[0] for t in symbols}) != 4:
        raise ValueError("Each action needs its own single-token completion")
    for scene, latest, histories in SCENES:
        for gold, history in histories.items():
            messages = prompt(history, latest)
            ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=False)
            if ids[-1] != 4 or len(ids) >= 768:
                raise ValueError("Unexpected prompt encoding")
            rows.append((scene, gold, list(ids)))
    return rows, [s[0] for s in symbols]


@torch.inference_mode()
def predict(model, tokenizer, examples, ids, seed, batch_size):
    torch.manual_seed(seed)
    order = list(examples)
    random.Random(seed).shuffle(order)
    predictions = []
    for start in range(0, len(order), batch_size):
        group = order[start : start + batch_size]
        inputs = tokenizer.pad([{"input_ids": x[2]} for x in group], padding=True, return_tensors="pt").to("cuda")
        if not inputs.attention_mask[:, -1].all():
            raise ValueError("Last column must be a real token")
        logits = model(**inputs, use_cache=False, logits_to_keep=1).logits[:, -1, ids].float()
        if not torch.isfinite(logits).all():
            raise ValueError("Non-finite scores")
        for (scene, label, _), values in zip(group, logits.tolist(), strict=True):
            best = max(range(4), key=values.__getitem__)
            predictions.append({"scene": scene, "gold": label, "prediction": list(ACTIONS)[best], "scores": values})
    return {"seed": seed, "metrics": score(predictions), "predictions": predictions}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--adapter")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", default=[127, 271, 419])
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args()
    if args.output.exists() or len(set(args.seeds)) != len(args.seeds):
        raise ValueError("Specify a new output file and distinct seeds")
    tokenizer = AutoProcessor.from_pretrained(args.model, revision=REVISION).tokenizer
    tokenizer.padding_side = "left"
    examples, ids = items(tokenizer)
    model = AutoModelForImageTextToText.from_pretrained(
        args.model, revision=REVISION, dtype=torch.bfloat16, attn_implementation="sdpa"
    ).to("cuda").eval()
    if args.adapter:
        model = PeftModel.from_pretrained(model, args.adapter).eval()
    results = {"model": MODEL, "revision": REVISION, "batch_size": args.batch_size, "actions": ACTIONS}
    for name in (["stock", "tuned"] if args.adapter else ["stock"]):
        with model.disable_adapter() if args.adapter and name == "stock" else nullcontext():
            results[name] = [predict(model, tokenizer, examples, ids, seed, args.batch_size) for seed in args.seeds]
    with args.output.open("x") as f:
        json.dump(results, f, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
