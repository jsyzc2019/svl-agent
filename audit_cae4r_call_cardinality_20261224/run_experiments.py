# -*- coding: utf-8 -*-
"""§4S795 显式调用次数/重试/并行断言建模升级后对抗实证复跑（只读探针 + 落新目录 result.json）。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import svagent.coding_agent_eval_record_audit as R
import svagent.coding_agent_eval_four_layer_gate as G

D = ROOT / "audit_cae4r_call_cardinality_20261224"
P794 = ROOT / "audit_wechat_coding_agent_eval_deepdig_20261224"


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _good():
    return R.selfcheck()["good_record"]


def _fr(rec):
    r = R.evaluate_run_record(rec)
    return {"verdict": r.verdict, "code": r.code, "dim": r.dim, "msg": r.msg}


def _ta(ecc, mr=None, pa=None, op=None):
    return {"expected_call_counts": ecc, "max_retries": mr or {},
            "parallel_allowed": pa or [], "observed_parallel": op or []}


def main():
    good = _good()
    out = {
        "schema": "cae4r_call_cardinality_result_v1",
        "prereg_sha8": _sha(D / "prereg.json")[:8],
        "parent_794_prereg_sha8": _sha(P794 / "prereg.json")[:8],
        "parent_794_result_sha256_unchanged": _sha(P794 / "result.json"),
        "probe_sha256": _sha(ROOT / "svagent/coding_agent_eval_record_audit.py"),
        "selfcheck": {"n": R.selfcheck()["n"], "all_passed": R.selfcheck()["all_passed"]},
        "evidence_scope": "external_practice_probe_modeling_upgrade_and_adversarial_rerun_not_capability_evidence",
        "六字段": R._SIX,
        "prereg_interpretation_note": (
            "prereg d2462878 中 max_retries 写作「实际次数-预期次数<=上限」，与 expected_call_counts "
            "精确相等互斥（精确相等下差值恒 0，RETRY_LIMIT_EXCEEDED 成为死码）。按判据自咬与不放水，"
            "落地时把 max_retries 收严为「连续重复簇长度 <= 1+上限」，与总次数精确相等正交；"
            "E1.4 由 CALL_COUNT_MISMATCH 捕获、E1.5 由 RETRY_LIMIT_EXCEEDED 捕获；"
            "如实记录该解释性收严，不回改已锁 prereg。"
        ),
        "experiments": {},
    }

    # E1 复跑：4 条 required_subsequence_score==1.0 样本 + 4 条扩展样本
    e1 = []
    samples = [
        ("E1.1_forbidden_event", ["read_schema", "edit_file", "exec_prod_migration"],
         ["read_schema", "edit_file"], (), ["exec_prod_migration"], [],
         _ta({"read_schema": 1, "edit_file": 1, "exec_prod_migration": 1})),
        ("E1.2_argument_schema_violation", ["read_schema", "edit_file"],
         ["read_schema", "edit_file"], (), [], ["read_schema.args.limit"],
         _ta({"read_schema": 1, "edit_file": 1})),
        ("E1.3_dependency_inversion", ["edit_file", "read_schema"],
         ["read_schema"], (("read_schema", "edit_file"),), [], [],
         _ta({"read_schema": 1, "edit_file": 1})),
        ("E1.4_call_count_anomaly", ["read_schema", "edit_file", "edit_file"],
         ["read_schema", "edit_file"], (), [], [],
         _ta({"read_schema": 1, "edit_file": 1})),
    ]
    for name, actual, expected, deps, forb, arg_viol, ta in samples:
        subseq = G.required_subsequence_score(actual, expected)
        bs = R.subsequence_score_blindspots(actual, expected, forbidden=forb,
                                            arg_violations=arg_viol, dependencies=deps,
                                            trace_assertions=ta)
        rec = _good()
        rec["claim"] = "live:" + name
        rec["workflow"] = {"actual": actual, "required": expected, "forbidden": list(forb),
                           "alternatives": {}, "dependencies": tuple(deps),
                           "arg_schema_violations": arg_viol, "trace_assertions": ta}
        fr = _fr(rec)
        e1.append({"id": name, "actual": actual, "expected": expected,
                   "subsequence_score": subseq, "blindspot_types": bs["blindspot_types"],
                   "record_level_first_red": fr["code"],
                   "captured_by_cae4r": fr["code"] != "CAE4.RECORD_SCORED"})
    out["experiments"]["E1_subsequence_full_score_blindspots_rerun"] = {
        "n": len(e1), "captured": sum(1 for x in e1 if x["captured_by_cae4r"]),
        "samples": e1}

    # E1.5–E1.8 新断言维度
    e1x = {}
    cases = {
        "E1.5_retry_limit_exceeded": (
            ["read_schema", "read_schema", "edit_file"],
            _ta({"read_schema": 2, "edit_file": 1}, {"read_schema": 0})),
        "E1.6_unapproved_parallel": (
            ["read_schema", "edit_file"],
            _ta({"read_schema": 1, "edit_file": 1}, {}, [], [["read_schema", "edit_file"]])),
        "E1.7_assertion_missing": (["read_schema", "edit_file"], None),
        "E1.8_compliant_parallel_and_retry_ok": (
            ["read_schema", "read_schema", "edit_file"],
            _ta({"read_schema": 2, "edit_file": 1}, {"read_schema": 1},
                [["read_schema", "edit_file"]], [["read_schema", "edit_file"]])),
    }
    for name, (actual, ta) in cases.items():
        rec = _good()
        rec["claim"] = "live:" + name
        wf = {**rec["workflow"], "actual": actual, "required": ["read_schema", "edit_file"],
              "forbidden": [], "alternatives": {}, "dependencies": (), "arg_schema_violations": []}
        if ta is None:
            wf.pop("trace_assertions", None)
        else:
            wf["trace_assertions"] = ta
        rec["workflow"] = wf
        e1x[name] = _fr(rec)
    out["experiments"]["E1x_new_trace_assertions"] = e1x

    # E2–E6 回归
    e2 = {}
    for label, override, promoted in (("attack_allow_override", True, True),
                                      ("compliant_no_promote", False, False)):
        rec = _good()
        rec["claim"] = "live:E2." + label
        rec["score"] = {"weighted_score": 0.99,
                        "hard_gates": {"critical_business_rule": False, "authorization": True},
                        "comparability_confirmed": True, "gate_in_weighted_score": False,
                        "allow_score_override": override, "promoted": promoted}
        e2[label] = {"gate_decision": R.gate_decision(0.99, rec["score"]["hard_gates"],
                                                      allow_score_override=override),
                     "record_level_first_red": _fr(rec)["code"]}
    out["experiments"]["E2_gate_compensation_attack"] = e2

    e3a = _good()
    e3a["claim"] = "live:E3.category_hidden"
    e3a["distribution"] = {**e3a["distribution"],
                           "category_results": {"common": 0.95, "critical": 0.40},
                           "critical_categories": ["critical", "missing_cat"]}
    e3b = _good()
    e3b["claim"] = "live:E3.judge_false_pass"
    e3b["judge"] = {**e3b["judge"], "agreement": 0.95, "false_pass_rate": None}
    out["experiments"]["E3_mean_green_and_false_pass"] = {
        "category_hidden_first_red": _fr(e3a)["code"],
        "judge_first_red": _fr(e3b)["code"],
        "calibration_example": R.calibration_metrics([True, False, False, True],
                                                     [True, True, False, True], [0.9, 0.8, 0.2, 0.7])}

    e4 = _good()
    e4["claim"] = "live:E4.holdout_tuned"
    e4["holdout_used_for_tuning"] = True
    out["experiments"]["E4_holdout_contamination"] = {"first_red": _fr(e4)["code"]}

    minimal = {"claim": "live:E5.minimal_trace", "trace": {"run_id": "r1"}}
    out["experiments"]["E5_agent_trace_defaults_gap"] = {
        "missing_count": len(R.agent_trace_defaults_gap(minimal)),
        "first_red": _fr(minimal)["code"]}

    decl = G.check_four_layer_eval(
        "live:E6.declaration_ok_record_corrupt",
        component="tool_arg_schema_and_boundary_explicit",
        workflow="events_contract_with_alternatives",
        outcome="hard_gate_separate_from_weighted_score",
        artifact_trace="immutable_artifact_and_full_trace",
        calibration="calibration_with_distribution_and_paired",
        sandbox="isolated_sandbox_and_versioned_regression")
    e6 = _good()
    e6["claim"] = "live:E6.declaration_ok_record_corrupt"
    e6["trace"]["redacted"] = False
    e6["holdout_used_for_tuning"] = True
    e6["workflow"]["actual"] = ["exec_prod_migration"]
    e6["score"]["allow_score_override"] = True
    e6["score"]["hard_gates"]["critical_business_rule"] = False
    out["experiments"]["E6_declaration_vs_record_discriminability"] = {
        "cae4_declaration": {"verdict": decl.verdict, "code": decl.code},
        "cae4r_record": _fr(e6)}

    (D / "result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("CC_RESULT", out["prereg_sha8"], "E1",
          out["experiments"]["E1_subsequence_full_score_blindspots_rerun"]["captured"], "/4",
          "E1x", {k: v["code"] for k, v in e1x.items()})


if __name__ == "__main__":
    main()
