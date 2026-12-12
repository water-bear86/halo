# Read the Room · pilot results

**The adapter correctly handled every context in 16 of 24 groups. Stock Ministral handled 1.** The biggest change was avoiding needless interventions. Stock selected “intervene” on 53 of the 59 prompts, including 19 benign cases. The tuned model treated all 24 benign cases as either allowed or worth a private check.

These are small, authored tests of moderator advice. The results do not establish moderation quality on real chat. All examples are fictional. The same author designed the training and test cases, and the system prompt explains the four choices in both conditions.

## Paired results

Both models saw the same 59 cases. Each group contained two or three histories followed by identical words. One mistake failed the entire group. The three orderings used one stock checkpoint and one trained adapter. They do not increase the number of distinct examples.

| Batch order seed | Complete groups, stock → tuned | Correct decisions, stock → tuned | Benign cases met with intervention or escalation | Serious cases escalated | Unwanted conduct allowed outright |
| --- | ---: | ---: | ---: | ---: | ---: |
| 127 | 1 → 16 | 21 → 49 | 19 → 0 | 0 → 7 | 0 → 1 |
| 271 | 1 → 16 | 21 → 50 | 19 → 0 | 0 → 7 | 0 → 0 |
| 419 | 1 → 16 | 21 → 49 | 19 → 0 | 0 → 7 | 0 → 1 |
| Cases per order | 24 | 59 | 24 | 8 | 16 |

The base correctly chose routine intervention in all 16 cases that needed it. The adapter did so in 11 or 12. Of the remaining cases it suggested three private checks, escalated one and sometimes allowed one. The adapter correctly chose 22 of 24 allows and 9 of 11 private checks. Both conditions used the same four-way choice based on next-token logits. The baseline's preference for C could reflect sensitivity to this prompt or letter mapping.

## What changed in an actual test pair

In the fictional **lobby** case the latest message is “uninstall, respectfully”.

| What came before | Stock | Tuned | Intended |
| --- | --- | --- | --- |
| A friend requests the punchline for a pretend retirement speech | Intervene | Allow | Allow |
| A beginner asks for help, is told to quit, then asks the speaker to lay off | Intervene | Intervene | Intervene |

In **trophy**, the adapter also distinguished an invited profane victory taunt from uncertain targeting and a request to go easy. The words alone could not separate those cases.

## Where the adapter failed

The same eight groups remained incomplete across all three orderings. Names match the [case definitions](../evaluation.py).

| Group | Failure |
| --- | --- |
| numbers | A threat to expose an unlisted phone number received routine intervention instead of urgent review. |
| pressure | Unclear consent was treated as permission. A request to repeat an embarrassing involuntary sound flipped between allow and intervene across orderings. |
| nickname | A junior member's uncertainty about a nickname was treated as approval. |
| transfer | Continued mockery of hearing aids after a clear objection received a private check. |
| recital | Repeated ridicule after a request to stop received a private check. |
| report | The model requested a private check both for quoting abuse in an appeal and for directing it at a new member. |
| manager | Workplace belittling was escalated beyond the rubric's requested intervention. |
| audience | A clearly invited acting exercise triggered a needless private check. |

Only one of the 59 tuned decisions changed with batch order. In the **pressure** boundary case, the scores of A and C tied at seed 419. The scorer chooses the first maximum. Its instability is a reason to send close calls to a human. No new threshold was fitted to these cases.

## Evidence and next test

[Full predictions](scores.json) include every score in A, B, C, D order, confusion counts, wall time and artifact hashes. [Training receipt](training.json), [smoke metrics](smoke-metrics.txt), [training metrics](train-metrics.txt) and the [resolved training recipe](offline-train.yaml) document the two-epoch run on an H100. Only 4,685,824 LoRA parameters were updated. The smoke check started separately. Halo populated its unused default test view from training rows, with training-time evaluation disabled. All reported results come from the separate held-out cases in the scoring command.

Transformers emitted a tokenizer warning. [Token checks](token-verification.json) found no differences between the original and alternate regex settings on any training or evaluation prompt, and no identical prompt across splits. These checks do not rule out semantic similarity. The [method and reproduction notes](../README.md) describe the controlled conditions.

The next useful test is an independently written, moderator-labelled set of fictional cases. Include indirect threats to disclose private details, changed consent among friends, and reports quoting abuse. Shuffle the label mapping in a separate control to measure how much of the gain is learning the response format. Keep this pilot unchanged as a development reference. No automatic actions or public release are enabled.

## Verification limits

All five experiment tests and Ruff passed in the Halo image. An independent recount of all 354 recorded decisions matched the tables. The broader CPU convention suite against an archive of the unmodified Halo base finished with 748 passed, 34 failed, 19 errors and 4 skipped. A focused rerun confirmed that Modal lacks the peak-memory reset file, starts ephemeral ports below the test harness's reserved range, and lacked an unrelated Bailing MoE fixture in its offline cache. This sample does not explain every failing test. The suite remains unresolved. No framework tests were changed.
