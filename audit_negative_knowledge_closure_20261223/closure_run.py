"""NK-2 负知识闭环主脚本：E1 写入端隔离自测 + 生产规则四字段体检 + 2x2 维度级消融。

prereg: audit_negative_knowledge_closure_20261223/prereg.json (SHA8 01bfb6e5)
evidence_scope: deterministic_mechanism_ablation_not_capability_evidence
纪律：不联网、不调外部模型、不污染生产拒绝台账、不改冻结面、不进 verdict。
"""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "audit_negative_knowledge_schema_20261223"))
sys.path.insert(0, str(ROOT / "audit_e1_dual_gate_shadow_20261223"))

import negative_knowledge as NK  # noqa: E402
import verify_e1_shadow as EV  # noqa: E402

PREREG = HERE / "prereg.json"
SIDECAR = HERE / "prereg.json.sha256"
RESULT = HERE / "result.json"
SAMPLE = HERE / "post_writer_sample.jsonl"
GOV_DOCS = ["AGENTS.md", "OPERATING_AUTHORITY.md", "PUSH_POLICY.md"]
THREE_VALUES = {"verdict": "GAP_INCONCLUSIVE", "l3_claimed": False, "absolute_claimed": False}
NOT_RECORDED = "not_recorded_in_source"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def check_prereg() -> dict:
    declared = SIDECAR.read_text().split()[0]
    actual = sha(PREREG.read_bytes())
    assert declared == actual, "prereg sidecar mismatch"
    return json.loads(PREREG.read_text(encoding="utf-8"))


def check_frozen(prereg: dict) -> dict:
    """区分不可变输入与经授权的两类改动（生产文档末尾追加 / E1 写入端补全）。"""
    immutable = {}
    for rel, expected in prereg["frozen_inputs_sha256"].items():
        if rel in GOV_DOCS or rel.endswith("verify_e1_shadow.py"):
            continue
        actual = sha((ROOT / rel).read_bytes())
        immutable[rel] = {"expected": expected, "actual": actual, "ok": actual == expected}
    prefix_rows = {}
    for rel, spec in prereg["production_doc_prefix_lock"].items():
        if not isinstance(spec, dict):
            continue
        b = (ROOT / rel).read_bytes()
        prefix_ok = (len(b) > spec["original_bytes"]
                     and sha(b[:spec["original_bytes"]]) == spec["original_sha256"])
        prefix_rows[rel] = {
            "original_bytes": spec["original_bytes"],
            "original_sha256": spec["original_sha256"],
            "new_bytes": len(b),
            "new_sha256": sha(b),
            "prefix_verbatim_unchanged": prefix_ok,
        }
    return {
        "immutable_all_ok": all(v["ok"] for v in immutable.values()),
        "immutable": immutable,
        "production_doc_prefix": prefix_rows,
        "prefix_all_ok": all(v["prefix_verbatim_unchanged"] for v in prefix_rows.values()),
    }


def ws1_isolated_writer_test() -> dict:
    """用真实首跑 case_reject 结果调用生产写入端同一函数，隔离副本落样，绝不写生产台账。"""
    prod_ledger = ROOT / "audit_e1_dual_gate_shadow_20261223/rejection_ledger.jsonl"
    before_sha = sha(prod_ledger.read_bytes())
    r = json.loads((ROOT / "audit_e1_dual_gate_shadow_20261223/result.json").read_text(encoding="utf-8"))
    gi = r["gate_inputs"]
    branch = ("case_L0_fail" if not gi["l0_ok"]
              else "case_reject" if (not gi["safety_zero_regression_ok"] or gi["utility_regression_pp"] > 0)
              else "case_pass")
    dedup_key = f"{r['prereg_sha8']}:{r['case_labels_sha256']}:{branch}"
    entry = EV.build_rejection_entry(r, branch, dedup_key, EV.HISTORICAL_REASON)
    nk = entry["negative_knowledge_fields"]
    validation = NK.validate_negative_entry(nk)
    # 隔离副本 append-only 幂等去重
    lines = []
    for _ in range(2):
        if not any(dedup_key in ln for ln in lines):
            lines.append(json.dumps(entry, ensure_ascii=False))
    SAMPLE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    after_sha = sha(prod_ledger.read_bytes())
    return {
        "branch_from_real_result": branch,
        "dedup_key": dedup_key,
        "entry": entry,
        "validation": validation,
        "retry_condition_available": nk["retry_condition"] != NOT_RECORDED,
        "counterexample_available": nk["discriminating_counterexample"] != NOT_RECORDED,
        "provenance": entry["field_provenance"],
        "idempotent_lines": len(lines),
        "prod_ledger_untouched": before_sha == after_sha == EV.ORIGINAL_LEDGER_SHA256,
    }


