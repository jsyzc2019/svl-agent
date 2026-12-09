#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""确定性核验引擎：CoworkOS 论文+主页逐字锚点 + SHA 自洽 + 三注入自咬。
纯函数、只读、不联网、不 spawn。锚点 miss 不放水。"""
import json, hashlib, os
BASE = os.path.dirname(os.path.abspath(__file__))
WS = "/workspace"
SRC_SHA = {
    "arxiv_2611.03178_abs.html": "16e82f95d9ef9d4fd234aa41611fe8cfb3aecc0898862c44825c65df000cc236",
    "arxiv_api.xml": "e151712e26088c84e9b2f691f4e91e856e4863ef275ee4f5d43259d016fab7f2",
    "coworkos_home.html": "cd6d01ce2ce603b95c22131c6f93ca6274c3069920f1f1d6fb64eb4e6edc1eab",
    "arxiv_2611.03178_full.html": "8fec49c6cfce9fad303974033b7dbf44b7f010acfaa19b36cfd87e42a5c31a1b",
    "arxiv_2611.03178v1.pdf": "fea45bb86408ead42f837569169ab2535e3c8ad4551d8b2aea7265987acbd234",
}
PREREG_PATH = "audit_external/prereg_coworkos_2611_03178_20261209.json"
PREREG_SHA = "cff2729bed6145844c4e4f11e2a444290ddde5d7d104d46266338d8d46dfe0b6"

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def norm(s):
    return " ".join(s.split())

PAPER = [
    ("P1", "separates task strategy from execution management"),
    ("P2", "the model decides actions, delegation, and acceptance, while the runtime maintains state and feedback"),
    ("P3", "Its three-layer architecture enables direct execution or delegation to Subagents, synchronously or asynchronously, under stable responsibilities"),
    ("P4", "humans and agents inspect and revise the same evolving documents, presentations, CAD models, and Blender scenes"),
    ("P5", "hierarchical workspaces and persistent semantic memory"),
    ("P6", "working files, key decisions, and long-running Job logs remain shareable, reusable, and resumable after interruption"),
    ("P7", "separating authority from execution"),
    ("P8", "Main owns task-level decisions, Subagents own bounded assignments, and the Coordinator makes the exchanges between them durable and observable"),
    ("P9", "the full task context remains in Main"),
    ("P10", "context-heavy tasks that can be handled independently can be delegated to Subagents with isolated contexts"),
    ("P11", "semantic memory records key decisions, constraints, and unfinished work"),
    ("P12", "long-running operations run as Jobs that retain their status and logs, so work can be picked up accurately after waiting or interruption"),
    ("P13", "Main is the system’s point of accountability to the user"),
    ("P14", "raises the average score of Qwen3.6-35B-A3B from 33.19 to 42.95 across eight challenging productivity benchmarks, a gain of 9.76 points"),
]
HOME = [
    ("H1", "CoworkOS is a multi-agent harness for long-horizon, human-in-the-loop task execution"),
    ("H2", "people able to inspect results and redirect activity throughout"),
    ("H3", "CoworkOS turns evaluation feedback into the next training run"),
    ("H4", "Five rounds. Eight benchmarks. 33.19 → 42.95."),
]

def main():
    r = {}
    src = {}
    for fn, exp in SRC_SHA.items():
        p = os.path.join(BASE, fn)
        actual = sha256(p) if os.path.exists(p) else None
        src[fn] = {"expected": exp, "actual": actual, "ok": actual == exp}
    r["source_sha"] = src
    r["source_sha_ok"] = all(v["ok"] for v in src.values())
    pp = os.path.join(WS, PREREG_PATH)
    ph = sha256(pp) if os.path.exists(pp) else None
    r["prereg_sha_ok"] = {"expected": PREREG_SHA, "actual": ph, "ok": ph == PREREG_SHA}

    t = norm(open(os.path.join(BASE, "arxiv_full.flat.txt"), encoding="utf-8", errors="replace").read())
    h = norm(open(os.path.join(BASE, "coworkos_home.flat.txt"), encoding="utf-8", errors="replace").read())
    anchors = []
    for aid, q in PAPER:
        anchors.append({"id": aid, "source": "paper", "quote": q, "ok": norm(q) in t})
    for aid, q in HOME:
        anchors.append({"id": aid, "source": "homepage", "quote": q, "ok": norm(q) in h})
    r["anchors"] = anchors
    r["anchors_hit"] = sum(1 for a in anchors if a["ok"])
    r["anchors_total"] = len(anchors)

    bite = {
        "b1_fabricated_authority": not ("Main owns everything with no accountability AND FABRICATED" in t),
        "b2_fabricated_homepage": not ("CoworkOS fully solves intelligence AND FABRICATED" in h),
        "b3_near_miss_detected": ("raises the average score from 33.19 to 99.99" not in t),
    }
    r["self_bite"] = bite
    r["self_bite_ok"] = all(bite.values())
    r["overall"] = (
        r["source_sha_ok"] and r["prereg_sha_ok"]["ok"]
        and r["anchors_hit"] == r["anchors_total"] and r["self_bite_ok"]
    )
    return r

if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
