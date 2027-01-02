"""
Adapted from https://github.com/martin-marek/jax-llm
"""

import os
import json
import math
import jax
import jax.numpy as jnp
import numpy as np
from pathlib import Path
from safetensors import safe_open
from dataclasses import dataclass
from collections import defaultdict
from typing import Callable, Dict, Any, Optional
from functools import partial, reduce
from huggingface_hub import snapshot_download
from jax.sharding import PartitionSpec as P, AxisType
from transformers import PreTrainedTokenizerFast, AddedToken

from retrieval_layer.network.weights import init_lora


@dataclass
class ModelOutput:
    """
    Standard output format for all model forward passes.

    Attributes:
        logits: Output logits [B, T, V]
        kv: KV cache dict (optional, None if not requested)
        aux: Auxiliary data dict for aux losses (optional, None if not collected)
    """

    logits: jnp.ndarray
    kv: Optional[Dict] = None
    aux: Optional[Dict[str, Any]] = None

    def __iter__(self):
        """Allow unpacking for backward compatibility."""
        yield self.logits
        if self.kv is not None:
            yield self.kv


@dataclass
class Model:
    weights: Dict
    forward: Callable
    init_kv: Callable
    tokenizer: Callable
    cfg: Dict


def _yarn_find_correction_dim(num_rotations, dim, base, max_position_embeddings):
    return (dim * math.log(max_position_embeddings / (num_rotations * 2 * math.pi))) / (2 * math.log(base))


def _yarn_find_correction_range(low_rot, high_rot, dim, base, max_position_embeddings, truncate):
    low = _yarn_find_correction_dim(low_rot, dim, base, max_position_embeddings)
    high = _yarn_find_correction_dim(high_rot, dim, base, max_position_embeddings)
    if truncate:
        low, high = math.floor(low), math.ceil(high)
    return max(low, 0), min(high, dim - 1)


def _yarn_linear_ramp_factor(lo, hi, dim):
    if lo == hi:
        hi += 0.001  # avoid a singularity when the correction range collapses to one point
    linear_func = (np.arange(dim, dtype=np.float64) - lo) / (hi - lo)
    return np.clip(linear_func, 0, 1)


def _yarn_get_mscale(scale, mscale=1.0):
    if scale <= 1:
        return 1.0
    return 0.1 * mscale * math.log(scale) + 1.0


