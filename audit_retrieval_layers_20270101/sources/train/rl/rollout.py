"""JAX prefill and decoding for ReLay RL.

Each rollout records the retrieved slots and the sampling support so the
trainer can replay those decisions while differentiating the objective.
"""

from __future__ import annotations

from functools import partial

import jax
import jax.numpy as jnp
import numpy as np
from jax.sharding import PartitionSpec as P

import retrieval_layer.attention.search as ro


def filtered_logits(logits, temperature, top_k, top_p):
    """Scaled logits and vocabulary indices on the sampler's top-k/top-p support."""
    vals, idx = jax.lax.top_k(logits, top_k)
    scaled = vals / temperature
    probs = jax.nn.softmax(scaled, axis=-1)
    cum = jnp.cumsum(probs, axis=-1)
    return jnp.where(cum - probs > top_p, -jnp.inf, scaled), idx


def sample_fast(logits, key, temperature, top_k, top_p, *, return_support=False):
    """Same distribution as retrieval_layer.network.generation.sample_token (top-k, then top-p over temperature softmax), but
    sorts only the top_k candidates instead of the whole 152k vocabulary."""
    logits = jax.sharding.reshard(logits, P("data", None))
    if temperature == 0.0:
        return jnp.argmax(logits, axis=-1, keepdims=True)
    scaled, idx = filtered_logits(logits, temperature, top_k, top_p)
    choice = jax.random.categorical(key, scaled, axis=-1)
    rows = jax.sharding.reshard(jnp.arange(idx.shape[0]), P("data"))[:, None]
    token = idx.at[rows, choice[..., None]].get(out_sharding=P("data", None))
    if return_support:
        return token, jnp.where(jnp.isfinite(scaled), idx, -1)
    return token


def token_logprob(logits, tok):
    rows = jax.sharding.reshard(jnp.arange(logits.shape[0]), P("data"))[:, None]
    chosen = logits.at[rows, tok].get(out_sharding=P("data", None))[:, 0]
    return chosen - jax.nn.logsumexp(logits, axis=-1)


@partial(
    jax.jit,
    static_argnames=(
        "forward",
        "init_kv",
        "max_seq_len",
        "G",
        "temperature",
        "top_k",
        "top_p",
        "record_support",
    ),
)
def prefill_many(
    forward,
    init_kv,
    params,
    prompt,
    prompt_mask,
    key,
    *,
    max_seq_len,
    G,
    temperature,
    top_k,
    top_p,
    record_support=False,
):
    """Prefill Q prompts once, tile each KV cache G times (contiguous groups), sample G first tokens each.
    Returns (kv, token [QG,1], lp0 [QG], pad_mask [QG,S], prompt top-k idx [Q,Nq,T,K])."""
    Q, T = prompt.shape
    kv = init_kv(Q, max_seq_len)
    pm = jnp.concatenate([prompt_mask, jnp.zeros((Q, max_seq_len - T), prompt_mask.dtype)], axis=1)
    out = forward(prompt, params, kv=kv, pos=0, pad_mask=pm, collect_aux=True)
    pre_idx = out.aux["retrieval_top_k_indices"][0]  # [Q,Nq,T,K]
    logits = out.logits[:, -1, :]
    kv = [jnp.repeat(layer, G, axis=1, out_sharding=P(None, "data", None, "model", None)) for layer in out.kv]
    logits_g = jnp.repeat(logits, G, axis=0, out_sharding=P("data", None))
    sampled = sample_fast(logits_g, key, temperature, top_k, top_p, return_support=record_support)
    token = (sampled[0] if record_support else sampled).astype(prompt.dtype)
    lp0 = token_logprob(logits_g, token)
    pm_g = jnp.repeat(pm, G, axis=0, out_sharding=P("data", None))
    result = kv, token, lp0, pm_g, pre_idx
    return (*result, sampled[1]) if record_support else result


