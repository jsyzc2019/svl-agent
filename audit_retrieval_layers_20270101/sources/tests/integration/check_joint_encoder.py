"""CPU regression checks for compact-bank chain rule and resumable joint state.

USE_TORCH=0 JAX_PLATFORMS=cpu python tests/integration/check_joint_encoder.py
"""

from pathlib import Path
import sys
import tempfile

import jax
import jax.numpy as jnp
from jax.sharding import Mesh
import numpy as np
import optax

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from train.rl.joint_encoder import JointEncoder
from train.rl.checkpoints import save_training_state, restore_training_state
from train.rl.rollout import _two_stage


def main():
    mesh = Mesh(np.array(jax.devices()).reshape(-1, 1), ("data", "model"))
    jax.set_mesh(mesh)
    rng = np.random.default_rng(5)
    ids = rng.integers(1, 20, (16, 256), dtype=np.int32)
    masks = rng.random(ids.shape) > 0.4
    masks[2] = False  # An empty chunk must not shift subsequent compact offsets.
    masks[-1, 20:] = False
    params = {
        "embed_model.retrieval_k_proj": jnp.array([0.1, 0.2]),
        "embed_model.retrieval_v_proj": jnp.array([0.3, -0.4]),
    }

    @jax.jit
    def encode(p, x, m):
        # Context within the complete chunk affects every valid output position.
        context = (x * m).sum(1, keepdims=True) / jnp.maximum(m.sum(1, keepdims=True), 1)
        h = (x + context).reshape(-1, 1)
        return (
            h * p["embed_model.retrieval_k_proj"],
            h * p["embed_model.retrieval_v_proj"],
            m.reshape(-1),
        )

    @jax.jit
    def vjp(tr, fr, x, m, gk, gv):
        def loss(p):
            k, v, _ = encode({**fr, **p}, x, m)
            return (k * gk).sum() + (v * gv).sum()

        return jax.value_and_grad(loss)(tr)

    joint = JointEncoder({}, params, mesh, batch_size=8)
    joint.encode, joint.vjp = encode, vjp
    joint.register("toy", ids, masks)
    bank = joint.refresh("toy")
    assert len(bank["mask"]) == masks.sum()
    gk, gv = [rng.normal(size=bank["k"].shape).astype(np.float32) for _ in range(2)]
    actual = joint.gradients(
        "toy",
        {"main_model.retrieval_k": jnp.asarray(gk), "main_model.retrieval_v": jnp.asarray(gv)},
    )
    dense_k = np.zeros((ids.size, 2), np.float32)
    dense_v = dense_k.copy()
    dense_k[masks.reshape(-1)] = gk
    dense_v[masks.reshape(-1)] = gv
    _, expected = vjp(params, {}, ids, masks, dense_k, dense_v)
    for k in actual:
        np.testing.assert_allclose(actual[k], expected[k], rtol=1e-5)
    joint.changed(params)
    assert joint.bank_versions["toy"] != joint.version
    joint.refresh("toy")
    assert joint.bank_versions["toy"] == joint.version
    print("PASS compact cotangents recover full-chunk encoder chain rule, including empty chunks")

    opt = optax.adam(3e-6)
    state = opt.init(params)
    _, state = opt.update(actual, state, params)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "step1.npz"
        np.savez(path, step=1, **{k: np.asarray(v) for k, v in params.items()})
        save_training_state(path, state, jax.random.PRNGKey(3), 1, {"toy": 32}, 1)
        restored = restore_training_state(path, opt.init(params))
        assert restored["opt_steps"] == 1 and restored["cursor"] == {"toy": 32}
        for a, b in zip(jax.tree.leaves(state), jax.tree.leaves(restored["opt_state"])):
            np.testing.assert_array_equal(a, b)
        for file in (path, path.with_suffix(".state.pkl")):
            original = file.read_bytes()
            file.write_bytes(original + b"corrupt")
            try:
                restore_training_state(path, opt.init(params))
            except ValueError as exc:
                if str(exc) != f"Checkpoint checksum mismatch: {file}":
                    raise
            else:
                raise AssertionError(f"Corrupt checkpoint accepted: {file}")
            finally:
                file.write_bytes(original)
    print("PASS Adam/RNG/cursor restore and mismatched-checkpoint rejection")

    scores = jnp.asarray(rng.normal(size=(2, 3, 1, 2071)).astype(np.float32))
    values, indices = _two_stage(scores, 64, 1024)
    ref_values, ref_indices = jax.lax.top_k(scores, 64)
    np.testing.assert_array_equal(indices, ref_indices)
    np.testing.assert_array_equal(values, ref_values)
    print("PASS fast segmented top-k equals exact top-k with a partial final segment")


if __name__ == "__main__":
    main()
