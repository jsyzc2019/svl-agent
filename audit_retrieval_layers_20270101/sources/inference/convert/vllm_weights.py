"""Export a loaded ReLay-LM model and corpus bank for vLLM."""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import jax
import ml_dtypes
import numpy as np
from safetensors.numpy import save_file

from utils.artifacts.checkpoint_names import ARCHITECTURE


def _hf_weight_name(name: str) -> str | None:
    if not name.startswith("main_model."):
        return None
    name = name.removeprefix("main_model.")
    if name == "embed_tokens":
        return "model.embed_tokens.weight"
    if name == "norm":
        return "model.norm.weight"
    if name == "lm_head":
        return "lm_head.weight"
    if not name.startswith("layers."):
        return None

    prefix, leaf = name.rsplit(".", 1)
    if leaf in {"q_proj", "k_proj", "v_proj", "o_proj", "q_norm", "k_norm"}:
        return f"model.{prefix}.self_attn.{leaf}.weight"
    if leaf in {"gate_proj", "up_proj", "down_proj"}:
        return f"model.{prefix}.mlp.{leaf}.weight"
    if leaf in {"input_layernorm", "post_attention_layernorm"}:
        return f"model.{prefix}.{leaf}.weight"
    if leaf in {
        "retrieval_layernorm",
        "retrieval_q_proj",
        "retrieval_o_proj",
        "retrieval_q_norm",
        "retrieval_k_norm",
    }:
        return f"model.{prefix}.{leaf}.weight"
    return None


def _reshape_hf_weight(name: str, value: np.ndarray) -> np.ndarray:
    if name.endswith(("q_proj.weight", "k_proj.weight", "v_proj.weight")):
        return value.reshape(-1, value.shape[-1])
    if name.endswith("o_proj.weight"):
        return value.reshape(value.shape[0], -1)
    return value


def _as_inference_array(value) -> np.ndarray:
    array = np.asarray(jax.device_get(value))
    if array.dtype == np.float32:
        array = array.astype(ml_dtypes.bfloat16)
    return np.ascontiguousarray(array)


def _copy_metadata_files(source: Path, destination: Path) -> None:
    for path in source.iterdir():
        if not path.is_file() or path.suffix == ".safetensors":
            continue
        if path.name in {"config.json", "model.safetensors.index.json"}:
            continue
        shutil.copy2(path, destination / path.name)


def export_vllm_model(
    model,
    bank_keys: np.ndarray,
    bank_values: np.ndarray,
    bank_mask: np.ndarray,
    output_dir: str | Path,
    hf_checkpoint_root: str | Path = "~/weights/huggingface",
    max_shard_bytes: int = 2_000_000_000,
) -> Path:
    """Write a standalone Hugging Face checkpoint for ReLayForCausalLM."""
    output = Path(output_dir).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    main_cfg = model.cfg["main_model"]
    if main_cfg.get("retrieval_learnable_scale") or main_cfg.get("retrieval_qk_gain_mult"):
        raise NotImplementedError(
            "vLLM export does not apply retrieval_learnable_scale / retrieval_qk_gain_mult "
            "(retrieval_layer/attention/layer.py::retrieval_layer); the exported model would mis-scale retrieval"
        )
    if len(main_cfg["retrieval_layers"]) != 1:
        raise NotImplementedError("vLLM export currently requires exactly one retrieval layer")

    valid = np.asarray(bank_mask).astype(bool).reshape(-1)
    keys = np.ascontiguousarray(bank_keys[valid]).astype(ml_dtypes.bfloat16)
    values = np.ascontiguousarray(bank_values[valid]).astype(ml_dtypes.bfloat16)
    layer_index = int(main_cfg["retrieval_layers"][0])

    source = Path(hf_checkpoint_root).expanduser() / main_cfg["model_id"]
    if not source.exists():
        raise FileNotFoundError(f"Base Hugging Face checkpoint not found: {source}")
    _copy_metadata_files(source, output)

    config = json.loads((source / "config.json").read_text())
    config.update(
        {
            "architectures": [ARCHITECTURE],
            "retrieval_layers": [layer_index],
            "retrieval_size": int(keys.shape[0]),
            "retrieval_num_heads": int(main_cfg["retrieval_num_heads"]),
            "retrieval_k_dim": int(main_cfg["retrieval_k_dim"]),
            "retrieval_v_dim": int(main_cfg["retrieval_v_dim"]),
            "retrieval_top_k": int(main_cfg["retrieval_top_k"]),
            "retrieval_lookup_chunk_size": int(main_cfg.get("retrieval_lookup_chunk_size") or 65536),
            "retrieval_k_prenormed": True,
            "retrieval_placement": main_cfg.get("retrieval_placement", "after_attention"),
            "retrieval_score_activation": "softmax",
            "retrieval_softmax_temp": float(main_cfg.get("retrieval_softmax_temp", 1.0)),
            "retrieval_phantom_log_n": 0.0,
            "retrieval_use_gating": bool(main_cfg.get("retrieval_use_gating", False)),
            "retrieval_use_product_keys": bool(main_cfg.get("retrieval_use_product_keys", False)),
            "span_window": int(main_cfg.get("span_window", 0) or 0),
        }
    )
    (output / "config.json").write_text(json.dumps(config, indent=2) + "\n")

    tensors = []
    for source_name, value in model.weights.items():
        target_name = _hf_weight_name(source_name)
        if target_name is not None:
            tensors.append((target_name, value))
    tensors.extend(
        [
            (f"model.layers.{layer_index}.retrieval_k", keys),
            (f"model.layers.{layer_index}.retrieval_v", values),
        ]
    )

    groups: list[list[tuple[str, object]]] = []
    current: list[tuple[str, object]] = []
    current_bytes = 0
    for name, value in tensors:
        size = int(math.prod(value.shape) * np.dtype(value.dtype).itemsize)
        if current and current_bytes + size > max_shard_bytes:
            groups.append(current)
            current = []
            current_bytes = 0
        current.append((name, value))
        current_bytes += size
    if current:
        groups.append(current)

    weight_map = {}
    total_size = 0
    for index, group in enumerate(groups, start=1):
        filename = f"model-{index:05d}-of-{len(groups):05d}.safetensors"
        shard = {}
        for name, value in group:
            array = value if isinstance(value, np.ndarray) else _as_inference_array(value)
            array = _reshape_hf_weight(name, array)
            shard[name] = array
            weight_map[name] = filename
            total_size += array.nbytes
        save_file(shard, output / filename)

    index = {"metadata": {"total_size": total_size}, "weight_map": weight_map}
    (output / "model.safetensors.index.json").write_text(json.dumps(index, indent=2) + "\n")
    return output
