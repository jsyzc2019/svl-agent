import jax
import jax.numpy as jnp
import numpy as np
import pytest
from jax.sharding import AxisType
from jax.sharding import PartitionSpec as P

from train.sft.loss import (
    compute_aux_losses,
    compute_doc_access_loss,
)
from retrieval_layer.network import model as relay_lm
from retrieval_layer.network import qwen3
from retrieval_layer.attention.layer import retrieval_lookup_chunked
from retrieval_layer.network.weights import init_lora
from train.rl.joint_encoder import make_functions
from train.sft.trainer import process_train_pairs


@pytest.mark.parametrize("encoder", [False, True], ids=["decoder", "joint-encoder"])
def test_all_linear_forward_and_gradients(encoder):
    mesh = jax.make_mesh(
        (1, 1),
        ("data", "model"),
        devices=jax.devices("cpu")[:1],
        axis_types=(AxisType.Explicit, AxisType.Explicit),
    )
    shapes = {
        "q_proj": (4, 4, 12),
        "k_proj": (2, 4, 12),
        "v_proj": (2, 4, 12),
        "o_proj": (12, 4, 4),
        "gate_proj": (24, 12),
        "up_proj": (24, 12),
        "down_proj": (12, 24),
    }
    cfg = dict(
        rms_norm_eps=1e-6,
        rope_theta=10000,
        num_hidden_layers=1,
        tie_word_embeddings=True,
        mask_type="bidirectional" if encoder else "causal",
    )
    lora = dict(enabled=True, rank=64, alpha=32, params=[rf"\.{name}$" for name in shapes])
    with jax.set_mesh(mesh):

        def random_weight(seed, shape):
            return jax.random.normal(jax.random.key(seed), shape, dtype=jnp.float32).astype(jnp.bfloat16)

        base = {
            f"layers.0.{name}": random_weight(i, shape) * 0.2
            for i, (name, shape) in enumerate(shapes.items())
        }
        for name, dim in (
            ("input_layernorm", 12),
            ("post_attention_layernorm", 12),
            ("q_norm", 4),
            ("k_norm", 4),
        ):
            base[f"layers.0.{name}"] = jnp.ones(dim, dtype=jnp.bfloat16)
        base.update(
            embed_tokens=random_weight(20, (32, 12)),
            norm=jnp.ones(12, dtype=jnp.bfloat16),
        )
        if encoder:
            base.update(
                retrieval_k_proj=random_weight(21, (12, 6)),
                retrieval_v_proj=random_weight(22, (12, 8)),
            )

        initialized = init_lora(dict(base), lora, qwen3.get_sharding)
        adapters = {k: v for k, v in initialized.items() if k not in base}
        assert len(adapters) == 14
        assert adapters["layers.0.o_a_proj"].shape == (64, 16)
        assert adapters["layers.0.k_b_proj"].shape == (8, 64)
        for name, value in adapters.items():
            if name.endswith("_b_proj"):
                assert np.all(np.asarray(value) == 0)

        tokens = jax.device_put(jnp.array([[1, 4, 8, 9, 5]]), P("data", None))
        mask = jax.device_put(jnp.ones(tokens.shape, dtype=bool), P("data", None))

        def forward(config, weights):
            if encoder:
                encode, _ = make_functions(config)
                return encode({f"embed_model.{k}": v for k, v in weights.items()}, tokens, mask)[:2]
            return (qwen3.forward(config, tokens, weights, mask).logits,)

        enabled = {**cfg, "lora": lora}
        for plain, adapted in zip(forward(cfg, base), forward(enabled, initialized), strict=True):
            np.testing.assert_array_equal(
                np.asarray(plain).view(np.uint16), np.asarray(adapted).view(np.uint16)
            )

        nonzero = {
            name: random_weight(30 + i, value.shape) * 0.03 if name.endswith("_b_proj") else value
            for i, (name, value) in enumerate(adapters.items())
        }

        def loss(trainable):
            outputs = forward(enabled, {**base, **trainable})
            return sum(
                (out.astype(jnp.float32) * random_weight(60 + i, out.shape)).sum()
                for i, out in enumerate(outputs)
            )

        gradients = jax.grad(loss)(nonzero)
        for name, gradient in gradients.items():
            assert bool(jnp.all(jnp.isfinite(gradient))), name
            assert bool(jnp.any(gradient != 0)), name


def pairs():
    tokens = {
        "batch": jnp.ones((1, 2), dtype=jnp.int32),
        "docs": jnp.ones((2, 2), dtype=jnp.int32),
        "chunk_doc_ids": jnp.array([11, 11]),
        "chunk_positions": jnp.array([0, 3]),
    }
    masks = {
        "batch_mask": jnp.ones((1, 2), dtype=bool),
        "loss_mask": jnp.ones((1, 2), dtype=bool),
        "docs_mask": jnp.ones((2, 2), dtype=bool),
        "pos_doc_mask": jnp.array([[True, False]]),
    }
    return process_train_pairs(tokens, masks)


