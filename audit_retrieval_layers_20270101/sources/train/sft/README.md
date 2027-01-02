# Supervised fine-tuning

![Figure 4. ReLay-LM trains with language modeling and document access losses during supervised fine-tuning, then with a binary reward during reinforcement learning.](../../figures/method/training.png)

## Train

Complete [setup](../README.md#setup) and run from the repository root. The trainer streams [four public QA sources](../../data/README.md#sft-shards). Preview the [configuration](../../configs/experiments/train.yaml) and data plan first. The plan queries the Hub and can cache a sample shard per source.

```bash
uv run python -m train.sft --cfg job
uv run python -m data download --dataset qa_hard_neg_think_sft4b --plan
```

For local checkpoints, leave `GCS_BUCKET` unset and choose a fresh output directory.

```bash
uv run python -m train.sft hydra.run.dir=outputs/sft
```

The [default schedule](../../configs/trainer/staged.yaml) has four stages ending at steps 5K, 10K, 15K and 100K. The reader retrieves 64 entries per head at layer 34 (zero-based). Each batch contains 16 examples with 512 reader tokens and 16 document chunks of 256 tokens per example. See the [losses](loss.py) and [optimizer](optimizer.py).

## Checkpoints

Pass `--sft-ckpt outputs/sft/relay_lm/100000` to use your checkpoint for [RL](../rl/README.md). Keep `outputs/sft/.hydra/config.yaml` when moving the checkpoint. To resume from a saved step, pass `trainer.resume_from=/path/to/relay_lm/50000` to the SFT launcher.

## Offline data

Run the download command without `--plan` while online. Set `GROUND_HF_PARQUET` to the downloaded directory and stage both Qwen model directories under `~/weights/huggingface/Qwen/`. Set `HF_HUB_OFFLINE=1` before starting training.
