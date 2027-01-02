"""Initialize, shard and combine JAX model weights and LoRA adapters."""

import math
import re

import jax
import jax.numpy as jnp
from jax.sharding import PartitionSpec as P
from omegaconf import OmegaConf


def merge_weights(names, weights):

    if len(names) != len(weights):
        raise ValueError("names and weights must have the same length")

    # make a new jax tree, loop through each of the weights in each weights and add them in format {name.{weight}}
    new_weights = {}
    for name, weight_dict in zip(names, weights):
        new_weights.update({f"{name}.{k}": v for k, v in weight_dict.items()})
    return new_weights


def merge_configs(names, configs):

    if len(names) != len(configs):
        raise ValueError("names and configs must have the same length")

    new_configs = {name: config for name, config in zip(names, configs)}
    return new_configs


def split_weights(weights, names):

    new_weights = []
    for name in names:
        new_weights.append(
            {k.replace(f"{name}.", ""): v for k, v in weights.items() if k.startswith(f"{name}.")}
        )
    return tuple(new_weights)


def init_lora(weights, lora_cfg, sharding_fn):
    rank = lora_cfg["rank"]
    patterns = [re.compile(p) for p in lora_cfg["params"]]
    lora_weights = {}
    rng_key = jax.random.PRNGKey(42)

    for key, val in weights.items():
        if any(p.search(key) for p in patterns):
            if key.rsplit(".", 1)[-1] == "o_proj" and val.ndim == 3:
                d1, d2 = val.shape[0], math.prod(val.shape[1:])
            else:
                d1, d2 = math.prod(val.shape[:-1]), val.shape[-1]

            # a_proj: [R, d2]
            a_key = key.replace("_proj", "_a_proj")
            rng_key, subkey = jax.random.split(rng_key)
            lora_weights[a_key] = jax.device_put(
                jax.nn.initializers.normal(stddev=1 / rank)(subkey, (rank, d2), jnp.bfloat16),
                sharding_fn(a_key),
            )

            # b_proj: [d1, R]
            b_key = key.replace("_proj", "_b_proj")
            lora_weights[b_key] = jax.device_put(
                jnp.zeros((d1, rank), dtype=jnp.bfloat16), sharding_fn(b_key)
            )
    weights.update(lora_weights)
    return weights


def get_retrieval_sharding(name):
    if "retrieval_q_proj" in name:
        return P("model", "data")
    if "retrieval_o_proj" in name:
        return P("data", "model")
    if "retrieval_k_proj" in name:
        return P("model", None)
    if "retrieval_v_proj" in name:
        return P("model", None)
    if "retrieval_q_norm" in name or "retrieval_k_norm" in name:
        return P()
    if "retrieval_k" in name or "retrieval_v" in name:
        return P("model", None)
    return P()


def get_retrieval_sharding_safe(name, num_heads, tp_devices):
    """Like get_retrieval_sharding, but falls back to replicated (P()) when num_heads doesn't
    divide evenly by tp_devices.

    retrieval_q_proj/retrieval_o_proj are created at their flat 2D shape ([num_heads*dim, hidden] or the
    o_proj transpose) sharded via get_retrieval_sharding, then immediately reshaped to split the
    heads out ([num_heads, dim, hidden]) -- see add_retrieval_layer. That reshape is a free view
    (no cross-chip data movement) only when every one of the tp_devices shards holds a whole
    number of complete heads, i.e. num_heads % tp_devices == 0. qwen3.py::get_sharding_safe
    guards the main model's q/k/v_proj against the identical class of problem, but checking raw
    flattened-dim divisibility there happens to always agree with head-boundary alignment
    because Qwen3's own head counts are multiples of any tp_devices this repo runs at -- that
    coincidence doesn't hold for retrieval_num_heads (commonly 4, i.e. < tp_devices=8), where
    shape[0] % tp_devices == 0 can pass while the per-shard row count still splits a head across
    two chips. These weights are a few tens of MB versus the 4B main model, so replicating them
    outright costs nothing meaningful.
    """
    if tp_devices > 1 and num_heads % tp_devices != 0:
        return P()
    return get_retrieval_sharding(name)