class EncoderReached(Exception):
    pass


def check_encoder_metadata(cfg, docs, weights, pad_mask, *, doc_ids, chunk_positions):
    np.testing.assert_array_equal(doc_ids, [11, 11])
    np.testing.assert_array_equal(chunk_positions, [0, 3])
    raise EncoderReached


def test_forward_receives_chunk_metadata(monkeypatch):
    inputs, _, masks, _ = pairs()
    monkeypatch.setattr(relay_lm, "embed_forward", check_encoder_metadata)
    with pytest.raises(EncoderReached):
        relay_lm.forward({"main_model": {}, "embed_model": {}}, inputs, {}, pad_mask=masks)


@pytest.mark.parametrize("aux", [None, {}, {"retrieval_scores": [], "retrieval_access_qk": ()}])
def test_enabled_doc_access_requires_scores(aux):
    config = {"doc_access_loss": {"enabled": True, "weight": 0.1}}
    with pytest.raises(ValueError, match="doc_access_loss requires retrieval_scores or retrieval_access_qk"):
        compute_aux_losses(aux, None, None, None, config)
    config["doc_access_loss"]["weight"] = 0
    assert compute_aux_losses(aux, None, None, None, config)["total"] == 0


@pytest.mark.parametrize("route", ["full", "fused"])
def test_document_access_excludes_misses(route):
    mesh = jax.make_mesh((1, 1), ("data", "model"), axis_types=(jax.sharding.AxisType.Explicit,) * 2)
    docs = jnp.array([[True], [True], [False], [True]])
    pos = jnp.array([[True, False], [True, False]])
    query = jnp.ones((2, 1, 1, 1))
    keys = jnp.array([[1.0], [2.0], [3.0], [4.0]])

    def loss(q, mask):
        inputs = {"docs_mask": docs, "pos_doc_mask": pos}
        if route == "fused":
            aux = {"retrieval_access_qk": [(q, keys)], "access_lse_chunk": 2}
        else:
            aux = {"retrieval_scores": [q * keys[:, 0]]}
        return compute_doc_access_loss(aux, mask, inputs, None)

    with jax.set_mesh(mesh):
        value, grad = jax.value_and_grad(loss)(query, jnp.ones((2, 1), dtype=bool))
        hit_only = loss(query, jnp.array([[True], [False]]))
        miss_value, miss_grad = jax.value_and_grad(loss)(query, jnp.array([[False], [True]]))
    assert value > 0
    np.testing.assert_allclose(value, hit_only)
    assert grad[0, 0, 0, 0] != 0
    np.testing.assert_array_equal(grad[1], 0)
    np.testing.assert_array_equal(miss_value, 0)
    np.testing.assert_array_equal(miss_grad, 0)


@pytest.mark.parametrize("per_query", [False, True])
def test_chunked_mask_slots_at_half_temperature(per_query):
    q = jnp.ones((2, 1, 1, 2))
    keys = jnp.array([[1.0, 1.0], [9.0, 9.0], [8.0, 8.0]])
    values = jnp.array([[3.0], [90.0], [80.0]])
    mask = jnp.array([True, False, False])
    if per_query:
        mask = jnp.stack([mask, jnp.zeros_like(mask)])
    cfg = {
        "retrieval_k_prenormed": True,
        "retrieval_top_k": 3,
        "retrieval_lookup_chunk_size": 2,
        "retrieval_softmax_temp": 0.5,
    }

    def read(q, keys, values, mask):
        weights, selected, _ = retrieval_lookup_chunked(
            q, {"retrieval_k": keys, "retrieval_v": values, "retrieval_mask": mask}, cfg
        )
        return jnp.sum(weights[..., None] * selected, axis=-2)

    actual = read(q, keys, values, mask)
    np.testing.assert_array_equal(actual.reshape(-1), [3, 0 if per_query else 3])
    empty = jnp.zeros_like(mask)
    np.testing.assert_array_equal(read(q, keys, values, empty), 0)
    for grad in jax.grad(lambda *args: read(*args, empty).sum(), argnums=(0, 1, 2))(q, keys, values):
        np.testing.assert_array_equal(grad, 0)


def test_retrieval_group_covers_both_towers():
    from train.sft.optimizer import parameter_group

    assert parameter_group("main_model.layers.34.retrieval_q_proj") == "retrieval"
    assert parameter_group("embed_model.retrieval_k_proj") == "retrieval"
    assert parameter_group("main_model.layers.34.q_proj") == "main"
    assert parameter_group("embed_model.layers.0.k_proj") == "embed"
