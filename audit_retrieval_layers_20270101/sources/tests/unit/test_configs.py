"""Check training launchers and Hydra recipes without loading model weights."""

import json
import shlex
import subprocess
import sys

import pytest
from hydra import compose, initialize_config_dir
from omegaconf import OmegaConf

from ablations.train.recipes import LAYERS, ROOT, VARIANTS, overrides


def test_sft_entry_point():
    cmd = [sys.executable, "-m", "train.sft"]
    cfg = OmegaConf.create(subprocess.check_output([*cmd, "--cfg", "job"], cwd=ROOT, text=True))
    assert cfg.trainer.steps == 100_000
    assert cfg.model.name == "relay_lm"
    assert cfg.model.retrieval.layers == [34] and cfg.model.retrieval.top_k == 64
    assert cfg.trainer.learning_rates.retrieval == 1e-4

    preview = subprocess.check_output(
        [sys.executable, "-m", "ablations.train", "L34", "--dry-run"], cwd=ROOT, text=True
    )
    args = shlex.split(preview)
    assert args[:3] == cmd
    cfg = OmegaConf.create(subprocess.check_output([*args, "--cfg", "job"], cwd=ROOT, text=True))
    assert cfg.trainer.steps == 10_000
    assert cfg.trainer.run_name == "sft10k_L34_seed42"


def test_rl_entry_point(monkeypatch):
    monkeypatch.delenv("RELAY_TRL", raising=False)
    preview = subprocess.check_output(
        [sys.executable, "-m", "train.rl", "frozen300", "--sft-ckpt", "sft", "--cohorts", "inputs"],
        cwd=ROOT,
        text=True,
    )
    args = json.loads(preview)
    assert args["steps"] == 300 and args["freeze_encoder_control"]
    assert args["datasets"] == "musique,hotpotqa,2wikimultihopqa"
    assert args["trl_python"] == sys.executable


@pytest.fixture(scope="module")
def recipes():
    with initialize_config_dir(config_dir=str(ROOT / "configs"), version_base="1.2"):
        return {
            arm: compose(config_name="experiments/train", overrides=overrides(arm, 43, "2026-11-01-03-00-34"))
            for arm in [*LAYERS, *VARIANTS]
        }


def test_paper_defaults(recipes):
    assert len({cfg.trainer.run_name for cfg in recipes.values()}) == len(recipes) == 31
    for arm, cfg in recipes.items():
        assert cfg.model.main_model.model_id == "Qwen/Qwen3-4B"
        retrieval = cfg.model.retrieval
        expected = [int(x) for x in arm.split("L")[1:]] if arm.startswith("L") else [34]
        assert retrieval.layers == expected
        assert retrieval.num_heads == 4
        if arm.startswith("PT256c"):
            assert retrieval.pool_search == 256 and retrieval.pool_read_kchunk == 64
            assert retrieval.top_k == 256 * int(arm[-1])
        else:
            assert retrieval.top_k == 64
        assert (retrieval.attention_mode == "dense") == (arm == "dense")
        assert retrieval.get("dense_chunked", False) == (arm == "dense")
        assert retrieval.approx_topk and retrieval.o_proj_zero_init
        assert retrieval.fused_access_loss and retrieval.gather_topk_grad and retrieval.topk_t_chunk == 32
        assert cfg.dataset.shuffle_seed == 43 and cfg.dataset.batch_size == 16
        t = cfg.trainer
        assert t.run_start_time == "2026-11-01-03-00-34"
        assert t.adam_b2 == 0.98 and t.checkpoint_interval == 500 and not t.evals
        stages = t.training_stages
        assert all(s.warmup_steps == 100 for s in stages)
        assert stages[-1].max_step == t.steps == 10000
        assert stages[-1].lr_schedule == "cosine" and stages[-1].min_lr == 0.0


def test_stage_schedule_and_freezing(recipes):
    retrieval = [".*retrieval_.*"]
    encoder = [".*retrieval_.*", ".*embed_model.*"]
    llm = [".*main_model.*"]
    baseline = [retrieval, encoder, encoder, encoder + llm]
    for arm, params in {
        "L34": baseline,
        "no-stage-1": baseline[1:],
        "no-stage-2": [retrieval, encoder, encoder + llm],
        "no-stage-3": [retrieval, encoder, encoder + llm],
        "single-stage": [encoder + llm],
        "freeze-llm": [retrieval, encoder, encoder, encoder],
        "freeze-encoder": [retrieval, retrieval, retrieval, retrieval + llm],
        "freeze-both": [retrieval] * 4,
    }.items():
        stages = recipes[arm].trainer.training_stages
        assert [s.trainable_params for s in stages] == params
        assert [s.max_step for s in stages[:-1]] == list(range(1000, 1000 * len(params), 1000))
        ce_start = {"no-stage-1": 1, "no-stage-2": 1, "single-stage": 0}.get(arm, 2)
        assert [s.ce_weight for s in stages] == [int(i >= ce_start) for i in range(len(params))]
        assert all(s.aux_losses.doc_access_loss.weight == 0.1 for s in stages)


def test_access_off_uses_ce_from_step_one(recipes):
    for arm, weight in {
        "access-off": 0,
        "access-0": 0,
        "access-0.01": 0.01,
        "L34": 0.1,
        "access-1": 1,
    }.items():
        stages = recipes[arm].trainer.training_stages
        early = 0 if arm == "access-off" else 0.1
        assert [s.aux_losses.doc_access_loss.weight for s in stages] == [
            early,
            early,
            weight,
            weight,
        ]
        assert [s.ce_weight for s in stages] == ([1] * 4 if arm == "access-off" else [0, 0, 1, 1])


def test_qa_prompt_default(tmp_path):
    from data.training.packing import read_prompt

    assert read_prompt(None) == "{question}\n"
    path = tmp_path / "prompt.txt"
    path.write_text("Ask {question}")
    assert read_prompt(path) == "Ask {question}"


def test_packed_training_and_streaming_bank():
    import numpy as np
    from data.corpus.documents import DocumentsDataset
    from data.training.packing import make_normalizer, pack_docs

    class Tokens:
        pad_token_id = 0
        eos_token = "!"

        def __call__(self, text, **kwargs):
            return {"input_ids": np.array([[ord(c) for c in text]])}

    row = make_normalizer({}, None, "|", 0.95, 1)(
        dict(pos_doc="abcd", neg_doc="x|y", neg_scores="0.1|0.99")
    )
    assert row["neg_doc"] == ["x"]
    packed, masks, pos, docs, offsets = pack_docs(
        Tokens(), row["pos_doc"], row["neg_doc"], 4, 3, pos_aug_max_offset=0
    )
    assert pos.tolist() == [1, 1, 0, 0] and docs.tolist() == [0, 0, 1, -1]
    assert offsets.tolist() == [0, 1, 0, 0]
    batches = list(DocumentsDataset(Tokens(), "test", batch_size=2, chunk_size=3,
        records=[{"text":"abcd", "id":7}, {"text":""}, {"text":"x","id":9}]).generator())
    ids, valid, source = map(np.concatenate, zip(*batches))
    assert source.tolist() == [7, 7, 9]
    np.testing.assert_array_equal(ids, packed[:3])
    np.testing.assert_array_equal(valid, masks[:3])
