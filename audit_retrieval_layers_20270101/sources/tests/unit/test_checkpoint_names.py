"""The pinned releases and new checkpoints must restore the same ReLay parameters."""

from types import SimpleNamespace

import jax.numpy as jnp
import numpy as np
import optax
import orbax.checkpoint as ocp
import pytest
from omegaconf import OmegaConf

from train.rl.checkpoints import overlay_sources
from utils.artifacts.checkpoint import load_checkpoint, load_inference_checkpoint, resolve_train_cfg
from utils.artifacts.checkpoint_names import export_config, source_keys


def test_released_config(tmp_path):
    path = tmp_path / ".hydra"
    path.mkdir()
    (path / "config.yaml").write_text(
        "model:\n  name: qwen3_mem_embed\n  memory: {mem_layers: [34], mem_top_k: 64}\n"
        "trainer:\n  learning_rates: {mem: 0.0001}\n  training_stages:\n"
        "    - trainable_params: ['.*mem_.*']\n"
    )
    job = OmegaConf.create({"checkpoint_dir": str(tmp_path / "qwen3_mem_embed/100000")})
    config, _, step = resolve_train_cfg(job)
    assert step == 100000
    assert config.model.name == "relay_lm"
    assert config.model.retrieval == {"layers": [34], "top_k": 64}
    assert config.trainer.learning_rates.retrieval == 1e-4
    assert config.trainer.training_stages[0].trainable_params == [".*retrieval_.*"]


@pytest.mark.parametrize("prefix", ["mem_", "retrieval_"])
def test_orbax_reader_encoder_and_optimizer(tmp_path, prefix):
    weights = {
        f"main_model.layers.34.{prefix}q_proj": jnp.array([1.5]),
        f"embed_model.{prefix}k_proj": jnp.array([2.5]),
        "main_model.norm": jnp.array([3.5]),
    }
    current = {k.replace(prefix, "retrieval_"): value for k, value in weights.items()}
    empty = {k: jnp.zeros_like(v) for k, v in current.items()}
    adam = optax.adam(1e-4)
    _, moments = adam.update(weights, adam.init(weights))
    saved = dict(weights=weights, opt_state=moments, stage_idx=2)
    with ocp.CheckpointManager(tmp_path, ocp.StandardCheckpointer()) as manager:
        manager.save(5, args=ocp.args.StandardSave(saved))
        manager.wait_until_finished()
        reader = SimpleNamespace(weights=dict(empty))
        assert load_inference_checkpoint(manager, reader, 5) == 5
        assert reader.weights == current
        model = SimpleNamespace(weights=dict(empty))
        step, opt, stage = load_checkpoint(manager, model, adam.init(empty), return_stage_idx=True)
        assert (step, stage) == (5, 2)
        assert model.weights == current
        for key in weights:
            new_key = key.replace(prefix, "retrieval_")
            np.testing.assert_array_equal(opt[0].mu[new_key], moments[0].mu[key])
            np.testing.assert_array_equal(opt[0].nu[new_key], moments[0].nu[key])


def test_composite_warm_start(tmp_path):
    state = {"weights": {"embed_model.mem_v_proj": jnp.array([7.0])}}
    with ocp.CheckpointManager(tmp_path, item_names=["state"]) as manager:
        manager.save(5, args=ocp.args.Composite(state=ocp.args.PyTreeSave(state)))
        manager.wait_until_finished()
    model = SimpleNamespace(weights={"embed_model.retrieval_v_proj": jnp.zeros(1)})
    with ocp.CheckpointManager(tmp_path, ocp.StandardCheckpointer()) as manager:
        assert load_checkpoint(manager, model, None, resume_step=5) == (0, None)
        assert model.weights["embed_model.retrieval_v_proj"].item() == 7.0


def test_pinned_reader_and_overlay_names():
    config = export_config(dict(architectures=["Qwen3MemEmbedForCausalLM"], mem_top_k=64, retrieval_top_k=16))
    assert config == dict(architectures=["ReLayForCausalLM"], retrieval_top_k=16)
    key = "model.layers.34.memory.mem_q_proj.weight"
    assert source_keys([key]) == {"model.layers.34.retrieval_q_proj.weight": key}
    assert overlay_sources(["step", "embed_model.mem_k_proj", "main_model.layers.34.mem_o_norm"]) == {
        "embed_model.retrieval_k_proj": "embed_model.mem_k_proj"
    }
    with pytest.raises(ValueError, match="Duplicate"):
        source_keys(["mem_k_proj", "retrieval_k_proj"])
