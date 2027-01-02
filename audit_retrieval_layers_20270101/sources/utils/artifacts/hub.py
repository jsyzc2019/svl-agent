"""Pinned ReLay artifacts. Explicit local inputs never require access to the Hub."""

import os
from pathlib import Path

from utils.artifacts.checkpoint_names import SFT_STEP

RL300 = "ragrawal36/relay-lm"
SFT100K = "ragrawal36/relay-lm-sft"
RL_TRAIN = "ragrawal36/relay-lm-rl"
HELDOUT = "ragrawal36/relay-lm-eval-multihop"
BEAM = "ragrawal36/relay-lm-eval-beam"
RULER = "ragrawal36/relay-lm-eval-ruler"

REVISIONS = {
    RULER: "e787a324457a341d200bb7f46362eb7293371749",
    BEAM: "1f787ee2ac5df31fe46fec989f39a1d3ad4ff748",
    RL300: "2b2f8c472a13c36574d1f39c0e23bd3d77a3f56a",
    SFT100K: "b9770147b080a022e0ca974d70d5d73fdf9e7e16",
    RL_TRAIN: "2fb05771c4fe6201576b8f41949144f8f3f03d95",
    HELDOUT: "7db3c03dc11358f9f589cd1c5170d96b23af2630",
    "ragrawal36/relay-lm-sft-scienceqa": "263e8fbe47d08963bb4dff83e2a0dbca2c787b86",
    "ragrawal36/relay-lm-sft-diverseqa": "76eef08d9930bfcfc194f47c8f59f58d6fd2e49a",
    "ragrawal36/relay-lm-sft-misc-qa": "59580670084e22d4f4f8c9bdd51036a988373242",
    "ragrawal36/relay-lm-sft-synthetic-multihop": "dab4298536ab28f666e9070d7cfdd900fe5fe184",
}


def dataset_namespace() -> str:
    """The prepared QA splits also support a local folder or another Hub owner."""
    return os.getenv("HF_USERNAME") or "ragrawal36"


def load_rl_split(name, part, *, namespace=None, streaming=False):
    """Read a paired RL configuration, retaining local and custom-owner overrides."""
    from datasets import load_dataset

    if name not in ("musique", "hotpotqa", "2wikimultihopqa") or part not in ("qa", "docs"):
        raise ValueError(f"Unknown RL split: {name}-{part}")
    owner = namespace or dataset_namespace()
    config = f"{name}-{part}"
    root = Path(owner).expanduser()
    if root.is_dir():
        path = root / config / "train.parquet"
        if path.is_file():
            return load_dataset("parquet", data_files=str(path), split="train", streaming=streaming)
        path = root / f"msa-{config}-with-ids" / "train.jsonl"
        return load_dataset("json", data_files=str(path), split="train", streaming=streaming)
    if owner != RL_TRAIN.split("/")[0]:
        # Existing custom namespaces store a separate repository per split.
        return load_dataset(f"{owner}/msa-{config}-with-ids", split="train", streaming=streaming)
    return load_dataset(RL_TRAIN, config, split="train", streaming=streaming, revision=REVISIONS[RL_TRAIN])


def evaluation_file(repo: str, filename: str) -> Path:
    """Fetch only the selected task or split of a versioned benchmark."""
    from huggingface_hub import hf_hub_download

    return Path(hf_hub_download(repo, filename, repo_type="dataset", revision=REVISIONS[repo]))


def _snapshot(repo: str, patterns: list[str], *, repo_type: str = "model") -> Path:
    from huggingface_hub import snapshot_download
    from huggingface_hub.errors import RepositoryNotFoundError

    try:
        return Path(
            snapshot_download(
                repo_id=repo,
                repo_type=repo_type,
                revision=REVISIONS[repo],
                allow_patterns=patterns,
            )
        )
    except RepositoryNotFoundError as exc:
        raise RuntimeError(
            f"Cannot access {repo}. Check access and run 'uv run hf auth login' or set HF_TOKEN."
        ) from exc


def resolve_export(source: str | Path = RL300, *, tokenizer_only: bool = False) -> Path:
    """Return the merged reader and encoder, or a user-provided export directory."""
    if str(source) != RL300:
        return Path(source).expanduser()
    patterns = (
        ["model/*.json", "model/merges.txt"]
        if tokenizer_only
        else ["meta.json", "encoder.safetensors", "model/*"]
    )
    return _snapshot(RL300, patterns)


def resolve_sft(source: str | Path = SFT100K) -> str:
    """Return the native Orbax step directory. Keep gs:// URLs intact."""
    if str(source) != SFT100K:
        return os.path.expanduser(source)
    root = _snapshot(SFT100K, [".hydra/config.yaml", f"{SFT_STEP}/*"])
    return str(root / SFT_STEP)


def resolve_cohorts(source: str | Path = HELDOUT) -> Path:
    """RL needs the evaluation questions for exclusion, without the passage banks."""
    if str(source) != HELDOUT:
        return Path(source).expanduser()
    return _snapshot(HELDOUT, ["cohorts/*.json"], repo_type="dataset") / "cohorts"
