# ReLay-LM in JAX

This package implements the reader and document encoder used for supervised
fine-tuning, RL rollouts and updates, and native JAX evaluation.
For inference, use the [PyTorch encoder](../inference/serving/bank_builder.py) and
[ReLay vLLM plugin](../inference/vllm/model.py) through the APIs below.

The encoder projects each document token into a key and a value.
In decoder block 34, the reader queries those keys after self-attention
and adds the weighted read to the residual stream before the MLP.

The [model config](../configs/model/relay_lm.yaml) groups these settings under
`model.retrieval`. For example, `model.retrieval.top_k=64` selects 64 entries
per head. New checkpoints use the `retrieval_` prefix for the layer's weights.
The [checkpoint loader](../utils/artifacts/checkpoint_names.py) translates older names
when reading the original SFT and RL releases.

| Workflow | Entry point |
| --- | --- |
| [Training](../train/README.md) | `from retrieval_layer import get_model` builds the JAX reader and encoder |
| [Document QA](../inference/README.md) | `from inference import ReLayLM` loads the vLLM reader |
| [Continuous chat](../relay_harness/README.md) | `from relay_harness import ReLayHarness` manages a growing bank |

## JAX model code

Start with [model.py](network/model.py). `embed_forward` creates the bank and
`forward_layer` applies the retrieval update.

| Component | Implementation |
| --- | --- |
| Qwen3 backbone and output type | [qwen3.py](network/qwen3.py) |
| Reader and encoder weights, sharding and LoRA | [weights.py](network/weights.py) |
| Shared corpus, masks and device placement | [bank.py](attention/bank.py) |
| Retrieval layer and top-k search | [layer.py](attention/layer.py) and [search.py](attention/search.py) |
| Dense and pooled retrieval variants | [variants.py](attention/variants.py) |
| JAX sampling, prefill and cached decoding | [generation.py](network/generation.py) |
