"""Run the paired experiment or score one model. No training labels or stored logits are loaded."""

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import mkstemp

import torch
from action_key import STANDARD
from banter_eval import pairs
from blind_score import evaluate
from challenge import BATCH, encode_inputs, run
from challenge_protocol import CONDITIONS, SEEDS
from huggingface_hub import snapshot_download
from peft import PeftModel
from recount_banter import summary
from score import MODEL, REVISION
from transfer import probes
from transformers import AutoModelForImageTextToText, AutoProcessor

ADAPTER = "based-fox/read-the-room-banter"
FILES = {
    "adapter_config.json": "ce2a468f5849d358d2820650a9c20f295286866de1fd2fe5713764e1d01bc06b",
    "adapter_model.safetensors": "4e3fbd1521cdabb813ed5b36f72176a264075b7ef75549f85a43da65cfa9065e",
}


def resolve_adapter(adapter):
    path = Path(adapter)
    if not path.is_dir():
        path = Path(snapshot_download(adapter, allow_patterns=list(FILES), token=False))
    for name, digest in FILES.items():
        if hashlib.sha256((path / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected {name} for the frozen challenger")
    return path


@torch.inference_mode()
def transfer(model, tok, symbols):
    items = list(probes())
    rows = []
    for i in range(0, len(items), BATCH):
        chunk = items[i : i + BATCH]
        ids = [tok.apply_chat_template(q, tokenize=True, add_generation_prompt=True, return_dict=False)
               for _, _, _, q in chunk]
        if not all(x[-1] == 4 and len(x) < 768 for x in ids):
            raise ValueError("Unexpected probe boundaries")
        batch = tok.pad([{"input_ids": x} for x in ids], padding=True, return_tensors="pt").to("cuda")
        logits = model(**batch, use_cache=False, logits_to_keep=1).logits[:, -1, symbols].float()
        if not torch.isfinite(logits).all():
            raise ValueError("Nonfinite probe logits")
        for (task, name, gold, _), values in zip(chunk, logits.tolist(), strict=True):
            rows.append({
                "task": task, "scene": name, "gold": gold,
                "prediction": STANDARD[values.index(max(values))], "scores": values,
            })
    return rows


def headline(data):
    report = {}
    for key in ("stock", "challenger"):
        if key not in data:
            continue
        groups = defaultdict(list)
        for r in data[key]["transfer"]:
            groups[(r["task"], r["scene"])].append(r["gold"] == r["prediction"])
        report[key] = {
            "banter": summary(data[key]["banter"]),
            "complete_groups_of_32": [x["metrics"]["all"]["groups_correct"] for x in data[key][STANDARD]],
            "correct_of_80": [x["metrics"]["all"]["correct"] for x in data[key][STANDARD]],
            "complete_pairs_of_12": sum(all(v) for (task, _), v in groups.items() if task == "boundary"),
            "general_of_24": sum(all(v) for (task, _), v in groups.items() if task == "general"),
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=("stock", "challenger", "both"), default="both")
    parser.add_argument("--base", default=MODEL)
    parser.add_argument("--adapter", default=ADAPTER)
    parser.add_argument("--seed", type=int, help="One order, otherwise all three orders")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        raise FileExistsError(args.output)
    seeds = SEEDS if args.seed is None else (args.seed,)
    torch.manual_seed(seeds[0])
    adapter = resolve_adapter(args.adapter) if args.arm != "stock" else None
    tok = AutoProcessor.from_pretrained(args.base, revision=REVISION, token=False).tokenizer
    tok.padding_side = "left"
    letters = [tok.encode(c, add_special_tokens=False) for c in STANDARD]
    if letters != [[1065], [1066], [1067], [1068]]:
        raise ValueError("Changed action tokens")
    symbols = [x[0] for x in letters]
    inputs = {cond: encode_inputs(tok, cond) for cond in CONDITIONS}
    humour = []
    for area, scene, index, _, messages in pairs():
        ids = list(tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=False))
        if ids[-1] != 4 or ids.count(4) != 1 or len(ids) >= 768:
            raise ValueError("Unexpected paired prompt")
        humour.append((f"{area}-{scene}", index, ids))
    if len(humour) != 80 or len({tuple(e[2]) for e in humour}) != 80:
        raise ValueError("Unexpected paired inventory")
    model = AutoModelForImageTextToText.from_pretrained(
        args.base, revision=REVISION, token=False, dtype=torch.bfloat16, attn_implementation="sdpa"
    ).to("cuda").eval()
    results = {"model": MODEL, "revision": REVISION, "batch_size": BATCH}
    for arm in ("stock", "challenger"):
        if args.arm not in (arm, "both"):
            continue
        if arm == "challenger":
            model = PeftModel.from_pretrained(model, adapter).eval()
        results[arm] = {
            name: [run(model, tok, symbols, name, items, seed) for seed in seeds] for name, items in inputs.items()
        }
        results[arm]["transfer"] = transfer(model, tok, symbols)
        results[arm]["banter"] = [evaluate(model, tok, symbols, humour, seed) for seed in seeds]
    results["headline"] = headline(results)
    if args.output is None:
        descriptor, name = mkstemp(prefix="room-", suffix=".json")
        with open(descriptor, "w", encoding="utf-8") as handle:
            json.dump(results, handle, allow_nan=False)
    else:
        name = str(args.output)
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(results, handle, allow_nan=False)
    sys.stdout.write(json.dumps({"output": name, **results["headline"]}) + "\n")


if __name__ == "__main__":
    main()
