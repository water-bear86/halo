> Historical first release. [Current Banter entry](../banter/README.md). Use [the original commit](https://github.com/water-bear86/halo/tree/40d8987d57ac403e19d9d2ac6dd2ce9d992e11a0) for the commands and results below.

# Read the Room · verified moderation adapter

[Write-up and challenge](https://feel-the-room-halo.lovable.app/) · [Interactive replay](https://huggingface.co/spaces/based-fox/read-the-room-halo) · [Adapter](https://huggingface.co/based-fox/read-the-room-halo) · [Full training and evaluation data](https://huggingface.co/datasets/based-fox/read-the-room-halo)

The adapter got every decision right in **25 of 32 groups**. Stock got **1**. In a group, two or three exchanges share the same last line or the same history. An error on any reading loses the point. The [original study](../contrast/README.md) lists all seven errors, including an unwanted nickname waved through and a coordinated harassment plan treated as routine. We selected this adapter after seeing those results. The [verification plan](PLAN.md) changes no model, key or criterion.

## Run it

Use one H100 with `public.ecr.aws/whitecircle/halo:hopper-1.3.1` from the repository root. All downloads are public. No service logging, installation or credentials are needed. The default writes predictions into a fresh temporary file and prints its path and the summary. Use a new path with `--output` or select a single model with `--arm stock` or `--arm challenger`. Use `--seed 127` for only the first ordering.

```bash
python experiments/read_the_room/release.py
```

The [competition command](../../../competition/submission.yaml) runs the same Python files as an immutable, checksum-verified zip application so it also works on Halo before this directory was added. To recreate the archive or recount the published scores offline, run these independently from the repository root.

```bash
python experiments/read_the_room/pack_scorer.py /tmp/evaluate.zip
python experiments/read_the_room/recount.py experiments/read_the_room/final/scores.json
```

To retrain, use a new writable /mnt/room-run. The [generator](../build_challenger.py) must produce SHA-256 `a9001d9387c2d061b8295ff5e7efc536193d249dbf5282dea6ba4cb0eae808a9`. The measured training run used an offline snapshot at the same revision, isolated output directories, and an independent three-step smoke run before loading the base afresh. The Hub release replaces the worker's snapshot path with the public base identifier and revision. Adapter tensor bytes are unchanged. The release script verifies this exact checkpoint.

```bash
python experiments/read_the_room/build_challenger.py /mnt/room-run/challenger.jsonl
python scripts/training/sft.py experiments/read_the_room/challenger.yaml
```

## What was checked

- [Full logits](scores.json) and [offline recount](recount.json) include the two models, four keys and two missing-field conditions in three paired batch orders, plus a single fixed pass over the supplemental checks. The 2,496 recorded decisions include repeated cases and shared masked prompts. The standard key uses BF16, SDPA and evaluation batches of 16. Ties favor the first maximum in A through D.
- [Verification receipt](verification.json) records the two offline passes and the public download checks. The first offline pass preceded a syntax-only cleanup to a dictionary literal. All 12 original model-by-condition prediction sets reproduce the earlier study, including the scores. The reproducibility run uses the same case inventory as the original comparison.
- Both readings were correct on 12/12 fresh boundary pairs, up from 0/12. General quiz accuracy fell from 21/24 to 19/24. Item 2 (greatest decimal) and item 13 (logical implication) changed from correct to incorrect, using zero-based IDs. These are small, same-author tests written after training.
- The training generator, split and probe tests passed, 12 tests in total. Ruff passed. The broader Halo CPU conventions suite had 747 passes, 35 failures, 19 errors and 4 skips. The unchanged base had 748 passes, 34 failures, 19 errors and 4 skips. The additional GPT-OSS routing assertion failed in isolation on the candidate and passed on the base. Cause unresolved. This work changes no framework code or upstream tests.
- No independent moderators have graded the fictional cases. The earlier external chat check in the writeup used an action versus no-action proxy. Of 76 actionable messages, the adapter allowed 11 and referred 16 for private review. Binary labels cannot establish the intended four-way response. No live community data were collected. Use only for research with a human reviewer.
