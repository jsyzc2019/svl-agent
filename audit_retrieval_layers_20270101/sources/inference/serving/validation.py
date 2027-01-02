"""Lightweight RL300 artifact checks. This module never imports Torch or JAX."""

import hashlib
import json
import math
from pathlib import Path

from utils.artifacts.checkpoint_names import ARCHITECTURE, export_config, normalize_keys


def validate_tp(tensor_parallel_size):
    if type(tensor_parallel_size) is not int or tensor_parallel_size < 1:
        raise ValueError("tensor_parallel_size must be a positive integer")


def validate_retrieval(retrieval, retrieval_temperature, slots=None, *, tensor_parallel_size=1):
    """Check the search profile before loading the encoder or vLLM."""
    validate_tp(tensor_parallel_size)
    if retrieval not in ("exact", "cagra"):
        raise ValueError("Choose exact or cagra retrieval")
    if not math.isfinite(retrieval_temperature) or retrieval_temperature <= 0:
        raise ValueError("Retrieval temperature must be finite and positive")
    per_rank = 64 if retrieval == "exact" else 256
    required = per_rank * tensor_parallel_size
    if slots is not None and slots < required:
        raise ValueError(
            f"{retrieval} retrieval needs at least {required} document tokens including EOS "
            f"({per_rank} per rank), got {slots}"
        )


def export_metadata(export, *, rl300):
    for filename in ("model/config.json", "encoder.safetensors"):
        if not (export / filename).is_file():
            raise FileNotFoundError(export / filename)
    meta = export_config(json.loads((export / "meta.json").read_text()))
    if rl300:
        if not (
            meta.get("rl_step") == 300
            and meta.get("lora_all_linear") is True
            and meta.get("encoder_lora_merged", 0) > 0
            and meta.get("lora_merged", 0) > 0
        ):
            raise ValueError("Expected a joint all-linear RL300 export with both adapters merged")
    elif meta.get("rl_step"):
        raise ValueError("An RL export cannot be used for the SFT arm")
    return meta


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def header(path):
    # Check file bounds without materializing model shards in the validation process.
    with path.open("rb") as f:
        n = int.from_bytes(f.read(8), "little")
        if not 0 < n <= 16 << 20:
            raise ValueError(f"Invalid safetensors header in {path}")
        return normalize_keys(json.loads(f.read(n))), path.stat().st_size - 8 - n


def check_tensor(source, key, shape):
    tensors, length = source
    entry = tensors.get(key, {})
    if entry.get("shape") != shape or entry.get("dtype") != "BF16":
        raise ValueError(f"Expected BF16 {key} with shape {shape}")
    start, end = entry["data_offsets"]
    if start < 0 or end > length or end - start != 2 * math.prod(shape):
        raise ValueError(f"Invalid offsets for {key}")


def reader_hashes(path):
    """Bind each worker's five retrieval tensors to the model shards, excluding dummy bank rows."""
    model = path / "model"
    index = normalize_keys(json.loads((model / "model.safetensors.index.json").read_text())["weight_map"])
    hashes = {}
    for name in (
        "retrieval_q_proj",
        "retrieval_o_proj",
        "retrieval_q_norm",
        "retrieval_k_norm",
        "retrieval_layernorm",
    ):
        key = f"model.layers.34.{name}.weight"
        shard = model / index[key]
        tensors, size = header(shard)
        start, end = tensors[key]["data_offsets"]
        with shard.open("rb") as handle:
            handle.seek(shard.stat().st_size - size + start)
            raw = handle.read(end - start)
        if name == "retrieval_o_proj" and raw.count(0) == len(raw):
            raise ValueError("Zero-initialized retrieval output projection cannot validate a trained model")
        hashes[name] = hashlib.sha256(raw).hexdigest()
    return hashes


def check_export(path):
    meta = export_metadata(path, rl300=True)
    required = {
        "main_model_id": "Qwen/Qwen3-4B",
        "embed_model_id": "Qwen/Qwen3-Embedding-0.6B",
        "retrieval_layers": [34],
        "lora_merged": 252,
        "encoder_lora_merged": 196,
        "encoder_lora_rank": 64,
    }
    model = path / "model"
    cfg = export_config(json.loads((model / "config.json").read_text()))
    settings = {
        "architectures": [ARCHITECTURE],
        "num_hidden_layers": 36,
        "hidden_size": 2560,
        "retrieval_layers": [34],
        "retrieval_placement": "after_attention",
        "retrieval_k_prenormed": True,
        "retrieval_num_heads": 4,
        "retrieval_k_dim": 1024,
        "retrieval_v_dim": 1024,
        "retrieval_top_k": 64,
        "retrieval_score_activation": "softmax",
        "retrieval_softmax_temp": 1.0,
        "retrieval_use_gating": False,
        "retrieval_use_product_keys": False,
        "retrieval_phantom_log_n": 0,
        "span_window": 0,
    }
    for data, expected in ((meta, required), (cfg, settings)):
        for name, value in expected.items():
            if data.get(name) != value:
                raise ValueError(f"RL300 export requires {name}={value!r}")
    if len(meta["rl_sha256"]) != 64 or len(bytes.fromhex(meta["rl_sha256"])) != 32:
        raise ValueError("Invalid RL overlay digest")
    index = normalize_keys(json.loads((model / "model.safetensors.index.json").read_text())["weight_map"])
    shards = {}
    for name in set(index.values()):
        if Path(name).name != name or not name.endswith(".safetensors"):
            raise ValueError("Expected local safetensors shards")
        shards[name] = header(model / name)
    for name, shape in {
        "retrieval_layernorm.weight": [2560],
        "retrieval_q_proj.weight": [4096, 2560],
        "retrieval_o_proj.weight": [2560, 4096],
        "retrieval_q_norm.weight": [1024],
        "retrieval_k_norm.weight": [1024],
    }.items():
        key = "model.layers.34." + name
        if key not in index:
            raise ValueError(f"Missing trained retrieval tensor {key}")
        check_tensor(shards[index[key]], key, shape)
    encoder = header(path / "encoder.safetensors")
    for key in ("retrieval_k_proj", "retrieval_v_proj"):
        check_tensor(encoder, key, [1024, 1024])
    check_tensor(encoder, "retrieval_k_norm", [1024])
    return meta
