"""Long-context (up to ~1M tokens) Qwen3.5 forward for the gold attention-mass baseline
(baselines/attention/gold_mass.py --arch qwen3_5). Same math as baselines/attention/qwen3_5.py, rebuilt for length:

- GatedDeltaNet: chunked gated delta rule (HF's torch_chunk_gated_delta_rule, 64-token chunks, UT transform) when the
  step length is a multiple of 64, the per-token scan otherwise (decode, trace chunks). 1M tokens = 16k sequential
  steps per layer instead of 1M.
- Full attention: blockwise over the cache with an online softmax, looping only over the blocks up to pos + T (no
  [T, S] logits). Optional per-region softmax mass (the gold-mass trace) accumulated in the same loop.
- KV heads split over a 'model' mesh axis (shard_map): Qwen3.5-4B has 4 KV heads -> one per chip on a v6e-4, so a 1M
  cache (8 layers x 2 x 1M x 4 x 256 bf16 = 16 GB) is 4 GB per chip. Weights replicated (8 GB), GatedDeltaNet/MLP
  computed redundantly on every chip.
- YaRN on the 64 rotary dims (rope_type yarn, factor 4, original 262,144: the model card's 1,010,000-token setting);
  cos/sin scaled by the YaRN attention factor, as transformers does.

Batch is 1 throughout (arrays carry no batch axis).
"""

import jax
import jax.numpy as jnp
import numpy as np
from jax.sharding import NamedSharding
from jax.sharding import PartitionSpec as P

F32 = jnp.float32
GDN_CHUNK = 64
NEG = -1e30


# ---------------------------------------------------------------------------------------------------------------
# GatedDeltaNet
# ---------------------------------------------------------------------------------------------------------------


def gdn_scan(q, k, v, g, beta, S):
    """Reference per-token recurrence (baselines/attention/qwen3_5.py::gdn_step). q (scaled), k: [T, H, dk]; v: [T, H, dv];
    g, beta: [T, H]; S: [H, dk, dv] f32. Returns out [T, H, dv], S."""

    def step(S, inp):
        k_i, v_i, q_i, b_i, g_i = inp
        S = S * jnp.exp(g_i)[:, None, None]
        pred = jnp.einsum("hkv,hk->hv", S, k_i)
        S = S + jnp.einsum("hk,hv->hkv", k_i, b_i[:, None] * (v_i - pred))
        return S, jnp.einsum("hkv,hk->hv", S, q_i)

    S, out = jax.lax.scan(step, S, (k, v, q, beta, g))
    return out, S


def gdn_chunked(q, k, v, g, beta, S, C=GDN_CHUNK):
    """Chunked gated delta rule, same result as gdn_scan (T multiple of C). Within a chunk: UT transform
    (I + strict_lower(beta k k^T * decay))^-1; across chunks: a scan over T / C steps."""
    T, H, dk = k.shape
    n = T // C
    rs = lambda x: x.reshape(n, C, H, -1).transpose(0, 2, 1, 3)  # noqa: E731  [n, H, C, d]
    q, k, v = rs(q), rs(k), rs(v)
    g = g.reshape(n, C, H).transpose(0, 2, 1)  # [n, H, C]
    beta = beta.reshape(n, C, H).transpose(0, 2, 1)
    gc = jnp.cumsum(g, -1)
    lower = jnp.tril(jnp.ones((C, C), bool))
    strict = jnp.tril(jnp.ones((C, C), bool), -1)
    diff = gc[..., :, None] - gc[..., None, :]
    decay = jnp.where(lower, jnp.exp(jnp.where(lower, diff, 0.0)), 0.0)  # [n, H, C, C]
    kb, vb = k * beta[..., None], v * beta[..., None]
    A = jnp.where(strict, jnp.einsum("nhik,nhjk->nhij", kb, k) * decay, 0.0)
    eye = jnp.eye(C, dtype=F32)
    Tm = jax.scipy.linalg.solve_triangular(eye + A, jnp.broadcast_to(eye, A.shape), lower=True)
    val = Tm @ vb  # [n, H, C, dv]
    kcd = Tm @ (kb * jnp.exp(gc)[..., None])  # [n, H, C, dk]
    qk = jnp.where(lower, jnp.einsum("nhik,nhjk->nhij", q, k) * decay, 0.0)

    def step(S, inp):
        q_i, k_i, val_i, kcd_i, qk_i, gc_i = inp
        v_new = val_i - kcd_i @ S
        out = (q_i * jnp.exp(gc_i)[..., None]) @ S + qk_i @ v_new
        last = gc_i[:, -1]
        S = S * jnp.exp(last)[:, None, None] + jnp.einsum(
            "hck,hcv->hkv", k_i * jnp.exp(last[:, None] - gc_i)[..., None], v_new
        )
        return S, out

    S, out = jax.lax.scan(step, S, (q, k, val, kcd, qk, gc))
    return out.transpose(0, 2, 1, 3).reshape(T, H, -1), S


