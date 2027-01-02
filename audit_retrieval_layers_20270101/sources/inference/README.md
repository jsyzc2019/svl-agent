# ReLay-LM inference

Ask questions about your own documents with the trained encoder and the
[ReLay vLLM plugin](vllm/). The [PyTorch encoder](serving/bank_builder.py) builds one bank of keys and values.
The reader queries that bank at every decoding step and reuses it across
independent questions. For a conversation with an evolving bank, see
[ReLay Harness](../relay_harness/README.md).

## Install

Run from the repository root on Linux x86-64 with [uv](https://docs.astral.sh/uv/)
and a CUDA 13 compatible NVIDIA driver. `uv` selects Python 3.12 and installs
vLLM, cuVS and the local plugin. vLLM discovers the plugin automatically.

```bash
uv sync
uv run python -m inference --help
```

The first run downloads [ReLay-LM RL300](https://huggingface.co/ragrawal36/relay-lm)
to the Hugging Face cache (9.3 GB). Set `HF_HOME` to choose a cache location. Once the full
snapshot is cached, you can run with `HF_HUB_OFFLINE=1`.

To use a [local export](#convert-training-checkpoints), pass `--export /path/to/export`
or call `ReLayLM.from_pretrained("/path/to/export")`. The directory must contain
`model/`, `encoder.safetensors` and `meta.json`.

## Ask questions

### 1. Single GPU, exact retrieval

The [sample corpus](examples/documents.jsonl) describes a fictional archive
in Dunfield that opened in October 1994. Repeat `--question` to reuse the bank.

```bash
uv run python -m inference \
    --documents inference/examples/documents.jsonl --seed 1 \
    --question "Which city hosts the River Archive?" \
    --question "In what month and year did the River Archive first open to the public?"
```

To use your own corpus, provide UTF-8 JSONL with a nonempty `text` string in
each record. The encoder appends EOS per document, keeps every 256-token
chunk and creates one slot per token, excluding padding.

### 2. Two GPUs, CAGRA retrieval

Use `--tp` (also `--tensor-parallel-size`) to split the reader and bank across
local GPUs. Both search methods support tensor parallelism. The default is one GPU.

```bash
uv run python -m inference \
    --documents inference/examples/documents.jsonl --seed 1 \
    --retrieval cagra --tp 2 \
    --question "Which archive holds the papers of the engineer who designed the first steel bridge across the Arlo River?"
```

| Search | Minimum tokens per GPU | Candidate selection |
| --- | ---: | --- |
| `exact` (default) | 64 | Score every key in the shard |
| `cagra` | 256 | Search a cuVS CAGRA index and rerank 256 candidates per shard using BF16 keys |

Each head reads the global top 64 across shards. Multiply the minimum by
`--tp` to get the required corpus size, including EOS. For example, CAGRA
with `--tp 2` requires at least 512 tokens. Set `CUDA_VISIBLE_DEVICES=2,3`
before the command to use the third and fourth GPUs.

On multi-GPU runs the launcher defaults to `NCCL_NVLS_ENABLE=0` for
compatibility with containers that lack NVSwitch multicast. It respects
an explicit NCCL setting.

Encoding runs on one GPU before vLLM starts. The BF16 bank uses 4 KiB per slot
in host memory and the same total across GPUs, excluding index and model
memory. With multiple GPUs, the driver also writes a temporary copy under
`$TMPDIR` (system temporary directory by default). Each worker loads its
own shard and the driver removes the file when loading finishes.

The CLI prints raw generations including reasoning tags. Set the retrieval
temperature with `--retrieval-temperature` or the Python argument
`retrieval_temperature` (default 0.75). Generation uses temperature 0.6, top-p 0.95,
top-k 20 and up to 4,096 new tokens. The formatted question and output
budget together must fit in 8,192 tokens.

## Python API

Save this as `ask.py` and run `uv run python ask.py`. The main guard
allows vLLM to spawn workers when `tensor_parallel_size` exceeds one.

```python
import json

from inference import ReLayLM


def main():
    model = ReLayLM.from_pretrained()
    with open("inference/examples/documents.jsonl", encoding="utf-8") as docs:
        model.index(json.loads(line)["text"] for line in docs if line.strip())
    print(model.generate("Which city hosts the River Archive?", seed=1))
    question = "In what month and year did the River Archive first open to the public?"
    print(model.generate(question, seed=1))
    model.close()


if __name__ == "__main__":
    main()
```

`from_pretrained` validates the export and loads its tokenizer. `index`
encodes the corpus, releases the encoder and starts vLLM. The plugin
selects the search backend at import time and the engine captures the
bank in CUDA graphs. Use a fresh process for a different bank or backend.

For token IDs and timing, use the underlying `RelayVLLM` engine after
indexing, before `model.close()` inside `main()`.

```python
engine = model.engine
prompt = engine.chat_prompt_ids("How can visitors request the original survey maps?")
result = engine.generate(prompt, max_new_tokens=512, seed=3)
print(result["text"], result["token_ids"], result["timing"])
```

The request timer runs from prompt submission to the last generated token.
Encoding, index building and engine startup happen before timing begins.
For tokenized inputs, the [multi-hop benchmark](../benchmarks/multihop/__main__.py)
shows how to use `TrainedBankEncoder.encode_docs` and `RelayVLLM.from_bank` directly.

## Convert training checkpoints

Skip this step for the Hub model. To use your own RL overlay, start from the
same SFT checkpoint used in training. The converter defaults to
[ReLay-LM SFT100K](https://huggingface.co/ragrawal36/relay-lm-sft).
Pass `--ckpt /path/to/relay_lm/100000` for a different Orbax checkpoint.
The joint export merges the decoder and encoder adapters.

```bash
export OVERLAY=outputs/rl300/ckpt/lora_step300.npz
export EXPORT="$PWD/outputs/export-rl300"
uv run python -m inference.convert \
    --lora-npz "$OVERLAY" \
    --expected-rl-step 300 --lora-all-linear --encoder-lora-rank 64 \
    --out "$EXPORT"
```

To compare Torch and JAX encoding on [HotpotQA](../data/README.md), add `--reference-docs 16` during
conversion. Then run the parity check.

```bash
uv run python -m inference.convert.verify \
    --export "$EXPORT" --out outputs/encoder_parity.json
```

For SFT alone use `uv run python -m inference.convert --out outputs/export-sft`
and the [benchmark driver](../benchmarks/README.md) with `--sft`. The document
CLI and `ReLayLM.from_pretrained` require the joint RL300 export.
