"""Document-access supervision for full or chunked retrieval.

The loss compares log-sum-exp over all valid slots with log-sum-exp over supporting
slots. The chunked path recomputes scores in the backward pass to avoid storing
the full batch × tokens × heads × slots tensor.
"""

from functools import partial

import jax
import jax.numpy as jnp
from jax.sharding import PartitionSpec as P

from utils.runtime.distributed import is_jax_mesh_active

NEG_INF = -jnp.inf


def _rep(x, spec):
    return jax.sharding.reshard(x, spec) if is_jax_mesh_active() else x


def _einsum(eq, a, b, dtype, spec):
    if is_jax_mesh_active():
        return jnp.einsum(eq, a, b, preferred_element_type=dtype, out_sharding=spec)
    return jnp.einsum(eq, a, b, preferred_element_type=dtype)


def _scores(q, kc, sqrt_h, temperature):
    s = _einsum("btnh,ch->btnc", q, kc, q.dtype, P("data", None, None, None))
    return (s.astype(jnp.float32) / sqrt_h) / temperature


def _split(k, valid, pos, chunk):
    M, H = k.shape
    n = M // chunk
    assert n * chunk == M, f"bank size {M} not a multiple of chunk {chunk}"
    kc = _rep(k, P(None, None)).reshape(n, chunk, H)
    vc = _rep(valid, P(None)).reshape(n, chunk)
    pc = jnp.moveaxis(pos.reshape(pos.shape[0], n, chunk), 1, 0)  # [n, B, C]
    return kc, vc, pc


def _lse_update(m, l, s, mask):
    sm = jnp.where(mask > 0, s, NEG_INF)
    new_m = jnp.maximum(m, jnp.max(sm, axis=-1))
    safe = jnp.where(jnp.isfinite(new_m), new_m, 0.0)
    l = l * jnp.where(jnp.isfinite(m), jnp.exp(m - safe), 0.0) + jnp.sum(
        jnp.exp(sm - safe[..., None]), axis=-1
    )
    return new_m, l


def _lse_fwd(q, k, valid, pos, sqrt_h, temperature, chunk):
    kc, vc, pc = _split(k, valid, pos, chunk)
    B, T, N, _ = q.shape
    z = jnp.full((B, T, N), NEG_INF, jnp.float32)
    z = _rep(z, P("data", None, None))
    zero = jnp.zeros_like(z)

    def body(carry, x):
        ma, la, mp, lp = carry
        k_i, v_i, p_i = x
        s = _scores(q, k_i, sqrt_h, temperature)  # [B,T,N,C] f32
        ma, la = _lse_update(ma, la, s, v_i[None, None, None, :])
        mp, lp = _lse_update(mp, lp, s, p_i[:, None, None, :])
        return (ma, la, mp, lp), None

    (ma, la, mp, lp), _ = jax.lax.scan(body, (z, zero, z, zero), (kc, vc, pc))
    lse_all = jnp.where(la > 0, ma + jnp.log(jnp.where(la > 0, la, 1.0)), NEG_INF)
    lse_pos = jnp.where(lp > 0, mp + jnp.log(jnp.where(lp > 0, lp, 1.0)), NEG_INF)
    return lse_all, lse_pos


@partial(jax.custom_vjp, nondiff_argnums=(4, 5, 6))
def access_lse(q, k, valid, pos, sqrt_h, temperature, chunk):
    return _lse_fwd(q, k, valid, pos, sqrt_h, temperature, chunk)


def _vjp_fwd(q, k, valid, pos, sqrt_h, temperature, chunk):
    lse_all, lse_pos = _lse_fwd(q, k, valid, pos, sqrt_h, temperature, chunk)
    return (lse_all, lse_pos), (q, k, valid, pos, lse_all, lse_pos)


