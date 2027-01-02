"""
JAX/TPU port of Qwen3.5's text stack (hybrid linear/full attention). Adapted from
retrieval_layer/network/qwen3.py's conventions; architecture verified against the real HF `transformers`
qwen3_5/qwen3_next source (>=5.2.0 -- the pinned 4.57.6 has no qwen3_5 support at all) and
cross-checked with https://github.com/Emericen/tiny-qwen.

Scope: text-only (no vision tower, no MTP speculative-decode head), single-chip replication
(no tensor-parallel sharding -- weights + KV both comfortably fit one v6e chip at our context
lengths; GatedDeltaNet's weight shapes have no natural TP split anyway), no YaRN (native
262144-token window already covers every context we feed it).

32 layers: 8 full-attention (i % 4 == 3) + 24 linear-attention ("GatedDeltaNet", Mamba-style
gated delta-rule). No MoE, tied embeddings.
"""

import json
import os
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Callable, Dict

import jax
import jax.numpy as jnp
from huggingface_hub import snapshot_download
from jax.sharding import AxisType
from jax.sharding import PartitionSpec as P
from safetensors import safe_open
from transformers import AddedToken, PreTrainedTokenizerFast

from retrieval_layer.network.qwen3 import ModelOutput


@dataclass
class Model:
    weights: Dict
    forward: Callable
    init_cache: Callable
    tokenizer: Callable
    cfg: Dict


# ---------------------------------------------------------------- norms


def rms_norm_gemma(x, gamma, eps):
    """(1+gamma)*rmsnorm(x), all internals in fp32. Used for input_layernorm,
    post_attention_layernorm, the final norm, and q_norm/k_norm -- all differ from
    qwen3.py::rms_norm (plain gamma*rmsnorm(x), no +1)."""
    xf = x.astype(jnp.float32)
    xf = xf * jax.lax.rsqrt(jnp.mean(xf**2, axis=-1, keepdims=True) + eps)
    return ((1.0 + gamma.astype(jnp.float32)) * xf).astype(x.dtype)


def rms_norm_gated(x, gamma, gate, eps):
    """RMSNormGated for linear_attn.norm. Op order matches real HF exactly (tiny-qwen's
    reference has a minor deviation here -- downcasts silu(gate) before the final multiply;
    real HF keeps silu(gate) in fp32 through the final multiply and only downcasts the
    product). weight-multiply happens AFTER the x-downcast, not before."""
    xf = x.astype(jnp.float32)
    xf = xf * jax.lax.rsqrt(jnp.mean(xf**2, axis=-1, keepdims=True) + eps)
    h = gamma * xf.astype(x.dtype)
    h = h * jax.nn.silu(gate.astype(jnp.float32))
    return h.astype(x.dtype)


# ---------------------------------------------------------------- rope (partial rotary)