@partial(
    jax.jit,
    donate_argnums=(3,),
    static_argnames=(
        "forward",
        "max_new",
        "temperature",
        "top_k",
        "top_p",
        "eos_ids",
        "nq",
        "retrieval_top_k",
    ),
)
def _decode_rec_with_cache(
    forward,
    params,
    T,
    kv,
    token,
    pad_mask,
    key,
    step_limit,
    *,
    max_new,
    temperature,
    top_k,
    top_p,
    eos_ids,
    nq,
    retrieval_top_k,
    first_support=None,
):
    QG = token.shape[0]
    eos = jnp.asarray(eos_ids, dtype=token.dtype)
    r2 = P("data", None)
    gen = jnp.zeros((QG, max_new), token.dtype, out_sharding=r2).at[:, 0].set(token[:, 0], out_sharding=r2)
    done0 = jnp.isin(token[:, 0], eos)
    lengths0 = jnp.ones((QG,), dtype=jnp.int32, out_sharding=P("data"))
    Nq, K = nq, retrieval_top_k
    idxb = jnp.zeros((QG, max_new, Nq, K), jnp.int32, out_sharding=P("data", None, None, None))

    support_spec = P("data", None, None)
    support = None
    if first_support is not None:
        support = jnp.zeros((QG, max_new, top_k), dtype=jnp.int32, out_sharding=support_spec)
        support = support.at[:, 0].set(first_support, out_sharding=support_spec)

    def cond(s):
        i, _, _, _, _, done, _, _, _, _ = s
        return (i < max_new - 1) & (i < step_limit) & (~jnp.all(done))

    def body(s):
        i, kv, cur, key, gen, done, lengths, mask, idxb, support = s
        pos = T + i
        mask = mask.at[:, pos].set(True, out_sharding=r2)
        key, sub = jax.random.split(key)
        step_params = params
        out = forward(cur, step_params, kv=kv, pos=pos, pad_mask=mask, collect_aux=True)
        step_idx = out.aux["retrieval_top_k_indices"][0][:, :, 0, :]  # [QG,Nq,K]
        idxb = idxb.at[:, i].set(step_idx, out_sharding=P("data", None, None, None))
        sampled = sample_fast(
            out.logits[:, 0, :],
            sub,
            temperature,
            top_k,
            top_p,
            return_support=support is not None,
        )
        if support is not None:
            tok, ids = sampled
            support = support.at[:, i + 1].set(ids, out_sharding=support_spec)
        else:
            tok = sampled
        tok = tok.astype(cur.dtype)
        live = ~done
        gen = gen.at[:, i + 1].set(jnp.where(live, tok[:, 0], 0), out_sharding=r2)
        lengths = lengths + live.astype(jnp.int32)
        done = done | jnp.isin(tok[:, 0], eos)
        return i + 1, out.kv, tok, key, gen, done, lengths, mask, idxb, support

    init = (jnp.int32(0), kv, token, key, gen, done0, lengths0, pad_mask, idxb, support)
    i, final_cache, _, _, gen, done, lengths, _, idxb, support = jax.lax.while_loop(cond, body, init)
    result = gen, lengths, done, idxb, i
    if first_support is not None:
        result = (*result, support)
    return result, final_cache


