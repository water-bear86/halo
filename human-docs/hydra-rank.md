# HYDRA-G4 ticket ranking protocol

## Decision

Three tickets arrive together, one each for BTC, ETH and ZEC. Choose the largest positive forecast after a 15 bps round trip. A ticket cannot duplicate a held asset or exceed the all-in stop budget. Break equal forecasts by earlier listing. Choose cash if no ticket qualifies. A hard guard can veto an unsafe paper order. It cannot silently repair a model answer in the decision score.

## Frozen comparison

Train one rank-8 attention LoRA from stock Gemma 4 E2B Instruct, revision `3e22461f65e89153144f8adb70e3b8c2cc9845a7`, with Halo SFT, seed 127. Generate 2,048 individual fiction cases. Exclude the public tape and all private history from training. Use the last checkpoint. Score stock and tuned together with greedy A–D token scores over the same inputs. Repeat on menu shuffles 127, 271 and 419. These are paired robustness checks of one fit.

The primary score is the percentage of 180 unseen pairs with **both** answers correct, averaged over shuffles. Each pair contains the same three tickets. Either the best eligible market becomes occupied or the budget tightens enough to invalidate it. In half the pairs an alternative survives. In the rest cash is correct. Use a held-out rendering, independently drawn values and a distinct generator. Report individual accuracy, unsafe proposals, misses and both intervention types. Compare an exact rule and a gross-forecast-only rule. Check unrelated multiple choice questions for drift.

## Historical stress test

Use the [Speirsy11 crypto-dataset](https://github.com/Speirsy11/crypto-dataset/tree/841a927536188d93d0e7d982654d7672d6c850a1) Binance USDT 15-minute candles under its [CC0 dedication](https://github.com/Speirsy11/crypto-dataset/blob/841a927536188d93d0e7d982654d7672d6c850a1/DATA_LICENSE). Check every source hash, UTC boundary and component count. Decide hourly from December 1 at 01:00 through December 7 at 21:00 UTC 2026 inclusive. This is a retrospective proxy. Related markets and dates featured in earlier work.

The signed move of the past hour gives the direction and its absolute size in whole bps is a deliberately simple momentum forecast. Set the stop to the past hour's high-low range in bps with a 10 bps floor, take profit at twice the stop, and limit planned loss including fees to 100 bps. Use the stable order BTC, ETH, ZEC. Open at the candle one bar after the decision, exit after two hours at latest, resolve ambiguous candles stop first and account for gaps. No more than one new ticket per hour, three active at most. Each arm sees only its own occupied assets. Veto invalid orders and record them. Every fill has $1,000 fixed exposure on $10,000 initial equity. Model long and short price changes symmetrically. Deduct 15 bps once. No borrow, leverage, funding, order book or actual fills.

Run stock, tuned, the exact rule and the largest gross forecast with the same guard. Report winning and losing bps separately, net, asset concentration, closed-equity drawdown and the original test of more fills without higher losses. The primary test concerns rule-following. A positive score or profitable replay cannot establish predictive alpha or qualify live trading.

## Supplemental synthetic P&L

This diagnostic was added during training, before scoring. Keep the primary metric and adapter unchanged. Each seven-day path shares the same innovations and first hour with its counterparts. Use seed 54107. Fix hourly log-return autocorrelation at +0.8, zero or −0.8 with stationary standard deviations of 21, 32 and 54 bps in market order. A common factor supplies 36% of innovation variance. A Gaussian bridge supplies four price steps per bar. Apply the frozen hourly rule, lag, stop, target, fees and positions in each world. Compare all four arms. A path with engineered persistence tests the mechanics of momentum. One draw per regime says little about real markets.
