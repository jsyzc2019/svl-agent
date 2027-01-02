"""Device checks for the 10K lookup ablations."""

import jax
import jax.numpy as jnp
import numpy as np
import pytest
from jax.sharding import AxisType

from retrieval_layer.attention.variants import _retrieval_lookup_pool_search, mean_pool_tokens
from retrieval_layer.attention.layer import retrieval_lookup_dense
from retrieval_layer.network.qwen3 import rms_norm


@pytest.fixture(autouse=True)
def device_mesh():
    mesh = jax.make_mesh(
        (1, 1),
        ("data", "model"),
        axis_types=(AxisType.Explicit,) * 2,
        devices=jax.devices()[:1],
    )
    with jax.set_mesh(mesh), jax.default_matmul_precision("highest"):
        yield


def fixture():
    rng = np.random.default_rng(42)

    def x(*shape):
        return jnp.asarray(rng.normal(size=shape), jnp.float32)

    return x(1, 5, 2, 4), x(1536, 4), x(1536, 3), jnp.arange(1536) < 1100


def test_dense_chunked():
    q, k, v, mask = fixture()
    cfg = {
        "rms_norm_eps": 1e-6,
        "retrieval_top_k": 64,
        "retrieval_fused_access_loss": True,
        "retrieval_topk_t_chunk": 3,
        "retrieval_approx_topk": False,
    }

    def read(q, k, v, chunked):
        w = {"retrieval_k": k, "retrieval_v": v, "retrieval_mask": mask, "retrieval_k_norm": jnp.ones(4)}
        _, y, aux = retrieval_lookup_dense(q, w, dict(cfg, retrieval_dense_chunked=chunked), True)
        if chunked:
            assert "retrieval_access_qk" in aux and "retrieval_scores" not in aux
        return jnp.sum(y**2), (y, aux["retrieval_dense_topk_probs"])

    grad = jax.value_and_grad(read, (0, 1, 2), has_aux=True)
    a, b = grad(q, k, v, True), grad(q, k, v, False)
    for x, y in zip(jax.tree.leaves(a), jax.tree.leaves(b)):
        np.testing.assert_allclose(x, y, atol=1e-5, rtol=1e-5)


