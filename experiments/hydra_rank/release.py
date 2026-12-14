"""Evaluate a stock model and its attention adapter with the same paper inputs."""

import argparse
import hashlib
import json
import logging
import tempfile
import urllib.request
from pathlib import Path

import torch
from challenge import PROBES, SEEDS, pairs
from peft import PeftModel
from replay import SOURCE, candles, replay
from scores import metrics, summarize
from tickets import LABELS, MARKETS, MODEL, REVISION, Menu, prompt
from transformers import AutoModelForImageTextToText, AutoProcessor

from halo.model_loading.finalization import finalize_loaded_model
from halo.models.head_transform import resolve_head_transform

logger = logging.getLogger(__name__)


def acquire(folder, month="12", prefix=""):
    for market in MARKETS:
        sym = market + "USDT"
        url = (
            f"https://media.githubusercontent.com/media/Speirsy11/crypto-dataset/{SOURCE}/data/"
            f"interval_id=15m/symbol_id={sym}/year=2026/month={month}/{sym}-15m-2026-{month}.parquet"
        )
        with urllib.request.urlopen(url, timeout=60) as f:
            (folder / f"{prefix}{market}.parquet").write_bytes(f.read(500000))
    return folder


def prepare(folder):
    out = folder / "decisions.jsonl"
    with out.open("x") as f:
        for seed in SEEDS:
            for i, (kind, a, b) in enumerate(pairs(seed)):
                for tag, menu in [("before", a), ("after", b)]:
                    row = {
                        "seed": seed,
                        "pair": i,
                        "constraint": kind,
                        "state": tag,
                        "user": prompt(menu, "challenge"),
                        "answer": LABELS[menu.best()],
                    }
                    f.write(json.dumps(row) + "\n")
    (folder / "general.json").write_text(json.dumps(PROBES, indent=2))
    return hashlib.sha256(out.read_bytes()).hexdigest()


class Gemma:
    def __init__(self):
        self.processor = AutoProcessor.from_pretrained(MODEL, revision=REVISION, token=False)
        tok = self.processor.tokenizer
        tok.padding_side = "left"
        ids = [tok.encode(c, add_special_tokens=False) for c in LABELS]
        if len({tuple(x) for x in ids if len(x) == 1}) != 4:
            raise ValueError("Require four distinct action tokens")
        self.labels = torch.tensor([x[0] for x in ids], device="cuda")
        self.model = (
            AutoModelForImageTextToText.from_pretrained(
                MODEL, revision=REVISION, token=False, dtype=torch.bfloat16, attn_implementation="eager"
            )
            .to("cuda")
            .eval()
        )
        finalize_loaded_model(self.model)
        self.transform = resolve_head_transform(self.model)

    def attach(self, adapter):
        self.model = PeftModel.from_pretrained(self.model, str(adapter), is_trainable=False, token=False).eval()

    def encode(self, items):
        texts = [
            self.processor.apply_chat_template(
                [{"role": "user", "content": [{"type": "text", "text": x}]}],
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
            for x in items
        ]
        if not all(s.endswith("<|turn>model\n") for s in texts):
            raise ValueError("Unrecognized Gemma generation header")
        return self.processor.tokenizer(texts, add_special_tokens=False, padding=True, return_tensors="pt").to("cuda")

    @torch.inference_mode()
    def predict(self, items, *, three_way=False, actions=None):
        result = []

        indices = self.labels
        if actions:
            ids = [self.processor.tokenizer.encode(x, add_special_tokens=False) for x in actions]
            if len({tuple(x) for x in ids if len(x) == 1}) != len(actions):
                raise ValueError("Expected distinct single-token actions")
            indices = torch.tensor([x[0] for x in ids], device="cuda")

        # Reproject only the requested action rows in FP32 to avoid BF16 output ties.
        def capture(module, args):
            hidden = args[0][:, -1, :].float()
            weight = module.weight.index_select(0, indices).float()
            bias = None if module.bias is None else module.bias.index_select(0, indices).float()
            result.append(self.transform.scale_logits(torch.nn.functional.linear(hidden, weight, bias)))

        handle = self.model.get_output_embeddings().register_forward_pre_hook(capture)
        try:
            for i in range(0, len(items), 16):
                self.model(**self.encode(items[i : i + 16]), use_cache=False, logits_to_keep=1)
        finally:
            handle.remove()
        logits = torch.cat(result)
        if logits.shape != (len(items), len(indices)) or not torch.isfinite(logits).all():
            raise ValueError("Invalid logits")
        return (logits[:, :3] if three_way else logits).argmax(-1).tolist()


def evaluate(folder, adapter, tape):
    scores = {}
    probes = {}
    portfolios = {}
    model = None
    for arm, policy in [("exact", Menu.best), ("gross", Menu.greedy), ("stock", None), ("tuned", None)]:
        if arm == "stock":
            model = Gemma()
        elif arm == "tuned":
            model.attach(adapter)
        scores[arm] = []
        for seed in SEEDS:
            torch.manual_seed(seed)
            groups = list(pairs(seed))
            menus = [menu for _, a, b in groups for menu in (a, b)]
            predictions = (
                [policy(m) for m in menus] if policy else model.predict([prompt(m, "challenge") for m in menus])
            )
            scores[arm].append(metrics(groups, predictions))
        if model is not None:
            answers = model.predict([q + " Answer with one letter." for q, _ in PROBES])
            probes[arm] = [LABELS[a] == truth for a, (_, truth) in zip(answers, PROBES, strict=True)]
        choose = policy or (lambda menu, model=model: model.predict([prompt(menu, "challenge")])[0])
        portfolios[arm] = replay(tape, choose)
        logger.info("Finished %s", arm)
    a, b = (portfolios[key]["metrics"] for key in ("stock", "tuned"))
    report = {
        "headline": summarize(scores),
        "paired": scores,
        "general": probes,
        "portfolios": portfolios,
        "old_gate": b["fills"] > a["fills"] and b["losing_bps"] <= a["losing_bps"],
    }
    (folder / "results.json").write_text(json.dumps(report, allow_nan=False))
    logger.info("Paired scores %s", report["headline"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--adapter", required=False)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--prepare", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    out = args.folder or Path(tempfile.mkdtemp(prefix="hydra-results-"))
    out.mkdir(exist_ok=True)
    tape = candles(args.source or acquire(out))
    logger.info("Input SHA256 %s in %s", prepare(out), out)
    if not args.prepare:
        if not args.adapter:
            parser.error("Specify --adapter as a local directory or Hub ID")
        evaluate(out, args.adapter, tape)


if __name__ == "__main__":
    main()
