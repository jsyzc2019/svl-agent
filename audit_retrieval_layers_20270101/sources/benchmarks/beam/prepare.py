"""Stage BEAM-IE from the public ReLay collection or rebuild from source."""

import argparse
import ast
import hashlib
import json
from pathlib import Path

from utils.artifacts.hub import BEAM, REVISIONS, RL300, evaluation_file, resolve_export

REV = "3205395e897e7318c7b094ef4e6047b9b82dbb03"


def to_str(v) -> str:
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, (int, float, bool)):
        return str(v)
    return json.dumps(v, ensure_ascii=False)


def flatten_chat(chat) -> list[dict]:
    """BEAM stores chat as `[[session_1_msgs], [session_2_msgs], ...]` (list of sessions,
    each a list of message dicts). Flatten to a single ordered list of messages, adding
    `session_idx` for reference. Some rows may already be flat -- handle both."""
    out = []
    if not isinstance(chat, list):
        return out
    for i, sess in enumerate(chat):
        if isinstance(sess, list):
            for m in sess:
                if isinstance(m, dict):
                    m = dict(m)
                    m.setdefault("session_idx", i)
                    out.append(m)
        elif isinstance(sess, dict):
            m = dict(sess)
            m.setdefault("session_idx", 0)
            out.append(m)
    return out


def format_turn_as_doc(m: dict) -> str:
    """Doc text for one chat turn. `{role}: {content}` -- keeps retrieval signal (who
    said it, e.g. assistant vs user) without letting a "[Session S / Turn T]" tag
    dominate the embedding vector."""
    role = to_str(m.get("role", "unknown")).strip() or "unknown"
    content = to_str(m.get("content", "")).strip()
    return f"{role}: {content}"


def flatten_source_chat_ids(value) -> list[int]:
    """Flatten BEAM's heterogeneous source_chat_ids while preserving order.

    Depending on the probe type the field is a list, a dict of lists (for example
    original vs updated facts), or occasionally nested combinations of both.
    """
    out: list[int] = []

    def visit(v) -> None:
        if isinstance(v, bool):
            return
        if isinstance(v, int):
            out.append(v)
        elif isinstance(v, list):
            for child in v:
                visit(child)
        elif isinstance(v, dict):
            for child in v.values():
                visit(child)

    visit(value)
    # A source can occur under multiple semantic labels. It is still one positive doc.
    return list(dict.fromkeys(out))


def nested_conversation(data, tok, other, budget):
    """Keep both sets of supporting messages and a prefix of a stable distractor order."""
    docs = data["docs"]
    cid = data["conversation_id"]
    gold = {i for q in data["qa"] for i in q["source_chat_ids"]}
    if not gold or not gold <= {d["id"] for d in docs}:
        raise ValueError("Missing BEAM supports")
    required = {i for i, d in enumerate(docs) if d["id"] in gold}
    optional = sorted(
        set(range(len(docs))) - required,
        key=lambda i: hashlib.sha256(f"beam-matched-v1:{cid}:{i}".encode()).digest(),
    )
    lengths = [len(t) for t in tok([d["text"] for d in docs], add_special_tokens=False)["input_ids"]]
    remaining = budget - sum(lengths[i] + 2 for i in required)
    if remaining <= 0:
        raise ValueError("Required turns exceed the budget")
    kept = []
    for i in optional:
        remaining -= lengths[i] + 2
        if remaining < 0:
            break
        kept.append(i)
    while True:
        chosen = sorted(required.union(kept))
        context = "\n\n".join(docs[i]["text"] for i in chosen)
        n = len(tok(context, add_special_tokens=False)["input_ids"])
        if n <= budget:
            break
        if not kept:
            raise ValueError("Supporting turns alone exceed budget")
        kept.pop()
    return dict(
        data,
        docs=[dict(docs[i], ordinal=i) for i in chosen],
        context=context,
        selected_ordinals=chosen,
        support_ordinals=sorted(required),
        context_sha256=hashlib.sha256(context.encode()).hexdigest(),
        source_context_sha256=data["context_sha256"],
        tokens_qwen3=n,
        tokens_qwen35=len(other(context, add_special_tokens=False)["input_ids"]),
        max_turn_tokens=max(lengths[i] for i in chosen),
        turns_over_4096=sum(lengths[i] > 4096 for i in chosen),
        target_tokens=budget,
    )


