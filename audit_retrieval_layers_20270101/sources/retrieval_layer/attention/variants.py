"""Training reads for the sparse versus dense and token versus chunk comparisons."""

import jax
import jax.numpy as jnp
from jax.sharding import PartitionSpec as P

from retrieval_layer.network.qwen3 import rms_norm
from retrieval_layer.attention.search import bank_top_k, retrieval_weight_from_logits
from utils.runtime.distributed import is_jax_mesh_active


def mean_pool_tokens(x, pad_mask, pool):
    """Masked mean over non-overlapping windows of `pool` tokens within each row.

    A row is one document chunk, so a window never mixes documents. A partial window averages its valid tokens;
    a window with no valid token is zero and masked out.

    Args:
        x: (batch, seq_len, channels), seq_len divisible by pool
        pad_mask: (batch, seq_len), nonzero = valid
        pool: int > 1

    Returns:
        (batch, seq_len // pool, channels), (batch, seq_len // pool) mask with pad_mask's dtype
    """
    B, S, H = x.shape
    if S % pool:
        raise ValueError(f"embed_pool_size {pool} does not divide the chunk length {S}")
    m = (pad_mask != 0).astype(jnp.float32).reshape(B, S // pool, pool)
    total = (x.astype(jnp.float32).reshape(B, S // pool, pool, H) * m[..., None]).sum(axis=2)
    count = m.sum(axis=2)
    pooled = total / jnp.maximum(count, 1.0)[..., None]
    return pooled.astype(x.dtype), (count > 0).astype(pad_mask.dtype)


def _retrieval_lookup_pool_search(q, w, cfg, collect_aux=False):
    """Pick pooled keys, then attend to all valid tokens in the selected chunks."""
    from retrieval_layer.attention.layer import _fused_topk_logits, _fused_value_read, _retrieval_temperature

    pool, K = int(cfg["retrieval_pool_search"]), int(cfg["retrieval_top_k"])
    if K % pool:
        raise ValueError(f"retrieval_pool_search {pool} does not divide retrieval_top_k {K}")
    if not cfg.get("retrieval_gather_topk_grad", False):
        raise NotImplementedError("retrieval_pool_search needs retrieval_gather_topk_grad")
    if collect_aux and not cfg.get("retrieval_fused_access_loss", False):
        raise NotImplementedError("retrieval_pool_search needs retrieval_fused_access_loss")
    if "retrieval_k_pool" not in w:
        raise ValueError("PT256 needs a pooled index over raw training keys")
    if cfg.get("per_query_isolation", False) or w["retrieval_k"].ndim != 2:
        raise NotImplementedError("retrieval_pool_search: no per_query_isolation or GQA bank")
    if K > w["retrieval_k"].shape[0]:
        raise ValueError("Chunk budget exceeds the number of available chunks")
    B, T, N, H = q.shape
    temp = _retrieval_temperature(cfg)
    retrieval_k_normed = rms_norm(w["retrieval_k"], w["retrieval_k_norm"], cfg["rms_norm_eps"])
    pool_k_normed = rms_norm(w["retrieval_k_pool"], w["retrieval_k_norm"], cfg["rms_norm_eps"])
    qs, ks = jax.lax.stop_gradient(q), jax.lax.stop_gradient(pool_k_normed)
    gm = w["retrieval_pool_mask"].reshape(1, 1, 1, -1)
    if is_jax_mesh_active():
        gm = jax.sharding.reshard(gm, P(None, None, None, None))

    def select(q_blk):  # [B,t,N,H]
        raw = jnp.einsum(
            "btnh,gh->bntg",
            q_blk,
            ks,
            preferred_element_type=q.dtype,
            out_sharding=P("data", "model", None, None),
        )
        raw = jnp.where(gm != 0, raw, jnp.asarray(-1e9, raw.dtype))
        return bank_top_k(raw, K // pool, cfg)[1]  # [B,N,t,K//pool]

    tc = int(cfg.get("retrieval_topk_t_chunk", 128) or 0)
    if tc <= 0 or T <= tc:
        groups = select(qs)
    else:
        nb = -(-T // tc)
        qp = jnp.pad(qs, ((0, 0), (0, nb * tc - T), (0, 0), (0, 0)))
        ib = jax.lax.map(select, jnp.moveaxis(qp.reshape(B, nb, tc, N, H), 1, 0))
        groups = jnp.moveaxis(ib, 0, 2).reshape(B, N, nb * tc, K // pool)[:, :, :T, :]
    groups = jax.lax.stop_gradient(groups)
    top_k_indices = (groups[..., None] * pool + jnp.arange(pool, dtype=groups.dtype)).reshape(B, N, T, K)
    kchunk = int(cfg["retrieval_pool_read_kchunk"])
    if kchunk <= 0 or K % kchunk:
        raise ValueError("Read block size must be a positive divisor of the token budget")
    top_k_logits = _fused_topk_logits(
        jnp.transpose(q, (0, 2, 1, 3)),
        top_k_indices,
        retrieval_k_normed,
        kchunk,
        P("data", "model", None, None, None),
    )
    retrieval_mask = w["retrieval_mask"]
    valid = (
        jnp.reshape(retrieval_mask, (-1,)).at[top_k_indices].get(out_sharding=P("data", "model", None, None))
    )
    top_k_logits = jnp.where(
        valid != 0, top_k_logits, -1e9
    )  # a partial chunk's padding never takes read weight
    aux_data = None
    if collect_aux:
        aux_data = {
            "retrieval_top_k_indices": top_k_indices,
            "retrieval_top_k_logits": top_k_logits,
            "retrieval_access_qk": (q, retrieval_k_normed),
            "retrieval_access_qk_pool": (q, pool_k_normed),
        }
    probs = retrieval_weight_from_logits(top_k_logits, temp, valid=valid != 0)
    read = _fused_value_read(
        top_k_indices, probs, w["retrieval_v"], kchunk, P("data", "model", None, None, None)
    )
    return probs, read, aux_data


def _retrieval_lookup_dense_chunked(q, w, cfg, temp, collect_aux):
    """Dense (no top-k) read for the 4B 10k ablation: every valid slot is read with its
    full-bank softmax weight, computed in blocks of `retrieval_topk_t_chunk` query tokens under
    jax.checkpoint, so neither the forward nor the backward stores a [B,N,T,M] tensor (each block's
    scores are recomputed in the backward). Shared [M] bank only (no per_query_isolation).

    Returns (sel_probs [B,N,T,K] or None, y [B,N,T,V], aux). sel_probs are the top-K slots' probabilities
    under FULL-bank normalization (diagnostic only; the read uses all slots), so read telemetry over
    them (entropy, effective slots, top-1) describes the dense distribution's top K, renormalized.
    `retrieval_dense_topk_retained_mass` is the dense mass those K slots hold. The access loss takes
    (q, normed keys) through retrieval_fused_access_loss, as in the sparse fused path."""
    if cfg.get("per_query_isolation", False):
        raise NotImplementedError("retrieval_dense_chunked does not support per_query_isolation")
    if cfg.get("retrieval_lookup_chunk_size") is not None:
        raise NotImplementedError("Chunked dense training requires a shared training bank")
    if collect_aux and not cfg.get("retrieval_fused_access_loss", False):
        raise ValueError(
            "retrieval_dense_chunked never builds the full score matrix: it needs "
            "retrieval_fused_access_loss for doc_access_loss"
        )
    keys = (
        w["retrieval_k"]
        if cfg.get("retrieval_k_prenormed", False)
        else rms_norm(w["retrieval_k"], w["retrieval_k_norm"], cfg["rms_norm_eps"])
    )
    B, T, N, H = q.shape
    M = keys.shape[0]
    K = min(int(cfg["retrieval_top_k"]), M)
    vals = w["retrieval_v"]
    if (
        is_jax_mesh_active()
    ):  # the training bank is small (16 q x 16 chunks x 256 = 65k slots): replicate it per block
        keys = jax.sharding.reshard(keys, P(None, None))
        vals = jax.sharding.reshard(vals, P(None, None))
    mm = None
    mask = w.get("retrieval_mask")
    if mask is not None:
        mm = jnp.reshape(mask, (1, 1, 1, -1)) != 0
        if is_jax_mesh_active():
            mm = jax.sharding.reshard(mm, P(None, None, None, None))
    scale = 1.0 / float(H) ** 0.5

    def block(q_blk):  # [B,t,N,H]
        s = (
            jnp.einsum(
                "btnh,mh->bntm",
                q_blk,
                keys,
                preferred_element_type=jnp.float32,
                out_sharding=P("data", "model", None, None),
            )
            * scale
        )  # f32 [B,N,t,M]
        if mm is not None:
            s = jnp.where(mm, s, -1e9)
        p = jax.nn.softmax(s / temp, axis=-1)
        if mm is not None:
            p = jnp.where(mm, p, 0.0)
        y = jnp.einsum(
            "bntm,mv->bntv",
            p.astype(vals.dtype),
            vals,
            preferred_element_type=jnp.float32,
            out_sharding=P("data", "model", None, None),
        ).astype(q.dtype)  # [B,N,t,V]
        if not collect_aux:
            return (y,)
        sg, pg = jax.lax.stop_gradient(s), jax.lax.stop_gradient(p)
        tl, idx = bank_top_k(sg, K, cfg)  # [B,N,t,K]
        sel = jnp.take_along_axis(pg, idx, axis=-1)
        return y, idx, tl, sel

    blk = jax.checkpoint(block)
    tc = int(cfg.get("retrieval_topk_t_chunk", 128) or 0)
    if tc <= 0 or T <= tc:
        out = blk(q)
    else:
        nb = -(-T // tc)
        qp = jnp.pad(q, ((0, 0), (0, nb * tc - T), (0, 0), (0, 0)))
        qb = jnp.moveaxis(qp.reshape(B, nb, tc, N, H), 1, 0)  # [nb,B,tc,N,H]
        ob = jax.lax.map(blk, qb)  # each [nb,B,N,tc,*]
        out = tuple(jnp.moveaxis(o, 0, 2).reshape(B, N, nb * tc, o.shape[-1])[:, :, :T, :] for o in ob)
    y = out[0]
    if not collect_aux:
        return None, y, None
    _, idx, tl, sel = out
    aux = {
        "retrieval_top_k_indices": idx,
        "retrieval_top_k_logits": tl,
        "retrieval_dense_topk_probs": sel,
        "retrieval_dense_topk_retained_mass": sel.sum(axis=-1).mean(),
    }
    if cfg.get("retrieval_fused_access_loss", False):
        aux["retrieval_access_qk"] = (q, keys)
    return sel, y, aux