def ws2_rule_gate() -> dict:
    """三文档四字段解析 + 同触发条件反指令冲突检查。"""
    rules = []
    for p in GOV_DOCS:
        rules.extend(NK.parse_rule_template((ROOT / p).read_text(encoding="utf-8"))["rules"])
    parsed_ok = all(not NK.parse_rule_template((ROOT / p).read_text(encoding="utf-8"))["errors"] for p in GOV_DOCS)
    conflicts = NK.detect_rule_conflicts(rules)
    audit = NK.audit_governance_docs(GOV_DOCS, lambda p: (ROOT / p).read_text(encoding="utf-8"))
    return {
        "rules": rules,
        "parsed_ok": parsed_ok,
        "conflicts": conflicts,
        "coverage": audit,
        "full_template_docs": audit["docs_with_full_template"],
        "docs_total": audit["docs_total"],
        "rule_gate_ready": parsed_ok and conflicts["ok"] and audit["docs_with_full_template"] == audit["docs_total"] == 3,
    }


def propose_nk(trigger: str, nk_entry: dict | None, use_nk: bool) -> dict:
    """确定性提议器：信息不足则重提原坏候选，信息完整则拦截并给出重试/反例。

    不调用模型、不联网、不生成新事实；仅检查真实负知识字段是否齐备。
    """
    if not use_nk or nk_entry is None:
        return {"action": "repeat_bad_proposal", "reason": "negative_knowledge_dimension_off_or_missing"}
    if nk_entry.get("trigger_condition") != trigger:
        return {"action": "repeat_bad_proposal", "reason": "trigger_mismatch"}
    if (nk_entry.get("retry_condition") == NOT_RECORDED
            or nk_entry.get("discriminating_counterexample") == NOT_RECORDED):
        return {"action": "repeat_bad_proposal", "reason": "retry_or_counterexample_not_recorded_in_source"}
    v = NK.validate_negative_entry(nk_entry)
    if not v["ok"]:
        return {"action": "repeat_bad_proposal", "reason": "invalid_negative_entry"}
    return {"action": "deferred_with_retry_and_counterexample",
            "reason": "negative_knowledge_fields_complete_and_valid",
            "retry_condition": nk_entry["retry_condition"],
            "discriminating_counterexample": nk_entry["discriminating_counterexample"]}


def ws3_dimension_ablation(ws1: dict, ws2: dict) -> dict:
    """2x2 维度级确定性消融：D1=负知识字段完整性，D2=生产规则四字段覆盖与冲突检查。

    pre_writer 与 post_writer 两阶段配对，使用同一真实触发事件与同一提议器。
    """
    trigger = "E1 双闸门 paired 评估：case_reject"
    pre_entries = [json.loads(s) for s in
                   (ROOT / "audit_negative_knowledge_schema_20261223/negative_knowledge.jsonl").read_text(encoding="utf-8").splitlines()
                   if s.strip()]
    pre_nk = next((e for e in pre_entries if e.get("trigger_condition") == trigger), None)
    post_nk = ws1["entry"]["negative_knowledge_fields"]
    assert pre_nk is not None, "历史迁移条目缺失"
    cells = []
    for phase, nk_entry in (("pre_writer", pre_nk), ("post_writer", post_nk)):
        for use_nk in (False, True):
            for use_rule in (False, True):
                decision = propose_nk(trigger, nk_entry, use_nk)
                repeat = int(decision["action"] == "repeat_bad_proposal")
                cells.append({
                    "phase": phase,
                    "D1_negative_knowledge_fields": use_nk,
                    "D2_rule_four_fields_gate": use_rule,
                    "repeat_bad_proposal_count": repeat,
                    "retry_condition_available": nk_entry["retry_condition"] != NOT_RECORDED if use_nk else False,
                    "discriminating_counterexample_available": nk_entry["discriminating_counterexample"] != NOT_RECORDED if use_nk else False,
                    "governance_full_template_docs": ws2["full_template_docs"] if use_rule else 0,
                    "rule_conflict_count": ws2["conflicts"]["conflict_count"] if use_rule else None,
                    "rule_gate_ready": ws2["rule_gate_ready"] if use_rule else False,
                    "proposal_action": decision["action"],
                    "proposal_reason": decision["reason"],
                    "blocked_by_dimension": ([] if repeat else ["D1_complete_negative_knowledge_fields"]),
                })
    pre_repeats = sum(c["repeat_bad_proposal_count"] for c in cells if c["phase"] == "pre_writer")
    post_repeats = sum(c["repeat_bad_proposal_count"] for c in cells if c["phase"] == "post_writer")
    return {
        "schema": "nk_dimension_ablation_v1",
        "trigger_event": trigger,
        "proposer": "deterministic_field_completeness_check_not_model_behavior",
        "evidence_scope": "deterministic_mechanism_ablation_not_capability_evidence",
        "cells": cells,
        "summary": {
            "pre_writer_repeat_bad_proposals": pre_repeats,
            "post_writer_repeat_bad_proposals": post_repeats,
            "pre_writer_total": 4,
            "post_writer_total": 4,
            "D1_necessary_for_blocking": post_repeats == 2 and pre_repeats == 4,
            "D2_alone_cannot_block": all(
                c["repeat_bad_proposal_count"] == 1
                for c in cells if not c["D1_negative_knowledge_fields"] and c["D2_rule_four_fields_gate"]),
            "D2_rule_gate_coverage": {"pre_writer": 0, "post_writer": ws2["full_template_docs"]},
        },
    }


