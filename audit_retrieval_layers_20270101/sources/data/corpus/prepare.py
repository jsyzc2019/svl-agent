"""Build local MSA training splits and disjoint multi-hop question/document pairs."""

import argparse
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

from data.corpus.cohorts import DATASETS


import numpy as np


def normalized_question(question):
    return " ".join(question.lower().split())


def cohort_questions(directory):
    excluded = set()
    for path in Path(directory).glob("*.json"):
        excluded.update(
            normalized_question(row["question"]) for row in json.loads(path.read_text())["queries"]
        )
    if not excluded:
        raise ValueError("Empty evaluation exclusion set")
    return excluded


def question_order(pools, seed):
    rng = np.random.default_rng(seed)
    return {name: rng.permutation(len(rows)) for name, rows in pools.items()}


def question_cursor(names, completed, width):
    return {
        name: ((completed - index + len(names) - 1) // len(names)) * width for index, name in enumerate(names)
    }


def draw_questions(step, pools, order, cursor, width):
    names = tuple(pools)
    name = names[(step - 1) % len(names)]
    start = cursor[name]
    indices = order[name]
    cursor[name] += width
    return name, [pools[name][indices[i % len(indices)]] for i in range(start, start + width)]


def question_digest(dataset, rows):
    identity = [dataset, [[row["question"], row["answer"]] for row in rows]]
    return hashlib.sha256(json.dumps(identity, ensure_ascii=False).encode()).hexdigest()


def load_qa(hf, name, tok, n_holdout=8):
    """Reserve the first eight valid rows of each source for development."""
    from data.training.packing import build_prefix_text
    from utils.artifacts.hub import load_rl_split

    ds = load_rl_split(name, "qa", namespace=hf)
    rows = []
    for r in ds:
        q, a = r["question"], r["answer"]
        if q and a:
            rows.append(
                {
                    "question": q,
                    "answer": a,
                    "prompt": build_prefix_text(tok, q, None, True, True),
                    "dataset": name,
                }
            )
    return rows[n_holdout:], rows[:n_holdout]


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def key(text):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold())


def rows(path):
    with path.open() as f:
        for line in f:
            yield json.loads(line)


def write(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f:
        for row in records:
            print(json.dumps(row, ensure_ascii=False), file=f)
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def prepare_training(documents, questions):
    docs, index = [], defaultdict(list)
    for item in documents:
        text = (item["text"] or "").strip()
        if text:
            index[text].append(len(docs))
            docs.append(dict(id=len(docs), text=text))
    qa = []
    for row in questions:
        positives = [t.strip() for t in row["pos_doc"].split("\n||||\n") if t.strip()]
        if not positives or any(t not in index for t in positives):
            raise ValueError(f"Missing supporting document for {row['question']!r}")
        ids = dict.fromkeys(i for text in positives for i in index[text])
        qa.append(dict(row, pos_doc_ids=list(ids)))
    if not docs or not qa:
        raise ValueError("Empty training split")
    return docs, qa


def supports(row, validation_docs):
    if "gold_texts" in row:
        return row["gold_texts"]
    if "context" in row:

        def decode(v):
            return json.loads(v) if isinstance(v, str) else v

        context = decode(row["context"])
        titles = {t for t, _ in decode(row["supporting_facts"])}
        if titles <= {t for t, _ in context}:
            return [title + "\n" + "".join(lines) for title, lines in context if title in titles]
        return []
    ids = row["pos_doc_ids"]
    if any(i < 0 or i >= len(validation_docs) for i in ids):
        return []
    return [validation_docs[i]["text"] for i in ids]


def select(dataset, candidates, validation_docs, docs, excluded, seed, count):
    seen, eligible = set(), []
    for row in candidates:
        q = key(row["question"])
        if not q or q in excluded or q in seen or not row.get("answer"):
            continue
        texts = supports(row, validation_docs)
        if not isinstance(texts, list) or not texts or not all(key(t) for t in texts):
            continue
        seen.add(q)
        eligible.append(
            dict(
                question=row["question"],
                answer=row["answer"],
                question_key=digest(q),
                gold_texts=list(dict.fromkeys(texts)),
            )
        )
    if count < 1 or len(eligible) < count:
        raise ValueError(f"{dataset}: need {count} distinct questions, found {len(eligible)}")
    eligible.sort(key=lambda r: digest(str(seed) + dataset + r["question_key"]))
    queries = eligible[:count]
    index = {key(d["text"]): d["id"] for d in docs}
    for row in queries:
        ids = []
        for text in row.pop("gold_texts"):
            k = key(text)
            if k not in index:
                index[k] = len(docs)
                docs.append(dict(id=len(docs), text=text))
            ids.append(index[k])
        row["gold_ids"] = ids
    return queries


def build(source, out, exclusions, seed, count):
    if len(exclusions) < 2:
        raise ValueError("Supply SFT and previous evaluation question lists")
    excluded = set()
    for path in exclusions:
        for row in rows(path):
            excluded.add(key(row.get("question") or row["query"]))
    out.mkdir(parents=True, exist_ok=False)
    manifest = dict(seed=seed, external_exclusions=len(excluded), datasets={})
    for ds in DATASETS:
        base = source / ds
        docs, qa = prepare_training(rows(base / "docs.jsonl"), rows(base / "qa.jsonl"))
        excluded.update(key(row["question"]) for row in qa)
        for kind, records in (("docs", docs), ("qa", qa)):
            write(out / f"msa-{ds}-{kind}-with-ids" / "train.jsonl", records)
    manifest["all_exclusions"] = len(excluded)
    for ds in DATASETS:
        base = source / ds
        docs = list(rows(out / f"msa-{ds}-docs-with-ids" / "train.jsonl"))
        original = len(docs)
        val = base / "validation_docs.jsonl"
        validation_docs = list(rows(val)) if val.exists() else []
        if any(d.get("id", i) != i for i, d in enumerate(validation_docs)):
            raise ValueError("Validation document IDs must match the row order")
        queries = select(
            ds,
            rows(base / "validation.jsonl"),
            validation_docs,
            docs,
            excluded,
            seed,
            count,
        )
        label = f"{ds}_heldout{count}"
        path = out / "corpora" / f"{label}_docs.jsonl"
        bank = dict(
            path=str(path),
            sha256=write(path, docs),
            docs=len(docs),
            original_bank_docs=original,
            added_gold_docs=len(docs) - original,
        )
        signature = digest(json.dumps([[r["question"], r["answer"]] for r in queries]))
        data = dict(
            dataset=ds,
            seed=seed,
            n=count,
            queries=queries,
            bank=bank,
            queries_sha256=signature,
        )
        target = out / "cohorts" / f"{label}.json"
        target.parent.mkdir(exist_ok=True)
        target.write_text(json.dumps(data, ensure_ascii=False))
        manifest["datasets"][ds] = dict(
            bank=bank,
            queries_sha256=signature,
            cohort_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
        )
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--exclude", type=Path, nargs="+", required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--count", type=int, default=256)
    a = p.parse_args(argv)
    build(a.source, a.out, a.exclude, a.seed, a.count)
