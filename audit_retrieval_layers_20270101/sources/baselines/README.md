# Baselines

Run `uv sync` from the repository root. Use the same [cohort and document
bank](../data/README.md#held-out-cohorts) across methods and a fresh output
directory per run. The shared [judge](../benchmarks/README.md#multi-hop-qa)
previews requests by default. Add `--execute` only for paid grading.

## RAG

The frozen Qwen3-Embedding-0.6B retriever ranks 256-token chunks. Choose
`--k` from 2, 3, 5, 10 or 20. Set `READER` to a trained reader directory
to evaluate the SFT+RL variant.

```bash
export READER=Qwen/Qwen3-4B
uv run python -m benchmarks.multihop --rag-reader "$READER" --k 20 --seed 1 \
  --dataset hotpotqa --out answers.jsonl
uv run python -m benchmarks.judge answers.jsonl --out graded.jsonl
```

### Train the RAG reader

The training scripts use PyTorch SDPA by default. Set `--attention flash_attention_2`
if FlashAttention 2 is installed. Only load trusted training checkpoints. The RL recipe reconstructs the paper's 300-step all-linear treatment from an earlier MLP-only implementation. Hardware and historical parity remain unverified.

```bash
uv run python -m baselines.rag.prepare_sft --out rag/examples --per-source 400000
uv run torchrun --nproc-per-node 4 -m baselines.rag.train_sft --data rag/examples/examples.pt --out rag/sft
uv run python -m baselines.rag.export --root rag
uv run python -m baselines.rag.prepare_rl --root rag
```

Start four persistent rollout workers in separate processes. Give each a dedicated GPU and a unique worker index from 0 through 3. Use four other GPUs for training. All processes must see the same absolute run directory. The trainer sends answers to OpenRouter for paid training rewards and requires `OPENROUTER_API_KEY`.

```bash
uv run python -m baselines.rag.rollout --root rag/run --worker "$INDEX"
uv run torchrun --nproc-per-node 4 -m baselines.rag.train_rl --root rag/run --execute
uv run python -m baselines.rag.export --root rag --adapter rag/run/checkpoints/300
```

## BEAM with SnapKV and MSA

Use [the same BEAM stage](../benchmarks/README.md#beam) for every arm. SnapKV compresses the globally prefilled stream by 32. MSA requires a compatible checkout with `src.msa_service` and `ckpt/MSA-4B`. Set `MSA_REPO` and a writable `MSA_WORK` directory. Use a separate process for each question index and seed. MSA wall time includes engine initialization. Keep these measurements separate from paper latency until the timing boundaries and device placement have been verified.

```bash
uv run torchrun --nproc-per-node 4 -m benchmarks.beam --stage inputs/beam \
  --conversation "$CID" --question 0 --seed 1 --arm snapkv32 --output snap.json
uv run python -m benchmarks.beam --stage inputs/beam --conversation "$CID" \
  --question 0 --seed 1 --arm msa_interleave --output msa.json
uv run python -m benchmarks.judge msa.json --out msa-graded.jsonl
```

Use `msa_direct` for one retrieval. The interleaved arm allows up to four calls.

## Full-context attention

[gold_mass.py](attention/gold_mass.py) measures attention to supporting documents as the number of distractors grows. [sample_wiki.py](attention/sample_wiki.py) builds the optional Wikipedia distractor pool. Run `uv run python -m baselines.attention.gold_mass --help` for model and dataset options. Use a fresh directory per model and protocol. The Qwen3.5 long-context implementation is isolated here and does not change training.
