# Read the Room - Banter

Track `ft-mistral` · Team lead @water-bear86 · Modal, Lovable and Nebius Token Factory · Public branch [read-the-room](https://github.com/water-bear86/halo/tree/read-the-room)

We trained RTR-LLM to work as a Discord moderator. We fine-tuned `mistralai/Ministral-3-3B-Instruct-2512-BF16` with a rank-8 LoRA using White Circle Halo. We contrasted short gaming messages and placed the same line in two different histories. We varied the answer key for each training exchange.

**The adapter solved 30 of 32 gaming pairs. Stock solved 1.** Both decisions in a pair must be correct. Both saw the same 64 fictional gaming cases on one H100, BF16 and SDPA, evaluation batch 16, greedy A–D. All three paired orderings (127, 271, 419) gave these pair counts. We trained once with seed 127. [Scores, controls and errors](../experiments/read_the_room/banter/README.md) · [Write-up and challenge](https://rtrllm.online/) · [Paper](https://huggingface.co/based-fox/read-the-room-banter/resolve/main/read-the-room.pdf)

We used three blind judges on Nebius Token Factory as a supplementary check. They matched both actions for Banter on 20 of 32 gaming pairs and stock on 7. The primary result above uses the original author labels.

After freezing the weights, we tested 100 new fictional conversations written on Nebius Token Factory. Banter matched 68 assigned actions and stock matched 32. Three other models judged the conversations blind. Of the 98 with a majority, Banter matched 74 and stock matched 53. Banter allowed two threats involving home addresses. [Fresh test, blind review and reproduction files](../experiments/read_the_room/banter/FRESH.md) · [Study supplement](https://huggingface.co/based-fox/read-the-room-banter/resolve/main/fresh-100.pdf)

## Reproduce

Run on the public Halo Hopper image. The following command works on the base and the submission. The equivalent checkout command is `python experiments/read_the_room/release.py`.

```bash
python -c 'import hashlib,runpy,sys; from huggingface_hub import hf_hub_download; p=hf_hub_download("based-fox/read-the-room-banter","evaluate.zip",revision="7b4df0408c14fc5e489f697d424acc960c7d4dc7",token=False); hashlib.sha256(open(p,"rb").read()).hexdigest()=="f3bda77c479cf0c446ce738d72aae574db6f78b19c3ac3291a7a7ee34d4e2121" or sys.exit("Scorer checksum mismatch"); sys.argv=[p]; runpy.run_path(p,run_name="__main__")'
```

## Sources and limits

We used White Circle Halo, Mistral AI's pinned base and Discord's public moderation guidance. The writeup credits ChatMod Bench, HateCheck and Civil Comments in Context for separate checks. OpenAI Codex GPT-6 wrote the fictional training cases and the original evaluation with their labels. DeepSeek V4.1 Flash (1017) and GLM-5.3-Flash wrote the new conversations. GPT-OSS 120B, Gemma 3 27B IT and Qwen3 30B A3B Instruct 2507 provided the blind judgments. We found no reused entrant work. The primary cases were seen during selection. One ambiguous gaming comment was allowed, one insult was escalated too far and general quiz performance fell. The optional runtime filter was excluded. No private server history, independent moderator labels or live validation.

## Acknowledgment

- Rules read and accepted by: @water-bear86, 2026-12-01
