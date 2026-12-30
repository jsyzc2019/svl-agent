#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""统一验证样本库（validation_sample_bank）——研究侧一次性样本的回收/积累/检索通路。

根因（prereg 见 audit_validation_sample_bank_20261229/prereg.json，十天授权 LOOP-003）：
  253 个研究目录产出的一次性盲测样本（47 文件 / 666 条）用完即弃、全仓零引用；
  真实配对判据唯一供给是夜心跳相邻配对（≤1 对/夜）——研究越多、样本池不涨。

边界（advisor-only，V7）：
  - 库为派生证据层（非信任根）：append-only、幂等、每条带来源 SHA 与 verdict 分级
  - 不伪造标签（V3）：criterion_kind 只做机械映射；跨审计复用的污染风险如实标注，
    是否可在某 prereg 中复用由使用方判据声明，bank 不自动裁决
  - 不碰冻结面、不写 KB、不进判定链、终裁权归用户
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK_REL = "life_kernel/data/validation_sample_bank.jsonl"
LOG_REL = "life_kernel/data/validation_sample_bank_log.jsonl"
AUTH_PATTERN = re.compile(
    r"^user-裁定-(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])[-\S]*$")

SAMPLE_GLOB = ("audit_*/**/samples*.json", "research_*/**/samples*.json")
# 目录/文件名 → 判据类型的机械映射表（V3：映射不到 = generic，不猜）
CRITERION_MAP = {
    "blind": "blind_evaluation",
    "admission": "skill_admission",
    "cross_domain": "cross_domain_confirm",
    "pair": "pair_control",
}
VERDICT_UNKNOWN = "UNVERIFIED"


def _sha8_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:8]


def _canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")


def _load_bank(path: str) -> list:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _source_verdict(source_dir: str, root: str) -> str:
    """读来源审计 result.json 的 verdict 分级；读不到如实 UNVERIFIED（V2）。"""
    for name in ("result.json",):
        p = os.path.join(root, source_dir, name)
        if os.path.exists(p):
            try:
                r = json.load(open(p, encoding="utf-8"))
                v = r.get("verdict")
                if isinstance(v, dict):
                    v = v.get("verdict") or v.get("code")
                if isinstance(v, str) and v:
                    return v
            except Exception:
                pass
    return VERDICT_UNKNOWN


def _criterion_kind(path: str, items: list) -> str:
    """机械映射判据类型（V3）：只看文件名/目录名的显式词，不猜。"""
    low = os.path.basename(path).lower()
    for token, kind in CRITERION_MAP.items():
        if token in low:
            return kind
    # 从首条样本的键名机械识别
    if items and isinstance(items[0], dict):
        keys = set(items[0].keys())
        if {"claim", "judge"} & keys:
            return "claim_judging"
        if {"input", "label"} & keys:
            return "pair_control"
    return "generic"


