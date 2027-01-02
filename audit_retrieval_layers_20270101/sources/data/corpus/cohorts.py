"""Load and validate multi-hop QA cohorts and their associated document banks."""

import json
from pathlib import Path

from utils.artifacts.hub import load_rl_split

DATASETS = ("musique", "hotpotqa", "2wikimultihopqa")


def cohort(path):
    data = json.loads(Path(path).read_text())
    for suffix in ("_heldout256", "_heldout500", "_heldout_samebank"):
        if data["dataset"].endswith(suffix):
            data["dataset_label"] = data["dataset"]
            data["dataset"] = data["dataset"].removesuffix(suffix)
            break
    if data.get("n", len(data["queries"])) != len(data["queries"]):
        raise ValueError("Incomplete cohort")
    if data["dataset"] not in DATASETS or not data["queries"]:
        raise ValueError("Expected a nonempty multi-hop QA cohort")
    seen = set()
    for q in data["queries"]:
        if "answer" in q:
            q.setdefault("ground_truth", q["answer"])
        if "gold_ids" in q:
            q.setdefault("gold_doc_ids", q["gold_ids"])
        key = " ".join(q["question"].lower().split())
        if key in seen or not key or not str(q.get("ground_truth") or "").strip():
            raise ValueError("Duplicate or incomplete query")
        seen.add(key)
    return data


def documents(data, path=None):
    """Resolve a supplied bank or the pinned Hub source. Refuse implicit bank substitutions."""
    import hashlib
    from datasets import load_dataset

    bank = data.get("bank", {})
    if path is not None:
        path = Path(path)
        if bank.get("sha256"):
            with path.open("rb") as handle:
                if hashlib.file_digest(handle, "sha256").hexdigest() != bank["sha256"]:
                    raise ValueError("Corpus SHA-256 mismatch")
        docs = load_dataset("json", data_files=str(path), split="train")
    elif (
        bank.get("path")
        or bank.get("sha256")
        or data.get("dataset_label", "").endswith(("_heldout256", "_heldout500"))
    ):
        raise ValueError("Supply --documents for the held-out cohort's own bank")
    elif bank.get("repo"):
        docs = load_dataset(bank["repo"], split="train", revision=bank.get("revision"))
    else:
        docs = load_rl_split(data["dataset"], "docs")
    if bank.get("docs", len(docs)) != len(docs) or "text" not in docs.column_names:
        raise ValueError("Document bank mismatch")
    return docs