def _vjp_bwd(sqrt_h, temperature, chunk, res, g):
    q, k, valid, pos, lse_all, lse_pos = res
    g_all, g_pos = g
    kc, vc, pc = _split(k, valid, pos, chunk)
    la = jnp.where(jnp.isfinite(lse_all), lse_all, 0.0)[..., None]
    lp = jnp.where(jnp.isfinite(lse_pos), lse_pos, 0.0)[..., None]
    ga = jnp.where(jnp.isfinite(lse_all), g_all, 0.0)[..., None]
    gp = jnp.where(jnp.isfinite(lse_pos), g_pos, 0.0)[..., None]
    scale = 1.0 / (sqrt_h * temperature)

    def body(dq, x):
        k_i, v_i, p_i = x
        s = _scores(q, k_i, sqrt_h, temperature)
        p_all = jnp.where(v_i[None, None, None, :] > 0, jnp.exp(s - la), 0.0)
        p_pos = jnp.where(p_i[:, None, None, :] > 0, jnp.exp(s - lp), 0.0)
        # d(score)/d(raw bf16 matmul output) = 1 / (sqrt_h * temperature); the matmul cotangent is
        # cast to the activation dtype, as autodiff of the bf16-output einsum does.
        dqk = ((ga * p_all + gp * p_pos) * scale).astype(q.dtype)  # [B,T,N,C]
        dq = dq + _einsum("btnc,ch->btnh", dqk, k_i, jnp.float32, P("data", None, None, None))
        dk_i = _einsum("btnc,btnh->ch", dqk, q, jnp.float32, P(None, None))
        return dq, dk_i.astype(k.dtype)

    dq0 = _rep(jnp.zeros(q.shape, jnp.float32), P("data", None, None, None))
    dq, dk = jax.lax.scan(body, dq0, (kc, vc, pc))
    dk = dk.reshape(k.shape)
    if is_jax_mesh_active():  # cotangents must carry their primal's sharding (Explicit mesh)
        dk = jax.sharding.reshard(dk, jax.typeof(k).sharding.spec)
        dq = jax.sharding.reshard(dq, jax.typeof(q).sharding.spec)
    return dq.astype(q.dtype), dk, jnp.zeros_like(valid), jnp.zeros_like(pos)


access_lse.defvjp(_vjp_fwd, _vjp_bwd)


def _shared(mask):
    # All queries see the whole bank, including documents from other data shards.
    return jax.sharding.reshard(mask, jax.sharding.PartitionSpec()) if is_jax_mesh_active() else mask


