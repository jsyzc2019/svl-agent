#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dispatch_template.py — 轴 C · 上下文外部化：派发模板强制 KB 引用段（advisor-only）。

SURPASS_AX_CHARTER_20270102.md §3 + 实施 prereg audit_external/
prereg_surpass_axes_impl_20270102.json（SHA8 45159c28，分析前锁）。

判据 C1：子任务派发必须带「KB 引用段」——每引用含 addressable + item_id，
且 item_id 在 knowledge_base_store.json 现场核验；KB 增益分档（冷启动/收敛）
接线点在月度 KB 根治（本轮不实现分档计算）。消费率三档口径（ops_digest 汇总，
只报数不阻断）：
  referenced    派发含引用
  adopted       执行产物显式回指卡 id 或 addressable
  re_referenced 后续独立任务再引同一卡
Machine Studying 74% 迁移教训（KB-EXT-SAF49/50）：引用是代理指标，须区分
「引用了」与「用上了」——adopted 证据要求产物文本显式回指，不接受隐式推断。

边界：纯新增校验器，不改既有派发通路行为；不进判定链。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KB_REL = "knowledge_base_store.json"
SCHEMA = "dispatch-record/v1"
REQUIRED_KEYS = ("dispatch_id", "ts", "task", "kb_refs", "context_note")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_dispatch(dispatch_id: str, task: str, kb_refs: list,
                  context_note: str = "") -> dict:
    """生成带强制 KB 引用段的派发记录（模板本体）。"""
    return {"schema": SCHEMA, "dispatch_id": dispatch_id, "ts": _now(),
            "task": task, "kb_refs": kb_refs, "context_note": context_note}


def validate_dispatch(record: dict, kb_ids: set | None = None) -> dict:
    """校验派发记录：无引用段 / 锚缺失 / item_id 不在 KB → FAIL 并列 reasons。"""
    reasons = []
    if not isinstance(record, dict):
        return {"status": "FAIL", "reasons": ["record_not_dict"]}
    for k in REQUIRED_KEYS:
        if k not in record:
            reasons.append(f"missing_key:{k}")
    refs = record.get("kb_refs")
    if not isinstance(refs, list) or not refs:
        reasons.append("kb_refs_empty_or_missing（强制 KB 引用段：>=1 条引用）")
    else:
        for i, r in enumerate(refs):
            if not isinstance(r, dict) or not r.get("addressable") or not r.get("item_id"):
                reasons.append(f"kb_refs[{i}] 缺 addressable 或 item_id 锚")
            elif kb_ids is not None and r["item_id"] not in kb_ids:
                reasons.append(f"kb_refs[{i}].item_id={r['item_id']} 不在 KB 现场")
    return {"status": "FAIL" if reasons else "PASS", "reasons": reasons,
            "schema": record.get("schema"), "dispatch_id": record.get("dispatch_id"),
            "n_refs": len(refs) if isinstance(refs, list) else 0}


def consumption_tiers(records: list) -> dict:
    """消费率三档统计（只报数不阻断；区分引用了与用上了）。"""
    ref_cards, adopted, re_ref = 0, 0, {}
    for r in records:
        if r.get("kb_refs"):
            ref_cards += 1
            prod = json.dumps(r.get("outcome") or r.get("artifact") or "", ensure_ascii=False)
            for ref in r["kb_refs"]:
                cid = ref.get("item_id") if isinstance(ref, dict) else None
                if cid and (cid in prod or ref.get("addressable", "") in prod):
                    adopted += 1
                    re_ref[cid] = re_ref.get(cid, 0) + 1
    return {"schema": "dispatch-consumption/v1", "n_dispatch": len(records),
            "referenced": ref_cards,
            "adopted_evidence_backref": adopted,
            "re_referenced_cards": {k: v for k, v in re_ref.items() if v >= 1},
            "note": "referenced=派发含引用（代理指标）；adopted=产物显式回指（用上了）；"
                    "re_referenced=跨任务复引。无派发记录时 MISSING 如实（ops_digest）"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="派发模板校验器（轴 C，advisor-only）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="校验派发记录 JSON")
    v.add_argument("--record", required=True, help="派发记录 JSON 文件")
    m = sub.add_parser("make", help="生成带 KB 引用段的派发记录模板")
    m.add_argument("--dispatch-id", required=True)
    m.add_argument("--task", required=True)
    m.add_argument("--ref", action="append", default=[],
                   help="KB 引用 addressable=item_id（可多次）")
    a = ap.parse_args(argv)
    if a.cmd == "validate":
        rec = json.loads(Path(a.record).read_text(encoding="utf-8"))
        kb = json.loads((ROOT / KB_REL).read_text(encoding="utf-8"))
        kb_ids = {i["item_id"] for i in kb.get("items", [])}
        print(json.dumps(validate_dispatch(rec, kb_ids), ensure_ascii=False, indent=1))
        return 0 if validate_dispatch(rec, kb_ids)["status"] == "PASS" else 1
    refs = []
    for r in a.ref:
        addr, _, iid = r.partition("=")
        refs.append({"addressable": addr, "item_id": iid})
    print(json.dumps(make_dispatch(a.dispatch_id, a.task, refs), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
