"""Check RL process isolation, rollout/replay sampling and training rewards."""

import os
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

import jax
import jax.numpy as jnp
import numpy as np
import pytest
from jax.sharding import AxisType
from jax.sharding import PartitionSpec as P

from train.rl.rollout import filtered_logits, sample_fast
from train.rl.train import TRLObjective, _tok_logp_entropy, decode_rec


def test_rl_xla_defaults():
    from train.rl.__main__ import configure_environment

    with patch.dict(os.environ):
        os.environ.pop("XLA_FLAGS", None)
        configure_environment()
        assert os.environ["XLA_FLAGS"] == "--xla_gpu_enable_command_buffer="
        os.environ["XLA_FLAGS"] = "--xla_force_host_platform_device_count=4"
        configure_environment()
        configure_environment()
        assert os.environ["XLA_FLAGS"].split() == [
            "--xla_force_host_platform_device_count=4", "--xla_gpu_enable_command_buffer="
        ]
        os.environ["XLA_FLAGS"] = "--xla_gpu_enable_command_buffer=FUSION"
        configure_environment()
        assert os.environ["XLA_FLAGS"] == "--xla_gpu_enable_command_buffer=FUSION"


def test_rollout_support_includes_truncated_rows_and_excludes_padding():
    from train.rl.joint_encoder import TrainingInvariantError
    from train.rl.train import validate_rollout_support

    tokens = np.array([[0, 9, 0], [7, 3, 0]])
    lengths = np.array([2, 3])
    support = np.array([[[0, 1], [9, -1], [-1, -1]], [[7, 4], [3, 1], [2, 0]]])
    validate_rollout_support(tokens, lengths, support)
    support[1, 2] = -1
    with pytest.raises(TrainingInvariantError, match="row 1, token 2"):
        validate_rollout_support(tokens, lengths, support)


def test_trl_child_runs_on_cpu_with_current_python(monkeypatch):
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "1,2")
    with patch.object(subprocess, "Popen") as launch, patch("tempfile.mkdtemp"):
        TRLObjective()
    assert launch.call_args.args[0][0] == sys.executable
    assert launch.call_args.kwargs["env"]["CUDA_VISIBLE_DEVICES"] == ""
    assert os.environ["CUDA_VISIBLE_DEVICES"] == "1,2"


def test_replay_uses_recorded_rollout_support():
    mesh = jax.make_mesh(
        (1, 1),
        ("data", "model"),
        devices=jax.devices("cpu")[:1],
        axis_types=(AxisType.Explicit, AxisType.Explicit),
    )
    with jax.set_mesh(mesh):
        rollout = jax.device_put(jnp.array([[2.0, 1.5, 0.0, -3.0]], jnp.bfloat16), P("data", None))
        key = jax.random.key(1)
        temperature, top_k, top_p = 0.7, 3, 0.8
        token, support = sample_fast(rollout, key, temperature, top_k, top_p, return_support=True)
        np.testing.assert_array_equal(token, sample_fast(rollout, key, temperature, top_k, top_p))
        scaled, ids = filtered_logits(rollout, temperature, top_k, top_p)
        np.testing.assert_array_equal(support, jnp.where(jnp.isfinite(scaled), ids, -1))
        assert int((support >= 0).sum()) == 2

        def step_forward(tokens, params, *, kv, pos, pad_mask, collect_aux):
            return SimpleNamespace(
                logits=rollout[:, None],
                kv=kv,
                aux={"retrieval_top_k_indices": (jnp.zeros((1, 1, 1, 1), jnp.int32),)},
            )

        mask = jax.device_put(jnp.ones((1, 4), bool), P("data", None))
        generated, lengths, _, _, _, history = decode_rec(
            step_forward,
            {},
            jnp.int32(1),
            None,
            token,
            mask,
            key,
            jnp.int32(2),
            max_new=3,
            temperature=temperature,
            top_k=top_k,
            top_p=top_p,
            eos_ids=(99,),
            nq=1,
            retrieval_top_k=1,
            first_support=support,
        )
        assert int(lengths[0]) == 3
        assert np.asarray((history == generated[..., None]).any(axis=-1)).all()
        from train.rl.train import validate_rollout_support

        validate_rollout_support(np.asarray(generated), np.asarray(lengths), np.asarray(history))

        # The replay strongly favors a token that rollout's nucleus masked.
        logits = jax.device_put(
            jnp.array([[[1.0, 0.5, 9.0, -3.0], [1.0, 1.0, 1.0, 1.0]]]),
            P("data", None, None),
        )
        tokens = jax.device_put(jnp.concatenate([jnp.zeros_like(token), token], axis=-1), P("data", None))

        def replay(_, params, **kwargs):
            return SimpleNamespace(logits=params["logits"])

        def evaluate(values, captured):
            return _tok_logp_entropy(
                replay,
                temperature,
                {"logits": values},
                tokens,
                tokens >= 0,
                top_k=top_k,
                top_p=top_p,
                support=captured,
            )

        assert not np.isfinite(evaluate(logits, None)[0]).all()
        logp, entropy = evaluate(logits, support[:, None])
        expected = jax.nn.log_softmax(logits[0, 0, :2] / temperature)
        np.testing.assert_allclose(logp[0, 0], expected[int(token[0, 0])], rtol=1e-6)
        np.testing.assert_allclose(entropy[0, 0], -(jnp.exp(expected) * expected).sum(), rtol=1e-6)
        gradient = jax.grad(lambda values: evaluate(values, support[:, None])[0].sum())(logits)
        assert np.isfinite(gradient).all()
        assert np.all(np.asarray(gradient[0, 0, :2]) != 0)
        np.testing.assert_array_equal(gradient[0, 0, 2:], 0)


def test_release_training_reward():
    from train.rl.__main__ import settings
    from train.rl.rewards import soft_overlong_penalty

    for name in ("rl300", "frozen300"):
        args, _ = settings([name, "--sft-ckpt", "sft", "--cohorts", "cohorts"])
        penalty = soft_overlong_penalty(
            np.array([640, 832, 1024]),
            args.max_new,
            args.overlong_cache,
            args.overlong_weight,
        )
        np.testing.assert_allclose(np.ones(3) + penalty, [1, 0.9, 0.8])
