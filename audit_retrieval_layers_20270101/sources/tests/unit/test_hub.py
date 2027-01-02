"""Check Hub defaults and local overrides without a network connection."""

import inspect
from pathlib import Path

import httpx
import huggingface_hub
import pytest
from huggingface_hub.errors import RepositoryNotFoundError

from inference import ReLayLM
from relay_harness import ReLayHarness
from train.rl.__main__ import settings
from utils.artifacts import hub


@pytest.fixture
def downloads(monkeypatch, tmp_path):
    calls = []

    def download(**kwargs):
        calls.append(kwargs)
        return str(tmp_path)

    monkeypatch.setattr(huggingface_hub, "snapshot_download", download)
    return calls


def test_inference_defaults(downloads, tmp_path):
    for api in (ReLayLM, ReLayHarness):
        assert inspect.signature(api.from_pretrained).parameters["export_dir"].default == hub.RL300
    assert hub.resolve_export() == tmp_path
    assert downloads == [
        dict(
            repo_id="ragrawal36/relay-lm",
            repo_type="model",
            revision=hub.REVISIONS[hub.RL300],
            allow_patterns=["meta.json", "encoder.safetensors", "model/*"],
        )
    ]
    hub.resolve_export(tokenizer_only=True)
    assert downloads[-1]["allow_patterns"] == ["model/*.json", "model/merges.txt"]


@pytest.mark.parametrize("recipe", ["rl300", "frozen300"])
def test_rl_defaults(recipe, downloads, tmp_path):
    args, execute = settings([recipe])
    assert not execute and not downloads
    assert args.sft_ckpt == "ragrawal36/relay-lm-sft"
    assert args.heldout_cohort_dir == "ragrawal36/relay-lm-eval-multihop"
    assert hub.resolve_cohorts(args.heldout_cohort_dir) == tmp_path / "cohorts"
    assert downloads[-1]["repo_type"] == "dataset"
    assert downloads[-1]["allow_patterns"] == ["cohorts/*.json"]
    assert hub.resolve_sft(args.sft_ckpt) == str(tmp_path / hub.SFT_STEP)
    assert downloads[-1]["allow_patterns"] == [".hydra/config.yaml", f"{hub.SFT_STEP}/*"]


def test_local_overrides_and_gcs(downloads, tmp_path, monkeypatch):
    assert hub.resolve_export(tmp_path) == tmp_path
    assert hub.resolve_export("missing/path") == Path("missing/path")
    assert hub.resolve_sft(tmp_path) == str(tmp_path)
    assert hub.resolve_sft("gs://bucket/run/100000") == "gs://bucket/run/100000"
    assert hub.resolve_cohorts(tmp_path) == tmp_path
    assert not downloads
    monkeypatch.delenv("HF_USERNAME", raising=False)
    assert hub.dataset_namespace() == "ragrawal36"
    monkeypatch.setenv("HF_USERNAME", str(tmp_path))
    assert hub.dataset_namespace() == str(tmp_path)


def test_missing_hub_access(monkeypatch):
    def deny(**kwargs):
        response = httpx.Response(404, request=httpx.Request("GET", "https://huggingface.co"))
        raise RepositoryNotFoundError("private", response=response)

    monkeypatch.setattr(huggingface_hub, "snapshot_download", deny)
    with pytest.raises(RuntimeError, match="hf auth login"):
        hub.resolve_export()


def test_pinned_revisions_and_training_namespace():
    from data.training.download import sources_from_dataset_cfg

    for sha in hub.REVISIONS.values():
        assert len(sha) == 40 and len(bytes.fromhex(sha)) == 20
    sources = sources_from_dataset_cfg("qa_hard_neg_think_sft4b")
    assert {s.repo for s in sources} == {
        "ragrawal36/relay-lm-sft-scienceqa",
        "ragrawal36/relay-lm-sft-diverseqa",
        "ragrawal36/relay-lm-sft-misc-qa",
        "ragrawal36/relay-lm-sft-synthetic-multihop",
    }
    assert set(hub.REVISIONS) == {
        hub.RL300,
        hub.SFT100K,
        hub.RL_TRAIN,
        hub.HELDOUT,
        hub.BEAM,
        hub.RULER,
        *(s.repo for s in sources),
    }


def test_rl_config_and_local_files(monkeypatch, tmp_path):
    import datasets

    monkeypatch.delenv("HF_USERNAME", raising=False)
    monkeypatch.setattr(datasets, "load_dataset", lambda *a, **kw: (a, kw))
    for name in ("musique", "hotpotqa", "2wikimultihopqa"):
        for part in ("qa", "docs"):
            args, kwargs = hub.load_rl_split(name, part, streaming=True)
            assert args == ("ragrawal36/relay-lm-rl", f"{name}-{part}")
            assert kwargs == dict(split="train", streaming=True, revision=hub.REVISIONS[hub.RL_TRAIN])
    path = tmp_path / "musique-qa" / "train.parquet"
    path.parent.mkdir()
    path.touch()
    assert hub.load_rl_split("musique", "qa", namespace=tmp_path)[1]["data_files"] == str(path)
    assert hub.load_rl_split("musique", "docs", namespace=tmp_path)[0] == ("json",)


def test_pinned_eval_file(monkeypatch, tmp_path):
    calls = []

    def fetch(repo, filename, **kwargs):
        calls.append((repo, filename, kwargs))
        return str(tmp_path / filename)

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", fetch)
    for repo in (hub.HELDOUT, hub.BEAM, hub.RULER):
        assert hub.evaluation_file(repo, "test") == tmp_path / "test"
        assert calls[-1] == (repo, "test", dict(repo_type="dataset", revision=hub.REVISIONS[repo]))