def archived_stage(source, stage, tok, other):
    """Import the independent 39-question archive. Do not derive it by truncating 1M."""
    grouped = {}
    with source.open() as f:
        for line in f:
            row = json.loads(line)
            cid = str(row["conversation_id"])
            if not cid or Path(cid).name != cid or not row["context"]:
                raise ValueError("Invalid archived conversation")
            data = grouped.setdefault(cid, dict(conversation_id=cid, context=row["context"], qa=[]))
            if row["context"] != data["context"]:
                raise ValueError("Inconsistent archived context")
            data["qa"].append({k: row[k] for k in ("question", "ground_truth", "idx")})
    indices = [q["idx"] for d in grouped.values() for q in d["qa"]]
    if len(indices) != 39 or len(set(indices)) != 39:
        raise ValueError("Expected exactly 39 distinct archived question IDs")
    with source.open("rb") as f:
        revision = hashlib.file_digest(f, "sha256").hexdigest()
    manifest = dict(split="archived_128k", revision=revision, n_questions=39, conversations=[])
    for cid, data in grouped.items():
        context = data["context"]
        digest = hashlib.sha256(context.encode()).hexdigest()
        # The archive supplies a flat context, so turn-level source IDs are unavailable.
        data.update(
            context_sha256=digest,
            docs=[dict(id=0, text=context)],
            tokens_qwen3=len(tok(context, add_special_tokens=False)["input_ids"]),
            tokens_qwen35=len(other(context, add_special_tokens=False)["input_ids"]),
        )
        (stage / "conversations" / f"{cid}.json").write_text(json.dumps(data))
        manifest["conversations"].append(
            dict(conversation_id=cid, context_sha256=digest, n_questions=len(data["qa"]))
        )
    (stage / "cohort.json").write_text(json.dumps(manifest, indent=2))


LENGTHS = {
    "128k": ("archived_128k", 20, 39),
    "256k": ("custom_256k", 35, 70),
    "512k": ("custom_512k", 35, 70),
    "1m": ("1M", 35, 70),
}