def add_retrieval_layer(cfg, model_cfg, weights, tp_devices=1):

    retrieval_cfg = cfg.get("retrieval", cfg)

    layers = retrieval_cfg.get("layers", [])
    unsupported = [
        k
        for k in (
            "pos_dim",
            "key_rope",
            "doc_code_dim",
            "num_kv_heads",
            "use_product_keys",
            "learnable_scale",
            "qk_gain_mult",
            "phantom_log_n",
            "use_gating",
            "batched_isolation",
            "per_query_isolation",
            "two_pass_topk",
            "span_window",
        )
        if retrieval_cfg.get(k)
    ]
    if retrieval_cfg.get("score_activation", "softmax") != "softmax":
        unsupported.append("score_activation")
    if unsupported:
        raise ValueError(f"Unsupported checkpoint retrieval options: {unsupported}")
    num_heads = retrieval_cfg.get("num_heads")
    k_dim = retrieval_cfg.get("k_dim")
    v_dim = retrieval_cfg.get("v_dim")
    if retrieval_cfg.get("placement", "after_attention") != "after_attention":
        raise ValueError("Expected retrieval after attention")
    # Zero-init the retrieval output projection: the retrieval branch starts as identity
    # (contributes nothing) and its write grows only as it earns CE reduction, so any
    # CE drop comes from retrieval. Also subsumes the old routing warmup.
    zero_init_o = retrieval_cfg.get("o_proj_zero_init", False)
    hidden_size = model_cfg["hidden_size"]

    if layers == []:
        return weights, model_cfg

    # Add retrieval settings from Hydra config to model config
    for key, value in OmegaConf.to_container(retrieval_cfg, resolve=True).items():
        # Keep retrieval settings distinct from the backbone's attention settings.
        model_cfg[f"retrieval_{key}"] = value

    key = jax.random.PRNGKey(42)

    for i in layers:
        prefix = f"layers.{i}."

        key, subkey = jax.random.split(key)
        weights[prefix + "retrieval_layernorm"] = jax.nn.initializers.ones(
            subkey, shape=(hidden_size,), dtype=jnp.bfloat16
        )

        for name, shape, target in [
            (
                "retrieval_q_proj",
                (num_heads * k_dim, hidden_size),
                (num_heads, k_dim, hidden_size),
            ),
            (
                "retrieval_o_proj",
                (hidden_size, num_heads * v_dim),
                (hidden_size, num_heads, v_dim),
            ),
        ]:
            key, subkey = jax.random.split(key)
            sharding = get_retrieval_sharding_safe(prefix + name, num_heads, tp_devices)
            if name == "retrieval_o_proj" and zero_init_o:
                weights[prefix + name] = jax.jit(
                    lambda: jnp.zeros(shape, dtype=jnp.bfloat16), out_shardings=sharding
                )()
            else:
                weights[prefix + name] = jax.jit(
                    lambda k: jax.random.normal(k, shape, dtype=jnp.bfloat16) * 0.02,
                    out_shardings=sharding,
                )(subkey)
            weights[prefix + name] = weights[prefix + name].reshape(target)

        weights[prefix + "retrieval_q_norm"] = jnp.full((k_dim,), 1.0, dtype=jnp.bfloat16)
        weights[prefix + "retrieval_k_norm"] = jnp.full((k_dim,), 1.0, dtype=jnp.bfloat16)
    weights["retrieval_k"] = jnp.array([])
    weights["retrieval_v"] = jnp.array([])

    return weights, model_cfg


def add_kv_head(weights, cfg):

    d_embed = weights["norm"].shape[0]
    k_dim = cfg["retrieval_k_dim"]
    v_dim = cfg["retrieval_v_dim"]

    key = jax.random.PRNGKey(44)
    key, k1, k2 = jax.random.split(key, 3)

    weights["retrieval_k_proj"] = jax.random.normal(k1, (d_embed, k_dim), dtype=jnp.bfloat16) * 0.02
    weights["retrieval_v_proj"] = jax.random.normal(k2, (d_embed, v_dim), dtype=jnp.bfloat16) * 0.02
    weights["retrieval_k_proj"] = jax.device_put(
        weights["retrieval_k_proj"], get_retrieval_sharding("retrieval_k_proj")
    )
    weights["retrieval_v_proj"] = jax.device_put(
        weights["retrieval_v_proj"], get_retrieval_sharding("retrieval_v_proj")
    )

    return weights
