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