def compute_yarn_rope(
    theta,
    dim,
    factor,
    original_max_position_embeddings,
    beta_fast=32.0,
    beta_slow=1.0,
    truncate=True,
):
    """NTK-by-parts YaRN RoPE: frequency interpolation + attention (mscale) scaling.

    Matches `transformers.modeling_rope_utils._compute_yarn_parameters` exactly (verified
    live against the installed transformers version: attention_scaling for factor=4.0 came
    out to 1.1386, matching 0.1*ln(4)+1). Returns
    (inv_freq: jnp.ndarray[dim//2], attention_scaling: float).
    """
    pos_freqs = theta ** (np.arange(0, dim, 2, dtype=np.float64) / dim)
    inv_freq_extrapolation = 1.0 / pos_freqs
    inv_freq_interpolation = 1.0 / (factor * pos_freqs)

    low, high = _yarn_find_correction_range(
        beta_fast, beta_slow, dim, theta, original_max_position_embeddings, truncate
    )
    inv_freq_extrapolation_factor = 1 - _yarn_linear_ramp_factor(low, high, dim // 2)
    inv_freq = (
        inv_freq_interpolation * (1 - inv_freq_extrapolation_factor)
        + inv_freq_extrapolation * inv_freq_extrapolation_factor
    )
    attention_scaling = _yarn_get_mscale(factor)
    return jnp.asarray(inv_freq, dtype=jnp.float32), float(attention_scaling)


def apply_rope(x, theta, pos, inv_freq=None, attention_scaling=1.0):
    """Plain RoPE by default (inv_freq=None); pass a precomputed YaRN inv_freq (see
    compute_yarn_rope) + attention_scaling to extend past the native context window.
    Backward compatible: existing plain-RoPE callers (e.g. the 32,768-capped streaming
    SnapKV baseline) are unaffected when inv_freq/attention_scaling aren't passed."""
    B, T, N, H = x.shape
    positions = pos + jnp.broadcast_to(jnp.arange(T)[None, :], [B, T])
    freq = inv_freq if inv_freq is not None else 1.0 / (theta ** (jnp.arange(0, H, 2, dtype=jnp.float32) / H))
    inp = jnp.einsum("bt,h->bth", positions, freq, precision=jax.lax.Precision.HIGHEST)
    sin, cos = (
        jnp.sin(inp).astype(x.dtype) * attention_scaling,
        jnp.cos(inp).astype(x.dtype) * attention_scaling,
    )
    x1, x2 = x[:, :, :, : H // 2], x[:, :, :, H // 2 :]
    sin, cos = sin[:, :, None, :], cos[:, :, None, :]  # [B, T, 1, H/2]
    return jnp.concatenate([x1 * cos - x2 * sin, x2 * cos + x1 * sin], axis=-1)


def rms_norm(x, gamma, eps):
    rms = jnp.sqrt(jnp.mean(x.astype(jnp.float32) ** 2, axis=-1, keepdims=True) + eps)
    return (gamma * x / rms).astype(x.dtype)


def attention_input_projections(cfg, x_norm, w):
    head_sharding = P("data", None, "model", None)
    projections = []
    lora = cfg.get("lora")
    for name in ("q", "k", "v"):
        weight = w[f"{name}_proj"]
        output = jnp.einsum(
            "btd,nhd->btnh",
            x_norm,
            weight,
            preferred_element_type=x_norm.dtype,
            out_sharding=head_sharding,
        )
        if lora is not None and f"{name}_a_proj" in w:
            a, b = w[f"{name}_a_proj"], w[f"{name}_b_proj"]
            hidden = jnp.einsum(
                "btd,rd->btr",
                x_norm,
                a,
                preferred_element_type=jnp.float32,
                out_sharding=P("data", None, None),
            )
            delta = jnp.einsum(
                "btr,nhr->btnh",
                hidden,
                b.reshape(*weight.shape[:2], a.shape[0]),
                preferred_element_type=jnp.float32,
                out_sharding=head_sharding,
            )
            output = output + (delta * (lora.get("alpha", 32) / a.shape[0])).astype(output.dtype)
        projections.append(output)
    return tuple(projections)


def attention_output_projection(cfg, attn_out, w):
    o = jnp.einsum(
        "btnh,dnh->btd",
        attn_out,
        w["o_proj"],
        preferred_element_type=attn_out.dtype,
        out_sharding=P("data", None, None),
    )
    lora = cfg.get("lora")
    if lora is not None and "o_a_proj" in w:
        a, b = w["o_a_proj"], w["o_b_proj"]
        hidden = jnp.einsum(
            "btnh,rnh->btr",
            attn_out,
            a.reshape(a.shape[0], *attn_out.shape[2:]),
            preferred_element_type=jnp.float32,
            out_sharding=P("data", None, None),
        )
        delta = jnp.einsum(
            "btr,dr->btd",
            hidden,
            b,
            preferred_element_type=jnp.float32,
            out_sharding=P("data", None, None),
        )
        o = o + (delta * (lora.get("alpha", 32) / a.shape[0])).astype(o.dtype)
    return o


def self_attention(cfg, x, w, attn_mask, kv=None, pos=0):
    B, T, D = x.shape

    # input norm
    x_norm = rms_norm(x, w["input_layernorm"], cfg["rms_norm_eps"])

    # QKV projection
    q, k, v = attention_input_projections(cfg, x_norm, w)

    # Q/K norm
    q = rms_norm(q, w["q_norm"], cfg["rms_norm_eps"])
    k = rms_norm(k, w["k_norm"], cfg["rms_norm_eps"])

    # RoPE
    q = apply_rope(
        q,
        cfg["rope_theta"],
        pos,
        cfg.get("yarn_inv_freq"),
        cfg.get("yarn_attention_scaling", 1.0),
    )
    k = apply_rope(
        k,
        cfg["rope_theta"],
        pos,
        cfg.get("yarn_inv_freq"),
        cfg.get("yarn_attention_scaling", 1.0),
    )

    # load kv cache
    if kv is not None:
        kv = jax.lax.dynamic_update_slice(kv, jnp.stack([k, v]), (0, 0, pos, 0, 0))
        k, v = kv

    # grouped-query attention
    attn_out = jax.nn.dot_product_attention(q, k, v, mask=attn_mask)

    o = attention_output_projection(cfg, attn_out, w)
    x += o

    return x, kv


def mlp(cfg, x, w):
    x_norm = rms_norm(x, w["post_attention_layernorm"], cfg["rms_norm_eps"])
    # LoRA is applied only when this model was loaded with lora.enabled=true (load() sets cfg['lora']
    # and init_lora creates the *_a_proj/*_b_proj adapters). Non-LoRA models have cfg.get('lora')==None
    # -> every branch below is skipped -> identical to the base forward. B is zero-init so a fresh
    # adapter starts as a no-op.
    lora_cfg = cfg.get("lora")
    alpha = lora_cfg.get("alpha", 32) if lora_cfg else 32

    # Gate proj
    gate_base = jnp.einsum(
        "btd,fd->btf",
        x_norm,
        w["gate_proj"],
        preferred_element_type=jnp.float32,
        out_sharding=P("data", None, "model"),
    )
    if lora_cfg is not None and "gate_a_proj" in w:
        rank = w["gate_a_proj"].shape[0]
        scaling = alpha / rank
        lora_gate = jnp.einsum("btd,rd->btr", x_norm, w["gate_a_proj"], preferred_element_type=jnp.float32)
        lora_gate = jnp.einsum(
            "btr,fr->btf",
            lora_gate,
            w["gate_b_proj"],
            preferred_element_type=jnp.float32,
            out_sharding=P("data", None, "model"),
        )
        gate_base = gate_base + lora_gate * scaling
    gate = jax.nn.silu(gate_base)

    # Up proj
    up_base = jnp.einsum(
        "btd,fd->btf",
        x_norm,
        w["up_proj"],
        preferred_element_type=x.dtype,
        out_sharding=P("data", None, "model"),
    )
    if lora_cfg is not None and "up_a_proj" in w:
        rank = w["up_a_proj"].shape[0]
        scaling = alpha / rank
        lora_up = jnp.einsum("btd,rd->btr", x_norm, w["up_a_proj"], preferred_element_type=jnp.float32)
        lora_up = jnp.einsum(
            "btr,fr->btf",
            lora_up,
            w["up_b_proj"],
            preferred_element_type=jnp.float32,
            out_sharding=P("data", None, "model"),
        )
        up_base = up_base + (lora_up * scaling).astype(up_base.dtype)
    up = up_base

    # Down proj
    down_base = jnp.einsum(
        "btf,df->btd",
        gate * up,
        w["down_proj"],
        preferred_element_type=x.dtype,
        out_sharding=P("data", None, None),
    )
    if lora_cfg is not None and "down_a_proj" in w:
        rank = w["down_a_proj"].shape[0]
        scaling = alpha / rank
        lora_down = jnp.einsum(
            "btf,rf->btr",
            gate * up,
            w["down_a_proj"],
            preferred_element_type=jnp.float32,
        )
        lora_down = jnp.einsum(
            "btr,dr->btd",
            lora_down,
            w["down_b_proj"],
            preferred_element_type=jnp.float32,
            out_sharding=P("data", None, None),
        )
        down_base = down_base + (lora_down * scaling).astype(down_base.dtype)

    x += down_base.astype(x.dtype)
    return x


def forward_layer(cfg, x, w, attn_mask, kv=None, pos=0):
    x, kv = self_attention(cfg, x, w, attn_mask, kv, pos)
    x = mlp(cfg, x, w)
    return x, kv


def create_mask(cfg, x, kv, pad_mask, pos=0):
    T = x.shape[1]
    S = kv[0].shape[2] if (kv is not None and kv[0] is not None) else T

    if cfg["mask_type"] == "causal":
        rows = jnp.arange(T)[:, None]
        cols = jnp.arange(S)[None, :]
        attn_mask = (cols <= rows + pos)[None]
    elif cfg["mask_type"] == "bidirectional":
        attn_mask = jnp.ones((T, S), dtype=bool)[None]
    else:
        raise ValueError(f"Unknown mask type: {cfg['mask_type']}")

    if pad_mask is not None:
        assert pad_mask.ndim == 2 and pad_mask.shape[1] == S, (
            f"pad_mask.shape={pad_mask.shape}, S={S}, should be shape (B, S)"
        )
        attn_mask = attn_mask & pad_mask[:, None, :]

    attn_mask = attn_mask[:, None].astype(jnp.bool_)
    return attn_mask


def forward(
    cfg,
    x,
    weights,
    pad_mask=None,
    kv=None,
    pos=0,
    return_hidden=False,
    collect_aux=False,
):
    """
    Forward pass through the model.

    Args:
        cfg: Model config
        x: Input token ids [B, T]
        weights: Model weights dict
        pad_mask: Padding mask [B, T]
        kv: KV cache (optional)
        pos: Position offset for KV cache
        return_hidden: Return hidden states instead of logits
        collect_aux: Whether to collect auxiliary data (ignored for base model)

    Returns:
        ModelOutput with logits, optional kv (base model has no aux data)
    """
    # Prepare attention mask
    attn_mask = create_mask(cfg, x, kv, pad_mask, pos)

    # embedding
    x = jax.device_put(x, P("data", None))
    x = weights["embed_tokens"].at[x, :].get(out_sharding=P("data", None, None)).astype(jnp.bfloat16)

    # iterate over hidden layers
    return_kv = kv is not None
    if kv is None:
        kv = defaultdict(lambda: None)
    for i in range(cfg["num_hidden_layers"]):
        layer_weights = {
            k.replace(prefix, ""): v for k, v in weights.items() if (prefix := f"layers.{i}.") in k
        }
        x, kv[i] = jax.remat(partial(forward_layer, cfg))(x, layer_weights, attn_mask, kv=kv[i], pos=pos)

    # logits
    out_embed = weights["embed_tokens"] if cfg["tie_word_embeddings"] else weights["lm_head"]
    x = rms_norm(x, weights["norm"], cfg["rms_norm_eps"])
    if return_hidden:
        return x

    logits = jnp.einsum(
        "btd,vd->btv",
        x,
        out_embed,
        preferred_element_type=x.dtype,
        out_sharding=P("data", None, "model"),
    )

    return ModelOutput(logits=logits, kv=kv if return_kv else None, aux=None)


def get_sharding(key):
    projection = key.rsplit(".", 1)[-1]
    if projection in ("q_a_proj", "k_a_proj", "v_a_proj"):
        return P(None, "data")
    if projection in ("q_b_proj", "k_b_proj", "v_b_proj"):
        return P("model", None)
    if projection == "o_a_proj":
        return P(None, "model")
    if projection == "o_b_proj":
        return P("data", None)
    # Standard Qwen layers (2D weights from checkpoint).
    if any(k in key for k in ("q_proj", "k_proj", "v_proj", "gate_proj", "up_proj")):
        return P("model", "data")
    if any(k in key for k in ("o_proj", "down_proj")):
        return P("data", "model")
    if any(k in key for k in ("embed_tokens", "lm_head")):
        return P("model", "data")

    return P()


def get_sharding_safe(key, shape, tp_devices):
    """Like get_sharding but falls back to replicated for non-divisible dims."""
    spec = get_sharding(key)
    for i, axis in enumerate(spec):
        if axis is not None and i < len(shape) and shape[i] % tp_devices != 0:
            return P()
    return spec


def init_kv(L, K, H, B, T):
    sharding = P(None, "data", None, "model", None)
    kv = [jnp.zeros((2, B, T, K, H), dtype=jnp.bfloat16, out_sharding=sharding) for _ in range(L)]
    return kv


def load(
    model_id="Qwen/Qwen3-0.6B-Base",
    tp_devices=1,
    load_weights=True,
    hf_ckpt_dir="~/weights/huggingface",
    mask_type="causal",
    lora_cfg=None,
    rope_scaling=None,
):
    """loads huggingface checkpoint

    rope_scaling: optional dict, HF convention, e.g.
      {'rope_type': 'yarn', 'factor': 4.0, 'original_max_position_embeddings': 32768}
    to extend past the native context window (see compute_yarn_rope). Only 'yarn' is
    supported. When None, plain RoPE is used (unchanged, capped at the checkpoint's native
    window) -- existing callers are unaffected.
    """
    hf_token = os.environ.get("HF_TOKEN")

    model_ckpt_dir = Path(hf_ckpt_dir).expanduser() / model_id

    # download checkpoint
    if not model_ckpt_dir.exists():
        snapshot_download(repo_id=model_id, local_dir=model_ckpt_dir, token=hf_token)

    # load tokenizer
    tokenizer_config = json.loads((model_ckpt_dir / "tokenizer_config.json").read_text())
    tokenizer_config["added_tokens_decoder"] = {
        int(k): AddedToken(**v) for k, v in tokenizer_config["added_tokens_decoder"].items()
    }
    tokenizer = PreTrainedTokenizerFast(
        tokenizer_file=str(model_ckpt_dir / "tokenizer.json"), **tokenizer_config
    )

    # load model config
    cfg = json.loads((model_ckpt_dir / "config.json").read_text())
    L, N, K, H, D = (
        cfg["num_hidden_layers"],
        cfg["num_attention_heads"],
        cfg["num_key_value_heads"],
        cfg["head_dim"],
        cfg["hidden_size"],
    )

    if rope_scaling is not None:
        assert rope_scaling.get("rope_type") == "yarn", (
            f"only yarn rope_scaling supported, got {rope_scaling}"
        )
        original_max_pos = rope_scaling.get(
            "original_max_position_embeddings",
            cfg.get("max_position_embeddings", 32768),
        )
        inv_freq, attention_scaling = compute_yarn_rope(
            cfg["rope_theta"],
            H,
            rope_scaling["factor"],
            original_max_pos,
            rope_scaling.get("beta_fast", 32.0),
            rope_scaling.get("beta_slow", 1.0),
            rope_scaling.get("truncate", True),
        )
        cfg["yarn_inv_freq"] = inv_freq
        cfg["yarn_attention_scaling"] = attention_scaling
        cfg["rope_scaling"] = rope_scaling

    # define sharding (FSDP + TP)
    # SINGLE_DEVICE=1: build a 1x1 mesh on a single chip so there is NO parallelism of
    # any kind (no data-parallel batch sharding, no bank sharding) and a true global
    # batch of 1 is expressible — P('data'/'model', ...) become no-ops over size-1 axes.
    # This is the "no sharding, BS=1, single-stream" regime; it also makes the retrieval
    # bank inherently unsharded (full bank on the one chip), matching MSA/RAG.
    if os.environ.get("SINGLE_DEVICE"):
        mesh = jax.make_mesh(
            (1, 1),
            ("data", "model"),
            axis_types=(AxisType.Explicit, AxisType.Explicit),
            devices=jax.devices()[:1],
        )
    else:
        fsdp_devices = jax.device_count() // tp_devices
        mesh = jax.make_mesh(
            (fsdp_devices, tp_devices),
            ("data", "model"),
            axis_types=(AxisType.Explicit, AxisType.Explicit),
        )
    jax.set_mesh(mesh)

    # load or init weights
    weights = {}
    if load_weights:
        for file in model_ckpt_dir.glob("*.safetensors"):
            with safe_open(file, framework="numpy") as f:
                for key in f.keys():
                    tensor = f.get_tensor(key)
                    weights[key] = jax.device_put(tensor, get_sharding_safe(key, tensor.shape, tp_devices))
    else:
        rng_key = jax.random.PRNGKey(42)
        for file in model_ckpt_dir.glob("*.safetensors"):
            with safe_open(file, framework="numpy") as f:
                for key in f.keys():
                    rng_key, subkey = jax.random.split(rng_key)
                    shape = f.get_tensor(key).shape
                    weights[key] = jax.device_put(
                        jax.nn.initializers.he_normal()(subkey, shape, jnp.bfloat16),
                        get_sharding_safe(key, shape, tp_devices),
                    )

    # define mask type
    cfg["mask_type"] = mask_type

    # shorten layer keys
    substrings = ["model.", "self_attn.", "mlp.", ".weight"]
    weights = {reduce(lambda k, s: k.replace(s, ""), substrings, k): v for k, v in weights.items()}

    # split head dimension
    for key in weights.keys():
        if "q_proj" in key and not (key.endswith("_a_proj") or key.endswith("_b_proj")):
            weights[key] = weights[key].reshape([N, H, D])
        if "k_proj" in key and not (key.endswith("_a_proj") or key.endswith("_b_proj")):
            weights[key] = weights[key].reshape([K, H, D])
        if "v_proj" in key and not (key.endswith("_a_proj") or key.endswith("_b_proj")):
            weights[key] = weights[key].reshape([K, H, D])
        if "o_proj" in key and not (key.endswith("_a_proj") or key.endswith("_b_proj")):
            weights[key] = weights[key].reshape([D, N, H])

    # Initialize LoRA weights if enabled
    if lora_cfg and lora_cfg.get("enabled", False):
        weights = init_lora(weights, lora_cfg, get_sharding)
        cfg["lora"] = lora_cfg

    model_forward = partial(forward, cfg)
    model_init_kv = partial(init_kv, L, K, H)

    return Model(weights, model_forward, model_init_kv, tokenizer, cfg)
