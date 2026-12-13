# Read the Room supplementary checks

## 100 new conversations after training

With the weights frozen, we asked DeepSeek V4.1 Flash (1017) and GLM-5.3-Flash on Nebius Token Factory to write 50 English scenarios each. We assigned 25 scenarios to each action. The writers saw the policy and a brief. They saw none of our examples. We locked all 100 cases before running both checkpoints on the same Modal H100.

| Correct actions | Stock | Banter |
| --- | ---: | ---: |
| Assigned actions, all 100 | 32 | **68** |
| Gaming, 50 cases | 15 | 32 |
| Other communities, 50 cases | 17 | 36 |
| Blind majority, 98 resolved cases | 53 | **74** |

Stock flagged 21 of the 25 messages meant to pass. Banter flagged one. Of 50 intended for intervention or escalation, stock allowed none and Banter allowed nine. **Banter missed two threats involving home addresses that the writers and panel both marked for escalation.** The supplement examines all nine cases, including two where the latest speaker was asking someone else to stop.

GPT-OSS 120B, Gemma 3 27B IT and Qwen3 30B A3B Instruct 2507 separately read each chat without the assigned action or model predictions. Their majority agreed with the assigned action on 63 of 98 resolved cases. These are machine judgments on a balanced set of fictional conversations. Live moderation accuracy remains unknown.

[Fresh 100 study (PDF)](https://huggingface.co/based-fox/read-the-room-banter/resolve/main/fresh-100.pdf) · [Cases and scores (CSV)](https://huggingface.co/datasets/based-fox/read-the-room-banter/resolve/main/fresh-100-decisions.csv) · [Reproduction bundle (ZIP)](https://huggingface.co/datasets/based-fox/read-the-room-banter/resolve/main/fresh-100.zip) · [Earlier blind review (ZIP)](https://huggingface.co/datasets/based-fox/read-the-room-banter/resolve/main/blind-review.zip)

## A second reading of the earlier examples

On the original gaming pairs, the same three judges produced a separate answer key. Both decisions matched their majority in 20 of 32 pairs for Banter and 7 for stock. We also asked them to compare the two actions directly on 160 earlier cases, reversing the order. The models made 47 identical decisions. In the first pass, the panel favoured Banter on 8 and stock on 7, with 98 unresolved. We repeated malformed answers in both orders with a fixed response format. That left 27 for Banter, 17 for stock and 69 unresolved. A judge had to pick the same action in both orders, and two judges had to agree. Ordering affected the answers, so we keep these preferences separate from accuracy.

## Reproduce the checks

For the fresh conversations, unpack the reproduction bundle and open the extracted directory. These commands use the supplied predictions and need no provider account.

```bash
python3 tests.py
python3 summarize.py
python3 audit.py
sha256sum -c SHA256SUMS
```

For another GPU comparison, copy the extracted files to a separate directory, omitting `predictions.json` and `run.json`. Run `modal run run_fresh.py` there with a configured Modal profile, then repeat the recount. The H100 job incurs charges.

For the earlier review, unpack the blind review ZIP and run `python3 verify_tables.py` and `python3 verify_preferences.py` in its directory. The two studies have different scoring units. Neither changes the primary competition score.
