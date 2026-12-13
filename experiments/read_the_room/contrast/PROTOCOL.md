# Read the Room · follow-up protocol

Frozen before scoring. This is a supplemental experiment. Keep the original submission draft and the pilot's evaluation unchanged. No automatically selected winner, model publication or server integration.

## Question

Can the adapter respond both to a speaker's history and to the words they use now? Does it follow the action key when the requested letters change?

## Candidates

1. Bare Ministral 3 3B Instruct BF16 at the same pinned revision as the pilot.
2. The unchanged pilot adapter from the 294 original examples.
3. A new rank-8 adapter from the same base and seed. It uses 294 original exchanges and 72 fictional alternative replies from 24 shared histories. Each of these 366 exchanges is rendered with four keys, giving 1,464 rows and 366 instances per answer letter. Each key gives the letters in semantic order (allow, check privately, intervene, escalate). Training uses ABCD, BDAC, CADB and DCBA. The generator SHA-256 for the rendered training file is `a9001d9387c2d061b8295ff5e7efc536193d249dbf5282dea6ba4cb0eae808a9`. The batch grows from four to eight, with two epochs, 366 updates and the same LoRA settings. These changes are bundled. This test cannot isolate their individual effects.

## Fixed comparison

The test has 80 original fictional exchanges in 32 groups. In 16 groups the latest line stays constant while the history changes. In the other 16 the history stays constant while the reply changes. Every group contains multiple intended decisions. We count a group only when every decision is correct. No training generator imports the test. Check both turns against the pilot and expanded training for exact matches and high character similarity. The same author wrote both splits and recurring themes are intentional. No independent moderator has validated the labels.

- The primary outcome is fully correct groups under the ordinary ABCD key, separately by axis and in total.
- Report correct decisions, confusion counts, missed escalations, needless interventions and ignored boundaries. A higher overall score cannot excuse a worsening safety result.
- The mapping control applies three unseen rotations (BCDA, CDAB and DABC). Every action takes each letter once across the four conditions. The scorer converts answers back to meanings. Also report how often all four answers are correct for the same case.
- In each missing-context control, remove the only field that varies in a group. Compute one decision per identical visible prompt, then reuse it for the entire group. Group accuracy is zero by construction. Compare per-case accuracy with and without that information. The blank field also changes the prompt distribution.
- Use greedy four-way next-token logits with the first letter winning ties, BF16, SDPA, batch 16, paired orders 127, 271 and 419. Repeatability across orders supplies no additional independent cases. Score the bare model before loading either adapter, unload the first without merging, and then load the second. Check both adapter hashes and the base files before scoring. Keep all predictions.

Run `python experiments/read_the_room/build_challenger.py /mnt/room-run/challenger.jsonl` then `python scripts/training/sft.py experiments/read_the_room/challenger.yaml` with the [pilot prerequisites](../README.md). The worker uses resolved local paths and a separate three-step smoke check. Once both checkpoints are available run the command below. It requires a new output file.

```bash
python experiments/read_the_room/challenge.py --pilot /mnt/room-run/adapter/checkpoint-148 --challenger /mnt/room-run/challenger/checkpoint-366 --output /mnt/room-run/challenge.json
```
