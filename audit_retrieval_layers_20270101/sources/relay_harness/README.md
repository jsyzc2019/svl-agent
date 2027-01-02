# ReLay Harness

Chat with ReLay-LM across context windows. The model keeps recent messages in
the prompt and retrieves earlier windows from a growing KV bank.

## Quick start

From the repository root on a Linux CUDA machine, run

```bash
uv sync
uv run python -m relay_harness
```

The harness shares the [RL300 checkpoint](https://huggingface.co/ragrawal36/relay-lm)
and cache with [document QA](../inference/README.md).
Pass `--export /path/to/export` to use local weights.

Enter one message per line. Use `/new` to clear the conversation and `/quit`
to exit. The default is one GPU. To split one reader and its bank across two
local GPUs, use `--tp` (also `--tensor-parallel-size`).

```bash
CUDA_VISIBLE_DEVICES=0,1 uv run python -m relay_harness --tp 2
```

## Python

```python
from relay_harness import ReLayHarness

if __name__ == "__main__":
    chat = ReLayHarness.from_pretrained()
    print(chat.ask("My train leaves from platform 12 at noon. Remember this."))
    print(chat.ask("Which platform should I go to?", max_new_tokens=64))
    print(chat.live_tokens, chat.bank_slots)
    chat.reset()
    chat.close()
```

## How the retrieval bank works

- At **32,768 content tokens**, the harness finishes the current message,
  encodes all messages in 256-token chunks and starts a fresh window with the
  system prompt. A user message that crosses the boundary is available through
  retrieval during the reply. Each bank change invalidates the old prefix cache.
- Set `--window-tokens` to change the threshold (minimum 256 tokens per GPU).
  The harness may archive earlier to fit chat formatting and the reply budget
  (`--max-new-tokens`, default 4,096) in the 40,960-token reader context.
- Each GPU indexes its share of every new window with CAGRA. Workers combine
  scores to select the global top 64 slots per head. Multi-GPU updates stage
  only the latest window in a temporary file. Allow GPU memory for the growing
  bank and index, plus space for the encoder on the first GPU.
