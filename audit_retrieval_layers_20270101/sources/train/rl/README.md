# Reinforcement learning

Both recipes use [ReLay-LM SFT100K](https://huggingface.co/ragrawal36/relay-lm-sft)
and exclude the same [held-out questions](https://huggingface.co/datasets/ragrawal36/relay-lm-eval-multihop).
JAX records the retrieval choices during [rollout](rollout.py) and replays them for the update. A CPU subprocess in the same environment computes the [TRL objective](trl_objective.py).

| Recipe | Steps | Questions × samples per step | Reader LR | Encoder LR |
| --- | ---: | ---: | ---: | ---: |
| `rl300` | 300 | 32 × 16 | 3e-5 | 1e-4 |
| `frozen300` | 300 | 32 × 16 | 3e-5 | Frozen |

Both use LoRA rank 64 and alpha 32. The joint run updates the [encoder](joint_encoder.py) and refreshes the document bank.

## Preview

After [setup](../README.md#setup), run from the repository root. These commands print the training settings.

```bash
uv run python -m train.rl rl300
uv run python -m train.rl frozen300
```

## Train

Set `OPENROUTER_API_KEY` in your shell or `.env`.
**Using `--execute` sends questions, reference answers and generated answers to paid OpenRouter judges.**

```bash
uv run python -m train.rl rl300 --execute
```

The first run downloads the native Orbax weights and model configuration (17.2 GB),
the exclusion lists and all six configurations of [relay-lm-rl](https://huggingface.co/datasets/ragrawal36/relay-lm-rl).
The model loader also uses the original Qwen reader and encoder files.
The SFT snapshot initializes RL with a fresh optimizer.

### Override the inputs

| Option | Input |
| --- | --- |
| `--sft-ckpt outputs/sft/relay_lm/100000` | Your own [SFT checkpoint](../sft/README.md#checkpoints) |
| `--cohorts inputs/cohorts` | Directory with all three exclusion lists |
| `HF_USERNAME` | [Local training splits](../../data/README.md#multi-hop-qa) or a custom Hub owner with separate repositories per split |

Use `frozen300` for the control. Reserve space for all five-step checkpoints under `outputs/rl300/ckpt/` or `outputs/frozen300/ckpt/`. To resume, repeat the training command with the same recipe and output directory and add `--resume outputs/rl300/ckpt/lora_step150.npz`. Use a trusted local checkpoint with matching `.state.pkl` and `.state.json` files.

TRL may warn about its optional vLLM generation support at startup.
This trainer uses JAX for rollouts and TRL for the CPU loss calculation.
Use `uv sync` to keep the GPU runtime on JAX 0.8.0. On H100s we observed
invalid samples with JAX 0.8.1, even when the loss and gradients were finite.
The launcher disables XLA command buffers by default and checks each
generated token against the sampler's allowed tokens before calling a judge.

See [RL trajectories](../../ablations/README.md#rl-trajectories) for evaluation.