def apply_rope_partial(x, theta, pos, rotary_dim):
    """Plain rotate-half RoPE applied to only the first `rotary_dim` channels of the last
    axis; the remaining channels pass through untouched. mRoPE (mrope_section=[11,11,10])
    provably degenerates to exactly this for text-only input -- all 3 mrope sections receive
    identical sequential position ids, so the interleaved section-overwrite is a no-op (every
    section computes the same frequency values to begin with). See wiki/architecture/qwen3-5.md
    for the full argument. rotary_dim=64 of head_dim=256 for Qwen3.5-4B."""
    B, T, N, H = x.shape
    x_rot, x_pass = x[..., :rotary_dim], x[..., rotary_dim:]
    positions = pos + jnp.broadcast_to(jnp.arange(T)[None, :], [B, T])
    freq = 1.0 / (theta ** (jnp.arange(0, rotary_dim, 2, dtype=jnp.float32) / rotary_dim))
    inp = jnp.einsum("bt,h->bth", positions, freq, precision=jax.lax.Precision.HIGHEST)
    sin, cos = jnp.sin(inp).astype(x.dtype), jnp.cos(inp).astype(x.dtype)
    x1, x2 = x_rot[:, :, :, : rotary_dim // 2], x_rot[:, :, :, rotary_dim // 2 :]
    sin, cos = sin[:, :, None, :], cos[:, :, None, :]
    x_rot_out = jnp.concatenate([x1 * cos - x2 * sin, x2 * cos + x1 * sin], axis=-1)
    return jnp.concatenate([x_rot_out, x_pass], axis=-1)


# ---------------------------------------------------------------- full-attention layer


def full_attention_layer(cfg, x, w, attn_mask, kv=None, pos=0):
    """Same shape as qwen3.py::self_attention, but: q_proj is split into query+gate
    (attn_output_gate=true), norms are Gemma-style, rope only rotates the first rotary_dim
    dims. GQA (Kh=4 -> N=16) stays on jax.nn.dot_product_attention's native handling."""
    B, T, D = x.shape
    eps = cfg["rms_norm_eps"]
    rotary_dim = cfg["rotary_dim"]

    x_norm = rms_norm_gemma(x, w["input_layernorm"], eps)

    q = jnp.einsum("btd,nhd->btnh", x_norm, w["q_proj"], preferred_element_type=x.dtype)
    gate = jnp.einsum("btd,nhd->btnh", x_norm, w["q_gate_proj"], preferred_element_type=x.dtype)
    k = jnp.einsum("bsd,khd->bskh", x_norm, w["k_proj"], preferred_element_type=x.dtype)
    v = jnp.einsum("bsd,khd->bskh", x_norm, w["v_proj"], preferred_element_type=x.dtype)

    q = rms_norm_gemma(q, w["q_norm"], eps)
    k = rms_norm_gemma(k, w["k_norm"], eps)

    q = apply_rope_partial(q, cfg["rope_theta"], pos, rotary_dim)
    k = apply_rope_partial(k, cfg["rope_theta"], pos, rotary_dim)

    if kv is not None:
        kv = jax.lax.dynamic_update_slice(kv, jnp.stack([k, v]), (0, 0, pos, 0, 0))
        k, v = kv

    attn_out = jax.nn.dot_product_attention(q, k, v, mask=attn_mask)
    y = attn_out * jax.nn.sigmoid(gate)  # [B,T,N,Hd], gate applied per-head
    # o_proj raw shape [D, N*H] (nn.Linear out x in) reshaped to [D,N,H] at load time
    o = jnp.einsum("btnh,dnh->btd", y, w["o_proj"], preferred_element_type=x.dtype)
    x = x + o
    return x, kv


# ---------------------------------------------------------------- linear-attention layer (GatedDeltaNet)


def linear_attention_layer(cfg, x, w, gdn_state):
    """GatedDeltaNet mixer. gdn_state = (S, conv) -- S:[B,Hv,dk,dv] float32 (must stay fp32
    for the model's entire multi-chunk lifetime, config confirms mamba_ssm_dtype=float32),
    conv:[B,conv_dim,K-1] at model dtype (stores the raw PRE-conv, pre-silu trailing window).
    No `pos` dependency at all -- purely a function of (state, new tokens)."""
    B, T, D = x.shape
    eps = cfg["rms_norm_eps"]
    n_k_heads, n_v_heads = cfg["linear_num_key_heads"], cfg["linear_num_value_heads"]
    d_k, d_v = cfg["linear_key_head_dim"], cfg["linear_value_head_dim"]
    key_dim = n_k_heads * d_k
    K = cfg["linear_conv_kernel_dim"]
    r = n_v_heads // n_k_heads

    x_norm = rms_norm_gemma(x, w["input_layernorm"], eps)

    S, conv_state = gdn_state

    beta = jax.nn.sigmoid(
        jnp.einsum("btd,vd->btv", x_norm, w["in_proj_b"], preferred_element_type=jnp.float32)
    )
    g = -jnp.exp(w["A_log"].astype(jnp.float32)) * jax.nn.softplus(
        jnp.einsum("btd,vd->btv", x_norm, w["in_proj_a"], preferred_element_type=jnp.float32)
        + w["dt_bias"].astype(jnp.float32)
    )

    qkv = jnp.einsum("btd,cd->btc", x_norm, w["in_proj_qkv"], preferred_element_type=x.dtype)
    padded = jnp.concatenate([conv_state, qkv], axis=1)  # [B, K-1+T, conv_dim]
    conv_w = w["conv1d"]  # [K, conv_dim] taps
    conv_out = sum(conv_w[i][None, None, :] * padded[:, i : i + T, :] for i in range(K))
    conv_out = jax.nn.silu(conv_out)
    new_conv_state = padded[:, -(K - 1) :, :]  # raw pre-silu tail

    q, k, v = jnp.split(conv_out, [key_dim, 2 * key_dim], axis=-1)
    q = q.reshape(B, T, n_k_heads, d_k).astype(jnp.float32)
    k = k.reshape(B, T, n_k_heads, d_k).astype(jnp.float32)
    v = v.reshape(B, T, n_v_heads, d_v).astype(jnp.float32)
    q = jnp.repeat(q, r, axis=2)  # block-repeat, NOT tile
    k = jnp.repeat(k, r, axis=2)

    def l2norm(t, eps=1e-6):
        return t * jax.lax.rsqrt(jnp.sum(t**2, axis=-1, keepdims=True) + eps)

    q = l2norm(q) / (d_k**0.5)
    k = l2norm(k)
    beta_t = jnp.moveaxis(beta, 1, 0)  # [T,B,Hv]
    g_t = jnp.moveaxis(g, 1, 0)
    q_t = jnp.moveaxis(q, 1, 0)  # [T,B,Hv,dk]
    k_t = jnp.moveaxis(k, 1, 0)
    v_t = jnp.moveaxis(v, 1, 0)  # [T,B,Hv,dv]

    def gdn_step(S, inputs):
        k_i, v_i, q_i, beta_i, g_i = inputs
        S = S * jnp.exp(g_i)[:, :, None, None]
        pred = jnp.einsum("bhkv,bhk->bhv", S, k_i)
        delta = beta_i[:, :, None] * (v_i - pred)
        S = S + jnp.einsum("bhk,bhv->bhkv", k_i, delta)
        out_i = jnp.einsum("bhkv,bhk->bhv", S, q_i)
        return S, out_i

    S_final, out = jax.lax.scan(gdn_step, S, (k_t, v_t, q_t, beta_t, g_t))
    out = jnp.moveaxis(out, 0, 1)  # [B,T,Hv,dv]

    z = jnp.einsum("btd,vd->btv", x_norm, w["in_proj_z"], preferred_element_type=x.dtype)
    z = z.reshape(B, T, n_v_heads, d_v)
    y = rms_norm_gated(out.astype(x.dtype), w["linear_attn_norm"], z, eps)
    # out_proj raw shape [D=2560, value_dim=4096] (nn.Linear out x in convention) -- no reshape needed
    o = jnp.einsum(
        "bth,oh->bto", y.reshape(B, T, n_v_heads * d_v), w["out_proj"], preferred_element_type=x.dtype
    )
    x = x + o
    return x, (S_final, new_conv_state)


# ---------------------------------------------------------------- mlp (dense SwiGLU, shared)


def mlp(cfg, x, w):
    x_norm = rms_norm_gemma(x, w["post_attention_layernorm"], cfg["rms_norm_eps"])
    gate = jax.nn.silu(jnp.einsum("btd,fd->btf", x_norm, w["gate_proj"], preferred_element_type=jnp.float32))
    up = jnp.einsum("btd,fd->btf", x_norm, w["up_proj"], preferred_element_type=x.dtype)
    down = jnp.einsum("btf,df->btd", gate * up, w["down_proj"], preferred_element_type=x.dtype)
    x = x + down.astype(x.dtype)
    return x


# ---------------------------------------------------------------- mask (full-attention layers only)


def create_mask(cfg, x, kv, pad_mask, pos=0):
    assert cfg["mask_type"] == "causal", "qwen3_5.py only supports causal masking (autoregressive generation)"
    T = x.shape[1]
    S = kv.shape[2] if kv is not None else T
    rows = jnp.arange(T)[:, None]
    cols = jnp.arange(S)[None, :]
    attn_mask = (cols <= rows + pos)[None]
    if pad_mask is not None:
        assert pad_mask.ndim == 2 and pad_mask.shape[1] == S
        attn_mask = attn_mask & pad_mask[:, None, :]
    return attn_mask[:, None].astype(jnp.bool_)


# ---------------------------------------------------------------- layer dispatch + forward


def forward_layer(cfg, x, w, attn_mask, cache_l, pos, layer_type):
    if layer_type == "linear_attention":
        x, cache_l = linear_attention_layer(cfg, x, w, cache_l)
    else:
        x, cache_l = full_attention_layer(cfg, x, w, attn_mask, kv=cache_l, pos=pos)
    x = mlp(cfg, x, w)
    return x, cache_l


def init_cache(cfg, B, S_max, dtype=jnp.bfloat16):
    """Heterogeneous per-layer cache. Full-attention layers: [2,B,S_max,Kh,H] buffer
    (dynamic_update_slice at pos, same convention as qwen3.py::init_kv). Linear-attention
    layers: fixed-size, position-independent (S always float32 regardless of `dtype` -- must
    stay fp32 for the model's entire multi-chunk lifetime; conv at `dtype`) -- no S_max
    dependency at all. `dtype` defaults to bf16 (production); pass float32 for the JAX-vs-HF
    correctness test to isolate architecture bugs from bf16 rounding."""
    cache = []
    Kh, Hd = cfg["num_key_value_heads"], cfg["head_dim"]
    n_v_heads, d_k, d_v = (
        cfg["linear_num_value_heads"],
        cfg["linear_key_head_dim"],
        cfg["linear_value_head_dim"],
    )
    conv_dim = cfg["linear_num_key_heads"] * d_k * 2 + n_v_heads * d_v
    K = cfg["linear_conv_kernel_dim"]
    # Explicit 'data' sharding on the batch axis, matching qwen3.py::init_kv's convention and
    # the rest of this forward pass (x is device_put with P('data', None) at the top of
    # forward()) -- under JAX's explicit-sharding mode, an unsharded jnp.zeros(...) defaults to
    # fully replicated, which then mismatches a 'data'-sharded operand at the first op that
    # combines them (a real bug hit and fixed live on a TPU box).
    for lt in cfg["layer_types"]:
        if lt == "linear_attention":
            S = jnp.zeros(
                (B, n_v_heads, d_k, d_v), dtype=jnp.float32, out_sharding=P("data", None, None, None)
            )
            conv = jnp.zeros((B, K - 1, conv_dim), dtype=dtype, out_sharding=P("data", None, None))
            cache.append((S, conv))
        else:
            cache.append(
                jnp.zeros((2, B, S_max, Kh, Hd), dtype=dtype, out_sharding=P(None, "data", None, None, None))
            )
    return cache


def forward(
    cfg,
    x,
    weights,
    pad_mask=None,
    cache=None,
    pos=0,
    return_hidden=False,
    dtype=jnp.bfloat16,
    stop_at_layer=None,
):
    return_cache = cache is not None
    if cache is None:
        cache = [None] * cfg["num_hidden_layers"]

    # attn_mask only needed by full-attention layers; build against the first one's kv shape
    attn_mask = None
    for i, lt in enumerate(cfg["layer_types"]):
        if lt != "linear_attention":
            attn_mask = create_mask(cfg, x, cache[i], pad_mask, pos)
            break

    xt = jax.device_put(x, P("data", None))
    h = weights["embed_tokens"].at[xt, :].get(out_sharding=P("data", None, None)).astype(dtype)

    for i in range(cfg["num_hidden_layers"]):
        prefix = f"layers.{i}."
        w = {k[len(prefix) :]: v for k, v in weights.items() if k.startswith(prefix)}
        h, cache[i] = forward_layer(cfg, h, w, attn_mask, cache[i], pos, cfg["layer_types"][i])
        if stop_at_layer is not None and i == stop_at_layer:
            return h  # unnormalized hidden state right after layer `stop_at_layer` (debug/test only)

    out_embed = weights["embed_tokens"]
    h = rms_norm_gemma(h, weights["norm"], cfg["rms_norm_eps"])
    if return_hidden:
        return h

    logits = jnp.einsum("btd,vd->btv", h, out_embed, preferred_element_type=h.dtype)
    return ModelOutput(logits=logits, kv=cache if return_cache else None, aux=None)


# ---------------------------------------------------------------- weight loading


def get_sharding(key):
    """No TP sharding -- fully replicated for every key. Weights (~8GB bf16) + the 8
    full-attention layers' KV at our max context (~5.6GB bf16) both fit comfortably on one
    v6e chip, and GatedDeltaNet's odd weight shapes (in_proj_qkv, conv1d groups, A_log,
    dt_bias) have no natural TP split -- not worth building sharding rules for."""
    return P()


def load(
    model_id="Qwen/Qwen3.5-4B",
    tp_devices=1,
    load_weights=True,
    hf_ckpt_dir="~/weights/huggingface",
    mask_type="causal",
    dtype=jnp.bfloat16,
):
    if tp_devices != 1:
        raise ValueError(
            f"baselines/attention/qwen3_5.py does not support tensor parallelism (weights "
            f"are fully replicated); got tp_devices={tp_devices}, must be 1"
        )
    hf_token = os.environ.get("HF_TOKEN")
    model_ckpt_dir = Path(hf_ckpt_dir).expanduser() / model_id

    if not model_ckpt_dir.exists():
        snapshot_download(repo_id=model_id, local_dir=model_ckpt_dir, token=hf_token)

    tokenizer_config = json.loads((model_ckpt_dir / "tokenizer_config.json").read_text())
    tokenizer_config["added_tokens_decoder"] = {
        int(k): AddedToken(**v) for k, v in tokenizer_config["added_tokens_decoder"].items()
    }
    tokenizer = PreTrainedTokenizerFast(
        tokenizer_file=str(model_ckpt_dir / "tokenizer.json"), **tokenizer_config
    )

    hf_cfg = json.loads((model_ckpt_dir / "config.json").read_text())
    tc = hf_cfg["text_config"]
    rope_params = tc.get("rope_parameters", {})

    cfg = {
        "num_hidden_layers": tc["num_hidden_layers"],
        "hidden_size": tc["hidden_size"],
        "num_attention_heads": tc["num_attention_heads"],
        "num_key_value_heads": tc["num_key_value_heads"],
        "head_dim": tc["head_dim"],
        "rms_norm_eps": tc["rms_norm_eps"],
        "rope_theta": float(rope_params["rope_theta"]),
        "partial_rotary_factor": float(rope_params["partial_rotary_factor"]),
        "rotary_dim": int(tc["head_dim"] * rope_params["partial_rotary_factor"]),
        "layer_types": tc["layer_types"],
        "linear_num_key_heads": tc["linear_num_key_heads"],
        "linear_num_value_heads": tc["linear_num_value_heads"],
        "linear_key_head_dim": tc["linear_key_head_dim"],
        "linear_value_head_dim": tc["linear_value_head_dim"],
        "linear_conv_kernel_dim": tc["linear_conv_kernel_dim"],
        "tie_word_embeddings": hf_cfg["tie_word_embeddings"],
        "mask_type": mask_type,
    }
    assert cfg["tie_word_embeddings"], "qwen3_5.py assumes tied embeddings (no separate lm_head)"
    N, K, H, D = cfg["num_attention_heads"], cfg["num_key_value_heads"], cfg["head_dim"], cfg["hidden_size"]
    n_k_heads, n_v_heads = cfg["linear_num_key_heads"], cfg["linear_num_value_heads"]
    d_k, d_v = cfg["linear_key_head_dim"], cfg["linear_value_head_dim"]
    key_dim, value_dim = n_k_heads * d_k, n_v_heads * d_v

    if os.environ.get("SINGLE_DEVICE"):
        mesh = jax.make_mesh(
            (1, 1),
            ("data", "model"),
            axis_types=(AxisType.Explicit, AxisType.Explicit),
            devices=jax.devices()[:1],
        )
    else:
        mesh = jax.make_mesh(
            (jax.device_count(), 1), ("data", "model"), axis_types=(AxisType.Explicit, AxisType.Explicit)
        )
    jax.set_mesh(mesh)

    weights = {}
    if load_weights:
        for file in model_ckpt_dir.glob("*.safetensors"):
            with safe_open(file, framework="numpy") as f:
                for key in f.keys():
                    # Exclude mtp.* and model.visual.* BEFORE any per-layer prefix slicing --
                    # mtp.layers.0.self_attn.q_proj.weight contains the substring "layers.0."
                    # and would otherwise contaminate layer 0 (a linear-attention layer)'s
                    # weight dict with a stray, wrongly-shaped self_attn.q_proj tensor.
                    if key.startswith("mtp.") or key.startswith("model.visual."):
                        continue
                    if not key.startswith("model.language_model."):
                        continue
                    name = key[len("model.language_model.") :]
                    tensor = f.get_tensor(key)
                    # A_log/dt_bias are raw fp32 scale/bias params (not projection weights) --
                    # keep them fp32 regardless of `dtype`, matching linear_attention_layer's
                    # own fp32 upcast of them; harmless either way but avoids a redundant
                    # bf16->fp32 round-trip on tiny (32-element) tensors.
                    cast_dtype = jnp.float32 if name.endswith(("A_log", "dt_bias")) else dtype
                    weights[name] = jax.device_put(tensor.astype(cast_dtype), get_sharding(name))
    else:
        # Build the skeleton by enumerating expected shapes directly (no checkpoint download
        # needed for a from-random init -- unlike qwen3.py, we can't glob safetensors we
        # never downloaded when load_weights=False).
        raise NotImplementedError("load_weights=False is not supported for qwen3_5 yet")

    # per-layer reshape.
    for i in range(cfg["num_hidden_layers"]):
        prefix = f"layers.{i}."
        lt = cfg["layer_types"][i]
        if lt == "linear_attention":
            raw_qkv = weights.pop(prefix + "linear_attn.in_proj_qkv.weight")  # [8192,2560]
            weights[prefix + "in_proj_qkv"] = raw_qkv.reshape(key_dim * 2 + value_dim, D)
            weights[prefix + "in_proj_z"] = weights.pop(prefix + "linear_attn.in_proj_z.weight")
            weights[prefix + "in_proj_b"] = weights.pop(prefix + "linear_attn.in_proj_b.weight")
            weights[prefix + "in_proj_a"] = weights.pop(prefix + "linear_attn.in_proj_a.weight")
            weights[prefix + "out_proj"] = weights.pop(prefix + "linear_attn.out_proj.weight")
            # conv1d.weight raw shape [conv_dim, 1, K] (PyTorch depthwise Conv1d convention)
            raw_conv = weights.pop(prefix + "linear_attn.conv1d.weight")
            weights[prefix + "conv1d"] = (
                jnp.asarray(raw_conv).reshape(raw_conv.shape[0], raw_conv.shape[-1]).T
            )  # [K, conv_dim]
            weights[prefix + "dt_bias"] = weights.pop(prefix + "linear_attn.dt_bias")
            weights[prefix + "A_log"] = weights.pop(prefix + "linear_attn.A_log")
            weights[prefix + "linear_attn_norm"] = weights.pop(prefix + "linear_attn.norm.weight")
        else:
            raw_q = weights.pop(
                prefix + "self_attn.q_proj.weight"
            )  # [N*H*2, D], head-major [q(H),gate(H)] per head
            raw_q = raw_q.reshape(N, 2, H, D)
            weights[prefix + "q_proj"] = raw_q[:, 0]
            weights[prefix + "q_gate_proj"] = raw_q[:, 1]
            weights[prefix + "k_proj"] = weights.pop(prefix + "self_attn.k_proj.weight").reshape(K, H, D)
            weights[prefix + "v_proj"] = weights.pop(prefix + "self_attn.v_proj.weight").reshape(K, H, D)
            weights[prefix + "o_proj"] = weights.pop(prefix + "self_attn.o_proj.weight").reshape(D, N, H)
            weights[prefix + "q_norm"] = weights.pop(prefix + "self_attn.q_norm.weight")
            weights[prefix + "k_norm"] = weights.pop(prefix + "self_attn.k_norm.weight")
        weights[prefix + "input_layernorm"] = weights.pop(prefix + "input_layernorm.weight")
        weights[prefix + "post_attention_layernorm"] = weights.pop(prefix + "post_attention_layernorm.weight")
        weights[prefix + "gate_proj"] = weights.pop(prefix + "mlp.gate_proj.weight")
        weights[prefix + "up_proj"] = weights.pop(prefix + "mlp.up_proj.weight")
        weights[prefix + "down_proj"] = weights.pop(prefix + "mlp.down_proj.weight")

    weights["embed_tokens"] = weights.pop("embed_tokens.weight")
    weights["norm"] = weights.pop("norm.weight")

    model_forward = partial(forward, cfg)
    model_init_cache = partial(init_cache, cfg)

    return Model(weights, model_forward, model_init_cache, tokenizer, cfg)