def stage_release(stage, length):
    """Convert the selected Parquet split to the same local layout as source preparation."""
    import pyarrow.parquet as pq

    split, expected_chats, expected_questions = LENGTHS[length]
    src = evaluation_file(BEAM, f"{length}/validation.parquet")
    revision = REV
    if length == "128k":
        with src.open("rb") as stream:
            revision = hashlib.file_digest(stream, "sha256").hexdigest()
    out = stage / "conversations"
    out.mkdir(parents=True, exist_ok=False)
    rows, ids = [], set()
    for batch in pq.ParquetFile(src).iter_batches(batch_size=1):
        data = batch.to_pylist()[0]
        cid = data["conversation_id"]
        if not cid.isdecimal() or (out / f"{cid}.json").exists():
            raise ValueError(f"Invalid or duplicate conversation ID {cid!r}")
        data["context"] = "\n\n".join(doc["text"] for doc in data["docs"])
        if hashlib.sha256(data["context"].encode()).hexdigest() != data["context_sha256"]:
            raise ValueError(f"BEAM context mismatch in {cid}")
        for question in data["qa"]:
            if question["idx"] in ids or question["conversation_id"] != cid:
                raise ValueError("Duplicate or mismatched BEAM question")
            ids.add(question["idx"])
        (out / f"{cid}.json").write_text(json.dumps(data, ensure_ascii=False))
        rows.append(
            dict(
                conversation_id=cid,
                context_sha256=data["context_sha256"],
                n_questions=len(data["qa"]),
                tokens_qwen3=data["tokens_qwen3"],
            )
        )
    if len(rows) != expected_chats or ids != set(range(expected_questions)):
        raise ValueError("Incomplete BEAM split")
    manifest = dict(
        dataset=BEAM,
        release_revision=REVISIONS[BEAM],
        revision=revision,
        split=split,
        conversations=rows,
        n_questions=len(ids),
        selection_uses_gold_annotations=length in ("256k", "512k"),
    )
    (stage / "cohort.json").write_text(json.dumps(manifest, indent=2))
    print("COMPLETE", length, len(rows), "conversations,", len(ids), "questions")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--stage", type=Path, required=True, help="Prepare the matched TP4 cohort in this directory"
    )
    p.add_argument("--export", default=RL300, help=f"Local export directory (default {RL300})")
    p.add_argument("--length", choices=LENGTHS, default="1m", help="Which published cohort to fetch")
    p.add_argument("--from-source", action="store_true", help="Rebuild from the upstream BEAM 1M split")
    p.add_argument("--nested", action="store_true", help="Also prepare 256K and 512K stages")
    p.add_argument("--archive-128k", type=Path, help="Separate 39-question JSONL archive")
    args = p.parse_args()
    if args.length != "1m" and (args.nested or args.archive_128k or args.from_source):
        p.error("Use --length alone to select a published split")
    if args.archive_128k and (args.nested or args.from_source or args.stage.exists()):
        p.error("Import 128K into its own new stage without --nested")
    if (args.stage / "cohort.json").exists():
        p.error("Use a fresh stage")
    if not args.from_source and not args.archive_128k:
        stage_release(args.stage, args.length)
        if args.nested:
            for scale in ("256k", "512k"):
                stage_release(args.stage / scale, scale)
        return
    from datasets import load_dataset
    from transformers import AutoTokenizer

    out = args.stage / "conversations"
    out.mkdir(parents=True, exist_ok=True)
    args.export = resolve_export(args.export, tokenizer_only=True)
    tok = AutoTokenizer.from_pretrained(args.export / "model")
    other = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-4B")
    if args.archive_128k:
        return archived_stage(args.archive_128k, args.stage, tok, other)
    source = load_dataset("Mohammadta/BEAM", split="1M", revision=REV, streaming=True)
    manifest = dict(
        dataset="Mohammadta/BEAM",
        revision=REV,
        split="1M",
        question_type="information_extraction",
        conversations=[],
    )
    qi = 0
    for c in source:
        cid = str(c["conversation_id"])
        path = out / f"{cid}.json"
        if path.exists():
            d = json.loads(path.read_text())
            assert d["qa"][0]["idx"] == qi
        else:
            msgs = flatten_chat(c["chat"])
            docs = [
                dict(id=int(m["id"]), text=format_turn_as_doc(m), session_idx=m["session_idx"]) for m in msgs
            ]
            duplicate_message_ids = len(docs) - len({d["id"] for d in docs})
            for ordinal, doc in enumerate(docs):
                doc["ordinal"] = ordinal
            context = "\n\n".join(d["text"] for d in docs)
            probes = ast.literal_eval(c["probing_questions"])["information_extraction"]
            qa = []
            for item in probes:
                ids = flatten_source_chat_ids(item.get("source_chat_ids"))
                assert ids and set(ids) <= {d["id"] for d in docs}
                qa.append(
                    dict(
                        idx=qi + len(qa),
                        question=item["question"],
                        ground_truth=item["answer"],
                        source_chat_ids=ids,
                        conversation_id=cid,
                    )
                )
            lengths = [
                len(x)
                for x in tok([d["text"] + tok.eos_token for d in docs], add_special_tokens=False)["input_ids"]
            ]
            d = dict(
                conversation_id=cid,
                docs=docs,
                context=context,
                qa=qa,
                tokens_qwen3=len(tok(context, add_special_tokens=False)["input_ids"]),
                tokens_qwen35=len(other(context, add_special_tokens=False)["input_ids"]),
                duplicate_message_ids=duplicate_message_ids,
                max_turn_tokens=max(lengths),
                turns_over_4096=sum(n > 4096 for n in lengths),
                context_sha256=hashlib.sha256(context.encode()).hexdigest(),
            )
            path.write_text(json.dumps(d))
        qi += len(d["qa"])
        m = {k: v for k, v in d.items() if k not in ("docs", "context", "qa")}
        m["n_questions"] = len(d["qa"])
        manifest["conversations"].append(m)
        print("READY", cid, m, flush=True)
    manifest["n_questions"] = qi
    assert qi == 70 and len(manifest["conversations"]) == 35
    manifest.update(
        seeds=[1, 2, 3],
        generation=dict(temperature=0.6, top_p=0.95, top_k=20, max_new_tokens=4096),
        judge="claude-sonnet-5-5 / low / SimpleQA",
        retrieval_temperature=0.75,
        arms=["relay_rl300", "relay_sft", "qwen3_4b", "qwen35_4b"],
    )
    (args.stage / "cohort.json").write_text(json.dumps(manifest, indent=2))
    if args.nested:
        for limit in (256, 512):
            target = args.stage / f"{limit}k"
            (target / "conversations").mkdir(parents=True, exist_ok=True)
            subset = dict(
                manifest,
                split=f"custom_{limit}k",
                conversations=[],
                selection_uses_gold_annotations=True,
                construction_seed="beam-matched-v1",
            )
            for info in manifest["conversations"]:
                filename = info["conversation_id"] + ".json"
                data = json.loads((out / filename).read_text())
                part = nested_conversation(data, tok, other, limit * 1024)
                (target / "conversations" / filename).write_text(json.dumps(part))
                subset["conversations"].append(
                    dict(
                        conversation_id=info["conversation_id"],
                        context_sha256=part["context_sha256"],
                        n_questions=len(part["qa"]),
                    )
                )
            (target / "cohort.json").write_text(json.dumps(subset, indent=2))
    print("COMPLETE", qi, flush=True)


if __name__ == "__main__":
    main()
