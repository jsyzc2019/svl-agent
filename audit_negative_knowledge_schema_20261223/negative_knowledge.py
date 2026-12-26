"""负知识条目 schema 与规则四字段模板体检（纯只读，不进判定/不注册 _LAZY/不写盘）。

来源：ZHIHU_HITL_RSI_DEEP_READ_20261223.md 建议 1（承知乎《人在环路的RSI实践与一些思考》A5/A7）。
一手锚点：audit_zhihu_hitl_rsi_20261223/sources/anchors.md（SHA8 9cc5a56c）。
分析前锁定：prereg.json（SHA8 2c9bc917）。

机制语义：
  - 负知识条目 = 被拒候选 + 触发条件 + 失败原因 + 适用边界 + 重试条件 +
    区分反例 + 一手证据 SHA + 来源台账，防止「回退理由丢失 → 重复提议同一坏规则」。
  - 规则 = 证据的函数：规则模板四字段（触发条件/适用范围/反例与区分案例/状态）
    且同触发条件同目标不得并存相反指令（draft/active/expired 状态机）。
  - 真实迁移从 E1 拒绝台账机械导出，源缺字段字面标注 not_recorded_in_source，不编造。

纪律：纯只读、不联网、不写生产文件、不编译门禁、不进 verdict、不自封 L3/L5。
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Iterable


REQUIRED_FIELDS = (
    "entry_id", "candidate", "trigger_condition", "failure_reason",
    "applicable_scope", "retry_condition", "discriminating_counterexample",
    "evidence_sha256", "source_ledger", "verdict_unchanged", "enters_verdict",
)
RULE_FIELDS = ("trigger", "scope", "counterexample", "status")
STATUS_ENUM = ("draft", "active", "expired")
_SHA64 = re.compile(r"^[0-9a-f]{64}$")
_RULE_RE = re.compile(r"^##\s+RULE:\s*(\S+)\s*$", re.M)
_KV_RE = re.compile(r"^-\s*([^:：]+)\s*[:：]\s*(.*)$")


def boundary_fields() -> dict[str, bool]:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def validate_negative_entry(entry: Any) -> dict:
    """校验一条负知识条目；只接受 dict，所有判断确定性可复现。"""
    out = {"ok": False, "code": "NK_INVALID_INPUT", "missing": [], "errors": [], **boundary_fields()}
    if not isinstance(entry, dict):
        out["errors"].append("entry_not_dict")
        return out
    missing = [k for k in REQUIRED_FIELDS if k not in entry]
    if missing:
        out["code"] = "NK_MISSING_FIELD"
        out["missing"] = missing
        out["errors"].append("missing_required_fields")
        return out
    if any(not isinstance(entry[k], str) or not entry[k].strip() for k in REQUIRED_FIELDS[:9]):
        out["errors"].append("empty_or_non_string_field")
    if not _SHA64.match(str(entry["evidence_sha256"])):
        out["errors"].append("bad_evidence_sha256")
    if entry["verdict_unchanged"] is not True or entry["enters_verdict"] is not False:
        out["code"] = "NK_BOUNDARY_VIOLATION"
        out["errors"].append("boundary_field_violation")
        return out
    p = entry.get("predicted_at")
    o = entry.get("observed_at")
    if p and o and isinstance(p, str) and isinstance(o, str) and o < p:
        out["code"] = "NK_CAUSALITY_VIOLATION"
        out["errors"].append("observed_before_predicted")
    if out["errors"]:
        return out
    out["ok"] = True
    out["code"] = "NK_OK"
    return out


def migrate_e1_ledger(raw_lines: Iterable[str]) -> dict:
    """从 E1 拒绝台账机械导出统一负知识条目；源缺字段不编造。"""
    entries: list[dict] = []
    source = "audit_e1_dual_gate_shadow_20261223/rejection_ledger.jsonl"
    for line in raw_lines:
        s = line.strip()
        if not s:
            continue
        raw = json.loads(s)
        dedup = str(raw.get("dedup_key", ""))
        entry = {
            "entry_id": "nk_e1_" + _sha256_bytes(dedup.encode("utf-8"))[:16],
            "candidate": str(raw.get("candidate", "")),
            "trigger_condition": "E1 双闸门 paired 评估：" + str(raw.get("decision_branch", "")),
            "failure_reason": str(raw.get("reason", "")),
            "applicable_scope": "prereg_sha8=%s; frozen_set_sha=%s" % (
                raw.get("prereg_sha8", ""), str(raw.get("frozen_set_sha", ""))[:16]),
            "retry_condition": "not_recorded_in_source",
            "discriminating_counterexample": "not_recorded_in_source",
            "evidence_sha256": _sha256_bytes(s.encode("utf-8")),
            "source_ledger": source,
            "verdict_unchanged": True,
            "enters_verdict": False,
        }
        entries.append(entry)
    return {"entries": entries, "source": source, "count": len(entries), **boundary_fields()}


def parse_rule_template(text: str) -> dict:
    """解析候选规则模板：## RULE: <id> + 四字段 + 可选指令行。"""
    blocks = list(_RULE_RE.finditer(text))
    rules: list[dict] = []
    errors: list[dict] = []
    for i, m in enumerate(blocks):
        end = blocks[i + 1].start() if i + 1 < len(blocks) else len(text)
        body = text[m.end():end]
        rid = m.group(1)
        kv: dict[str, str] = {}
        for line in body.splitlines():
            km = _KV_RE.match(line.strip())
            if km:
                kv[km.group(1).strip()] = km.group(2).strip()
        rule = {
            "rule_id": rid,
            "trigger": kv.get("触发条件", ""),
            "scope": kv.get("适用范围", ""),
            "counterexample": kv.get("反例与区分案例", ""),
            "status": kv.get("状态", ""),
            "directive": kv.get("指令", ""),
        }
        missing = [k for k in RULE_FIELDS if not rule[k]]
        if missing:
            errors.append({"rule_id": rid, "code": "NK_MISSING_FIELD", "missing": missing})
        if rule["status"] and rule["status"] not in STATUS_ENUM:
            errors.append({"rule_id": rid, "code": "NK_INVALID_INPUT", "missing": ["status_enum"]})
        rules.append(rule)
    return {"rules": rules, "errors": errors, "count": len(rules), "ok": not errors, **boundary_fields()}


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", s).lower()


