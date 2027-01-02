"""Same-filter ReLay examples rendered as ordinary RAG reader SFT sequences.

Prepare once on CPU; training consumes the immutable token artifact, not HF streams.
Run from the repository root with ``python -m baselines.rag.sft_data``.
"""

import argparse
import hashlib
import json
import multiprocessing as mp
import random
from array import array
from itertools import islice
from pathlib import Path

import numpy as np
import torch
import yaml
from datasets import load_dataset
from dotenv import load_dotenv
from huggingface_hub import HfApi
from transformers import AutoTokenizer

from baselines.rag.reader import build_rag_prompt, chat_prompt
from data.training.packing import make_normalizer, pack_docs, qa_filter_predicate
from utils.artifacts.hub import REVISIONS

ROOT = Path(__file__).resolve().parents[2]
SOURCES = [
    "science_qa_hard_neg_think",
    "diverse_qa_hard_neg_think",
    "combined_hard_neg_sft4b",
    "multihop_qa_sft",
]


def _init_worker(model, revision):
    global _worker_tokenizer
    _worker_tokenizer = AutoTokenizer.from_pretrained(model, revision=revision)


def _filter_worker(item):
    return qa_filter_predicate(item, _worker_tokenizer, 512, True, 4096)


def _serialize_worker(args):
    item, seed, max_length = args
    return serialize(item, _worker_tokenizer, seed, max_length)


def prepared_rows(stream, normalizer, tok, pool, seed, start_index, max_length, limit):
    """Bounded ordered CPU work; identical accepted order and shuffle seeds."""
    accepted = 0
    stream = iter(stream)
    while raw_batch := list(islice(stream, 512)):
        items = [normalizer(raw) for raw in raw_batch]
        for item in items:
            item["prompt_template"] = "{question}\n"
        flags = (
            pool.map(_filter_worker, items, chunksize=8)
            if pool
            else [qa_filter_predicate(item, tok, 512, True, 4096) for item in items]
        )
        selected = [item for item, valid in zip(items, flags) if valid]
        if limit:
            selected = selected[: limit - accepted]
        jobs = [(item, seed + start_index + accepted + i, max_length) for i, item in enumerate(selected)]
        rows = (
            pool.map(_serialize_worker, jobs, chunksize=8)
            if pool
            else [serialize(item, tok, s, cap) for item, s, cap in jobs]
        )
        row_iter = iter(rows)
        for valid in flags:
            if valid:
                yield next(row_iter)
                accepted += 1
                if limit and accepted >= limit:
                    return
            else:
                yield None


def file_sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


class MappedRows:
    """Read-only packed tokens; one shared OS page cache across DP workers."""

    def __init__(self, directory):
        directory = Path(directory)
        self.tokens = np.memmap(directory / "tokens.bin", mode="r", dtype="<i4")
        self.offsets = np.load(directory / "offsets.npy", mmap_mode="r")
        self.prompts = np.load(directory / "prompts.npy", mmap_mode="r")
        self.source_ids = np.load(directory / "sources.npy", mmap_mode="r")

    def __len__(self):
        return len(self.prompts)

    def __getitem__(self, i):
        if not 0 <= i < len(self):
            raise IndexError(i)
        return dict(
            input_ids=self.tokens[self.offsets[i] : self.offsets[i + 1]],
            prompt_length=int(self.prompts[i]),
            source=int(self.source_ids[i]),
        )


def serialize(item, tokenizer, seed, max_length):
    """No truncation. Reuse historical evidence selection, shuffle only its order."""
    chunks, masks, positives, doc_ids, _ = pack_docs(
        tokenizer, item["pos_doc"], item["neg_doc"], 16, 256, pos_aug_max_offset=0
    )
    selected = [i for i in range(16) if doc_ids[i] >= 0]
    random.Random(seed).shuffle(selected)
    passages = [
        tokenizer.decode(chunks[i][masks[i].astype(bool)].tolist(), skip_special_tokens=True)
        for i in selected
    ]
    prefix = chat_prompt(tokenizer, build_rag_prompt(item["question"], passages))
    response = item["answer"] + tokenizer.eos_token
    prefix_ids = tokenizer.encode(prefix, add_special_tokens=False)
    ids = tokenizer.encode(prefix + response, add_special_tokens=False)
    # Boundary must be exact; otherwise labels can include prompt text or lose targets.
    if ids[: len(prefix_ids)] != prefix_ids:
        raise ValueError("Tokenizer merged across the assistant response boundary")
    if len(ids) > max_length:
        raise ValueError(f"Untruncated example has {len(ids)} tokens, cap={max_length}")
    if len(ids) == len(prefix_ids):
        raise ValueError("Empty response")
    return dict(
        input_ids=ids,
        prompt_length=len(prefix_ids),
        response_tokens=len(ids) - len(prefix_ids),
        gold_chunks=int(sum(positives[i] for i in selected)),
        negative_chunks=int(sum(1 - positives[i] for i in selected)),
        question_sha256=hashlib.sha256(item["question"].encode()).hexdigest(),
    )


