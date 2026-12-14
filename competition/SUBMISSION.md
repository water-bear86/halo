# HYDRA-G4

Track `ft-gemma` · Team lead @water-bear86 · Modal · Intended public fork branch `hydra-direction`

Public write-up: https://hydra-g4.lovable.app
X post: https://x.com/AngusDurrie/status/2132311785231581215

We fitted a new LoRA on `google/gemma-4-E2B-it` to choose long, short or skip from signed indicators. The model controls direction. The simulator enforces risk and settlement. The first attempt collapsed to letter C. We retrained with direct action words and a smaller learning rate.

On 1292 July market-hours, mean three-class recall was 33.06861348528015% for stock and 36.643960518073996% for tuned, with the same three option orders on each side. The tuned portfolio failed the separate requirement to trade more without increasing cumulative losing bps. These hypothetical spot replays omit borrowing, order books and funding. See [the protocol](../human-docs/hydra-direction.md) for the split and definitions.

## Reproduction

Use the public Halo Hopper 1.3.1 image on one H100. From the checkout run the following command. It downloads the adapter, evaluation program and data, checks each digest and writes the results in a new temporary directory.

```bash
python -c 'url={'"'"'model'"'"': '"'"'https://huggingface.co/based-fox/hydra-g4/resolve/3fe782a8035138f13b7b7b14b170776501eac6bf/'"'"', '"'"'dataset'"'"': '"'"'https://huggingface.co/datasets/based-fox/hydra-g4/resolve/06351c688fe81cc7929a18b668b648b31158261e/'"'"'}
sha={'"'"'model'"'"': {'"'"'adapter_config.json'"'"': '"'"'84d5c27fdd235f83fcadf5a65ae8763c56b5005d11d9b043170fb3a95389cfb5'"'"', '"'"'adapter_model.safetensors'"'"': '"'"'2f853dced8d2e5910b56c7d7b9db3842c140e76291f92c17593b0c4152a87f74'"'"', '"'"'direction.zip'"'"': '"'"'fb1176f3d4ae8c3293e1cac25cee861bb08ed4cdbf6b23df48fa5911c5a68883'"'"'}, '"'"'dataset'"'"': {'"'"'train.jsonl'"'"': '"'"'04248f72d23a975988a982f8bc2a8fadf9e8871c943bf8399734f93d0a6d351d'"'"', '"'"'source/sha256.json'"'"': '"'"'6097963241ac6f1620d30a2dbdceda137f24ca186debbec9fe0ab5eac3462507'"'"', '"'"'source/07-BTC.parquet'"'"': '"'"'7994dd1692e693181486a6035ec2841556ea3c23ac1ecc896f70effac130ba56'"'"', '"'"'source/07-ETH.parquet'"'"': '"'"'0b513b5ce456d9f9c9db8d343db9aa1586e52ded5e56da0481af92289077dd21'"'"', '"'"'source/07-ZEC.parquet'"'"': '"'"'fd72990ceec6edd15fe47f341af47c61cdd9466575a3d985ee88ea97239111c5'"'"'}}
import concurrent.futures,hashlib,json,os,pathlib,subprocess,sys,tempfile,urllib.request
root=pathlib.Path(tempfile.mkdtemp(prefix="hydra-"))
print(root,flush=True)
def fetch(item):
    group,name,digest=item
    target=root/group/name
    target.parent.mkdir(parents=True,exist_ok=True)
    with urllib.request.urlopen(url[group]+name,timeout=90) as r:
        blob=r.read()
    if hashlib.sha256(blob).hexdigest()!=digest:
        raise ValueError("Digest mismatch "+name)
    target.write_bytes(blob)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(fetch,[(g,n,d) for g,fs in sha.items() for n,d in fs.items()]))
model=root/"model"
dataset=root/"dataset"
env=dict(os.environ,HF_HUB_DISABLE_IMPLICIT_TOKEN="1",WANDB_MODE="disabled",PYTHONPATH=os.getcwd(),PYTHONDONTWRITEBYTECODE="1")
subprocess.run([sys.executable,model/"direction.zip","--source",dataset/"source","--train",dataset/"train.jsonl","--adapter",model,"--folder",root/"result"],check=True,env=env)
r=json.loads((root/"result/report.json").read_text())
print({k:r["scores"][k]["mean_macro_recall_pct"] for k in ("stock","tuned")})
'
```

[Write-up and trade explorer](https://huggingface.co/spaces/based-fox/hydra-g4) · [Model](https://huggingface.co/based-fox/hydra-g4) · [Training and evaluation data](https://huggingface.co/datasets/based-fox/hydra-g4)

The same command returned identical reports on the clean base and changed checkouts. White Circle supplied Halo, Google supplied Gemma and Speirsy11 supplied CC0 Binance USDT candle summaries. OpenAI Codex assisted implementation and analysis. Modal ran SFT and evaluation. No private exchange data or agent logs are part of the release.

## Acknowledgment

- Rules read and accepted by: @water-bear86, 2026-12-01
