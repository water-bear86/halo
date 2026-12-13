# Read the Room — Banter

**30 of 32 complete gaming pairs for RTR-LLM, 1 for stock Ministral.** One pair earns a point only if both decisions are correct. Both models saw the same fictional English messages and the same policy. The primary score excludes the optional leetspeak filter.

[Paper](https://huggingface.co/based-fox/read-the-room-banter/resolve/main/read-the-room.pdf) · [Write-up and quiz](https://rtrllm.online/) · [Adapter](https://huggingface.co/based-fox/read-the-room-banter) · [Dataset](https://huggingface.co/datasets/based-fox/read-the-room-banter) · [Local runner](https://github.com/water-bear86/RTR-LLM/releases/tag/v0.2.0)

## Reproduce the competition result

From the repository root on one H100 in `public.ecr.aws/whitecircle/halo:hopper-1.3.1`, use the following command. Public downloads require no login. Use a fresh output path for each run.

```bash
python experiments/read_the_room/release.py --output /tmp/banter-results.json
python experiments/read_the_room/recount_banter.py /tmp/banter-results.json
```

The scorer also accepts `--arm stock` or `--arm challenger` alone. The recount expects both models and all three orders. The manifest uses a checksum-verified copy of this scorer so it also runs on the unchanged base checkout. To rebuild the executable archive, run `python experiments/read_the_room/pack_scorer.py /tmp/evaluate.zip`. The downloadable archive contains Python source and test cases, no model answers.

| Evaluation | Stock | Banter |
| --- | ---: | ---: |
| Standalone pairs, out of 16 | 1 | 14 |
| Same line with changing game history, out of 16 | 0 | 16 |
| Individual gaming decisions, out of 64 | 21 | 62 |
| Other humour pairs, out of 8 | 0 | 8 |
| Earlier 80 cases, correct at orders 127, 271, 419 | 20, 22, 22 | 74, 75, 74 |
| Earlier 32 complete groups, same order | 1, 1, 1 | 26, 27, 26 |
| Additional boundary pairs, out of 12 | 0 | 12 |
| General questions, out of 24 | 21 | 19 |

The first four rows repeated across orders. Both models used BF16, SDPA, batch size 16 and the first maximum among four next-token logits. These orders reuse the same weights and examples. The quiz draws eight from the earlier 80 cases, using order 127.

## Rebuild the training rows

Create a new writable directory at /mnt/room-run. The following commands rebuild 8,200 examples and start training from the pinned base. The recorded run used a local snapshot of that revision. The published adapter config uses the public model name and revision. The tensors are unchanged.

```bash
python experiments/read_the_room/build_banter.py /mnt/room-run/challenger.jsonl
sha256sum /mnt/room-run/challenger.jsonl
python scripts/training/sft.py experiments/read_the_room/challenger.yaml
```

Training SHA-256 is `4e020356e03cb50d085f2c9d1880115d8b545663975857daa524017189003471`. One fresh rank-8 LoRA used two epochs, 2,050 steps and seed 127. All 2,050 unique situations are synthetic. The training files include offensive material, including quoted slurs and harassment. No private Discord history, real member profiles, public benchmark items or post-hoc filter examples were used.

## Evidence and limitations

- [Plan](../banter-plan.txt) and [selection disclosure](RELEASE.md). Results were known when this checkpoint was selected. One author generated the English examples and labels. Neither live deployment nor independent moderator agreement was tested.
- [Training receipt](training.json), [clean rerun metadata](verification.json), [raw reproducibility scores](reproduction.json), [recount](recount.json). Both anonymous executions produced identical bytes. The original benchmark, rotations and missing-field controls are separate from gaming. The 21 focused tests passed. The wider Halo CPU suite retained 34 failures and 19 errors, with the same test IDs as the Community run.
- [Five-model scores](scores.json), [comparison](comparison.json) and [paired diagnostics](paired.json). Run `python experiments/read_the_room/banter/analyze.py` to recount discordant pairs and the masked-input ceiling. All original and gaming logits for stock and Banter match the clean reproduction. The public diagnostics use external data and are excluded from the single competition command.
- The two gaming misses were an ambiguous jab allowed and an insult escalated too far. In a separate public chat diagnostic Banter allowed five actionable messages of 76, compared with two for Community. The optional runtime filter was added after reviewing an error. No live moderation is enabled here.
- [First release at its original revision](https://github.com/water-bear86/halo/tree/40d8987d57ac403e19d9d2ac6dd2ce9d992e11a0/experiments/read_the_room/final). Its evaluation remains pinned to different weights.
