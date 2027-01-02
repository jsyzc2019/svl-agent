"""Shared title filtering and deterministic MSA and Wikipedia distractor inputs."""

import csv
import json

import numpy as np

from utils.artifacts.hub import load_rl_split

DATASETS = {"musique": "musique", "hotpotqa": "hotpotqa", "2wiki": "2wikimultihopqa"}


def norm_title(t):
    return " ".join(str(t or "").split()).lower()


def doc_title(text):
    """MSA docs carry their title as the first line."""
    return norm_title(str(text).strip().split("\n", 1)[0])


def distractor_order(corpus, gold_ids, gold_titles, filler, seed):
    """corpus: [(doc_id, text)] of the dataset; filler: [(source, text)] title-first docs used once the corpus runs
    out (another dataset's docs, or Wikipedia passages). Returns [(source, text)]: shuffled non-gold corpus docs, then
    the shuffled filler, without any doc whose title is a gold title."""
    rng = np.random.default_rng(seed)
    own = [("corpus", t) for d, t in corpus if d not in gold_ids and doc_title(t) not in gold_titles]
    fl = [(src, t) for src, t in filler if doc_title(t) not in gold_titles]
    return [own[i] for i in rng.permutation(len(own))] + [fl[i] for i in rng.permutation(len(fl))]


def load_questions(ds, n, hf_user):
    qa = load_rl_split(DATASETS[ds], "qa", namespace=hf_user)
    docs = load_rl_split(DATASETS[ds], "docs", namespace=hf_user)
    corpus = [(int(r["id"]), str(r["text"]).strip()) for r in docs]
    by_id = dict(corpus)
    qs = []
    for i, r in enumerate(qa):
        if len(qs) >= n:
            break
        ids = [int(x) for x in (r.get("pos_doc_ids") or []) if int(x) >= 0]
        if not ids or any(x not in by_id for x in ids):
            raise SystemExit(f"{ds} row {i}: gold ids {ids} not all in the docs corpus")
        ans = r.get("answer")
        qs.append(
            {
                "qid": f"{ds}:{i}",
                "question": str(r["question"]),
                "answer": ans if isinstance(ans, str) else json.dumps(ans),
                "gold_ids": ids,
            }
        )
    return qs, corpus, by_id


def load_wiki(path):
    """DPR passages as title-first docs [("wiki", "title\ntext")]."""
    csv.field_size_limit(1 << 24)
    with open(path, newline="") as f:
        r = csv.reader(f, delimiter="\t")
        next(r)
        return [("wiki", f"{row[2]}\n{row[1]}") for row in r]


def load_corpus_docs(ds, hf_user):
    """Another dataset's MSA docs as filler [(ds, text)]."""
    docs = load_rl_split(DATASETS[ds], "docs", namespace=hf_user)
    return [(ds, str(r["text"]).strip()) for r in docs]
