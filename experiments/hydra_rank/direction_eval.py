"""One command for stock and fitted direction comparisons."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import torch
from challenge import PROBES
from direction import ACTIONS, DEV, RETRO, SEEDS, TEST
from direction_score import evaluate, examples, panel, save_inputs
from release import Gemma
from tickets import LABELS


def score(model, cases, words):
    outputs = {}
    for seed in SEEDS:
        torch.manual_seed(seed)
        rows = list(examples(cases, seed, words=words))
        indices = model.predict([x[2] for x in rows], three_way=not words, actions=ACTIONS if words else None)
        for (key, order, _), index in zip(rows, indices, strict=True):
            outputs.setdefault(key, []).append(order[index])
    return outputs


def probes(model):
    predictions = model.predict([q + " Answer with one letter." for q, _ in PROBES])
    return [LABELS[i] == a for i, (_, a) in zip(predictions, PROBES, strict=True)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--sample", choices=["dev", "test", "retro"], default="test")
    args = parser.parse_args()
    train_hash = hashlib.sha256(args.train.read_bytes()).hexdigest()
    words = train_hash == "04248f72d23a975988a982f8bc2a8fadf9e8871c943bf8399734f93d0a6d351d"
    if not words and train_hash != "1a9e23778c8f2485430e8bc305e7874209ac5229860ce17a9d99b36e284fb7e3":
        raise ValueError("Training set mismatch")
    fit = {json.loads(r)["prompt"][0]["content"].splitlines()[1] for r in args.train.read_text().splitlines()}
    folder = args.folder or Path(tempfile.mkdtemp(prefix="hydra-side-"))
    folder.mkdir(exist_ok=True)
    data, cases = panel(args.source, {"dev": DEV, "test": TEST, "retro": RETRO}[args.sample])
    digest = save_inputs(cases, folder / "inputs.jsonl", fit, words=words)
    model = Gemma()
    forecasts = {}
    general = {}
    for name in ("stock", "tuned"):
        if name == "tuned":
            model.attach(args.adapter)
        forecasts[name] = score(model, cases, words)
        general[name] = probes(model)
    result = evaluate(data, cases, forecasts)
    result.update(sample=args.sample, sha256=digest, general=general)
    with (folder / "report.json").open("x") as f:
        json.dump(result, f, allow_nan=False)


if __name__ == "__main__":
    main()
