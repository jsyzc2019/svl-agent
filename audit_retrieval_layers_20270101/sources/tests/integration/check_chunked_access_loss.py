"""Chunked doc_access_loss (model.retrieval.fused_access_loss, train/sft/loss.py) must
equal the original full-score-matrix doc_access_loss: same loss and same gradients w.r.t. the
retrieval queries q and the normed keys k, with padding slots, several positives per row, a row whose
loss mask is partly off, and temperature != 1. Also checks the retrieval layer's aux switch.

  JAX_PLATFORMS=cpu uv run python tests/integration/check_chunked_access_loss.py
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.setdefault("JAX_PLATFORMS", "cpu")
# 4 simulated devices: the whole test runs under the training mesh layout (data=4, model=1,
# Explicit axes), so the sharded code paths (reshard, out_sharding, cotangent shardings) are exercised.
os.environ["XLA_FLAGS"] = os.environ.get("XLA_FLAGS", "") + " --xla_force_host_platform_device_count=4"

import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402
import numpy as np  # noqa: E402

from train.sft.loss import compute_doc_access_loss  # noqa: E402

from jax.sharding import AxisType, NamedSharding, PartitionSpec as P  # noqa: E402

MESH = jax.make_mesh((4, 1), ("data", "model"), axis_types=(AxisType.Explicit, AxisType.Explicit))
jax.set_mesh(MESH)


def setup(seed, B=4, T=24, N=2, H=32, dpq=6, L=16):
    r = np.random.default_rng(seed)
    num_docs = B * dpq
    q = jnp.asarray(r.normal(size=(B, T, N, H)), jnp.bfloat16)
    k = jnp.asarray(r.normal(size=(num_docs * L, H)), jnp.bfloat16)
    lens = r.integers(1, L + 1, size=num_docs)
    lens[3] = 0  # one fully padded chunk
    docs_mask = jnp.asarray((np.arange(L)[None, :] < lens[:, None]).astype(np.float32))
    pos = np.zeros((B, dpq), np.float32)
    pos[:, 0] = 1
    pos[:, 1] = r.integers(0, 2, size=B)  # 1-2 positives per row
    lm = np.ones((B, T), np.float32)
    lm[1, : T // 2] = 0  # partly masked row
    put = lambda x, spec: jax.device_put(x, NamedSharding(MESH, spec))
    # q / k as the model produces them (data-sharded); batch masks replicated, as the trainer feeds them.
    return (
        put(q, P("data", None, None, None)),
        put(k, P("data", None)),
        put(docs_mask, P(None, None)),
        put(jnp.asarray(pos), P(None, None)),
        put(jnp.asarray(lm), P(None, None)),
    )


def scores(q, k):  # exactly retrieval_lookup's: bf16 matmul output, / sqrt(H) in f32, layout [B,T,N,M]
    lg = jnp.einsum(
        "btnh,mh->bntm", q, k, preferred_element_type=q.dtype, out_sharding=P("data", "model", None, None)
    )
    lg = lg / jnp.sqrt(jnp.array(q.shape[-1], dtype=jnp.float32))
    return jnp.transpose(lg, (0, 2, 1, 3))


def loss_orig(q, k, docs_mask, pos, lm, temp):
    aux = {"retrieval_scores": [(scores(q, k),)]}
    return compute_doc_access_loss(
        aux, lm, {"docs_mask": docs_mask, "pos_doc_mask": pos}, None, temperature=temp
    )


def loss_chunk(q, k, docs_mask, pos, lm, temp, chunk):
    aux = {"retrieval_access_qk": [(q, k)], "access_lse_chunk": chunk}
    return compute_doc_access_loss(
        aux, lm, {"docs_mask": docs_mask, "pos_doc_mask": pos}, None, temperature=temp
    )


for seed, temp, chunk in [(0, 1.0, 32), (1, 0.5, 64), (2, 1.0, 384), (3, 2.0, 16)]:
    q, k, dm, pos, lm = setup(seed)
    lo = loss_orig(q, k, dm, pos, lm, temp)
    lc = loss_chunk(q, k, dm, pos, lm, temp, chunk)
    assert abs(float(lo) - float(lc)) < 0.0001 * max(1.0, abs(float(lo))), (
        f"loss equal (seed {seed}, temp {temp}, chunk {chunk})",
        f"orig={float(lo):.6f} chunked={float(lc):.6f}",
    )
    go = jax.grad(lambda a, b: loss_orig(a, b, dm, pos, lm, temp), argnums=(0, 1))(q, k)
    gc = jax.grad(lambda a, b: loss_chunk(a, b, dm, pos, lm, temp, chunk), argnums=(0, 1))(q, k)
    for name, a, b in (("dq", go[0], gc[0]), ("dk", go[1], gc[1])):
        a32, b32 = np.asarray(a, np.float32), np.asarray(b, np.float32)
        rel = np.linalg.norm(a32 - b32) / (np.linalg.norm(a32) + 1e-12)
        cos = float((a32 * b32).sum() / (np.linalg.norm(a32) * np.linalg.norm(b32) + 1e-12))
        # bf16 cotangents: the original casts the whole [B,T,N,M] cotangent to bf16 once; the
        # chunked path does the same per chunk but accumulates dq across chunks in f32.
        assert rel < 0.02 and cos > 0.9995, (
            f"{name} equal (seed {seed})",
            f"rel_err={rel:.2e} cos={cos:.6f}",
        )
    # grads that the chunked path produces must not be identically zero
    assert float(jnp.abs(gc[0].astype(jnp.float32)).sum()) > 0, f"grads nonzero (seed {seed})"

# retrieval layer switch: retrieval_fused_access_loss swaps aux retrieval_scores -> retrieval_access_qk, same lookup.
from retrieval_layer.attention.layer import retrieval_lookup  # noqa: E402

q, k, dm, pos, lm = setup(5)
w = {
    "retrieval_k": k,
    "retrieval_k_norm": jax.device_put(jnp.ones((k.shape[1],), jnp.bfloat16), NamedSharding(MESH, P(None))),
    "retrieval_v": k,
}
cfg = {"rms_norm_eps": 1e-6, "retrieval_top_k": 8, "retrieval_approx_topk": False}
s0, v0, a0 = retrieval_lookup(q, w, cfg, collect_aux=True)
s1, v1, a1 = retrieval_lookup(q, w, dict(cfg, retrieval_fused_access_loss=True), collect_aux=True)
assert bool((s0 == s1).all() and (v0 == v1).all()), "retrieval_lookup: same read with the switch"
assert (
    "retrieval_scores" in a0
    and "retrieval_access_qk" not in a0
    and ("retrieval_access_qk" in a1)
    and ("retrieval_scores" not in a1)
), "retrieval_lookup: aux swaps retrieval_scores for retrieval_access_qk"

# retrieval_gather_topk_grad: same read (indices, scores, values) and same gradients w.r.t. q, keys,
# values as the dense path, with padding slots in the bank.
q, k, dm, pos, lm = setup(6)
r = np.random.default_rng(6)
v = jax.device_put(jnp.asarray(r.normal(size=k.shape), jnp.bfloat16), NamedSharding(MESH, P("data", None)))
mmask = jax.device_put(jnp.asarray(dm).reshape(-1) > 0, NamedSharding(MESH, P(None)))
kn = jax.device_put(jnp.ones((k.shape[1],), jnp.bfloat16), NamedSharding(MESH, P(None)))
base = {
    "rms_norm_eps": 1e-6,
    "retrieval_top_k": 8,
    "retrieval_approx_topk": False,
    "retrieval_fused_access_loss": True,
}


def read(qq, kk, vv, gather, tchunk=0):
    ww = {"retrieval_k": kk, "retrieval_k_norm": kn, "retrieval_v": vv, "retrieval_mask": mmask}
    sc, vals, aux = retrieval_lookup(
        qq, ww, dict(base, retrieval_gather_topk_grad=gather, retrieval_topk_t_chunk=tchunk), collect_aux=True
    )
    return sc, vals, aux


s0, v0, a0 = read(q, k, v, False)
s1, v1, a1 = read(q, k, v, True)
assert bool((a0["retrieval_top_k_indices"] == a1["retrieval_top_k_indices"]).all()), (
    "gather top-k: same indices"
)
assert bool(
    np.allclose(np.asarray(s0, np.float32), np.asarray(s1, np.float32), atol=0.001) and (v0 == v1).all()
), "gather top-k: same scores/values"
assert "retrieval_access_qk" in a1 and "retrieval_scores" not in a1, (
    "gather top-k: aux keeps retrieval_access_qk"
)
# token-blocked top-k selection (T=24 in blocks of 5 / 7, padded): identical indices
for tch in (5, 7):
    s2, v2, a2 = read(q, k, v, True, tch)
    assert bool(
        (a2["retrieval_top_k_indices"] == a0["retrieval_top_k_indices"]).all() and (v2 == v0).all()
    ), f"gather top-k, t_chunk={tch}: same indices and read"
proj = jnp.asarray(r.normal(size=(v.shape[1],)), jnp.float32)


def f(qq, kk, vv, gather):
    sc, vals, _ = read(qq, kk, vv, gather)
    return jnp.sum(sc.astype(jnp.float32)[..., None] * vals.astype(jnp.float32) * proj)


g0 = jax.grad(f, argnums=(0, 1, 2))(q, k, v, False)
g1 = jax.grad(f, argnums=(0, 1, 2))(q, k, v, True)
for name, a, b in zip(("dq", "dk", "dv"), g0, g1):
    a32, b32 = np.asarray(a, np.float32), np.asarray(b, np.float32)
    rel = np.linalg.norm(a32 - b32) / (np.linalg.norm(a32) + 1e-12)
    assert rel < 0.02, (f"gather top-k: {name} equal", f"rel_err={rel:.2e}")

print("All checks passed")
