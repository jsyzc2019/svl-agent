# Utilities

Use `split_thinking` to separate a Qwen reasoning trace from the answer.
An unfinished trace returns an empty answer.

```python
from utils.runtime.text import split_thinking

reasoning, answer = split_thinking("<think>Check the archive.</think>Dunfield")
assert answer == "Dunfield"
```

| Module | Purpose |
| --- | --- |
| [hub.py](artifacts/hub.py) | Resolve pinned Hugging Face snapshots and local overrides |
| [checkpoint_names.py](artifacts/checkpoint_names.py) | Read checkpoints saved with older parameter names |
| [text.py](runtime/text.py) | Parse generated text for evaluation |
| [checkpoint.py](artifacts/checkpoint.py) | Save and restore Orbax checkpoints, recover Hydra configs and upload to GCS |
| [distributed.py](runtime/distributed.py) | Set up JAX device meshes and multi-host execution |

See [RL checkpoints](../train/rl/checkpoints.py) for LoRA overlays and optimizer state.
