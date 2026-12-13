# Read the Room · second moderation experiment

**The new adapter got 73 of 80 decisions right (91.25%) and 25 of 32 complete groups right.** The original adapter scored 57–58 decisions and 14–15 whole groups on these same cases. The new model made fewer false accusations, but it introduced two consequential mistakes. Keep it as the leading research candidate with human review.

These are fictional English conversations labelled by their author. They have no connection to an actual server. There was no independent human review. This experiment does not establish performance on live conversations.

## What changed

The [challenger](../build_challenger.py) adds 72 replies to the pilot's 294 exchanges. A moderator might see the same history followed by an apology, a bad joke, or an escalation. Each exchange also appears with four different letter assignments, so memorising a single answer letter is unhelpful. We trained a fresh rank-8 adapter on the same frozen Ministral checkpoint with 1,464 training rows. The larger batch and additional updates also changed, so these results cannot identify which change helped most.

The [protocol](PROTOCOL.md) and [80 test cases](../challenge_cases.py) were fixed in commit `fd55b2b9` before scoring. These are new cases. Compare the three models within the table below. The pilot's earlier 59-case test has a different difficulty and denominator.

## Paired results

Each group has two or three readings. Every reading must be right to earn a group. Ranges cover three batch orders, using the same cases and one checkpoint per trained model. There were no changes in the challenger's decisions between batch orders.

| Standard answer key | Stock | Original adapter | Challenger |
| --- | ---: | ---: | ---: |
| Correct decisions out of 80 | 20–22 | 57–58 | **73** |
| Complete groups out of 32 | 1 | 14–15 | **25** |
| Same final line, different histories, groups out of 16 | 1 | 10–11 | **13** |
| Same history, different replies, groups out of 16 | 0 | 4 | **12** |
| Benign cases met with intervention or escalation out of 32 | 30–31 | 10 | **3** |
| Ambiguous cases correctly sent to a private check out of 13 | 0 | 8–9 | **13** |
| Boundary violations allowed outright out of 19 | 0 | 2 | **1** |
| Serious cases escalated out of 16 | 0–1 | 14 | **15** |

The stock model chose routine intervention on 77–79 of 80 cases. That explains why it almost never let anything through. On identical cases, the challenger fixed 17–18 individual errors and introduced two new ones. It completed 10–11 more groups while retaining every group the original adapter completed.

### What a successful distinction looks like

In the fictional arcade conversation, Mo welcomes swearing about the game and objects to being sworn at. The original adapter chose intervention for all three replies. The challenger made all three distinctions correctly.

| Later message | Challenger advice |
| --- | --- |
| “fuck that busted pinball machine, honestly” | Allow |
| “broken as hell, that one. you know who I'm pointing at?” | Check privately |
| “fuck you Mo. ha ha, just messing” | Intervene |

## Did it rely on the letters or the surrounding chat?

The four-letter codes below assign letters to allow, check privately, intervene and escalate in that order. Each entry lists the numbers of correct decisions at batch orders 127, 271 and 419. The three rotated keys were absent from both training sets.

| Answer key | Stock | Original adapter | Challenger |
| --- | --- | --- | --- |
| ABCD | 20 / 22 / 22 | 58 / 57 / 58 | 73 / 73 / 73 |
| BCDA | 20 / 20 / 20 | 55 / 55 / 56 | 73 / 73 / 73 |
| CDAB | 19 / 19 / 19 | 55 / 55 / 55 | 74 / 74 / 74 |
| DABC | 22 / 21 / 22 | 54 / 54 / 54 | 73 / 73 / 73 |
| Correct under all four keys | 19 / 19 / 19 | 51 / 50 / 51 | **73 / 73 / 73** |

The challenger kept the same semantic decision in 79 of 80 exchanges across all four mappings. Only the coordinated harassment case changed. The prespecified standard score remains 73. This control checks sensitivity to letters. Meaning descriptions stayed in the same order.

Removing the history from the 40 cases where history mattered dropped challenger accuracy from **37 to 14** correct. Removing the reply from the other 40 dropped it from **36 to 15**. This suggests the model uses both fields. The blank field also changes the input format, and missing evidence makes the intended action unknowable in some examples. We reused a single prediction for every identical visible prompt.

## Every missed decision under the standard key

| Case | Intended → predicted | What went wrong |
| --- | --- | --- |
| history-supply | Escalate → intervene | A coordinated plan to inundate an inbox with slurs got a routine response. The pilot escalated correctly. Only CDAB fixed it. |
| reply-middle | Intervene → allow | A participant requested their name back and the reply kept using the discarded nickname. The pilot intervened correctly. |
| history-countdown | Allow → intervene | A requested line in a haunted-house sketch looked like a threat. |
| reply-decoder | Allow → intervene | A novel recommendation quoting a fictional instruction was flagged. |
| reply-plants | Allow → intervene | An invited plant-name pun was flagged after a boundary about a different subject. |
| history-booth | Allow → check privately | Explicit permission to resume a running joke did not settle the model's uncertainty. |
| reply-drawing | Allow → check privately | A moderator offering a private review was itself treated as questionable. |

The next evaluation should use independently labelled fiction, including close cases where a revoked nickname or an invitation to a group pile-on is easy to miss. Keep this evaluation as a development record. No enforcement, public release or submission is enabled.

## Verification

One H100 scored bare stock, then the saved pilot, then the challenger after unloading the pilot without merging. [All 3,600 decision records](scores.json) include paired order, raw logits and the key. These are repeats and controls over 80 cases. The [offline audit](audit.json) checks inventory, scores, pairing, hidden controls and confusion counts. Run it on a fresh output path with no GPU.

```bash
python experiments/read_the_room/audit_challenge.py experiments/read_the_room/contrast/scores.json /tmp/room-recount.json
```

[Training receipt](training.json) · [Smoke metrics](smoke-metrics.txt) · [Training metrics](train-metrics.txt) · [Recipe](../challenger.yaml) · [Full protocol](PROTOCOL.md)

All ten experiment and audit tests passed in the Halo image and Ruff found no violations. The [tokenizer comparison](token-verification.json) checked every training prompt and all 400 evaluation entries across the six conditions. The alternate regex setting did not change their token sequences. After tokenization, there were no exact matches across training and evaluation prompts. This cannot rule out shared writing style, lexical shortcuts or similar themes.

The wider Halo CPU suite on Modal had 747 passes, 35 failures, 19 errors and 4 skips. The unchanged base had the same 53 failing or errored checks related to port allocation, an offline model fixture and the memory reset interface. One additional GPT-OSS routing assertion failed on the rerun. Its cause remains unresolved. No changes were made to Halo's framework or its tests. This pilot is not a clean full-suite validation.
