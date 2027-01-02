"""Translate names in the original SFT and RL releases at the I/O boundary.

The pinned Hub snapshots are immutable. Keep their on-disk names here so
training, serving, and newly written checkpoints share one vocabulary.
"""

import re

ARCHITECTURE = "ReLayForCausalLM"
LEGACY_ARCHITECTURE = "Qwen3MemEmbedForCausalLM"
LEGACY_MODEL = "qwen3_mem_embed"
SFT_STEP = f"{LEGACY_MODEL}/100000"


def parameter_name(name: str) -> str:
    """Translate saved parameter names and the corresponding benchmark setting."""
    if name == "memory_temperature":
        return "retrieval_temperature"
    return re.sub(r"(^|\.)(?:memory\.)?mem_", r"\1retrieval_", name)


def source_keys(names) -> dict[str, str]:
    """Map current keys to stored keys without materializing checkpoint arrays."""
    keys = {}
    for name in names:
        key = parameter_name(name)
        if key in keys:
            raise ValueError(f"Duplicate checkpoint keys for {key}: {keys[key]}, {name}")
        keys[key] = name
    return keys


def normalize_keys(mapping):
    return {key: mapping[name] for key, name in source_keys(mapping).items()}


def export_config(config):
    """Read old HF fields while giving explicit vLLM overrides priority."""
    result = dict(config)
    for key, value in config.items():
        if key.startswith("mem_"):
            target = "retrieval_backend" if key == "mem_retrieval" else parameter_name(key)
            result.setdefault(target, value)
            del result[key]
    if result.get("architectures") == [LEGACY_ARCHITECTURE]:
        result["architectures"] = [ARCHITECTURE]
    return result


def normalize_train_config(cfg):
    """Upgrade a saved Hydra config in memory, leaving the snapshot untouched."""
    model = cfg.model
    if model.name == LEGACY_MODEL:
        model.name = "relay_lm"
    if "memory" in model:
        if "retrieval" in model:
            raise ValueError("Ambiguous checkpoint retrieval settings")
        model.retrieval = {k.removeprefix("mem_"): v for k, v in model.pop("memory").items()}
    trainer = cfg.get("trainer", {})
    rates = trainer.get("learning_rates", {})
    if "mem" in rates:
        rates["retrieval"] = rates.pop("mem")
    for stage in trainer.get("training_stages", []) or []:
        if "trainable_params" in stage:
            stage.trainable_params = [p.replace("mem_", "retrieval_") for p in stage.trainable_params]
    return cfg
