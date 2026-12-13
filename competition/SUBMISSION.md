# Read the Room

Track `ft-mistral` · Team lead @water-bear86 · Modal · Public branch [read-the-room](https://github.com/water-bear86/halo/tree/read-the-room)

We trained a rank-8 LoRA for `mistralai/Ministral-3-3B-Instruct-2512-BF16` with White Circle Halo. The model recommends a response to a human moderator. A joke may be invited, unclear or unwelcome. We varied earlier context and the last reply, then reassigned the letters used to express each action.

**The adapter solved 25 of 32 groups. Stock solved 1.** Every reading in a group must be correct. Both saw the same 80 fictional cases on one H100, BF16 and SDPA, evaluation batch 16, greedy A–D. All three paired orderings (127, 271, 419) gave these group counts. We trained once with seed 127. [Scores, controls and errors](../experiments/read_the_room/final/README.md) · [Writeup](https://huggingface.co/spaces/based-fox/read-the-room-halo)

## Reproduce

Run on the public Halo Hopper image. The following command works on the base and the submission. The equivalent checkout command is `python experiments/read_the_room/release.py`.

```bash
python -c 'import hashlib,runpy,sys; from huggingface_hub import hf_hub_download; p=hf_hub_download("based-fox/read-the-room-halo","evaluate.zip",revision="6e7980bc8d4144080e994ea11ba6f0458396071c",token=False); hashlib.sha256(open(p,"rb").read()).hexdigest()=="dea7f5b9a05baed030936e850115720dd624d77a41721416853991ee9692ea8a" or sys.exit("Scorer checksum mismatch"); sys.argv=[p]; runpy.run_path(p,run_name="__main__")'
```

## Sources and limits

We used White Circle Halo, Mistral AI's pinned base and Discord's public moderation guidance. The writeup credits ChatMod Bench, HateCheck and Civil Comments in Context for separate checks. Codex authored the fiction and labels. We found no reused entrant work. The primary cases were seen during selection. A nickname violation slipped through, a harassment plan was under-escalated and general quiz performance fell. No private server history, independent moderator labels or live validation.

## Acknowledgment

- Rules read and accepted by: @water-bear86, 2026-12-01
