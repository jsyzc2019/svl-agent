# Tests

Run from the repository root. Use `uv run --group test` to include pytest
and Ruff in the [project environment](../README.md#install).

## CPU checks

The unit tests run without a checkpoint or API keys. Tests that require CUDA
skip on a CPU host. The second command simulates four JAX devices for the
sharded lookup tests. On hosts without a CUDA driver, the JAX CUDA
plugin may log a device discovery error before the CPU tests start.

```bash
JAX_PLATFORMS=cpu uv run --group test python -m pytest -q
JAX_PLATFORMS=cpu XLA_FLAGS=--xla_force_host_platform_device_count=4 \
    uv run --group test python -m pytest -q tests/unit/test_lookup.py -k sharded
```

## Training

The training check initializes a tiny reader and encoder, applies two SFT
updates, samples completions and replays the TRL gradients in JAX. It uses
synthetic rewards. The remaining checks isolate individual components.
For the GPU environment's JAX 0.8.0, disable XNNPACK for CPU checks so
BF16 projections can accumulate in FP32. Pytest does this automatically.

```bash
(
export JAX_PLATFORMS=cpu
export XLA_FLAGS="${XLA_FLAGS:-} --xla_cpu_use_xnnpack=false"
uv run python tests/integration/check_training.py
uv run python tests/integration/check_trl.py
uv run python tests/integration/check_rl_bridge.py
uv run python tests/integration/check_joint_encoder.py
uv run python tests/integration/check_chunked_access_loss.py
uv run python tests/integration/check_gold_mass_qwen_attn.py
XLA_FLAGS="$XLA_FLAGS --xla_force_host_platform_device_count=4" uv run python tests/integration/check_qwen35_long.py
)
```

## GPU inference

These checks use the [cached RL300 model](../inference/README.md) or fetch it
on first use. Each starts a fresh vLLM engine. Use one GPU by default or append `--tp 2` to any integration command
to check sharded retrieval.

```bash
uv run python tests/integration/check_inference.py exact
uv run python tests/integration/check_inference.py cagra
uv run python tests/integration/check_inference.py chat
```

The document checks inspect each worker's trained block, search backend
and bank range, then query the same bank twice. Chat rebuilds the index
twice, asks a follow-up question and resets the session.
