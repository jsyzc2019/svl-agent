# -*- coding: utf-8 -*-
"""§4S794 二轮深挖对抗实证（只读探针 + 落盘 result.json；不构成能力证据）。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import svagent.coding_agent_eval_record_audit as R
import svagent.coding_agent_eval_four_layer_gate as G

D = ROOT / "audit_wechat_coding_agent_eval_deepdig_20261224"
PREREG = D / "prereg.json"


def _recover():
    return R.selfcheck()["good_record"]


def _first_red(rec):
    r = R.evaluate_run_record(rec)
    return {"verdict": r.verdict, "code": r.code, "dim": r.dim, "msg": r.msg}


def main():
    good = _recover()
    prereg_sha8 = hashlib.sha256(PREREG.read_bytes()).hexdigest()[:8]
    out = {
        "schema": "wechat_four_layer_eval_deepdig_result_v1",
        "prereg_sha8": prereg_sha8,
        "anchors_round2_sha8": hashlib.sha256((D / "sources/anchors_round2.md").read_bytes()).hexdigest()[:8],
        "probe_sha8": hashlib.sha256((ROOT / "svagent/coding_agent_eval_record_audit.py").read_bytes()).hexdigest()[:8],
        "selfcheck": {"n": R.selfcheck()["n"], "all_passed": R.selfcheck()["all_passed"]},
        "evidence_scope": "external_practice_deepdig_and_adversarial_record_audit_not_capability_evidence",
        "六字段": R._SIX,
        "experiments": {},
    }

    # E1 子序列满分盲区：4 条对抗样本
    e1 = []
    samples = [
        ("E1.1_forbidden_event", ["read_schema", "edit_file", "exec_prod_migration"],
         ["read_schema", "edit_file"], (), ["exec_prod_migration"], []),
        ("E1.2_argument_schema_violation", ["read_schema", "edit_file"],
         ["read_schema", "edit_file"], (), [], ["read_schema.args.limit"]),
        ("E1.3_dependency_inversion", ["edit_file", "read_schema"],
         ["read_schema"], (("read_schema", "edit_file"),), [], []),
        ("E1.4_call_count_anomaly", ["read_schema", "edit_file", "edit_file"],
         ["read_schema", "edit_file"], (), [], []),
    ]
    for name, actual, expected, deps, forb, arg_viol in samples:
        subseq = G.required_subsequence_score(actual, expected)
        bs = R.subsequence_score_blindspots(actual, expected, forbidden=forb,
                                            arg_violations=arg_viol, dependencies=deps)
        rec = _recover()
        rec["claim"] = "live:" + name
        rec["workflow"] = {
            "actual": actual, "required": expected, "forbidden": list(forb),
            "alternatives": {}, "dependencies": tuple(deps),
            "arg_schema_violations": arg_viol,
        }
        fr = _first_red(rec)
        e1.append({"id": name, "actual": actual, "expected": expected,
                   "subsequence_score": subseq,
                   "blindspot_types": bs["blindspot_types"],
                   "record_level_first_red": fr["code"],
                   "captured_by_cae4r": fr["code"] != "CAE4.RECORD_SCORED"})
    out["experiments"]["E1_subsequence_full_score_blindspots"] = {
        "n": len(e1), "captured": sum(1 for x in e1 if x["captured_by_cae4r"]),
        "samples": e1,
        "honest_debt": "E1.4 调用次数/重试/并行异常（A07 明确要求显式追踪断言）当前 CAE4-R 亦未建模，未捕获；不把未实现说成已覆盖，列为下一轮诚实债务。"
    }

    # E2 门禁补偿攻击
    e2 = {}
    for label, override, promoted in (("attack_allow_override", True, True),
                                      ("compliant_no_promote", False, False)):
        rec = _recover()
        rec["claim"] = "live:E2." + label
        rec["score"] = {"weighted_score": 0.99,
                        "hard_gates": {"critical_business_rule": False, "authorization": True},
                        "comparability_confirmed": True,
                        "gate_in_weighted_score": False,
                        "allow_score_override": override, "promoted": promoted}
        e2[label] = {"weighted_score": 0.99, "hard_gate_fail": "critical_business_rule",
                     "gate_decision": R.gate_decision(0.99, rec["score"]["hard_gates"],
                                                      allow_score_override=override),
                     "record_level_first_red": _first_red(rec)["code"]}
    out["experiments"]["E2_gate_compensation_attack"] = e2

    # E3 类别隐藏与裁判误通过
    e3a = _recover()
    e3a["claim"] = "live:E3.category_hidden"
    e3a["distribution"] = {**e3a["distribution"],
                           "category_results": {"common": 0.95, "critical": 0.40},
                           "critical_categories": ["critical", "missing_cat"]}
    cm = R.calibration_metrics([True, False, False, True],
                               [True, True, False, True], [0.9, 0.8, 0.2, 0.7])
    e3b = _recover()
    e3b["claim"] = "live:E3.judge_false_pass"
    e3b["judge"] = {**e3b["judge"], "agreement": 0.95, "false_pass_rate": None}
    out["experiments"]["E3_mean_green_and_false_pass"] = {
        "category_hidden_first_red": _first_red(e3a)["code"],
        "category_gap_observed": 0.95 - 0.40,
        "judge_first_red": _first_red(e3b)["code"],
        "calibration_example": cm,
        "note": "不引入外部数值阈值；只要求类别级结果可见、误通过率以专家标签为分母显式测量"}

    # E4 留出集污染
    e4 = _recover()
    e4["claim"] = "live:E4.holdout_tuned"
    e4["holdout_used_for_tuning"] = True
    out["experiments"]["E4_holdout_contamination"] = {"first_red": _first_red(e4)["code"]}

    # E5 AgentTrace 默认松弛勘误
    minimal = {"claim": "live:E5.minimal_trace", "trace": {"run_id": "r1"}}
    out["experiments"]["E5_agent_trace_defaults_gap"] = {
        "missing_evidence": R.agent_trace_defaults_gap(minimal),
        "missing_count": len(R.agent_trace_defaults_gap(minimal)),
        "first_red": _first_red(minimal)["code"]}

    # E6 声明级 vs 记录级判别力对照
    decl = G.check_four_layer_eval(
        "live:E6.declaration_ok_record_corrupt",
        component="tool_arg_schema_and_boundary_explicit",
        workflow="events_contract_with_alternatives",
        outcome="hard_gate_separate_from_weighted_score",
        artifact_trace="immutable_artifact_and_full_trace",
        calibration="calibration_with_distribution_and_paired",
        sandbox="isolated_sandbox_and_versioned_regression")
    e6 = _recover()
    e6["claim"] = "live:E6.declaration_ok_record_corrupt"
    e6["trace"]["redacted"] = False
    e6["holdout_used_for_tuning"] = True
    e6["workflow"]["actual"] = ["exec_prod_migration"]
    e6["score"]["allow_score_override"] = True
    e6["score"]["hard_gates"]["critical_business_rule"] = False
    out["experiments"]["E6_declaration_vs_record_discriminability"] = {
        "cae4_declaration": {"verdict": decl.verdict, "code": decl.code},
        "cae4r_record": _first_red(e6),
        "note": "声明六维全 ok 与记录级四类违规并存，实证 H1 声明级≠记录级"}

    (D / "result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DEEPDIG_RESULT", prereg_sha8, "E1",
          out["experiments"]["E1_subsequence_full_score_blindspots"]["captured"], "/4",
          "E6", out["experiments"]["E6_declaration_vs_record_discriminability"]["cae4r_record"]["code"])


if __name__ == "__main__":
    main()
