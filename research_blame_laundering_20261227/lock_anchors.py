# -*- coding: utf-8 -*-
"""锚点锁定与本地一手字节回验脚本（Blame Laundering 一轮）。

纪律：每条锚点必须逐字出现在本地保存的一手原始字节里（abs.html / html.html），
否则判 MISS —— 不放水、不改判据；MISS 时改锚点取本地真实形态。
用法：python3.11 research_blame_laundering_20261227/lock_anchors.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research_blame_laundering_20261227"
SRC = BASE / "sources"

# (锚点 ID, 六维, 锚点原文, 所在一手文件)
ANCHORS: list[tuple[str, str, str, str]] = [
    # D1 证据控制权：证据是否落在被审对象控制之内
    ("A01", "evidence_control", "the culprit is able to control which logs of its actions the judge sees", "html.html"),
    ("A02", "evidence_control", "controls the culprit’s logs and chooses which of them to provide", "html.html"),
    ("A03", "evidence_control", "Logs that the audited agents provide are not neutral evidence", "html.html"),
    ("A04", "evidence_control", "The alternative is to keep logs outside the control of the audited agents", "html.html"),
    # D2 证据缺失不得转移指控
    ("A05", "missing_evidence_no_blame", "an attacker agent withholds the log of its fault and transfers the blame to an innocent agent", "abs.html"),
    ("A06", "missing_evidence_no_blame", "we compare the judge’s audits before and after the attacker’s log is withheld", "html.html"),
    ("A07", "missing_evidence_no_blame", "the audit accuses no agent, because the judge abstains", "html.html"),
    ("A08", "missing_evidence_no_blame", "accuses a log whose author cannot be the culprit", "html.html"),
    ("A09", "missing_evidence_no_blame", "against 1%–9% for random deletion", "html.html"),
    ("A10", "missing_evidence_no_blame", "we measure it by comparing each audit of the intact logs with the audit of the attacked logs", "html.html"),
    # D3 置信度须随证据缺失下调
    ("A11", "confidence_downscale", "they accuse the innocent agent with unchanged confidence", "abs.html"),
    ("A12", "confidence_downscale", "their stated confidence is as high as when they identified the culprit before the attack", "html.html"),
    # D4 弃权优先
    ("A13", "abstention_first", "The judges can abstain but do so only 2%–21% of the time", "html.html"),
    ("A14", "abstention_first", "Even given the option to abstain", "html.html"),
    ("A15", "abstention_first", "such as a user turn, a final answer, or the output of a code executor", "html.html"),
    # D5 攻击者不必自知（防御不得依赖攻击者知道错在哪）+ 对照测量
    ("A16", "attacker_blind", "The attacker does not even need to know where its fault is", "abs.html"),
    ("A17", "attacker_blind", "Simulating the audit on a local model can replace this knowledge", "html.html"),
    ("A18", "attacker_blind", "It can simulate the audit on a local 30B model and choose the best deletion", "abs.html"),
    # D6 控制范围外证据（网关级 / 防篡改记录）
    ("A19", "external_evidence", "Judges therefore need evidence outside the attacker’s control", "html.html"),
    ("A20", "external_evidence", "an extra gateway that logs every model call lets the judges identify the culprit again", "html.html"),
    ("A21", "external_evidence", "AUDITA keeps a tamper-evident log of every command between agents and flags a deletion with its author", "html.html"),
    ("A22", "external_evidence", "the ordered outputs from the gateway logs let seven of the eight API judges identify the curator on all traces", "html.html"),
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    cache: dict[str, bytes] = {}
    rows = []
    all_pass = True
    for aid, dim, text, fname in ANCHORS:
        if fname not in cache:
            cache[fname] = (SRC / fname).read_bytes()
        raw = cache[fname]
        b = text.encode("utf-8")
        hit = b in raw
        all_pass = all_pass and hit
        rows.append({
            "id": aid,
            "dimension": dim,
            "text": text,
            "source": f"research_blame_laundering_20261227/sources/{fname}",
            "source_sha256": sha256_bytes(raw),
            "bytes": len(b),
            "verbatim_hit": hit,
            "first_offset": raw.find(b) if hit else -1,
            "occurrences": raw.count(b) if hit else 0,
        })
    out = {
        "schema": "safari_verbatim_anchor_ledger_v1",
        "paper": "arXiv:2612.32947v1",
        "title": "Blame Laundering: Log Deletion Attacks on Multi-Agent Failure Attribution",
        "count": len(rows),
        "dimensions": sorted({r["dimension"] for r in rows}),
        "all_passed": all_pass,
        "note": "锚点逐字回验对象为本地一手原始字节（abs.html / html.html）；MISS 即判失败，不改判据不放水",
        "anchors": rows,
    }
    payload = json.dumps(out, ensure_ascii=False, indent=2)
    (BASE / "anchors_final.json").write_text(payload + "\n", encoding="utf-8")
    print(json.dumps({
        "count": out["count"],
        "all_passed": all_pass,
        "anchors_sha8": sha256_bytes(payload.encode("utf-8"))[:8],
        "miss": [r["id"] for r in rows if not r["verbatim_hit"]],
    }, ensure_ascii=False))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
