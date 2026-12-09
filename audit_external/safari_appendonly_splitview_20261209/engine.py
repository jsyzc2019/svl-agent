#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""确定性核验引擎：RFC9162/RFC6962 逐字锚点 + SHA 自洽 + 三注入自咬。
纯函数、只读、不联网、不 spawn。锚点 miss 不放水。"""
import json, hashlib, re, os
BASE = os.path.dirname(os.path.abspath(__file__))
WS = "/workspace"
SRC_SHA = {
    "rfc9162.txt": "a0e432ce7580c99fcc8faf0cf3f6191f9ce6b4864f949158e020d4ecb295081f",
    "rfc9162.pdf": "f0fafb9ef6f0555fc9ea5a65fb3552dea5957999aeb04162b2e8d0a748b1a89d",
    "rfc6962.txt": "08fdf31c10b9f20872a65c027a9fe8cee27280f930120784241a57de744752af",
}
PREREG_PATH = "audit_external/prereg_safari_appendonly_splitview_20261209.json"
PREREG_SHA = "a3c26ccd7bf6952cb0d6f86120d76ac657eca64604a67e51a5c4bd6c5574bd62"

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def norm(s):
    return " ".join(s.replace("\ufeff", " ").split())

# (id, source, quote)  source: 9162 / 6962
ANCHORS = [
    ("A1",  "9162", "The append-only property of each log is achieved using Merkle Trees"),
    ("A2",  "9162", "Merkle consistency proofs prove the append-only property of the tree"),
    ("A3",  "9162", "circumvented by a misbehaving log that shows different, inconsistent views of itself to different clients"),
    ("A4",  "9162", "it is necessary to treat each log as a trusted third party"),
    ("A5",  "9162", "such mechanisms are outside the scope of this document"),
    ("A6",  "9162", "This technique, known as \"gossip\", is an active area of research and not defined here"),
    ("A7",  "9162", "an STH with a root hash that does not match the one calculated from a copy of the log, proving violation of the append-only property"),
    ("A8",  "9162", "this domain separation is required to give second preimage resistance"),
    ("A9",  "9162", "efficiently detect various misbehaviors of the log"),
    ("A10", "6962", "publicly auditable, append-only, untrusted logs"),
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

    t9 = norm(open(os.path.join(BASE, "rfc9162.txt"), encoding="utf-8", errors="replace").read())
    t6 = norm(open(os.path.join(BASE, "rfc6962.txt"), encoding="utf-8", errors="replace").read())
    anchors = []
    for aid, srcid, q in ANCHORS:
        hay = t9 if srcid == "9162" else t6
        anchors.append({"id": aid, "source": "RFC"+srcid, "quote": q, "ok": norm(q) in hay})
    r["anchors"] = anchors
    r["anchors_hit"] = sum(1 for a in anchors if a["ok"])
    r["anchors_total"] = len(anchors)

    bite = {
        "b1_fabricated_splitview": not ("shows different views AND FABRICATED" in t9),
        "b2_fabricated_gossip": not ("gossip is fully defined here AND FABRICATED" in t9),
        "b3_near_miss_detected": ("treat each log as a fully trusted second party" not in t9),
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
