# HYDRA-G4

Track `ft-gemma` · Team lead @water-bear86 · Modal · Intended public fork branch `hydra-direction`

We fitted a new LoRA on `google/gemma-4-E2B-it` to choose long, short or skip from signed indicators. The model controls direction. The simulator enforces risk and settlement. The first attempt collapsed to letter C. We retrained with direct action words and a smaller learning rate.

On 1292 July market-hours, mean three-class recall was 33.06861348528015% for stock and 36.643960518073996% for tuned, with the same three option orders on each side. The tuned portfolio failed the separate requirement to trade more without increasing cumulative losing bps. These hypothetical spot replays omit borrowing, order books and funding. See [the protocol](../human-docs/hydra-direction.md) for the split and definitions.

## Private rehearsal

```bash
python /tmp/input/direction.zip --source /tmp/input/prices --train /tmp/input/train.jsonl --adapter /tmp/input/adapter --sample test
```

The verified local paths depend on staged public-source inputs. Public links and final approval are pending. White Circle supplied Halo, Google supplied Gemma and Speirsy11 supplied CC0 Binance USDT candle summaries. OpenAI Codex assisted implementation and analysis. Modal ran SFT and evaluation.

## Acknowledgment

- Rules read and accepted by: @water-bear86, 2026-12-01
