#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S818 保留裁定证据落盘（只读真实台账）。"""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from tools import evolution_governance as G
from tools import meta_improver_pair as MIP
from tools import self_evolution_engine as SE

A = ROOT / "audit_self_evolution_refactor_20261227"
OUT = A / "retain_decision_result.json"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rows = lambda rel: [json.loads(l) for l in (ROOT / rel).read_text(encoding="utf-8").splitlines() if l.strip()]

hb, gov = rows("life_kernel/data/heartbeat_evolution_log.jsonl"), rows("life_kernel/data/evolution_governance_log.jsonl")
pre4 = json.loads((A / "prereg_v4.json").read_text(encoding="utf-8"))
dec = [r for r in gov if r.get("event") == "EVO_RULE_RETAIN_DECISION"]
rule = MIP.current_rule(gov)
pairs = SE.build_action_pairs(hb, gov)
perf = SE.production_rule_performance(rule, pairs)
judgements = [r for r in gov if r.get("event") == "EVO_JUDGEMENT"]
last = judgements[-1]
out = {
    "schema": "retain_decision_evidence_v1",
    "authorization_verbatim": pre4["authorization_verbatim"],
    "prereg_v4_sha256": sha(A / "prereg_v4.json"),
    "ruling": "RETAIN_AND_REJUDGE_LATER",
    "ruling_verbatim": "保留积累再判",
    "decided_by": "user", "decided_at": "2026-12-27 08:08 GMT+8",
    "retain_decision_events": len(dec),
    "retain_decision_event_fields": sorted(dec[-1].keys()) if dec else [],
    "retained_rule": {"rule_id": rule.get("rule_id"),
                      "rule_spec": {k: rule.get(k) for k in ("recurring", "hit_zero", "no_regression")}},
    "production_rule_performance_on_real_pairs": perf,
    "rejudge_conditions": pre4["rejudge_conditions_locked"],
    "rejudge_actual_last_run": last.get("rejudge_check"),
    "rejudge_due_now": last.get("rejudge"),
    "mechanism_wiring": {
        "rejudge_flag_in_ledger": "EVO_JUDGEMENT.rejudge / .rejudge_reason / .rejudge_check",
        "auto_rollback": False,
        "auto_adopt_allowed": False,
        "criteria_unchanged": "prereg v2 criteria_v2 原样适用",
    },
    "invariants": {
        "governance_invariants_all_ok": G.governance_invariants()["all_ok"],
        "six_fields_ok": all(r.get(k) == v for r in hb + gov for k, v in
                             dict(verdict_unchanged=True, consumed=False, is_gate_verdict=False,
                                  ambient_still_zero=True, enters_verdict=False,
                                  never_self_declare_L5=True).items() if k in r),
        "verdict": json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))["verdict"],
    },
    "honesty_boundary": [
        "保留裁定不等于认可当前表现：生产规则在 19 对 / 38 字段真实配对上的读数 25/38（65.8%）已如实落账",
        "复判到期条件为配对数 ≥24 ∧ False 字段 ≥30 ∧ 距上次判定 ≥3 夜，三项须同时满足；当前缺 5 配对 / 5 False 字段",
        "复判不通过时也不自动回滚；回滚仍属用户裁定",
        "本次复跑为夜间窗口外 MANUAL 演练（不占配额），已如实标注；窗口内 SCHEDULED 通路已于 §4S816 验证",
    ],
}
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(A / (OUT.name + ".sha256")).write_text(sha(OUT) + "  " + OUT.name + "\n", encoding="utf-8")
for f in sorted(A.glob("*.json")):
    (A / (f.name + ".sha256")).write_text(sha(f) + "  " + f.name + "\n", encoding="utf-8")
for f in sorted(A.glob("*.py")):
    (A / (f.name + ".sha256")).write_text(sha(f) + "  " + f.name + "\n", encoding="utf-8")
print(json.dumps({"retain_events": len(dec), "perf": perf, "rejudge_due_now": last.get("rejudge"),
                  "missing": (last.get("rejudge_check") or {}).get("missing_conditions")}, ensure_ascii=False, indent=2))