def collate(rows, pad_id, fixed_length=None):
    length = fixed_length or ((max(len(r["input_ids"]) for r in rows) + 255) // 256) * 256
    if any(len(r["input_ids"]) > length for r in rows):
        raise ValueError("Batch context limit would truncate an example")
    ids = torch.full((len(rows), length), pad_id, dtype=torch.long)
    mask = torch.zeros_like(ids)
    labels = torch.full_like(ids, -100)
    for i, row in enumerate(rows):
        n, p = len(row["input_ids"]), row["prompt_length"]
        ids[i, :n] = torch.tensor(row["input_ids"])
        mask[i, :n] = 1
        labels[i, p:n] = ids[i, p:n]
    return dict(input_ids=ids, attention_mask=mask, labels=labels)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument(
        "--per-source", type=int, default=10000, help="Accepted examples/source; 0 exhausts every source"
    )
    ap.add_argument("--max-length", type=int, default=8192)
    ap.add_argument("--model", default="Qwen/Qwen3-4B")
    ap.add_argument("--revision", default="1cfa9a7208912126459214e8b04321603b3df60c")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument(
        "--workers", type=int, default=0, help="Ordered CPU preprocessing workers; 0 runs serially"
    )
    ap.add_argument("--sources", nargs="+", choices=SOURCES, default=SOURCES)
    ap.add_argument(
        "--row-offset",
        type=int,
        default=0,
        help="Global accepted-row offset for independently prepared sources",
    )
    ap.add_argument(
        "--revisions-from", type=Path, help="Pin source revisions to an earlier length_audit.json"
    )
    args = ap.parse_args()
    load_dotenv(ROOT / ".env")
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / "examples.pt").exists():
        raise FileExistsError("Use a new output directory; prepared datasets are immutable")
    tok = AutoTokenizer.from_pretrained(args.model, revision=args.revision)
    pool = (
        mp.get_context("spawn").Pool(args.workers, _init_worker, (args.model, args.revision))
        if args.workers
        else None
    )
    audit = dict(
        sources={},
        seed=args.seed,
        model=args.model,
        revision=args.revision,
        max_length=args.max_length,
        requested_per_source=args.per_source,
        row_offset=args.row_offset,
        sample_only=bool(args.per_source),
        historical_filter_seq_len=512,
    )
    offsets, prompts, source_ids = array("q", [0]), array("i"), array("b")
    token_file = (args.out / "tokens.bin").open("wb")

    api = HfApi()
    pinned = json.loads(args.revisions_from.read_text())["sources"] if args.revisions_from else {}
    for source_index, source in enumerate(SOURCES):
        if source not in args.sources:
            continue
        cfg = yaml.safe_load((ROOT / f"configs/dataset/sources/{source}.yaml").read_text())
        if args.revisions_from:
            if pinned[source]["dataset"] != cfg["hf_name"]:
                raise ValueError(f"Dataset identity changed for {source}")
            revision = pinned[source]["revision"]
        else:
            revision = REVISIONS.get(cfg["hf_name"]) or api.dataset_info(cfg["hf_name"]).sha
        normalizer = make_normalizer(
            cfg.get("field_map"),
            cfg.get("think_field"),
            cfg.get("doc_separator"),
            cfg.get("neg_score_threshold"),
            cfg.get("min_neg_docs", 0),
        )
        stream = load_dataset(cfg["hf_name"], split="train", revision=revision, streaming=True)
        stream = stream.shuffle(seed=args.seed, buffer_size=2000)
        stats = dict(
            dataset=cfg["hf_name"],
            revision=revision,
            split="train",
            seen=0,
            accepted=0,
            rejected=0,
            gold_chunks=0,
            negative_chunks=0,
            no_negative_examples=0,
        )
        lengths, response_lengths = [], []
        for row in prepared_rows(
            stream,
            normalizer,
            tok,
            pool,
            args.seed,
            args.row_offset + len(prompts),
            args.max_length,
            args.per_source,
        ):
            stats["seen"] += 1
            if row is None:
                stats["rejected"] += 1
                continue
            row["source"] = source_index
            np.asarray(row["input_ids"], dtype="<i4").tofile(token_file)
            offsets.append(offsets[-1] + len(row["input_ids"]))
            prompts.append(row["prompt_length"])
            source_ids.append(source_index)
            lengths.append(len(row["input_ids"]))
            response_lengths.append(row["response_tokens"])
            stats["accepted"] += 1
            stats["gold_chunks"] += row["gold_chunks"]
            stats["negative_chunks"] += row["negative_chunks"]
            stats["no_negative_examples"] += row["negative_chunks"] == 0
            if stats["accepted"] % 128 == 0:
                print(source, stats["accepted"], "accepted", flush=True)
            if args.per_source and stats["accepted"] >= args.per_source:
                break
        if not lengths:
            raise ValueError(f"No accepted examples for {source}")
        stats["length_percentiles"] = dict(
            zip(["p50", "p90", "p95", "p99", "max"], np.percentile(lengths, [50, 90, 95, 99, 100]).tolist())
        )
        stats["response_percentiles"] = np.percentile(response_lengths, [50, 90, 95, 99, 100]).tolist()
        stats["overflow_counts"] = {
            str(cap): sum(n > cap for n in lengths) for cap in [4096, 5120, 6144, 8192]
        }
        audit["sources"][source] = stats
        print(json.dumps(stats), flush=True)
    if pool:
        pool.close()
        pool.join()
    token_file.close()
    np.save(args.out / "offsets.npy", np.asarray(offsets, dtype="<i8"))
    np.save(args.out / "prompts.npy", np.asarray(prompts, dtype="<i4"))
    np.save(args.out / "sources.npy", np.asarray(source_ids, dtype="i1"))
    audit["examples"] = len(prompts)
    audit["max_observed_length"] = max(s["length_percentiles"]["max"] for s in audit["sources"].values())
    audit["files"] = {
        name: file_sha256(args.out / name)
        for name in ["tokens.bin", "offsets.npy", "prompts.npy", "sources.npy"]
    }
    torch.save(dict(format="memmap-v1", pad_id=tok.pad_token_id, manifest=audit), args.out / "examples.pt")
    audit["artifact_sha256"] = file_sha256(args.out / "examples.pt")
    (args.out / "length_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print("Saved", len(prompts), "examples to", args.out, flush=True)


if __name__ == "__main__":
    main()