@pytest.mark.parametrize("c", [1, 2, 4, 5])
def test_read_whole_chunks(c):
    q, k, v, mask = fixture()
    kp, mp = mean_pool_tokens(k.reshape(6, 256, 4), mask.reshape(6, 256), 256)
    np.testing.assert_allclose(kp[4, 0], k[1024:1100].mean(axis=0), atol=1e-6)
    assert not mp[5, 0]
    gain = jnp.ones(4)
    cfg = {
        "retrieval_pool_search": 256,
        "retrieval_pool_read_kchunk": 64,
        "retrieval_top_k": 256 * c,
        "retrieval_gather_topk_grad": True,
        "retrieval_fused_access_loss": True,
        "retrieval_topk_t_chunk": 3,
        "retrieval_approx_topk": False,
        "rms_norm_eps": 1e-6,
    }

    def read(q, k, v, ref):
        if ref:
            dots = jnp.einsum("btnh,mh->bntm", q, rms_norm(kp[:, 0], gain, 1e-6))
            groups = jax.lax.top_k(jnp.where(mp[:, 0], dots, -jnp.inf), c)[1]
            inside = (jnp.arange(1536) // 256 == groups[..., None]).any(axis=-2)
            logits = jnp.einsum("btnh,mh->bntm", q, rms_norm(k, gain, 1e-6)) / 2
            weights = jax.nn.softmax(jnp.where(inside & mask, logits, -jnp.inf), axis=-1)
            y = jnp.einsum("bntm,mv->bntv", weights, v)
        else:
            w = {
                "retrieval_k": k,
                "retrieval_v": v,
                "retrieval_mask": mask,
                "retrieval_k_norm": gain,
                "retrieval_k_pool": kp[:, 0],
                "retrieval_pool_mask": mp[:, 0],
            }
            p, y, aux = _retrieval_lookup_pool_search(q, w, cfg, True)
            assert p.shape[-1] == 256 * c and "retrieval_access_qk_pool" in aux
        return jnp.sum(y**2), y

    grad = jax.value_and_grad(read, (0, 1, 2), has_aux=True)
    for x, y in zip(jax.tree.leaves(grad(q, k, v, False)), jax.tree.leaves(grad(q, k, v, True))):
        np.testing.assert_allclose(x, y, atol=1e-5, rtol=1e-5)


def test_pt256_supervises_both_search_and_token_keys():
    from train.sft.loss import compute_doc_access_loss

    q = jnp.ones((1, 1, 1, 1))
    docs = jnp.array([[1, 1], [1, 0]], dtype=bool)
    inputs = {"docs_mask": docs, "pos_doc_mask": jnp.array([[1, 0]])}
    token = jnp.array([[1.0], [2.0], [3.0], [99.0]])
    pool = jnp.array([[1.5], [3.0]])

    def loss(token, pool):
        aux = {
            "retrieval_access_qk": [(q, token)],
            "retrieval_access_qk_pool": [(q, pool)],
            "effective_pool_mask": jnp.ones(2),
            "access_lse_chunk": 2,
        }
        return compute_doc_access_loss(aux, jnp.ones((1, 1)), inputs, None)

    value, (dt, dp) = jax.value_and_grad(loss, (0, 1))(token, pool)
    token_loss = np.logaddexp(np.logaddexp(1.0, 2.0), 3.0) - np.logaddexp(1.0, 2.0)
    pool_loss = np.logaddexp(1.5, 3.0) - 1.5
    np.testing.assert_allclose(value, (token_loss + pool_loss) / 2, atol=1e-6)
    assert dt[0, 0] < 0 and dp[0, 0] < 0 and dt[-1, 0] == 0


def test_full_topk_and_masks():
    from retrieval_layer.attention.layer import retrieval_lookup

    q = jax.random.normal(jax.random.key(1), (2, 3, 2, 4))
    k = jax.random.normal(jax.random.key(2), (8, 4))
    v = jax.random.normal(jax.random.key(3), (8, 5))
    mask = jnp.array([1, 1, 0, 1, 1, 0, 1, 1])
    cfg = {
        "retrieval_top_k": 8,
        "retrieval_approx_topk": False,
        "rms_norm_eps": 1e-6,
        "retrieval_score_activation": "softmax",
    }

    def read(q, k, v, dense, cfg=cfg):
        w = {"retrieval_k": k, "retrieval_v": v, "retrieval_k_norm": jnp.ones(4), "retrieval_mask": mask}
        p, y, _ = (retrieval_lookup_dense if dense else retrieval_lookup)(q, w, cfg, False)
        return y if dense else jnp.einsum("bntk,bntkv->bntv", p, y)

    a = read(q, k, v, False, cfg)
    b = read(q, k, v, True, cfg)
    np.testing.assert_allclose(a, b, rtol=1e-5, atol=2e-6)
    grad = lambda dense: jax.grad(
        lambda q, k, v: jnp.square(read(q, k, v, dense, cfg)).sum(), argnums=(0, 1, 2)
    )(q, k, v)
    for ga, gb in zip(grad(False), grad(True)):
        np.testing.assert_allclose(ga, gb, rtol=3e-5, atol=1e-5)
    w = {"retrieval_k": k, "retrieval_v": v, "retrieval_k_norm": jnp.ones(4), "retrieval_mask": jnp.zeros(8)}
    p, y, _ = retrieval_lookup_dense(q, w, cfg, True)
    assert np.isfinite(y).all() and np.array_equal(y, jnp.zeros_like(y))
    assert np.array_equal(p, jnp.zeros_like(p))

    def sparse_zero(q, k, v):
        p, vs, _ = retrieval_lookup(
            q,
            {
                "retrieval_k": k,
                "retrieval_v": v,
                "retrieval_k_norm": jnp.ones(4),
                "retrieval_mask": jnp.zeros(8),
            },
            cfg,
        )
        return jnp.einsum("bntk,bntkv->bntv", p, vs)

    y = sparse_zero(q, k, v)
    assert np.isfinite(y).all() and np.array_equal(y, jnp.zeros_like(y))
    for g in jax.grad(lambda q, k, v: jnp.square(sparse_zero(q, k, v)).sum(), argnums=(0, 1, 2))(q, k, v):
        assert np.isfinite(g).all() and np.array_equal(g, jnp.zeros_like(g))
    partial_w = {**w, "retrieval_mask": jnp.array([1, 1, 1, 1, 0, 0, 0, 0])}
    p, vs, _ = retrieval_lookup(q, partial_w, cfg)
    y = jnp.einsum("bntk,bntkv->bntv", p, vs)
    np.testing.assert_allclose(y, retrieval_lookup_dense(q, partial_w, cfg)[1], rtol=1e-5, atol=2e-6)
    # Both queries must see the same four valid slots, regardless of batch row.
    np.testing.assert_allclose(
        y,
        retrieval_lookup_dense(
            q,
            {**partial_w, "retrieval_k": k[:4], "retrieval_v": v[:4], "retrieval_mask": jnp.ones(4)},
            {**cfg, "retrieval_top_k": 4},
        )[1],
        rtol=1e-5,
        atol=2e-6,
    )
    for lookup in (retrieval_lookup, retrieval_lookup_dense):
        with np.testing.assert_raises_regex(ValueError, "per_query_isolation"):
            lookup(q, partial_w, {**cfg, "per_query_isolation": True})
    w["retrieval_mask"] = mask
    p, y, aux = retrieval_lookup_dense(q, w, {**cfg, "retrieval_top_k": 3}, True)
    np.testing.assert_allclose(
        aux["retrieval_dense_topk_probs"],
        jnp.take_along_axis(p, aux["retrieval_top_k_indices"], axis=-1),
    )
    assert aux["retrieval_top_k_indices"].shape[-1] == 3 and p.shape[-1] == 8
    masked_grad = jax.grad(
        lambda v: jnp.square(retrieval_lookup_dense(q, {**w, "retrieval_v": v}, cfg)[1]).sum()
    )(v)
    assert np.array_equal(np.array(masked_grad)[np.array(mask) == 0], np.zeros((2, 5)))


def test_sharded_masked_lookup(monkeypatch):
    if jax.default_backend() != "cpu" or len(jax.devices()) != 4:
        pytest.skip("requires four logical CPU devices")
    from jax.sharding import PartitionSpec
    from retrieval_layer.attention.bank import place_bank
    from retrieval_layer.attention import search

    mesh = jax.make_mesh((1, 4), ("data", "model"), axis_types=(AxisType.Explicit,) * 2)
    rng = np.random.default_rng(0)
    with jax.set_mesh(mesh):
        q = rng.normal(size=(1, 4, 2, 4)).astype("float32")
        k = rng.normal(size=(128, 4)).astype("float32")
        v = rng.normal(size=(128, 3)).astype("float32")
        mask = (np.arange(128) % 7) != 0
        bank = place_bank(k, v, mask, mesh, shard_axis="model", dtype=jnp.float32)
        assert len(bank.retrieval_v.addressable_shards) == 4 and bank.retrieval_k.addressable_shards[
            0
        ].data.shape == (
            32,
            4,
        )
        query = jax.device_put(q, PartitionSpec("data", "model", None, None))
        sc = np.where(mask, q @ k.T / 2, -np.inf)
        ids = np.argsort(-sc, axis=-1)[..., :4]
        prob = np.exp(np.take_along_axis(sc, ids, axis=-1))
        prob /= prob.sum(-1, keepdims=True)
        for budget in [2**31, 0]:
            monkeypatch.setattr(search, "SCORE_BUDGET", budget)
            w, vals, idx, _ = search.sharded_top_k_ip(
                query,
                bank.retrieval_k,
                bank.retrieval_v,
                4,
                retrieval_mask=bank.retrieval_mask,
                chunk_size=16,
                concrete_mesh=mesh,
                shard_axis="model",
            )
            np.testing.assert_array_equal(idx, ids)
            np.testing.assert_array_equal(vals, v[ids])
            np.testing.assert_allclose(w, prob, atol=1e-6)