def detect_rule_conflicts(rules: Iterable[dict]) -> dict:
    """同 trigger + 同 target 上 must 与 must_not 并存 → RULE_CONFLICT。"""
    seen: dict[tuple[str, str], set[str]] = {}
    for r in rules:
        d = r.get("directive", "")
        if ":" not in d:
            continue
        kind, target = d.split(":", 1)
        if kind not in ("must", "must_not"):
            continue
        key = (_norm(r.get("trigger", "")), _norm(target))
        seen.setdefault(key, set()).add(kind)
    conflicts = [
        {"trigger": k[0], "target": k[1], "directives": sorted(v)}
        for k, v in seen.items() if len(v) > 1
    ]
    return {
        "conflicts": conflicts,
        "conflict_count": len(conflicts),
        "ok": not conflicts,
        "code": "RULE_CONFLICT" if conflicts else "NK_OK",
        **boundary_fields(),
    }


def audit_governance_docs(paths: Iterable[str], read_text) -> dict:
    """只读体检生产治理文档四字段覆盖现状；不修改任何文件。"""
    rows = []
    for p in paths:
        text = read_text(p)
        covered = {
            "触发条件": "触发条件" in text,
            "适用范围": "适用范围" in text,
            "反例与区分案例": "反例与区分案例" in text,
            "状态": "状态:" in text or "状态：" in text,
        }
        rows.append({"path": p, "covered": covered, "full_template": all(covered.values())})
    return {
        "docs": rows,
        "docs_with_full_template": sum(1 for r in rows if r["full_template"]),
        "docs_total": len(rows),
        "policy": "本轮只读体检，不自动改写生产治理文件",
        **boundary_fields(),
    }