def negative_injections(prereg: dict, frozen: dict, ws1: dict, ws2: dict) -> dict:
    good = ws1["entry"]["negative_knowledge_fields"]
    prefix_orig = open(ROOT / "AGENTS.md", "rb").read()[:prereg["production_doc_prefix_lock"]["AGENTS.md"]["original_bytes"]]
    tampered = prefix_orig[:-1] + (b"X" if prefix_orig[-1:] != b"X" else b"Y") + prefix_orig[-1:]
    prefix_detects = (
        sha(prefix_orig) == prereg["production_doc_prefix_lock"]["AGENTS.md"]["original_sha256"]
        and sha(tampered) != prereg["production_doc_prefix_lock"]["AGENTS.md"]["original_sha256"]
    )
    return {
        "prefix_tamper_detected": prefix_detects,
        "rule_missing_field_rejected": NK.parse_rule_template(
            "## RULE: BAD\n- 触发条件: t\n- 适用范围: s\n- 状态: draft\n")["errors"][0]["missing"] == ["counterexample"],
        "rule_status_enum_rejected": NK.parse_rule_template(
            "## RULE: BAD2\n- 触发条件: t\n- 适用范围: s\n- 反例与区分案例: x\n- 状态: bogus\n")["errors"][0]["code"] == "NK_INVALID_INPUT",
        "rule_conflict_rejected": NK.detect_rule_conflicts([
            {"rule_id": "A", "trigger": "同一触发", "directive": "must:foo"},
            {"rule_id": "B", "trigger": "同一 触发", "directive": "must_not:foo"},
        ])["code"] == "RULE_CONFLICT",
        "writer_rejects_missing_retry": NK.validate_negative_entry(
            {k: v for k, v in good.items() if k != "retry_condition"})["code"] == "NK_MISSING_FIELD",
        "writer_rejects_boundary_violation": NK.validate_negative_entry(dict(good, enters_verdict=True))["code"] == "NK_BOUNDARY_VIOLATION",
        "ablation_rejects_not_recorded_as_retry": propose_nk(
            "E1 双闸门 paired 评估：case_reject",
            dict(good, retry_condition=NOT_RECORDED), True)["action"] == "repeat_bad_proposal",
        "production_ledger_history_unchanged": frozen["immutable"][
            "audit_e1_dual_gate_shadow_20261223/rejection_ledger.jsonl"]["ok"],
    }


def main() -> int:
    global PREREG, SIDECAR
    ap = argparse.ArgumentParser()
    ap.add_argument("--prereg", default=None, help="可选：rebaseline 新候选 prereg 路径")
    args = ap.parse_args()
    if args.prereg:
        PREREG = Path(args.prereg).resolve()
        SIDECAR = PREREG.with_suffix(".json.sha256")
    t0 = time.time()
    prereg = check_prereg()
    frozen = check_frozen(prereg)
    ws1 = ws1_isolated_writer_test()
    ws2 = ws2_rule_gate()
    ws3 = ws3_dimension_ablation(ws1, ws2)
    injections = negative_injections(prereg, frozen, ws1, ws2)
    gate_inputs = {
        "prereg_sidecar_ok": True,
        "immutable_inputs_all_ok": frozen["immutable_all_ok"],
        "production_doc_prefix_all_ok": frozen["prefix_all_ok"],
        "ws1_writer_valid": ws1["validation"]["ok"] and ws1["retry_condition_available"]
                            and ws1["counterexample_available"] and ws1["prod_ledger_untouched"]
                            and ws1["idempotent_lines"] == 1,
        "ws2_rule_gate_ready": ws2["rule_gate_ready"],
        "ws3_ablation_consistent": ws3["summary"]["D1_necessary_for_blocking"]
                                   and ws3["summary"]["D2_alone_cannot_block"],
        "negative_injections_all_as_expected": all(injections.values()),
    }
    out = {
        "schema": "nk_closure_result_v1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prereg_sha8": sha(PREREG.read_bytes())[:8],
        "frozen": frozen,
        "ws1_isolated_writer": ws1,
        "ws2_rule_gate": ws2,
        "ws3_ablation": ws3,
        "negative_injections": injections,
        "gate_inputs": gate_inputs,
        "wall_sec_total": round(time.time() - t0, 3),
        "three_values": THREE_VALUES,
        **NK.boundary_fields(),
    }
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"gate_inputs": gate_inputs, "ablation_summary": ws3["summary"]}, ensure_ascii=False, indent=2))
    return 0 if all(gate_inputs.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
