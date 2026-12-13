# Independent confirmation of the ranking experiment

The first run remains in the [original results](../experiments/hydra_rank/evidence/measurements.json). Its test is now development evidence. No December scores will select a second adapter. The following comparison uses new menus and no new private history.

## Frozen plan

Fit one new rank-8 SFT adapter from the same Gemma revision on the original 2,048 singles plus 3,072 synthetic menu pairs. Vary order, presentation, available risk and existing positions. Some context changes leave the right answer alone. Keep the last checkpoint, with no selection by score. Changing data volume and style together precludes isolating a single cause.

Use market signals from the pinned CC0 Binance spot collection in August, September and November 2026. October stays closed. The model sees whole-bps summaries of the preceding hour only. The months were chosen before scoring. These are retrospective tests on another venue. Some calendar dates appeared in past HYDRA research. None of the new training examples uses price history.

For each month, reserve days 1–7 for complete portfolios with the same 165 clocks, stops, costs and lag as the first replay. For the intervention test use days 9–28. On each hour derive the three tickets from that market's previous four settled bars. Use a random loss cap and either occupy a market or reduce the cap. Sample by a stable hash within each stratum. Include switches, forced cash and unchanged answers in equal numbers. No selection uses a future price, a trade result or a model prediction. Use the same pair counts per month. Give all arms new wording. Screen against both training mixes for duplicate menus. Never supply the gold choice as input.

The primary metric is the mean share of pairs with both decisions right across three orders (127, 271, 419). Also report all-order accuracy, individual answers, constraints violated, missed eligible trades, unchanged decisions and a repeat of the general probe. Compare stock, the first and second adapters, a gross-only chooser and the exact rule. Evaluate the risk of underestimating the base with an additional worked example for stock. We prefer the new candidate only if mean pair accuracy and all-order accuracy both improve on the first adapter and the share of occupied or over-budget answers does not rise. Otherwise retain the original. Report every arm either way. The selection set cannot then serve as a blind test of the selected model.

Separate from ranking, report all three paper weeks for stock, each adapter, the exact rule and the gross-only control. Include losing weeks, winning and losing bps, fills and drawdown for each. The economic comparison cannot override the primary decision score. A better ranker need not make a profitable trader.

## Input audit before scoring

Every 15-minute timestamp is present. Of 26,208 asset bars across the three complete months, 94 have 14 underlying minutes instead of 15. Count the common mask across assets once per hour. The replay excludes every decision whose lookback, lag or entire possible settlement window intersects such a bar. This removes August 2 at 09:00, 10:00 and 11:00 UTC. That leaves 162, 165 and 165 clocks. This filter is a retrospective coverage check, never a price signal. For the separate decision panel only the preceding four bars matter. Missing minutes remove 18, 1 and 7 potential panel hours respectively before selection. No imputation.

For the decision panel, require distinct gross forecasts and an initially eligible trade. Sample up to 40 of each of three outcomes in each of three months, using the smallest available stratum for all nine if necessary. The display order changes within repeats. Tied gross forecasts remain in the economic replay, where the first listed wins. The worked-example arm is a prompt sensitivity check on the decision panel only. It is excluded from the trading comparison.

## Checks after model selection

The second adapter passed the three selection criteria. Its weights and the comparison command stay fixed. Stock chose A for all 2,160 prompts even when given a worked example. A separate check repeats the identical prompts with unrestricted greedy vocabulary, stopping after at most 12 tokens. Count a response only if it ends and contains just the requested letter after whitespace and an optional empty thought header. There is no credit for a partial or invalid reply.

The three draws repeat an order for 145 scenarios. For an additional test of the frozen choice, take every complete hour of day 29 through the end of each of the same three months, in UTC. Require no overlap of two tickets with a training or selection menu. Begin with an empty portfolio and a cap of 100 bps. On odd decision hours lower the cap to 60. On even hours mark the original winner occupied, cycling markets when cash already won. Resolve the intervention before shuffling. Preserve ties and initially empty choices. Check all six permutations without replacement. Include stock, both adapters, the exact rule, a gross-only chooser and one that checks costs and holdings but ignores stops. Report every eligible hour and also the subset that started with an available trade. No choice of model, fit, forecast or execution change will depend on either diagnostic.

## Results

The second adapter solved 985 of 1,080 paired presentations, versus 711 for the first and 122 for stock. It solved all three draws on 311 of 360 cases. At least one asset order repeated across draws in 145 cases. The model selection used this panel.

On the [additional unused hours](../experiments/hydra_rank/evidence/six-orders.json), the second adapter solved all six orders for 121 of 166 hours, including 65 of 86 hours that began with an eligible trade. The first solved 31 and stock solved none. Always holding cash solves 80 hours because the intervention only removes choices. The exact rule solves all 166.

With [ordinary greedy generation](../experiments/hydra_rank/evidence/response-format.json), stock did not finish within 12 tokens on any of the 2,160 requests. This budget cannot measure stock’s ability given longer answers. The second adapter returned a complete single letter on all of them and solved 989 of 1,080 pairs. A second pass reproduced the strict scores and checked spacing in empty response headers. The result was unchanged.

The three-week replay failed the original economic goal. The second adapter made 245 fills and lost $435.01. Stock made 115 and lost $185.92. The exact rule lost $438.78. All three arms lost money each week. [Full selection and replay record](../experiments/hydra_rank/evidence/transfer.json)

To repeat the additional checks in the Halo image, use the public-data bundle at `$BUNDLE` with fresh output paths. The original comparison remains the command in the manifest.

```bash
python experiments/hydra_rank/generation.py --panel "$BUNDLE/dataset/transfer.jsonl" --second "$BUNDLE/model/second" --output /tmp/hydra-native.json
python experiments/hydra_rank/six_orders.py --source "$BUNDLE/dataset/source" --first "$BUNDLE/model/first" --second "$BUNDLE/model/second" --folder /tmp/hydra-exhaustive
python experiments/hydra_rank/stress.py --adapter "$BUNDLE/model/second" --output /tmp/hydra-second-paths.json
```
