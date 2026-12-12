# Read the Room

Track `ft-mistral` · Team lead @water-bear86 · Modal · Private draft, no public branch yet

We adapted `mistralai/Ministral-3-3B-Instruct-2512-BF16` with Halo LoRA to advise a human moderator. The same joke can be invited, unclear or unwelcome. We train on fictional conversations and test whether changing the preceding conversation changes the model's decision appropriately.

## Result

Stock averaged **1 of 24** complete groups and the adapter averaged **16 of 24**. Each group requires every reading to be correct. Both conditions used the same 59 cases on one H100, BF16, SDPA, prompts below 768 tokens, batch size 8 and greedy selection over A–D. The seeds vary batch order. We trained once with seed 127.

| Order seed | Stock | LoRA |
| --- | ---: | ---: |
| 127 | 1 | 16 |
| 271 | 1 | 16 |
| 419 | 1 | 16 |

## Reproduce

Follow the [recipe and setup](../experiments/read_the_room/README.md) to generate the training data and adapter first. The comparison uses one H100.

```bash
python experiments/read_the_room/score.py --adapter /mnt/room-run/adapter/checkpoint-148 --output /mnt/room-run/scores.json
```

## Sources and limits

The experiment uses the [Ministral checkpoint](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512-BF16) and [Discord's public guidance](https://discord.com/guidelines). We reused no other entrant's work. One author produced both splits. There are no private chats, independent human labels, live validation or automatic moderation. See the [full predictions](../experiments/read_the_room/pilot/scores.json).

## Acknowledgment

- Rules read and accepted by: @water-bear86, 2026-12-01
