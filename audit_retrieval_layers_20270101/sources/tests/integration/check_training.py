"""Single-device SFT and rollout/replay check on a tiny randomly initialized ReLay."""

from functools import partial
from pathlib import Path
import sys
import os
import shutil
import jax
import jax.numpy as jnp
from jax.sharding import PartitionSpec as P
import numpy as np
from omegaconf import OmegaConf
import optax

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from retrieval_layer.network import model as relay
from retrieval_layer.network.weights import add_retrieval_layer, add_kv_head
from retrieval_layer.network.qwen3 import init_kv
from retrieval_layer.network.weights import merge_weights, split_weights
from train.sft.trainer import Trainer
from train.sft.trainer import freeze_dict
from train.rl import train as rl
from train.rl.rollout import install_decode_lookup


def tower(rng):
    def random(*shape):
        return jnp.array(rng.normal(0, 0.10, shape), jnp.float32)

    w = {"embed_tokens": random(64, 32), "norm": jnp.ones(32)}
    for name in ["input_layernorm", "post_attention_layernorm", "q_norm", "k_norm"]:
        w["layers.0." + name] = jnp.ones(16 if name[1] == "_" else 32)
    for name in "qkv":
        w[f"layers.0.{name}_proj"] = random(2, 16, 32)
    w["layers.0.o_proj"] = random(32, 2, 16)
    for name in ["up", "gate", "down"]:
        w[f"layers.0.{name}_proj"] = random(32, 32)
    return w


