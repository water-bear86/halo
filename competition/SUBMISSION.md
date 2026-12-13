# HYDRA-G4

Track `ft-gemma` · Team lead @water-bear86 · Modal · Intended public branch `hydra-rank`

A trader has three tickets. What happens when the strongest ticket would double an open position or break the loss limit? We used Halo SFT to train a fresh adapter for `google/gemma-4-E2B-it` on synthetic portfolio decisions. The task asks for the best eligible forecast after costs, or cash.

**Complete pairs went from 1.481481% for stock to 57.592593% for tuned.** Each of the three orders contains 180 pairs. Both answers must be correct. The paired runs use one H100, greedy A–D decoding, batch 16, BF16 and FP32 choice projection. The training seed is 127. [Protocol and limitations](../human-docs/hydra-rank.md) · [All measurements](../experiments/hydra_rank/evidence/measurements.json)

## Private rehearsal

Both clean checkouts used the same staged adapter, evaluator and price files. Public links and final review remain pending.

```bash
python /tmp/input/model/evaluate.zip --source /tmp/input/source --adapter /tmp/input/model --folder /tmp/report
```

The exact rule can implement this task directly. The historical replay uses a Binance spot-price proxy from Speirsy11 under CC0. It cannot establish an edge on Hyperliquid. We reused White Circle Halo and Google's Gemma. The wider convention suite has unresolved failures.

## Acknowledgment

- Rules read and accepted by: @water-bear86, 2026-12-01
