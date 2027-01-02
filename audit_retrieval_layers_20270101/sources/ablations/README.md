# Ablations

Follow the [training setup](../train/README.md#setup) and run all commands from the repository root.

## SFT variants

All 31 [recipes](../configs/experiments/recipes.toml) use the [SFT trainer](../train/sft/trainer.py) and the same [QA inputs](../train/sft/README.md). Each runs for 10,000 steps. Preview a recipe, then remove `--dry-run` to train.

```bash
uv run python -m ablations.train L34 --seed 42 --dry-run
uv run python -m ablations.train freeze-encoder --seed 42 --dry-run
```

| Experiment | Example recipe IDs |
| --- | --- |
| Retrieval layers, indexed from zero | `L9`, `L34`, `L18L34` |
| Frozen parameters | `freeze-llm`, `freeze-encoder`, `freeze-both` |
| [Training stages](../configs/trainer/) | `single-stage`, `no-stage-2` |
| Document access loss | `access-off`, `access-0`, `access-1` |
| [Dense and pooled retrieval](../retrieval_layer/attention/variants.py) | `dense`, `PT256c2` |

`PT256c2` selects two pooled chunks, then reads their valid tokens. `dense` normalizes attention over all valid slots. Run `uv run python -m ablations.train --help` for all IDs and the paper's shuffle seeds.

## Native evaluation

Set `CKPT` to an Orbax step directory. With the [prepared HotpotQA cohort and bank](../data/README.md#multi-hop-qa), generate answers on one GPU and replay the first 512 generated tokens to measure attention to positive documents.

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m ablations.evaluate --ckpt "$CKPT" \
  --cohort inputs/cohorts/hotpotqa_heldout256.json \
  --documents inputs/corpora/hotpotqa_heldout256_docs.jsonl \
  --trace-tokens 512 --max-new 4096 --seed 42 --out outputs/l34-hp-42.jsonl
```

- **RL checkpoints** use `--ckpt "$SFT" --overlay "$OVERLAY"` with the original SFT directory and the RL LoRA file.
- **Teacher forcing** uses `--teacher` in place of `--trace-tokens 512`. Supply `teacher_text` for every query to measure token NLL and attention mass.
- **Distractors** use `--target-docs N` to select a prefix of up to 4N chunks while retaining all positive documents. The output records actual valid slots.
- **Aggregation** uses `uv run python -m benchmarks.multihop.summarize --metric attn_mass_gold FILES...` or `--metric correct` for graded outputs. Supply one file per benchmark and seed for a single method. Each seed averages three benchmark means. The reported spread is sample SD across seeds.

## RL trajectories

Use the [joint and frozen runs](../train/rl/README.md) and the same SFT checkpoint for both. The evaluator defaults to [SFT100K](https://huggingface.co/ragrawal36/relay-lm-sft). Use `--sft PATH` for a local checkpoint.

The dynamics command averages reward over each three-benchmark cycle and computes a 64-step exponential moving average. The curve command verifies the pinned [held-out questions and banks](../data/README.md#held-out-cohorts). To use a new sample from `data prepare`, pass `--prepared` and the directory containing your manifest.

```bash
uv run hf download ragrawal36/relay-lm-eval-multihop --repo-type dataset --local-dir inputs
uv run python -m ablations.trajectory.dynamics outputs/rl300/metrics.jsonl
CUDA_VISIBLE_DEVICES=0 uv run python -m ablations.trajectory.curve \
  --arm joint --step 15 --checkpoint outputs/rl300/ckpt/lora_step15.npz \
  --data inputs --judge-env .env --output outputs/rl300/eval-15
```

Add `--execute` to generate answers and call paid OpenRouter judges. Evaluate `joint` and `frozen` every 15 steps through 300. For the common starting point, use `--arm sft --step 0` and omit `--checkpoint`. Each evaluation uses exact top-64 retrieval at read temperature 1 on the same 86 MuSiQue, 85 HotpotQA and 85 2WikiMultihopQA questions.