def compute_doc_access_loss(aux_data, mask, input_mask, inputs, temperature=1.0, **kwargs):
    """
    Computes documentation access loss with Global In-Batch Negatives.

    Guarantees:
    1. Loss >= 0 (Numerically stable log-ratio).
    2. No cross-query contamination (Each query has its own specific positives).
    3. In-batch negatives (Queries compete against all docs in the batch).
    """
    retrieval_scores_list = aux_data.get("retrieval_scores")
    qk_list = aux_data.get("retrieval_access_qk")
    if qk_list:
        token_loss = _chunked_doc_access_loss(qk_list, aux_data, mask, input_mask, temperature)
        qk_pool = aux_data.get("retrieval_access_qk_pool")
        if not qk_pool:
            return token_loss
        num_docs = input_mask["docs_mask"].shape[0]
        pool_mask = aux_data["effective_pool_mask"]
        pool_aux = {
            **aux_data,
            "effective_doc_len": pool_mask.shape[0] // num_docs,
            "effective_retrieval_mask": pool_mask,
        }
        return 0.5 * (token_loss + _chunked_doc_access_loss(qk_pool, pool_aux, mask, input_mask, temperature))
    if not retrieval_scores_list or len(retrieval_scores_list) == 0:
        return 0.0

    loss_mask = mask  # (B, T)
    docs_mask = input_mask["docs_mask"]  # (num_docs, raw_doc_len)
    num_docs, raw_doc_len = docs_mask.shape
    doc_len = aux_data.get("effective_doc_len", raw_doc_len)

    # 1. Build per-token validity mask (Padding Mask)
    effective_retrieval_mask = aux_data.get("effective_retrieval_mask", None)
    if effective_retrieval_mask is not None:
        doc_token_mask = effective_retrieval_mask.reshape(num_docs, doc_len)
    else:
        doc_token_mask = docs_mask

    # mask_expanded: (1, 1, 1, num_docs, doc_len) - True for non-padding tokens
    mask_expanded = _shared(doc_token_mask)[None, None, None, :, :] > 0

    total_loss = 0.0

    for scores_item in retrieval_scores_list:
        # Handle shape unpacking
        if isinstance(scores_item, tuple) and len(scores_item) == 2:
            s1, s2 = scores_item
            B, T, N, _ = s1.shape
            logits = (s1[..., :, None] + s2[..., None, :]).reshape(B, T, N, -1)
        else:
            logits = scores_item[0] if isinstance(scores_item, tuple) else scores_item
            B, T, N, M = logits.shape

        # 2. Scale and Reshape: (B, T, N, num_docs, doc_len)
        scaled_logits = (logits / temperature).reshape(B, T, N, num_docs, doc_len)

        # 3. Create the Global Positive Mask (B, num_docs)
        # Each query i only treats docs in its own block as potential positives
        if input_mask is not None and "pos_doc_mask" in input_mask:
            pos_mask_local = _shared(input_mask["pos_doc_mask"])  # (B, docs_per_query)
            B_local, M_local = pos_mask_local.shape
            block_eye = jnp.eye(B, dtype=pos_mask_local.dtype)
            # Diagonal gating: Query i only sees Positives in Block i
            pos_doc_mask_global = (block_eye[:, :, None] * pos_mask_local[None, :, :]).reshape(B, num_docs)
        else:
            # Fallback: Assume doc i is positive for query i (Standard Diagonal)
            pos_doc_mask_global = jnp.eye(B, num_docs, dtype=jnp.bool_)

        # pos_mask_broad: (B, 1, 1, num_docs, 1)
        pos_mask_broad = pos_doc_mask_global[:, None, None, :, None] > 0

        # 4. Precompute T-independent masks at (B, N, num_docs*doc_len)
        # mask_expanded: (1,1,1,num_docs,doc_len) and pos_mask_broad: (B,1,1,num_docs,1) have no T axis.
        # Broadcasting them to scaled_logits.shape was the source of the 16 GB OOM.
        total_slots = num_docs * doc_len

        flat_token_mask_2d = jnp.broadcast_to(
            mask_expanded.reshape(1, 1, total_slots),
            (B, N, total_slots),
        )  # (B, N, total_slots) — zero-copy

        flat_pos_mask_2d = jnp.broadcast_to(
            (pos_mask_broad & mask_expanded).reshape(B, 1, total_slots),
            (B, N, total_slots),
        )  # (B, N, total_slots) — zero-copy

        # 5. Prepare T-first layout for scan
        logits_T_first = jnp.moveaxis(
            scaled_logits.reshape(B, T, N, total_slots), 1, 0
        )  # (T, B, N, total_slots)
        supervised = loss_mask * jnp.any(flat_pos_mask_2d[:, 0], axis=-1)[:, None]
        loss_mask_T_first = jnp.moveaxis(supervised, 1, 0)  # (T, B)

        # 6. Scan over T: one time step at a time — avoids materializing (B,T,N,slots)
        def scan_body(carry, x):
            logits_t, loss_mask_t = x  # (B, N, total_slots), (B,)

            log_z_t = jax.nn.logsumexp(
                logits_t,
                axis=-1,
                where=flat_token_mask_2d,
            )  # (B, N), -inf where mask is all-False
            log_pos_t = jax.nn.logsumexp(
                logits_t,
                axis=-1,
                where=flat_pos_mask_2d,
            )  # (B, N), -inf where mask is all-False

            # Guard against (-inf)-(-inf)=nan; loss_mask_t zeros out these positions anyway.
            log_z_t = jnp.where(jnp.isfinite(log_z_t), log_z_t, 0.0)
            log_pos_t = jnp.where(jnp.isfinite(log_pos_t), log_pos_t, 0.0)

            layer_loss_t = log_z_t - log_pos_t  # (B, N), >= 0
            carry = carry + jnp.sum(layer_loss_t * loss_mask_t[:, None])
            return carry, None

        loss_sum, _ = jax.lax.scan(
            scan_body,
            init=jnp.zeros((), dtype=jnp.float32),
            xs=(logits_T_first, loss_mask_T_first),
        )

        # 7. Normalize
        total_loss += loss_sum / (jnp.sum(supervised) * N + 1e-9)

    return total_loss / len(retrieval_scores_list)