def decode_rec(
    forward,
    params,
    T,
    kv,
    token,
    pad_mask,
    key,
    step_limit,
    *,
    max_new,
    temperature,
    top_k,
    top_p,
    eos_ids,
    nq,
    retrieval_top_k,
    first_support=None,
):
    """Decode using an owned KV cache and record the slot IDs of every fed token."""
    statics = dict(
        max_new=max_new,
        temperature=temperature,
        top_k=top_k,
        top_p=top_p,
        eos_ids=eos_ids,
        nq=nq,
        retrieval_top_k=retrieval_top_k,
    )
    if not (isinstance(kv, list) and kv and all(isinstance(x, jax.Array) for x in kv)):
        # Absent or non-array caches keep the original call path unchanged.
        result, _ = _decode_rec_with_cache(
            forward,
            params,
            T,
            kv,
            token,
            pad_mask,
            key,
            step_limit,
            first_support=first_support,
            **statics,
        )
        return result
    compiled, formats, others = _decode_compiled(
        forward, params, T, kv, token, pad_mask, key, step_limit, first_support, statics
    )
    # The executable is keyed on the full format (device order, sharding incl. mesh shape, layout) of every
    # argument, so a cache hit has exactly the argument formats it was compiled for. Re-check the one thing the
    # relayout below depends on, before any cache layer is consumed. (Do not compare non-cache arguments with
    # compiled.input_formats: JAX reports Format(None, None) for eliminated unused parameters and accepts
    # uncommitted inputs, so strict equality would reject valid calls.)
    if others != _formats((params, T, token, pad_mask, key, step_limit, first_support)) or not all(
        x.sharding == f.sharding for x, f in zip(kv, formats)
    ):
        raise RuntimeError("Decode argument formats changed under a cached executable")
    placed = []
    for i, (layer, fmt) in enumerate(zip(kv, formats)):
        if layer.format != fmt:
            layer = jax.device_put(layer, fmt, donate=True)
            jax.block_until_ready(layer)
        placed.append(layer)
        kv[i] = None
    result, _ = compiled(params, T, placed, token, pad_mask, key, step_limit, first_support)
    return result


_DECODE_CACHE = {}


def _formats(tree):
    """Hashable full description of every leaf: shape, dtype, weak type, device order, spec, memory kind, layout."""
    out = []
    for x in jax.tree.leaves(tree):
        if isinstance(x, jax.Array):
            sh = x.sharding
            devices = tuple(d.id for d in getattr(sh, "_device_assignment", ()) or ())
            out.append(
                (
                    "array",
                    tuple(x.shape),
                    str(x.dtype),
                    bool(getattr(x, "weak_type", False)),
                    bool(getattr(x, "_committed", True)),
                    devices,
                    repr(sh),
                    getattr(sh, "memory_kind", None),
                    repr(x.format.layout) if hasattr(x, "format") else "no-layout",
                )
            )
        else:
            a = np.asarray(x)
            out.append(("host", type(x).__name__, tuple(a.shape), str(a.dtype)))
    return tuple(out)


def _decode_compiled(forward, params, T, kv, token, pad_mask, key, step_limit, first_support, statics):
    """Compile the unchanged decode function with XLA-chosen (AUTO) layouts for the donated cache only."""
    from jax.experimental.layout import Format, Layout

    others = (params, T, token, pad_mask, key, step_limit, first_support)
    cache_key = (
        forward,
        tuple(sorted(statics.items())),
        jax.tree.structure((params, kv, first_support)),
        _formats(others),
        tuple((tuple(x.shape), str(x.dtype)) + _formats([x])[0][4:8] for x in kv),
    )
    if cache_key not in _DECODE_CACHE:

        def positional(params, T, kv, token, pad_mask, key, step_limit, first_support):
            return _decode_rec_with_cache.__wrapped__(
                forward,
                params,
                T,
                kv,
                token,
                pad_mask,
                key,
                step_limit,
                first_support=first_support,
                **statics,
            )

        auto = Format(Layout.AUTO)
        fn = jax.jit(
            positional,
            donate_argnums=(2,),
            in_shardings=(None, None, auto, None, None, None, None, None),
            out_shardings=(None, auto),
        )
        abstract_kv = [jax.ShapeDtypeStruct(x.shape, x.dtype, sharding=x.sharding) for x in kv]
        compiled = fn.lower(params, T, abstract_kv, token, pad_mask, key, step_limit, first_support).compile()
        args, _ = compiled.input_formats
        if len(args) != 8 or len(args[2]) != len(kv):
            raise RuntimeError("Unexpected decode argument formats")
        _DECODE_CACHE[cache_key] = (compiled, list(args[2]), _formats(others))
    return _DECODE_CACHE[cache_key]


