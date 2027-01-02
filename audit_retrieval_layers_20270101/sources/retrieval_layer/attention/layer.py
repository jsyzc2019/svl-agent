"""JAX retrieval reads and residual updates for training and native decoding."""

import os

import jax
import jax.numpy as jnp
from jax.sharding import PartitionSpec as P

from retrieval_layer.network.qwen3 import rms_norm
from utils.runtime.distributed import is_jax_mesh_active

from .search import CHUNK_SIZE, bank_top_k, retrieval_weight_from_logits, sharded_top_k_ip


def _retrieval_temperature(cfg):
    if cfg.get("per_query_isolation"):
        raise ValueError("per_query_isolation is unsupported: ReLay uses a shared document bank")
    temp = float(os.environ.get("RELAY_SOFTMAX_TEMP", cfg.get("retrieval_softmax_temp", 1.0)))
    return temp


def _skip_retrieval_scores_aux() -> bool:
    """Avoid materializing full-bank scores when only top-k indices and weights are needed."""
    return os.environ.get("RELAY_SKIP_SCORES_AUX", "0") == "1"


def _get_concrete_mesh(w):
    """Extract the concrete Mesh from retrieval_k's sharding, if available."""
    retrieval_k = w.get("retrieval_k")
    if retrieval_k is None:
        return None
    sharding = getattr(retrieval_k, "sharding", None)
    return getattr(sharding, "mesh", None)


def retrieval_lookup(q, w, cfg, collect_aux=False):
    retrieval_mask = w.get("retrieval_mask", None)
    if retrieval_mask is not None and getattr(retrieval_mask, "ndim", 1) != 1:
        raise NotImplementedError(
            "per-example [B, M] retrieval_mask is only supported by retrieval_lookup_chunked "
            "(set retrieval_lookup_chunk_size); this lookup variant assumes a shared [M] mask."
        )

    retrieval_k_normed = (
        w["retrieval_k"]
        if cfg.get("retrieval_k_prenormed", False)
        else rms_norm(w["retrieval_k"], w["retrieval_k_norm"], cfg["rms_norm_eps"])
    )
    concrete_mesh = _get_concrete_mesh(w)
    shard_axis = cfg.get("retrieval_shard_axis", "model")
    temp = _retrieval_temperature(cfg)

    # Use shard_map path when the bank is distributed across devices
    if concrete_mesh is not None and concrete_mesh.shape.get(shard_axis, 1) > 1:
        q_t = jnp.transpose(q, (0, 2, 1, 3))  # [B, N, T, H]
        top_k_scores, top_k_values, top_k_indices, _ = sharded_top_k_ip(
            q_t,
            retrieval_k_normed,
            w["retrieval_v"],
            cfg["retrieval_top_k"],
            retrieval_mask=retrieval_mask,
            chunk_size=CHUNK_SIZE,
            concrete_mesh=concrete_mesh,
            shard_axis=shard_axis,
            return_all_scores=False,
            temp=temp,
            cfg=cfg,
        )
        aux_data = None
        if collect_aux:
            aux_data = {
                "retrieval_top_k_indices": top_k_indices,
                "retrieval_top_k_logits": top_k_scores,
            }
        return top_k_scores, top_k_values, aux_data

    # Replicated / single-device: full score matrix (fine for small M)
    if cfg.get("retrieval_gather_topk_grad", False):
        return _retrieval_lookup_gather_topk(q, w, cfg, retrieval_k_normed, retrieval_mask, temp, collect_aux)
    else:
        logits = jnp.einsum(
            "btnh,mh->bntm",
            q,
            retrieval_k_normed,
            preferred_element_type=q.dtype,
            out_sharding=P("data", "model", None, None),
        )
        logits = logits / jnp.sqrt(jnp.array(q.shape[-1], dtype=jnp.float32))

    if retrieval_mask is not None:
        # Broadcast retrieval_mask [M] against logits [B, N, T, M]. If retrieval_mask arrived here
        # sharded on 'model' (e.g. from a placement that expected the sharded path but
        # _get_concrete_mesh couldn't resolve the mesh under jit -- happens under
        # tp=4 mesh(data=1, model=4) with RELAY_SHARD_AXIS=model), a naive broadcast
        # produces PartitionSpec('data', 'model', None, 'model') -- duplicate 'model'.
        # Reshape + explicitly-replicated 4D spec fixes it. Cost: one all-gather of a
        # 1D [M] mask (2-8 MB for M ~ 2M) per attention layer per call; negligible.
        if is_jax_mesh_active():
            retrieval_mask_b = jax.sharding.reshard(
                retrieval_mask.reshape(1, 1, 1, -1), P(None, None, None, None)
            )
            logits = jnp.where(retrieval_mask_b, logits, -1e9)
        else:
            logits = jnp.where(retrieval_mask, logits, -1e9)

    top_k_logits, top_k_indices = bank_top_k(logits, cfg["retrieval_top_k"], cfg)
    aux_data = None
    if collect_aux:
        aux_data = {
            "retrieval_top_k_indices": top_k_indices,
            "retrieval_top_k_logits": top_k_logits,
        }
        # retrieval_scores is the (B,T,N,M) full-score field. On corpus-scale banks
        # (M ~ millions) it OOMs even in bf16. Eval paths that only need top-K
        # indices and probabilities can set RELAY_SKIP_SCORES_AUX=1
        # to avoid retaining full scores.
        if cfg.get("retrieval_fused_access_loss", False):
            aux_data["retrieval_access_qk"] = (q, retrieval_k_normed)
        elif not _skip_retrieval_scores_aux():
            aux_data["retrieval_scores"] = (jnp.transpose(logits, (0, 2, 1, 3)),)

    top_k_scores = retrieval_weight_from_logits(top_k_logits, temp)
    # All masked logits share the finite sentinel. Softmax would otherwise make
    # them uniform and read invalid values, even though no slot is visible.
    if retrieval_mask is not None:
        top_k_scores = jnp.where(jnp.any(retrieval_mask != 0), top_k_scores, 0)
    top_k_values = w["retrieval_v"].at[top_k_indices].get(out_sharding=P("data", "model", None, None, None))
    return top_k_scores, top_k_values, aux_data


