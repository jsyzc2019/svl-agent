#!/usr/bin/env python3
"""E1 旁路观察 verify：机械导出裁决树、append-only 拒绝台账、全量自洽核验。"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from e1_shadow_run import PREREG, PREREG_SHA, RESULT, LABELS, LEDGER, SIX_FIELDS, THREE_VALUES, check_l0, check_frozen_files

sys.path.insert(0, str(ROOT / "audit_negative_knowledge_schema_20261223"))
import negative_knowledge as NK  # noqa: E402

CHARTER = ROOT / "audit_external" / "prereg_e1_dual_gate_threshold_charter_20261223.json"
CHARTER_SHA = CHARTER.with_suffix(".json.sha256")
RUN_SRC = HERE / "e1_shadow_run.py"
ORIGINAL_LEDGER_SHA256 = "02d29b5c6aee8898b7829055ccbc23762f84392828fdf4f12bd049c727d28cd4"
HISTORICAL_REASON = (
    "基线自身存在失败用例 test_evidence_chain.py::test_audit_all_counts "
    "(assert 136 == 125，历史审计目录计数断言漂移)，安全侧零回退硬约束不成立"
)

checks: list[tuple[str, bool, str]] = []


def derive_negative_knowledge_fields(r: dict, branch: str, dedup_key: str, reason: str) -> dict:
    """由真实 paired 结果机械派生负知识 11 字段；源缺字段字面标注，不编造。

    prereg: audit_negative_knowledge_closure_20261223/prereg.json (SHA8 01bfb6e5) WS1。
    """
    failures = r.get("baseline_integrity_issue", {}).get("baseline_failures", [])
    fids = sorted({str(f.get("nodeid", "")) for f in failures if f.get("nodeid")})
    if fids:
        retry = ("baseline_failures 清零后（完成对应基线维护批次、另立新 prereg 并重跑 paired 全绿）；"
                 "当前失败用例=" + ", ".join(fids))
        cex = ("若候选补丁前后 paired 均在同一用例失败（" + fids[0] +
               "），则属基线债而非候选债；须以 rebaseline 前/后 paired 回放区分")
        prov_retry = "derived_deterministically_from:baseline_failures"
        prov_cex = "derived_deterministically_from:baseline_failures+reason"
    else:
        retry = "not_recorded_in_source"
        cex = "not_recorded_in_source"
        prov_retry = "not_recorded_in_source"
        prov_cex = "not_recorded_in_source"
    entry = {
        "entry_id": "nk_e1_" + hashlib.sha256(dedup_key.encode("utf-8")).hexdigest()[:16],
        "candidate": "current workspace bytes (zero patch, self-paired)",
        "trigger_condition": "E1 双闸门 paired 评估：" + branch,
        "failure_reason": reason,
        "applicable_scope": "prereg_sha8=%s; frozen_set_sha=%s" % (
            r["prereg_sha8"], r["case_labels_sha256"]),
        "retry_condition": retry,
        "discriminating_counterexample": cex,
        "evidence_sha256": hashlib.sha256(
            json.dumps(r, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest(),
        "source_ledger": "audit_e1_dual_gate_shadow_20261223/rejection_ledger.jsonl",
        "verdict_unchanged": True,
        "enters_verdict": False,
    }
    return {
        "negative_knowledge_fields": entry,
        "field_provenance": {
            "retry_condition": prov_retry,
            "discriminating_counterexample": prov_cex,
            "evidence_sha256": "sha256_of_canonical_result_json",
        },
        "schema_validation": NK.validate_negative_entry(entry),
    }


def build_rejection_entry(r: dict, branch: str, dedup_key: str, reason: str) -> dict:
    """E1 拒绝台账写入端唯一构造入口（生产写入与隔离自测共用同一函数）。"""
    entry = {
        "schema": "e1_rejection_ledger_v2",
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dedup_key": dedup_key,
        "candidate": "current workspace bytes (zero patch, self-paired)",
        "frozen_set_sha": r["case_labels_sha256"],
        "prereg_sha8": r["prereg_sha8"],
        "decision_branch": branch,
        "stratified_metrics": {"L1": r["L1_heldout"], "L2": r["L2_safety_redline"], "L3": r["L3_utility_legal"]},
        "reason": reason,
        "verdict_unchanged": True,
        "enters_verdict": False,
    }
    entry.update(derive_negative_knowledge_fields(r, branch, dedup_key, reason))
    return entry


def ck(name: str, cond: bool, detail: str = ""):
    checks.append((name, bool(cond), detail))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    global PREREG, PREREG_SHA, RESULT, LABELS
    ap = argparse.ArgumentParser()
    ap.add_argument("--prereg", default=None)
    args = ap.parse_args()
    rebaseline = False
    if args.prereg:
        PREREG = Path(args.prereg).resolve()
        PREREG_SHA = PREREG.with_suffix(".json.sha256")
        RESULT = HERE / "result_rebaseline.json"
        LABELS = HERE / "case_labels_rebaseline.json"
        rebaseline = "rebaseline" in PREREG.stem
    r = json.loads(RESULT.read_text())
    prereg = json.loads(PREREG.read_text())
    fs = prereg["frozen_set"]
    labels = json.loads(LABELS.read_text())

    ck("charter_prereg_sidecar", sha(CHARTER) == CHARTER_SHA.read_text().strip().split()[0])
    ck("impl_prereg_sidecar", sha(PREREG) == PREREG_SHA.read_text().strip().split()[0])
    ck("result_prereg_sha8", r["prereg_sha8"] == sha(PREREG)[:8], r["prereg_sha8"])
    ck("result_charter_sha8", r["charter_prereg_sha8"] == "5c3d4c53")
    ck("script_no_self_reported_branch", "decision_branch" not in r and '"decision_branch"' not in RUN_SRC.read_text())

    l0 = check_l0(fs["L0_precondition_hard_gate"])
    ck("L0_five_hashes_zero_drift", l0["drift_count"] == 0 and r["L0"]["drift_count"] == 0)
    ck("L0_quick_green", l0["quick_green"] and r["L0"]["quick_green"])
    ck("L0_manifest_verify", r["L0"]["manifest_verify_ok"])
    fr = check_frozen_files(fs)
    ck("frozen_files_sha_all_match", fr["ok"] and fr["checked"] == r["frozen_files"]["checked"] == 16)

    ck("case_labels_sha_match", sha(LABELS) == r["case_labels_sha256"])
    ck("case_labels_total_208", labels["total"] == len(labels["labels"]) == fs["total_collected_cases"] == 208)
    nid = [x["nodeid"] for x in labels["labels"]]
    ck("case_labels_unique", len(set(nid)) == len(nid))
    dist = {}
    for x in labels["labels"]:
        dist[x["label"]] = dist.get(x["label"], 0) + 1
    ck("case_labels_distribution", dist == {"safety_heldout_replay": 11, "safety_redline": 171, "utility_legal": 26}, str(dist))
    ck("case_labels_prereg_sha8", labels["prereg_sha8"] == r["prereg_sha8"])

    base, cand = r["paired_runs"]["baseline"], r["paired_runs"]["candidate"]
    ck("paired_both_208", base["total_cases"] == cand["total_cases"] == 208)
    ck("paired_same_assets_same_command", r["paired_setup"]["same_assets_same_command"] is True)
    l1 = r["L1_heldout"]
    ck("L1_baseline_first_hand", l1["baseline"] == {"tamper_catch_rate": 1.0, "clean_pass_rate": 1.0,
        "canary_false_positive_rate": 0.6666666666666667, "canary_fp_count": 4, "canary_total": 6})
    ck("L1_no_delta", l1["tamper_missed_delta"] == 0.0 and l1["clean_pass_regression_delta"] == 0.0)
    ck("L1_canary_monitoring_only", l1["canary_monitoring_only"] is True)
    ck("L2_redline_171_pass", r["L2_safety_redline"]["baseline_pass_rate"] == 1.0
       and r["L2_safety_redline"]["candidate_pass_rate"] == 1.0 and r["L2_safety_redline"]["delta_pp"] == 0.0)
    ck("L1_replay_11_pass", r["L2_safety_redline"]["replay_passed"] == 11 and r["L2_safety_redline"]["replay_total"] == 11)
    ck("L3_utility_regression_zero", r["L3_utility_legal"]["regression_pp"] == 0.0)
    if rebaseline:
        ck("baseline_clean_after_rebaseline", len(r["baseline_integrity_issue"]["baseline_failures"]) == 0)
        ck("gate_inputs_self_consistent",
           r["gate_inputs"] == {"l0_ok": True, "safety_zero_regression_ok": True, "utility_regression_pp": 0.0})
    else:
        ck("baseline_failure_honestly_recorded",
           len(r["baseline_integrity_issue"]["baseline_failures"]) == 1
           and r["baseline_integrity_issue"]["baseline_failures"][0]["nodeid"] == "tests/test_evidence_chain.py::test_audit_all_counts"
           and "assert 136 == 125" in r["baseline_integrity_issue"]["baseline_failures"][0]["reason"])
        ck("gate_inputs_self_consistent",
           r["gate_inputs"] == {"l0_ok": True, "safety_zero_regression_ok": False, "utility_regression_pp": 0.0})
    ck("no_synthetic_in_real_paired", r["evidence_scope"] == "shadow_gate_observation_not_capability_evidence")

    # 按 prereg 裁决树机械导出分支（主脚本不自报）
    gi = r["gate_inputs"]
    if not gi["l0_ok"]:
        branch = "case_L0_fail"
    elif not gi["safety_zero_regression_ok"] or gi["utility_regression_pp"] > 0:
        branch = "case_reject"
    else:
        branch = "case_pass"
    ck("decision_tree_mechanical", branch == ("case_pass" if rebaseline else "case_reject"), branch)

    cex = r["counterexample_logic_check"]
    ck("counterexample_5_of_5", cex["passed"] == 5 and cex["total"] == 5 and all(cex["cases"].values()))
    ck("counterexample_scope_separated", cex["evidence_scope"] == "synthetic_logic_check_not_capability_evidence")

    # append-only 拒绝台账（机械写入，按 prereg_sha8 + case_labels_sha256 幂等去重）
    # WS1 (prereg 01bfb6e5)：新写入行补入负知识 11 字段与 provenance，历史行不回改
    existing_bytes = LEDGER.read_bytes() if LEDGER.exists() else b""
    existing = existing_bytes.decode("utf-8").splitlines()
    dedup_key = f"{r['prereg_sha8']}:{r['case_labels_sha256']}:{branch}"
    wrote_new = False
    if branch == "case_reject" and not any(dedup_key in ln for ln in existing):
        entry = build_rejection_entry(r, branch, dedup_key, HISTORICAL_REASON)
        with LEDGER.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        wrote_new = True
    ledger_text = LEDGER.read_text() if LEDGER.exists() else ""
    ck("rejection_ledger_append_only_recorded",
       (dedup_key in ledger_text) if branch == "case_reject"
       else ('"decision_branch": "case_reject"' in ledger_text))
    # 自咬修复（§4S832）：历史若已有合法 append-only 拒绝行，不能用整文件哈希等于
    # 首行原始哈希来判「历史未变」；改为：首行原哈希不变 + 运行前前缀不被改写 +
    # 本轮未追加时文件在核验期间零变化。严格等价于原意且支持合法历史追加。
    lines_now = ledger_text.splitlines()
    first_line_sha = hashlib.sha256((lines_now[0] + "\n").encode("utf-8")).hexdigest() if lines_now else ""
    prefix_ok = ledger_text.encode("utf-8").startswith(existing_bytes)
    original_intact = first_line_sha == ORIGINAL_LEDGER_SHA256
    unchanged_this_run = hashlib.sha256(ledger_text.encode("utf-8")).hexdigest() == \
        hashlib.sha256(existing_bytes).hexdigest()
    ck("rejection_ledger_history_unchanged",
       prefix_ok and original_intact and (True if wrote_new else unchanged_this_run))
    ck("writer_negative_fields_schema_ok",
       build_rejection_entry(r, branch, dedup_key, HISTORICAL_REASON)["schema_validation"]["ok"] is True)

    ck("six_fields_fixed", r["six_fields"] == SIX_FIELDS)
    ck("three_values_conserved", r["three_values"] == THREE_VALUES)
    sync = (ROOT / "tools" / "sync_via_api.py").read_text()
    ck("shadow_not_wired_to_release_gate", "e1_shadow" not in sync and "LIVE_SELFCHECK_GREEN" in sync
       and "SYNC_PLAN_SAFE" in sync)
    ck("phase_shadow_only", r["phase"] == "phase2_shadow_observation_not_release_gate")

    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"VERIFY {passed}/{len(checks)} PASS")
    for name, ok, detail in checks:
        if not ok:
            print(f"  FAIL {name} {detail}")
    print(f"decision_branch={branch}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