def linear_attention(cfg, x, w, state):
    """baselines/attention/qwen3_5.py::linear_attention_layer without the batch axis, chunked when T % 64 == 0. x [T, D]."""
    from baselines.attention.qwen3_5 import rms_norm_gated, rms_norm_gemma

    T = x.shape[0]
    eps = cfg["rms_norm_eps"]
    nk, nv = cfg["linear_num_key_heads"], cfg["linear_num_value_heads"]
    dk, dv = cfg["linear_key_head_dim"], cfg["linear_value_head_dim"]
    K = cfg["linear_conv_kernel_dim"]
    S, conv_state = state
    xn = rms_norm_gemma(x, w["input_layernorm"], eps)
    beta = jax.nn.sigmoid(jnp.einsum("td,vd->tv", xn, w["in_proj_b"], preferred_element_type=F32))
    g = -jnp.exp(w["A_log"].astype(F32)) * jax.nn.softplus(
        jnp.einsum("td,vd->tv", xn, w["in_proj_a"], preferred_element_type=F32) + w["dt_bias"].astype(F32)
    )
    qkv = jnp.einsum("td,cd->tc", xn, w["in_proj_qkv"], preferred_element_type=x.dtype)
    padded = jnp.concatenate([conv_state, qkv], axis=0)  # [K-1+T, conv_dim]
    conv = sum(w["conv1d"][i][None, :] * padded[i : i + T, :] for i in range(K))
    conv = jax.nn.silu(conv)
    new_conv = padded[-(K - 1) :, :]
    q, k, v = jnp.split(conv, [nk * dk, 2 * nk * dk], axis=-1)
    r = nv // nk
    q = jnp.repeat(q.reshape(T, nk, dk).astype(F32), r, axis=1)
    k = jnp.repeat(k.reshape(T, nk, dk).astype(F32), r, axis=1)
    v = v.reshape(T, nv, dv).astype(F32)
    l2 = lambda t: t * jax.lax.rsqrt(jnp.sum(t**2, -1, keepdims=True) + 1e-6)  # noqa: E731
    q, k = l2(q) / (dk**0.5), l2(k)
    out, S = (gdn_chunked if T % GDN_CHUNK == 0 else gdn_scan)(q, k, v, g, beta, S)
    z = jnp.einsum("td,vd->tv", xn, w["in_proj_z"], preferred_element_type=x.dtype).reshape(T, nv, dv)
    y = rms_norm_gated(out.astype(x.dtype)[None], w["linear_attn_norm"], z[None], eps)[0]
    o = jnp.einsum("th,oh->to", y.reshape(T, nv * dv), w["out_proj"], preferred_element_type=x.dtype)
    return x + o, (S, new_conv)


def mlp(cfg, x, w):
    from baselines.attention.qwen3_5 import mlp as q35_mlp

    return q35_mlp(cfg, x[None], w)[0]


# ---------------------------------------------------------------------------------------------------------------
# Full attention
# ---------------------------------------------------------------------------------------------------------------


