# Retrieval Layers: Fast End-to-End Retrieval with Sparse Attention

[Project website](https://micah-lab-columbia.github.io/retrieval-layers/) · [ArXiv](https://arxiv.org/abs/2612.44477) · [Checkpoints and datasets](https://huggingface.co/collections/ragrawal36/retrieval-layers-6b31f5552edbba71149e3e41)

![Figure 1. ReLay-LM accuracy and latency on multi-hop QA and BEAM-IE, and retrieval accuracy on RULER through 32M tokens.](figures/evaluation/benchmarks.png)

![Figure 2. RAG adds retrieved passages to the prompt. ReLay-LM attends to a shared key-value bank and trains the encoder end to end.](figures/method/retrieval_comparison.png)

## Install

```bash
git clone https://github.com/rohunagrawal/retrieval-layers.git
cd retrieval-layers
uv sync
```

## Quick start

Ask a question about the [sample documents](inference/examples/documents.jsonl).
The first run downloads ReLay-LM and starts vLLM on one GPU.

```bash
uv run python -m inference \
    --documents inference/examples/documents.jsonl \
    --question "Which city hosts the River Archive?" --seed 1
```

The answer should be **Dunfield**.

To use your own documents, point `--documents` at a JSONL file with one
`{"text": "..."}` object per line.

## Chat

Start an interactive session with [ReLay Harness](relay_harness/README.md).
Type `/new` to reset the conversation or `/quit` to exit.

```bash
uv run python -m relay_harness
```

## Guides

| Task | Guide |
| --- | --- |
| Use the Python API, CAGRA, or multiple GPUs | [Inference](inference/README.md) |
| Train ReLay-LM | [Data](data/README.md) · [Supervised fine-tuning](train/sft/README.md) · [Reinforcement learning](train/rl/README.md) |
| Reproduce the paper's experiments | [Benchmarks](benchmarks/README.md) · [Baselines](baselines/README.md) · [Ablations](ablations/README.md) |

## Repo layout

```text
retrieval-layers/
├── inference/
│   ├── serving/        # PyTorch encoder, document bank and reader API
│   ├── convert/        # Export and verify trained checkpoints
│   └── vllm/           # ReLay vLLM plugin, search backends and Triton kernels
├── relay_harness/chat/ # Continuous conversation and bank updates
├── retrieval_layer/
│   ├── network/        # JAX reader, encoder, weights and generation
│   └── attention/      # Retrieval layer, document bank and search
├── train/
│   ├── sft/            # Supervised fine-tuning
│   └── rl/             # Rollout, replay and DAPO
├── configs/            # Experiment recipes, model, dataset and trainer settings
├── data/
│   ├── training/       # Download, stream and pack training examples
│   ├── generation/     # Generate SFT answers and mine negatives
│   └── corpus/         # Prepare documents, chunks and held-out cohorts
├── benchmarks/         # Multi-hop QA, BEAM and RULER
├── baselines/          # RAG, SnapKV and full-context controls
├── ablations/          # Training variants and checkpoint comparisons
├── utils/
│   ├── artifacts/      # Hugging Face downloads and checkpoint loading
│   └── runtime/        # Distributed execution and text helpers
├── figures/            # Method diagrams and evaluation plots
└── tests/              # Unit and integration checks
```

See [tests](tests/README.md) for checks you can run without a checkpoint,
and [utils](utils/README.md) for shared helpers.

## Citation

```text
@misc{agrawal2026retrievallayersfastendtoend,
      title={Retrieval Layers: Fast End-to-End Retrieval with Sparse Attention}, 
      author={Rohun Agrawal and Hongfei Zhang and Venkata Anoop Suhas Kumar Morisetty and Kuan Heng Lin and Mihir Agarwal and Aleksander Holynski and Davis Wertheimer and Naigang Wang and Pavel Izmailov and Micah Goldblum},
      year={2026},
      eprint={2612.44477},
      archivePrefix={arXiv},
      primaryClass={cs.CL},
      url={https://arxiv.org/abs/2612.44477}, 
}
```