def _chunked_doc_access_loss(qk_list, aux_data, loss_mask, input_mask, temperature):
    """Compute the access loss from queries and normalized keys in chunks.

    With model.retrieval.fused_access_loss, this avoids storing a [B,T,N,M] tensor.
    """

    docs_mask = input_mask["docs_mask"]
    num_docs, raw_doc_len = docs_mask.shape
    doc_len = aux_data.get("effective_doc_len", raw_doc_len)
    effective_retrieval_mask = aux_data.get("effective_retrieval_mask", None)
    doc_token_mask = (
        effective_retrieval_mask.reshape(num_docs, doc_len)
        if effective_retrieval_mask is not None
        else docs_mask
    )
    doc_token_mask = _shared(doc_token_mask)
    total = 0.0
    for q, k in qk_list:
        B, T, N, H = q.shape
        valid = (doc_token_mask.reshape(-1) > 0).astype(jnp.float32)  # [M]
        if input_mask is not None and "pos_doc_mask" in input_mask:
            pos_local = _shared(input_mask["pos_doc_mask"])  # [B, docs_per_query]
            eye = jnp.eye(B, dtype=pos_local.dtype)
            pos_docs = (eye[:, :, None] * pos_local[None, :, :]).reshape(B, num_docs)
        else:
            pos_docs = jnp.eye(B, num_docs, dtype=jnp.float32)
        pos = (
            ((pos_docs[:, :, None] > 0) & (doc_token_mask[None, :, :] > 0)).reshape(B, -1).astype(jnp.float32)
        )
        chunk = int(aux_data.get("access_lse_chunk", 4096))
        while k.shape[0] % chunk:
            chunk //= 2
        lse_all, lse_pos = access_lse(q, k, valid, pos, float(H) ** 0.5, float(temperature), chunk)
        log_z = jnp.where(jnp.isfinite(lse_all), lse_all, 0.0)
        log_pos = jnp.where(jnp.isfinite(lse_pos), lse_pos, 0.0)
        supervised = loss_mask * jnp.any(pos, axis=-1)[:, None]
        per = (log_z - log_pos) * supervised[:, :, None]  # [B,T,N]
        total += jnp.sum(per) / (jnp.sum(supervised) * N + 1e-9)
    return total / len(qk_list)


def compute_aux_losses(aux_data, mask, input_mask, inputs, aux_loss_config):
    """Apply the current stage's document-access weight alongside the LM loss."""
    cfg = (aux_loss_config or {}).get("doc_access_loss", {})
    weight = cfg.get("weight", 0) if cfg.get("enabled", False) else 0
    if not weight:
        return {"total": 0.0, "losses": {}}
    data = aux_data or {}
    if not data.get("retrieval_scores") and not data.get("retrieval_access_qk"):
        raise ValueError(
            "doc_access_loss requires retrieval_scores or retrieval_access_qk from the active retrieval lookup"
        )
    loss = compute_doc_access_loss(data, mask, input_mask, inputs, temperature=cfg.get("temperature", 1.0))
    loss = jnp.where(jnp.isnan(loss), jnp.zeros_like(loss), loss)
    return {"total": weight * loss, "losses": {"doc_access_loss": loss}}
