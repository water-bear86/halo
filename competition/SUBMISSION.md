# HYDRA-G4

Track `ft-gemma` · Team lead @water-bear86 · Modal · Intended public branch `hydra-rank`

Can Gemma change its choice when a portfolio constraint changes? We trained `google/gemma-4-E2B-it` with Halo on synthetic trades and compared the adapters on market-derived tickets. The model receives forecasts, stop distances, a loss cap and current positions. It chooses a market or cash.

**The selected adapter solved 985 of 1,080 pairs. Stock solved 122.** Both decisions in a scenario have to be correct. We ran the same 360 scenarios on one H100 with three order draws, with seeds 127, 271 and 419, BF16, FP32 action projection, batch 16. Each adapter fit once with seed 127. [Protocol](../human-docs/hydra-transfer.md) · [Full results and controls](../experiments/hydra_rank/evidence/transfer.json)

## Private rehearsal

Clean Halo archives produced identical scores with the same locally staged model and prices. Public links and final review remain pending.

```bash
python /tmp/input/transfer.zip --source /tmp/input/prices --first /tmp/input/first --second /tmp/input/second --folder /tmp/report
```

White Circle Halo supplied training, Google supplied Gemma, and Speirsy11 supplied CC0 Binance spot candles. The exact rule solves this task. Stock always chose the first ticket. The panel informed model selection. The selected adapter also passed a separate [ordering test](../experiments/hydra_rank/evidence/six-orders.json) more often than stock. Both models and the rule lost money every week in the paper replay. Neither this score nor simulated trades establish profitability. The wider Halo convention suite has unresolved failures. Historical and simulated results are retained in the evidence folder.

## Acknowledgment

- Rules read and accepted by: @water-bear86, 2026-12-01
