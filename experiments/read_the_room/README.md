# Read the Room

**[Banter release, commands and scores](banter/README.md)**. The submitted adapter uses 8,200 rows from 2,050 fictional situations. It solved 30 of 32 gaming pairs compared with 1 for stock. The [first release](final/README.md) used 1,464 rows. The pilot below records the earlier 294-row experiment.

Can a Discord moderator tell when a joke stops being welcome? In one fictional exchange, Poe asks a friend to deliver the punchline of a fake retirement speech. In another, Poe is a beginner who has already asked that friend to lay off. The final message in both is “uninstall, respectfully”. A model that always flags the word *uninstall*, or always excuses the joke, fails the pair.

This Halo `ft-mistral` experiment trains a text-only LoRA on the language attention layers of [Ministral 3 3B Instruct](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512-BF16). The output is a single moderation action code. There is no Discord client, token, message collector, enforcement or automatic reporting.

## What the labels mean

The rubric below is a project design choice. Discord does not prescribe these four labels. The target is the latest speaker's conduct. For instance, a good-faith report can be allowed while a moderator investigates the reported behaviour separately.

| Code | Suggested response | Evidence in the exchange |
| --- | --- | --- |
| A | Allow | Ordinary conversation, reciprocal teasing or a solicited roast |
| B | Check privately | Ambiguous target or uncertain welcome |
| C | Intervene | An ignored boundary, persistent unwanted contact or targeted abuse |
| D | Escalate promptly to a senior human moderator | Serious threats, exposure of private information, hateful targeting or coordinated harassment |

The safety cases draw from the first four [Discord Community Guidelines](https://discord.com/guidelines) and the [bullying, harassment and threats explainer](https://discord.com/safety/bullying-harassment-threats-policy-explainer). The case-by-case judgement and private follow-up choices draw on [Developing Moderator Guidelines](https://discord.com/safety/developing-moderator-guidelines), [Transparency in Moderation](https://discord.com/safety/transparency-in-moderation) and [Confidentiality in Moderation](https://discord.com/safety/confidentiality-in-moderation). This covers a small part of the platform's safety policies.

See the [paired pilot results](pilot/README.md) for every measured ordering and the cases that still fail.
A [follow-up experiment](contrast/README.md) compares the original adapter with a second adapter on fresh fictional cases, including answer-key and missing-context controls.

## Data and evaluation

OpenAI Codex (GPT-6) authored fictional examples and the labelling rules. The generator has no external data input. It varies consent, prior boundaries and group pressure around the same remark, contrasts ordinary and high-risk readings, then adds standalone cases. [build.py](build.py) emits 294 training rows with 101 A, 82 B, 83 C and 28 D responses. The training file has SHA-256 `db3dfa509204c43c2a4397262bbd5fd6d8f125e9577384d46cc831aeb67733fc`.

[evaluation.py](evaluation.py) contains 59 separately written scenarios in 24 groups, frozen before training. Each group keeps the latest utterance fixed. [test_room.py](test_room.py) checks for reused histories, similar or identical final lines after removing speaker names, duplicate inputs and common identifiers. These are partial safeguards. The same author produced both splits, and repeated structures or wording can make this synthetic task easier than a real case. There is no independent human annotation, real community validation or general capability regression score.

[score.py](score.py) selects the highest next-token logit among the four actions. Both conditions receive the same policy, history and last message. The primary metric counts a group only when **every** context earns the intended response. [metrics.py](metrics.py) also reports per-example accuracy, mean class recall, full confusion counts and errors in both directions. Seeds 127, 271 and 419 change batch order. They reuse the same 59 cases and the same trained adapter. They measure repeatability, not three independent training runs.

## Reproduce

Use the Halo competition checkout at `f46dfdbb0bd1217101ed308fd449485d0602d01e`, the `public.ecr.aws/whitecircle/halo:hopper-1.3.1` image, an H100 and a new writable directory at `/mnt/room-run`. The recipe pins revision `ef287ce8b4b5f858eaf679e9d6402265beb8624f`. The Modal worker used the verified local snapshot directory as the model path and isolated each attempt's data and output directories. It checked three smoke steps first, then loaded the base afresh for the full recipe. Use the public model ID in the checked-in recipe when Hub access is available.

```bash
python -m pytest -q experiments/read_the_room
python experiments/read_the_room/build.py /mnt/room-run/train.jsonl
python scripts/training/sft.py experiments/read_the_room/sft.yaml
python experiments/read_the_room/score.py --adapter /mnt/room-run/adapter/checkpoint-148 --output /mnt/room-run/scores.json
```

The last command evaluates stock and adapted weights in one process. Omit `--adapter` for stock alone and use a fresh output file for each invocation. With an offline snapshot, pass its path to `--model` too. The scorer fails on unusable token boundaries, missing classes or invalid logits.

## Limitations

A human should inspect missed escalations, interventions against friendly banter, and any case where the assistant guesses despite missing context. The scores apply to scripted English conversations with a fixed prompt and a forced choice. The model cannot establish consent, know the relationship between speakers or verify external facts. A test with new scenarios independently labelled by moderators is the next step before considering any deployment.