def rope(x, pos, inv_freq, scaling, rotary_dim):
    """Partial rotate-half RoPE on the first rotary_dim channels; x [T, N, H]. cos/sin scaled by `scaling` (YaRN)."""
    T = x.shape[0]
    p = (pos + jnp.arange(T)).astype(F32)
    ang = jnp.einsum("t,h->th", p, inv_freq, precision=jax.lax.Precision.HIGHEST)
    sin = (jnp.sin(ang) * scaling).astype(x.dtype)[:, None, :]
    cos = (jnp.cos(ang) * scaling).astype(x.dtype)[:, None, :]
    xr, xp = x[..., :rotary_dim], x[..., rotary_dim:]
    x1, x2 = xr[..., : rotary_dim // 2], xr[..., rotary_dim // 2 :]
    return jnp.concatenate([x1 * cos - x2 * sin, x2 * cos + x1 * sin, xp], axis=-1)


def block_attention(q, kc, vc, pos, block, region_ids=None, n_regions=0):
    """Causal attention of q [T, N, H] (query i at position pos + i) over the cache kc/vc [S, Kh, H] (S a multiple of
    block), online softmax over the blocks up to pos + T. GQA: query head n uses kv head n // (N // Kh).
    region_ids [S] int (with n_regions): also returns the softmax mass per region [N, T, R]."""
    T, N, H = q.shape
    Kh = kc.shape[1]
    G = N // Kh
    qg = q.reshape(T, Kh, G, H).astype(F32) / jnp.sqrt(F32(H))
    nb = (pos + T + block - 1) // block
    qpos = pos + jnp.arange(T)
    track = region_ids is not None

    def body(b, carry):
        m, l, acc, reg = carry
        kb = jax.lax.dynamic_slice_in_dim(kc, b * block, block, 0).astype(F32)
        vb = jax.lax.dynamic_slice_in_dim(vc, b * block, block, 0).astype(F32)
        s = jnp.einsum("tkgh,skh->kgts", qg, kb)
        ok = (b * block + jnp.arange(block))[None, :] <= qpos[:, None]  # [T, block]
        s = jnp.where(ok, s, NEG)
        m_new = jnp.maximum(m, s.max(-1))
        a = jnp.exp(m - m_new)
        p = jnp.where(ok, jnp.exp(s - m_new[..., None]), 0.0)
        l = l * a + p.sum(-1)
        acc = acc * a[..., None] + jnp.einsum("kgts,skh->kgth", p, vb)
        if track:
            rid = jax.lax.dynamic_slice_in_dim(region_ids, b * block, block, 0)
            reg = reg * a[..., None] + jnp.einsum(
                "kgts,sr->kgtr", p, jax.nn.one_hot(rid, n_regions, dtype=F32)
            )
        return m_new, l, acc, reg

    init = (
        jnp.full((Kh, G, T), NEG, F32),
        jnp.zeros((Kh, G, T), F32),
        jnp.zeros((Kh, G, T, H), F32),
        jnp.zeros((Kh, G, T, max(n_regions, 1)), F32),
    )
    m, l, acc, reg = jax.lax.fori_loop(0, nb, body, init)
    out = (acc / l[..., None]).reshape(N, T, H).transpose(1, 0, 2)
    return out, (reg / l[..., None]).reshape(N, T, -1) if track else None


def full_attention(cfg, x, w, kv, pos, rp, block, axis, region_ids=None, n_regions=0):
    """One full-attention layer on this device's KV heads. kv: (k [S, Kl, H], v) local; x [T, D] replicated.
    The o_proj partial sums are psum'd over `axis`."""
    from baselines.attention.qwen3_5 import rms_norm_gemma

    eps = cfg["rms_norm_eps"]
    N, Kh = cfg["num_attention_heads"], cfg["num_key_value_heads"]
    Kl = kv[0].shape[1]
    G = N // Kh
    dev = jax.lax.axis_index(axis) if axis else 0
    h0 = dev * Kl  # first local kv head
    sl = lambda a, start, size: jax.lax.dynamic_slice_in_dim(a, start, size, 0)  # noqa: E731
    xn = rms_norm_gemma(x, w["input_layernorm"], eps)
    q = jnp.einsum("td,nhd->tnh", xn, sl(w["q_proj"], h0 * G, Kl * G), preferred_element_type=x.dtype)
    gate = jnp.einsum("td,nhd->tnh", xn, sl(w["q_gate_proj"], h0 * G, Kl * G), preferred_element_type=x.dtype)
    k = jnp.einsum("td,khd->tkh", xn, sl(w["k_proj"], h0, Kl), preferred_element_type=x.dtype)
    v = jnp.einsum("td,khd->tkh", xn, sl(w["v_proj"], h0, Kl), preferred_element_type=x.dtype)
    q = rms_norm_gemma(q, w["q_norm"], eps)
    k = rms_norm_gemma(k, w["k_norm"], eps)
    inv_freq, scaling = rp
    q = rope(q, pos, inv_freq, scaling, cfg["rotary_dim"])
    k = rope(k, pos, inv_freq, scaling, cfg["rotary_dim"])
    kc = jax.lax.dynamic_update_slice_in_dim(kv[0], k.astype(kv[0].dtype), pos, 0)
    vc = jax.lax.dynamic_update_slice_in_dim(kv[1], v.astype(kv[1].dtype), pos, 0)
    out, reg = block_attention(q, kc, vc, pos, block, region_ids, n_regions)
    y = out.astype(x.dtype) * jax.nn.sigmoid(gate)
    o = jnp.einsum(
        "tnh,dnh->td",
        y,
        jax.lax.dynamic_slice_in_dim(w["o_proj"], h0 * G, Kl * G, 1),
        preferred_element_type=F32,
    )
    if axis:
        o = jax.lax.psum(o, axis)
    return x + o.astype(x.dtype), (kc, vc), reg


# ---------------------------------------------------------------------------------------------------------------
# Model step
# ---------------------------------------------------------------------------------------------------------------


def rope_params(cfg, yarn):
    """(inv_freq [rotary_dim/2], cos/sin scaling): plain, or YaRN factor 4 over 262,144 (model card)."""
    from retrieval_layer.network.qwen3 import compute_yarn_rope

    d, theta = cfg["rotary_dim"], cfg["rope_theta"]
    if not yarn:  # numpy, not jax arrays: shard_map cannot close over arrays sharded on an Explicit mesh
        return (1.0 / (theta ** (np.arange(0, d, 2, dtype=np.float64) / d))).astype(np.float32), 1.0
    inv, sc = compute_yarn_rope(theta, d, 4.0, 262144)
    return np.asarray(inv, np.float32), sc


def step(cfg, weights, cache, ids, pos, rp, block, axis, region_ids=None, n_regions=0, dtype=jnp.bfloat16):
    """Forward of ids [T] at positions pos.. through every layer, updating cache. Returns (cache, logits [T, V],
    regions [L_full, N_local, T, R] or None)."""
    h = weights["embed_tokens"][ids].astype(dtype)
    new, regs = [], []
    for i, lt in enumerate(cfg["layer_types"]):
        w = {k[len(p) :]: v for k, v in weights.items() if k.startswith(p := f"layers.{i}.")}
        if lt == "linear_attention":
            h, c = linear_attention(cfg, h, w, cache[i])
        else:
            h, c, reg = full_attention(cfg, h, w, cache[i], pos, rp, block, axis, region_ids, n_regions)
            if reg is not None:
                regs.append(reg)
        new.append(c)
        h = mlp(cfg, h, w)
    from baselines.attention.qwen3_5 import rms_norm_gemma

    h = rms_norm_gemma(h, weights["norm"], cfg["rms_norm_eps"])
    logits = jnp.einsum("td,vd->tv", h, weights["embed_tokens"], preferred_element_type=F32)
    return new, logits, (jnp.stack(regs) if regs else None)


class Long:
    """Qwen3.5 on a ('model',) mesh over all devices: replicated weights, KV heads sharded. Methods are jitted per
    (T, cache size, rope, tracing)."""

    def __init__(
        self,
        model_id="Qwen/Qwen3.5-4B",
        block=2048,
        weights=None,
        cfg=None,
        tokenizer=None,
        dtype=jnp.bfloat16,
    ):
        if weights is None:
            from baselines.attention import qwen3_5 as q35

            m = q35.load(model_id)
            weights, cfg, tokenizer = m.weights, m.cfg, m.tokenizer
        self.cfg, self.tokenizer, self.block, self.dtype = (
            cfg,
            tokenizer,
            block,
            dtype,
        )  # dtype: activations, caches
        n = jax.device_count()
        Kh = cfg["num_key_value_heads"]
        self.n_model = n if Kh % n == 0 else 1
        # ('data' = 1, 'model' = n), Explicit like the rest of the repo: retrieval_layer.network.generation.sample_token and friends name 'data'
        from jax.sharding import AxisType

        self.mesh = jax.make_mesh(
            (1, self.n_model),
            ("data", "model"),
            axis_types=(AxisType.Explicit,) * 2,
            devices=jax.devices()[: self.n_model],
        )
        rep = NamedSharding(self.mesh, P())
        self.weights = {k: jax.device_put(v, rep) for k, v in weights.items()}
        self.rp = {False: rope_params(cfg, False), True: rope_params(cfg, True)}
        self._fns = {}

    def init_cache(self, S):
        assert S % self.block == 0
        cfg = self.cfg
        Kh, Hd = cfg["num_key_value_heads"], cfg["head_dim"]
        nv, dk, dv = cfg["linear_num_value_heads"], cfg["linear_key_head_dim"], cfg["linear_value_head_dim"]
        conv_dim = cfg["linear_num_key_heads"] * dk * 2 + nv * dv
        K = cfg["linear_conv_kernel_dim"]
        kv_sh = NamedSharding(self.mesh, P(None, "model", None))
        rep = NamedSharding(self.mesh, P())
        cache = []
        for lt in cfg["layer_types"]:
            if lt == "linear_attention":
                cache.append(
                    (
                        jax.device_put(jnp.zeros((nv, dk, dv), F32), rep),
                        jax.device_put(jnp.zeros((K - 1, conv_dim), self.dtype), rep),
                    )
                )
            else:
                z = jax.device_put(jnp.zeros((S, Kh, Hd), self.dtype), kv_sh)
                cache.append((z, jax.device_put(jnp.zeros((S, Kh, Hd), self.dtype), kv_sh)))
        return cache

    def _specs(self):
        cs = [
            (P(), P()) if lt == "linear_attention" else (P(None, "model", None), P(None, "model", None))
            for lt in self.cfg["layer_types"]
        ]
        return cs

    def fn(self, yarn, n_regions=0):
        key = (yarn, n_regions)
        if key in self._fns:
            return self._fns[key]
        cfg, block = self.cfg, self.block
        cs = self._specs()
        rp = self.rp[yarn]
        axis = "model"

        if n_regions:

            def body(weights, cache, ids, pos, rid):
                c, lg, rg = step(cfg, weights, cache, ids, pos, rp, block, axis, rid, n_regions, self.dtype)
                return c, lg, rg

            in_specs = (P(), cs, P(), P(), P())
            out_specs = (cs, P(), P(None, "model", None, None))
        else:

            def body(weights, cache, ids, pos):
                c, lg, _ = step(cfg, weights, cache, ids, pos, rp, block, axis, dtype=self.dtype)
                return c, lg

            in_specs = (P(), cs, P(), P())
            out_specs = (cs, P())
        sm = jax.shard_map(body, mesh=self.mesh, in_specs=in_specs, out_specs=out_specs, check_vma=False)
        f = jax.jit(sm, donate_argnums=(1,))
        self._fns[key] = f
        return f

    def run(self, cache, ids, pos, yarn, region_ids=None, n_regions=0):
        """ids: np int array [T]. Returns (cache, logits [T, V]) or (cache, logits, regions [L_full, N, T, R])."""
        ids = ids.astype(jnp.int32) if isinstance(ids, jax.Array) else jnp.asarray(np.asarray(ids, np.int32))
        pos = jnp.int32(pos)
        if n_regions:
            return self.fn(yarn, n_regions)(self.weights, cache, ids, pos, region_ids)
        return self.fn(yarn)(self.weights, cache, ids, pos)