def _retrieval_lookup_gather_topk(q, w, cfg, retrieval_k_normed, retrieval_mask, temp, collect_aux):
    """retrieval_lookup for cfg.retrieval_gather_topk_grad (shared [M] bank, no per_query_isolation): top-k
    indices from a stop-gradient bf16 score matrix, top-k logits recomputed from the gathered keys."""
    if collect_aux and not (cfg.get("retrieval_fused_access_loss", False) or _skip_retrieval_scores_aux()):
        raise ValueError(
            "retrieval_gather_topk_grad never builds the full score matrix: it needs "
            "retrieval_fused_access_loss (or RELAY_SKIP_SCORES_AUX=1) for doc_access_loss"
        )
    B, T, N, H = q.shape
    K = cfg["retrieval_top_k"]
    qs, ks = jax.lax.stop_gradient(q), jax.lax.stop_gradient(retrieval_k_normed)
    mm = None
    if retrieval_mask is not None:
        mm = retrieval_mask.reshape(1, 1, 1, -1)
        if is_jax_mesh_active():
            mm = jax.sharding.reshard(mm, P(None, None, None, None))

    def select(q_blk):  # [B,t,N,H]
        raw = jnp.einsum(
            "btnh,mh->bntm",
            q_blk,
            ks,
            preferred_element_type=q.dtype,
            out_sharding=P("data", "model", None, None),
        )  # bf16
        if mm is not None:
            raw = jnp.where(mm, raw, jnp.asarray(-1e9, raw.dtype))
        return bank_top_k(raw, K, cfg)[1]  # [B,N,t,K]

    # Top-k is per query token, so selecting it in blocks of `retrieval_topk_t_chunk` tokens gives the
    # same indices while the transient bf16 score block is [B,N,tc,M] instead of [B,N,T,M].
    tc = int(cfg.get("retrieval_topk_t_chunk", 128) or 0)
    if tc <= 0 or T <= tc:
        top_k_indices = select(qs)
    else:
        nb = -(-T // tc)
        qp = jnp.pad(qs, ((0, 0), (0, nb * tc - T), (0, 0), (0, 0)))
        qb = jnp.moveaxis(qp.reshape(B, nb, tc, N, H), 1, 0)  # [nb,B,tc,N,H]
        ib = jax.lax.map(select, qb)  # [nb,B,N,tc,K]
        top_k_indices = jnp.moveaxis(ib, 0, 2).reshape(B, N, nb * tc, K)[:, :, :T, :]
    top_k_indices = jax.lax.stop_gradient(top_k_indices)
    kg = retrieval_k_normed.at[top_k_indices].get(
        out_sharding=P("data", "model", None, None, None)
    )  # [B,N,T,K,H]
    tl = jnp.einsum(
        "btnh,bntkh->bntk",
        q,
        kg,
        preferred_element_type=q.dtype,
        out_sharding=P("data", "model", None, None),
    )
    top_k_logits = tl / jnp.sqrt(jnp.array(H, dtype=jnp.float32))
    if retrieval_mask is not None:
        valid = (
            jnp.reshape(retrieval_mask, (-1,))
            .at[top_k_indices]
            .get(out_sharding=P("data", "model", None, None))
        )
        top_k_logits = jnp.where(valid, top_k_logits, -1e9)
    aux_data = None
    if collect_aux:
        aux_data = {
            "retrieval_top_k_indices": top_k_indices,
            "retrieval_top_k_logits": top_k_logits,
        }
        if cfg.get("retrieval_fused_access_loss", False):
            aux_data["retrieval_access_qk"] = (q, retrieval_k_normed)
    top_k_scores = retrieval_weight_from_logits(top_k_logits, temp)
    if retrieval_mask is not None:
        top_k_scores = jnp.where(jnp.any(retrieval_mask != 0), top_k_scores, 0)
    top_k_values = w["retrieval_v"].at[top_k_indices].get(out_sharding=P("data", "model", None, None, None))
    return top_k_scores, top_k_values, aux_data


def retrieval_lookup_chunked(q, w, cfg, collect_aux=False, return_all_scores=None):
    # Rollout replay records the selected indices without retaining full-bank logits.
    if return_all_scores is None:
        return_all_scores = collect_aux and not _skip_retrieval_scores_aux()
    retrieval_mask = w.get("retrieval_mask", None)
    lookup_chunk_size = cfg.get("retrieval_lookup_chunk_size", CHUNK_SIZE)
    if cfg.get("retrieval_k_prenormed", False):
        retrieval_k_normed = w["retrieval_k"]
    else:
        retrieval_k_normed = rms_norm(w["retrieval_k"], w["retrieval_k_norm"], cfg["rms_norm_eps"])
    concrete_mesh = _get_concrete_mesh(w)
    shard_axis = cfg.get("retrieval_shard_axis", "model")

    q_t = jnp.transpose(q, (0, 2, 1, 3))  # [B, N, T, H]
    top_k_scores, top_k_values, top_k_indices, all_scores = sharded_top_k_ip(
        q_t,
        retrieval_k_normed,
        w["retrieval_v"],
        cfg["retrieval_top_k"],
        retrieval_mask=retrieval_mask,
        chunk_size=lookup_chunk_size,
        concrete_mesh=concrete_mesh,
        shard_axis=shard_axis,
        return_all_scores=return_all_scores,
        temp=_retrieval_temperature(cfg),
        cfg=cfg,
    )
    aux_data = None
    if collect_aux:
        aux_data = {
            "retrieval_top_k_indices": top_k_indices,
            "retrieval_top_k_logits": top_k_scores,
        }
        if all_scores is not None and not _skip_retrieval_scores_aux():
            # all_scores [B, N, T, M] → transpose to [B, T, N, M] to match full-matrix path
            aux_data["retrieval_scores"] = (jnp.transpose(all_scores, (0, 2, 1, 3)),)
    return top_k_scores, top_k_values, aux_data


def _fused_topk_logits(q_t, top_k_indices, retrieval_k_normed, kchunk, gather_sharding):
    """logits_k [B,N,T,K] via a jax.remat chunk-scan over K: gathers KCHUNK keys per step and
    contracts with q, so the [B,N,T,K,H] key tensor never materializes (fwd or bwd). Lets the
    pass-2 logits stay O([B,N,T,K]) at large batch."""
    B, N, T, K = top_k_indices.shape
    D = q_t.shape[-1]
    nkc = K // kchunk
    idx_s = jnp.moveaxis(top_k_indices.reshape(B, N, T, nkc, kchunk), 3, 0)  # [nkc,B,N,T,kchunk]

    @jax.remat
    def step(_, ii):
        k_c = retrieval_k_normed.at[ii].get(out_sharding=gather_sharding)  # [B,N,T,kchunk,H]
        lg = jnp.einsum("bntd,bntcd->bntc", q_t, k_c, preferred_element_type=jnp.float32)
        return None, lg

    _, lg_s = jax.lax.scan(step, None, idx_s)  # [nkc,B,N,T,kchunk]
    return jnp.moveaxis(lg_s, 0, 3).reshape(B, N, T, K) / jnp.sqrt(jnp.array(D, jnp.float32))


def _fused_value_read(top_k_indices, top_k_scores, retrieval_v, kchunk, gather_sharding):
    """Weighted value read y [B,N,T,V] via a jax.remat chunk-scan over K: gathers KCHUNK values
    per step and accumulates, so the [B,N,T,K,V] value tensor never materializes. Replaces the
    dense gather + einsum('bntk,bntkv->bntv') that OOMs at large batch (34G at B256)."""
    B, N, T, K = top_k_indices.shape
    V = retrieval_v.shape[-1]
    nkc = K // kchunk
    idx_s = jnp.moveaxis(top_k_indices.reshape(B, N, T, nkc, kchunk), 3, 0)  # [nkc,B,N,T,kchunk]
    w_s = jnp.moveaxis(top_k_scores.reshape(B, N, T, nkc, kchunk), 3, 0)  # [nkc,B,N,T,kchunk]

    @jax.remat
    def step(acc, iw):
        ii, ww = iw
        v_c = retrieval_v.at[ii].get(out_sharding=gather_sharding)  # [B,N,T,kchunk,V]
        return acc + jnp.einsum("bntc,bntcv->bntv", ww.astype(v_c.dtype), v_c), None

    init = jnp.zeros((B, N, T, V), dtype=top_k_scores.dtype)
    if gather_sharding is not None and is_jax_mesh_active():
        # In an explicit mesh scan carry must match the gathered values from step one.
        init = jax.sharding.reshard(init, P(*gather_sharding[:3], gather_sharding[-1]))
    y, _ = jax.lax.scan(step, init, (idx_s, w_s))
    return y  # [B,N,T,V]


def retrieval_lookup_dense(q, w, cfg, collect_aux=False):
    """Full-bank read without the O(BNTM*Dv) gathered-value tensor.

    Diagnostic top-k indices describe ranking only; the read and its gradients use
    all valid slots. Supported for the ordinary floating-point shared K/V bank.
    """
    if w["retrieval_k"].ndim != 2 or not jnp.issubdtype(w["retrieval_k"].dtype, jnp.floating):
        raise NotImplementedError("dense reads require a floating-point shared bank")
    temp = _retrieval_temperature(cfg)
    if cfg.get("retrieval_dense_chunked"):
        from retrieval_layer.attention.variants import _retrieval_lookup_dense_chunked

        return _retrieval_lookup_dense_chunked(q, w, cfg, temp, collect_aux)
    keys = (
        w["retrieval_k"]
        if cfg.get("retrieval_k_prenormed", False)
        else rms_norm(w["retrieval_k"], w["retrieval_k_norm"], cfg["rms_norm_eps"])
    )
    scores = jnp.einsum(
        "btnh,mh->bntm",
        q,
        keys,
        preferred_element_type=q.dtype,
        out_sharding=P("data", "model", None, None),
    )
    scores = scores / jnp.sqrt(jnp.array(q.shape[-1], dtype=jnp.float32))
    B, M = q.shape[0], keys.shape[0]
    valid = jnp.ones((B, M), dtype=jnp.bool_)
    mask = w.get("retrieval_mask")
    if mask is not None:
        valid = valid & (mask != 0)
    if is_jax_mesh_active():
        valid = jax.sharding.reshard(valid, P("data", None))
    masked = jnp.where(valid[:, None, None, :], scores, -1e9)
    probs = jax.nn.softmax(masked / temp, axis=-1)
    probs = jnp.where(valid[:, None, None, :], probs, 0)
    y = jnp.einsum(
        "bntm,mv->bntv",
        probs,
        w["retrieval_v"],
        preferred_element_type=probs.dtype,
        out_sharding=P("data", "model", None, None),
    )
    aux = None
    if collect_aux:
        k = min(int(cfg["retrieval_top_k"]), M)
        top_logits, indices = jax.lax.top_k(masked, k)
        selected_probs = jnp.take_along_axis(probs, indices, axis=-1)
        aux = {
            "retrieval_top_k_indices": indices,
            "retrieval_top_k_logits": top_logits,
            "retrieval_dense_topk_probs": selected_probs,
            "retrieval_dense_topk_retained_mass": selected_probs.sum(axis=-1).mean(),
        }
        if not _skip_retrieval_scores_aux():
            aux["retrieval_scores"] = (jnp.transpose(masked, (0, 2, 1, 3)),)
    return probs, y, aux


def retrieval_layer(cfg, x, w, collect_aux=False):

    # RELAY_TOP_K env override (inference-time knob; avoids fragile Hydra model.retrieval.* overrides)
    _tk = os.environ.get("RELAY_TOP_K")
    if _tk:
        cfg = {**cfg, "retrieval_top_k": int(_tk)}
    x_norm = rms_norm(x, w["retrieval_layernorm"], cfg["rms_norm_eps"])

    # query proj
    q = jnp.einsum(
        "btd,nhd->btnh",
        x_norm,
        w["retrieval_q_proj"],
        preferred_element_type=x.dtype,
        out_sharding=P("data", None, "model", None),
    )
    q = rms_norm(q, w["retrieval_q_norm"], cfg["rms_norm_eps"])
    dense_read = (
        os.environ.get("RELAY_ATTENTION_MODE", cfg.get("retrieval_attention_mode", "sparse")) == "dense"
    )
    pool_read = bool(cfg.get("retrieval_pool_search"))
    if pool_read and (dense_read or cfg.get("retrieval_lookup_chunk_size")):
        raise ValueError("PT256 training requires ordinary shared token keys")
    if pool_read:
        from retrieval_layer.attention.variants import _retrieval_lookup_pool_search

        top_k_scores, top_k_values, aux_data = _retrieval_lookup_pool_search(q, w, cfg, collect_aux)
    elif dense_read:
        top_k_scores, top_k_values, aux_data = retrieval_lookup_dense(q, w, cfg, collect_aux)
    else:
        if cfg.get("retrieval_lookup_chunk_size", None) is not None:
            # chunked lookup
            top_k_scores, top_k_values, aux_data = retrieval_lookup_chunked(q, w, cfg, collect_aux)
        else:
            # full lookup
            top_k_scores, top_k_values, aux_data = retrieval_lookup(q, w, cfg, collect_aux)

    if dense_read or pool_read:
        # Dense and pooled reads return y [B,N,T,V]; just reorder to [B,T,N,V].
        y = jnp.transpose(top_k_values, (0, 2, 1, 3))
    else:
        y = jnp.einsum(
            "bntk,bntkv->btnv",
            top_k_scores,
            top_k_values,
            preferred_element_type=top_k_scores.dtype,
            out_sharding=P("data", None, "model", None),
        )

    o = jnp.einsum(
        "btnv,dnv->btd",
        y,
        w["retrieval_o_proj"],
        preferred_element_type=x.dtype,
        out_sharding=P("data", None, None, None),
    )

    if collect_aux:
        aux_data = {} if aux_data is None else dict(aux_data)
        # per-slot softmax weights for the positive-slot-mass diagnostic
        aux_data["retrieval_top_k_probs"] = (
            aux_data.pop("retrieval_dense_topk_probs") if dense_read else top_k_scores
        )
    x += o.astype(x.dtype)

    return x, aux_data