def harvest(root: str = ROOT, write: bool = False, authorization_ref: str = "") -> dict:
    """确定性回收：同仓库状态两次运行 digest 全同（V1）。写库须授权引用（V4）。"""
    if write and not (authorization_ref and AUTH_PATTERN.match(authorization_ref)):
        raise SystemExit("authorization-ref 必须形如 user-裁定-YYYY-MM-DD-<主题>（V4）")
    bank_path = os.path.join(root, BANK_REL)
    existing_ids = {r.get("sample_id") for r in _load_bank(bank_path)}
    candidates, skipped = [], []
    seen_files = set()
    for pattern in SAMPLE_GLOB:
        for path in sorted(glob.glob(os.path.join(root, pattern), recursive=True)):
            if path.endswith(".sha256") or path in seen_files:
                continue
            seen_files.add(path)
            rel = os.path.relpath(path, root)
            source_dir = rel.split(os.sep)[0]
            try:
                data = open(path, "rb").read()
                d = json.loads(data)
            except Exception:
                skipped.append({"source_file": rel, "reason": "SKIP_UNPARSEABLE"})
                continue
            if isinstance(d, dict):
                items = d.get("samples") or d.get("cases") or []
            elif isinstance(d, list):
                items = d
            else:
                items = []
            if not items:
                skipped.append({"source_file": rel, "reason": "SKIP_EMPTY"})
                continue
            src_sha8 = _sha8_bytes(data)
            verdict = _source_verdict(source_dir, root)
            kind = _criterion_kind(rel, items)
            for idx, it in enumerate(items):
                cid = _sha8_bytes(_canonical({"src": src_sha8, "i": idx, "item": it}))
                if cid in existing_ids:
                    skipped.append({"sample_id": cid, "reason": "SKIP_DUPLICATE"})
                    continue
                existing_ids.add(cid)
                candidates.append({
                    "sample_id": cid,
                    "source_dir": source_dir,
                    "source_file": rel,
                    "source_sha8": src_sha8,
                    "item_index": idx,
                    "criterion_kind": kind,
                    "verdict_grade": verdict,
                    "item": it,
                })
    digest = hashlib.sha256(_canonical(
        {"candidates": [c["sample_id"] for c in candidates],
         "skipped": skipped})).hexdigest()
    written = False
    if write and candidates:
        os.makedirs(os.path.dirname(bank_path), exist_ok=True)
        with open(bank_path, "a", encoding="utf-8") as f:
            for c in candidates:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
        rec = {"schema": "validation-bank-log/v1",
               "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "authorization_ref": authorization_ref,
               "added": len(candidates), "skipped_n": len(skipped),
               "digest": digest, "auto_adopt_allowed": False,
               "verdict_unchanged": True, "consumed": False,
               "is_gate_verdict": False, "ambient_still_zero": True,
               "enters_verdict": False, "never_self_declare_L5": True,
               "final_ruling_belongs_to_user": True}
        log_path = os.path.join(root, LOG_REL)
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        written = True
    return {"schema": "validation-bank-harvest/v1", "written": written,
            "candidates": candidates, "skipped": skipped, "digest": digest,
            "bank_size_before": len(existing_ids) if write else None,
            "bank_size_after": len(existing_ids) if write else None}


def stats(root: str = ROOT) -> dict:
    rows = _load_bank(os.path.join(root, BANK_REL))
    from collections import Counter
    by_kind = Counter(r.get("criterion_kind") for r in rows)
    by_grade = Counter(r.get("verdict_grade") for r in rows)
    by_src = Counter(r.get("source_dir") for r in rows)
    return {"schema": "validation-bank-stats/v1", "total": len(rows),
            "by_criterion_kind": dict(by_kind.most_common()),
            "by_verdict_grade": dict(by_grade.most_common()),
            "by_source_dir_n": len(by_src),
            "honest_boundary": "样本可检索≠可直接复用：跨审计复用须使用方 prereg 声明并评估污染风险（V5）"}


def query(criterion: str, root: str = ROOT) -> dict:
    rows = _load_bank(os.path.join(root, BANK_REL))
    hits = [r for r in rows if r.get("criterion_kind") == criterion]
    return {"schema": "validation-bank-query/v1", "criterion": criterion,
            "hit_count": len(hits),
            "hits": [{"sample_id": h["sample_id"], "source_dir": h["source_dir"],
                      "verdict_grade": h["verdict_grade"]} for h in hits[:20]],
            "note": "advisor-only；复用须使用方 prereg 声明（V5），bank 不自动裁决"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="统一验证样本库（advisor-only）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("harvest", help="回收研究目录一次性样本（写库须 --write + 授权）")
    h.add_argument("--write", action="store_true")
    h.add_argument("--authorization-ref", default="")
    sub.add_parser("stats", help="库统计")
    q = sub.add_parser("query", help="按判据类型检索")
    q.add_argument("--criterion", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "harvest":
        print(json.dumps(harvest(write=a.write, authorization_ref=a.authorization_ref),
                         ensure_ascii=False, indent=1))
    elif a.cmd == "stats":
        print(json.dumps(stats(), ensure_ascii=False, indent=1))
    elif a.cmd == "query":
        print(json.dumps(query(a.criterion), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