def run(mesh):
    rng = np.random.default_rng(42)
    base = dict(
        num_hidden_layers=1,
        rms_norm_eps=1e-6,
        rope_theta=10000.0,
        tie_word_embeddings=True,
        hidden_size=32,
    )
    retrieval = OmegaConf.create(
        dict(
            placement="after_attention",
            layers=[0],
            num_heads=2,
            k_dim=16,
            v_dim=16,
            top_k=4,
            approx_topk=False,
            o_proj_zero_init=True,
        )
    )
    main, cfg = add_retrieval_layer(retrieval, dict(base, mask_type="causal"), tower(rng))
    enc = add_kv_head(tower(rng), cfg)
    ecfg = dict(base, mask_type="bidirectional")
    forward = partial(relay.forward, dict(main_model=cfg, embed_model=ecfg))
    w = merge_weights(["main_model", "embed_model"], [main, enc])
    w = jax.tree.map(lambda t: t.astype(jnp.float32), w)

    def batch(shape):
        return jax.device_put(rng.integers(0, 64, shape, dtype=np.int32), P("data", None))

    prompt, docs = batch((2, 8)), batch((4, 8))
    masks = dict(
        batch_mask=jnp.ones_like(prompt, bool),
        docs_mask=jnp.ones_like(docs, bool),
        pos_doc_mask=jax.device_put(np.array([[True, False], [False, True]]), P("data", None)),
    )
    opt = optax.adamw(1e-3)
    state = opt.init(w)
    aux = freeze_dict(dict(doc_access_loss=dict(enabled=True, weight=0.1, temperature=1.0)))
    query = "main_model.layers.0.retrieval_q_proj"
    key = "embed_model.retrieval_k_proj"
    original = {k: np.array(w[k]) for k in (query, key)}
    for step in range(2):
        w, state, ce, stats, bad_loss, bad_grad, norm, _ = Trainer._train_step(
            forward,
            opt,
            w,
            state,
            dict(batch=prompt, docs=docs),
            batch((2, 8)),
            masks,
            jnp.ones_like(prompt),
            1.0,
            aux,
        )
        access = stats["losses"]["doc_access_loss"]
        assert not bad_loss and not bad_grad and ce > 0 and access > 0 and norm > 0
        print(
            "SFT step",
            step + 1,
            "CE, access, grad norm",
            float(ce),
            float(access),
            float(norm),
            flush=True,
        )
    assert all(np.any(np.asarray(w[k]) != v) for k, v in original.items())
    print("PASS SFT", flush=True)
    main, enc = split_weights(w, ["main_model", "embed_model"])

    def encode(e):
        return relay.embed_forward(
            ecfg,
            docs,
            jax.tree.map(lambda t: t.astype(jnp.bfloat16), e),
            masks["docs_mask"],
        )[:2]

    (keys, values), pullback = jax.vjp(encode, enc)
    cfg.update(retrieval_lookup_chunk_size=16)
    os.environ["RELAY_SKIP_SCORES_AUX"] = "1"
    install_decode_lookup(segment=16)
    main.update(retrieval_k=keys, retrieval_v=values, retrieval_mask=masks["docs_mask"].reshape(-1))
    weights = merge_weights(["main_model"], [main])
    rl.REPLAY_KEY = "main_model.layers.0.retrieval_replay_idx"
    sampling = dict(temperature=1.0, top_k=20, top_p=0.95)
    kv, token, _, pm, pre, support = rl.prefill_many(
        forward,
        partial(init_kv, 1, 2, 16),
        weights,
        prompt,
        masks["batch_mask"],
        jax.random.key(2),
        max_seq_len=12,
        G=2,
        record_support=True,
        **sampling,
    )
    gen, lengths, _, idx, _, history = rl.decode_rec(
        forward,
        weights,
        jnp.int32(8),
        kv,
        token,
        pm,
        jax.random.key(3),
        jnp.int32(4),
        max_new=4,
        eos_ids=(99,),
        nq=2,
        retrieval_top_k=4,
        first_support=support,
        **sampling,
    )
    assert np.all(np.asarray(lengths) == 4)
    assert (np.asarray(history) == np.asarray(gen)[..., None]).any(-1).all()
    ro = dict(
        idxb=idx,
        pre_idx=pre,
        support=np.array(history),
        prompt=np.array(prompt),
        pmask=np.array(masks["batch_mask"]),
        gen=np.array(gen),
    )
    chunk = rl.make_replay_chunks(
        ro,
        np.arange(4),
        np.array(lengths),
        prompt_pad=8,
        max_new=4,
        group=2,
        chunk_size=4,
        pad_id=0,
        top_k=20,
    )[0]
    tokens, mask, indices, support = rl.place_replay_chunk(mesh, *chunk[4:])
    trainable = {query: weights.pop(query)}
    grad_fn, logp_fn = rl.make_grad_fn(forward, joint_encoder=True, **sampling)
    args = (trainable, weights, tokens, mask, indices)
    lp, entropy = logp_fn(*args, support)
    assert np.isfinite(np.asarray(lp[:, 7:])).all()
    gl = np.zeros((4, 12), np.float32)
    ge = np.zeros_like(gl)
    client = rl.TRLObjective()
    try:
        config = client.init(dict(learning_rate=3e-5, warmup_steps=5, max_grad_norm=1.0), 2, 300)
        assert config["loss_type"] == "dapo"
        # Synthetic verdicts replace the paid judge. Use real replay log-probabilities.
        with client.call("adv", rewards=np.array([0, 1, 1, 0], np.float32), G=2) as z:
            adv = z["adv"]
        with client.call(
            "grad",
            logps=np.asarray(lp[:, 7:]),
            mask=np.ones((4, 4), np.float32),
            adv=adv,
            num_items=16.0,
            entropies=np.asarray(entropy[:, 7:]),
        ) as z:
            gl[:, 8:] = z["grad"]
            ge[:, 8:] = z["grad_ent"]
        np.testing.assert_allclose(gl[:, 8:], np.broadcast_to(-adv[:, None] / 16, (4, 4)), atol=1e-6)
        print("PASS TRL DAPO on replayed tokens", flush=True)
    finally:
        client.p.stdin.close()
        client.p.wait(timeout=30)
        shutil.rmtree(client.tmp)
    loss, (g, bg) = grad_fn(
        *args,
        jax.device_put(gl, P("data", None)),
        jax.device_put(ge, P("data", None)),
        support,
    )
    (eg,) = pullback(
        (
            bg["main_model.retrieval_k"].astype(keys.dtype),
            bg["main_model.retrieval_v"].astype(values.dtype),
        )
    )
    norms = [float(optax.global_norm(tree)) for tree in (g, eg)]
    assert np.isfinite(loss) and all(np.isfinite(n) and n > 0 for n in norms), norms
    for params, grads, rate in [(trainable, g, 3e-5), (enc, eg, 1e-4)]:
        optimizer = optax.adamw(rate, weight_decay=0.0)
        update, _ = optimizer.update(grads, optimizer.init(params), params)
        updated = optax.apply_updates(params, update)
        delta = optax.global_norm(jax.tree.map(jnp.subtract, updated, params))
        assert np.isfinite(delta) and delta > 0
    print("PASS RL rollout, replay and reader/encoder gradients", norms, flush=True)


if __name__ == "__main__":
    print(jax.devices(), flush=True)
    mesh = jax.make_mesh(
        (1, 1),
        ("data", "model"),
        axis_types=(jax.sharding.AxisType.Explicit,) * 2,
        devices=jax.devices()[:1],
    )
    with jax.set_mesh(mesh):
        run(mesh)
