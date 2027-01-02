# Train ReLay-LM

| Stage | Starting point | Output |
| --- | --- | --- |
| [Supervised fine-tuning](sft/README.md) | Qwen3-4B, Qwen3-Embedding-0.6B and [QA data](../configs/dataset/sources/) | 100,000-step Orbax checkpoint |
| [Reinforcement learning](rl/README.md) | SFT checkpoint and [multi-hop QA data](../data/README.md#multi-hop-qa) | 300-step LoRA checkpoint and optimizer state |
| [Ablations](../ablations/README.md) | The same inputs as the corresponding stage | 10,000-step SFT variants and frozen-encoder RL |

## Setup

Run `uv sync` once from the repository root. The same environment supports both training stages. Preview the defaults without downloading weights or calling a judge.

```bash
uv sync
uv run python -m train.sft --cfg job
uv run python -m train.rl rl300
```

You can start [RL](rl/README.md) directly from the
[SFT100K checkpoint](https://huggingface.co/ragrawal36/relay-lm-sft) on Hugging Face.
The [training datasets](../data/README.md) and both checkpoints are public.

Follow the [SFT guide](sft/README.md) to train the reader and encoder, then the [RL guide](rl/README.md) to run DAPO. Keep the SFT run's `.hydra/config.yaml` and checkpoint together. RL reads both to rebuild the model.