# The optional exact search selects candidates per segment for one-token decode.
# All other reads fall back to the original sharded implementation.
_orig = ro._replicated_top_k


def _two_stage(sc, k, seg):
    """sc [B,N,1,M] -> exact top-k (values, indices) along the last axis via per-segment top-k."""
    B, N, T, M = sc.shape
    pad = (-M) % seg
    if pad:
        sc = jnp.pad(sc, ((0, 0), (0, 0), (0, 0), (0, pad)), constant_values=-jnp.inf)
    nseg = sc.shape[-1] // seg
    sc5 = sc.reshape(B, N, T, nseg, seg)
    # Run the per-segment top-k one retrieval head at a time. Each row's top-k is independent
    # of every other row, so values/indices are identical; XLA's sort scratch (keys + s32 iota + sorted copies,
    # ~13.6 GiB/device at Q32/G16 for all heads at once) shrinks by a factor of N. The heads are unrolled (no
    # lax.map: a nested while loop inside the decode loop made XLA copy the whole KV carry) and chained with
    # identity optimization barriers so each sort starts after the previous one and reuses its scratch.
    outs, prev = [], None
    for n in range(N):
        part = sc5[:, n]
        if prev is not None:
            prev, part = jax.lax.optimization_barrier((prev, part))
            outs[-1] = prev
        prev = jax.lax.top_k(part, k)  # [B,T,nseg,k] x2
        outs.append(prev)
    v1 = jnp.stack([o[0] for o in outs], axis=1)  # [B,N,T,nseg,k]
    i1 = jnp.stack([o[1] for o in outs], axis=1)
    i1 = i1 + (jnp.arange(nseg, dtype=i1.dtype) * seg)[:, None]
    v2, p = jax.lax.top_k(v1.reshape(B, N, T, nseg * k), k)
    return v2, jnp.take_along_axis(i1.reshape(B, N, T, nseg * k), p, axis=-1)


def _decode_lookup(segment):
    def fast(
        query,
        retrieval_k,
        retrieval_v,
        top_k,
        retrieval_mask,
        chunk_size,
        D,
        Dv,
        B,
        N,
        T,
        use_mesh,
        return_all_scores=False,
        temp=1.0,
    ):
        if T != 1 or return_all_scores:
            return _orig(
                query,
                retrieval_k,
                retrieval_v,
                top_k,
                retrieval_mask,
                chunk_size,
                D,
                Dv,
                B,
                N,
                T,
                use_mesh,
                return_all_scores=return_all_scores,
                temp=temp,
            )

        def score_topk(q, mk, mm):
            sc = jnp.einsum(
                "bntd,md->bntm", q, mk, preferred_element_type=q.dtype
            )  # same bf16 dot as the scan
            if mm is not None:
                sc = jnp.where(
                    jnp.reshape(mm, (1, 1, 1, -1)),
                    sc,
                    jnp.asarray(jnp.finfo(jnp.bfloat16).min, sc.dtype),
                )
            return _two_stage(sc, top_k, segment)

        if use_mesh:
            spec = P("data", "model", None, None)
            vals, idx = jax.sharding.auto_axes(score_topk, out_sharding=(spec, spec))(
                query, retrieval_k, retrieval_mask
            )
        else:
            vals, idx = score_topk(query, retrieval_k, retrieval_mask)
        logits = vals.astype(jnp.float32) / jnp.sqrt(
            jnp.array(D, dtype=jnp.float32)
        )  # as in the scan: scale after the dot
        top_k_scores = ro.retrieval_weight_from_logits(logits, temp).astype(query.dtype)
        if use_mesh:
            top_k_values = retrieval_v.at[idx].get(out_sharding=P("data", "model", None, None, None))
        else:
            top_k_values = retrieval_v[idx]
        return top_k_scores, top_k_values, idx, None

    return fast


def install_decode_lookup(segment=1024):
    ro._replicated_top_k = _decode_lookup(segment)
    return ro._replicated_top_k
