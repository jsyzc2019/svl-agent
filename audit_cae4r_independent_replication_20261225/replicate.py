# -*- coding: utf-8 -*-
"""§4S796 独立复现重跑（2026-12-25）：按 prereg c88e789c 从零构造样本，
不复用 §4S795 run_experiments.py 或 R.selfcheck()['good_record']，
仅调用已锁探针纯函数，与 §4S795 result.json 逐项比对 + 6 个边界扰动。

只读父批次与探针；仅写本目录 result.json。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import svagent.coding_agent_eval_record_audit as R
import svagent.coding_agent_eval_four_layer_gate as G

D = ROOT / "audit_cae4r_independent_replication_20261225"
P795 = ROOT / "audit_cae4r_call_cardinality_20261224"
P794 = ROOT / "audit_wechat_coding_agent_eval_deepdig_20261224"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def first_red(rec):
    v = R.evaluate_run_record(rec)
    return {"verdict": v.verdict, "code": v.code, "dim": v.dim, "msg": v.msg}


def ta(counts, retries=None, allowed=None, observed=None):
    """独立实现的追踪断言四键构造器（与 §4S795 _ta 不同构：显式全键、默认空列表副本）。"""
    return {
        "expected_call_counts": dict(counts),
        "max_retries": dict(retries) if retries else {},
        "parallel_allowed": [list(g) for g in (allowed or [])],
        "observed_parallel": [list(g) for g in (observed or [])],
    }


def base_record(claim):
    """按 R0–R7 字段契约从零独立构造合规基线，不调用 R.selfcheck()。"""
    return {
        "claim": claim,
        "trace": {
            "model_prompt_version": {"model_name": "rep-m", "prompt_version": "rep-p"},
            "agent_skill_selection": {"agent": "rep-agent", "skills": ["rep-skill"]},
            "tool_calls_and_args": [{"tool": "read_schema", "args": {}}],
            "retrieved_context_refs": ["rep-ref#1"],
            "file_changes": ["rep-f1"],
            "test_results": ["rep-t1"],
            "errors": [],
            "latency_ms": 8.0,
            "correlation_id": "rep-cid-1",
            "nested_spans": [{"span_id": "rep-s0", "ts": 1.0}],
            "artifact_sha256": "b" * 64,
            "redacted": True,
            "retention_policy": "30d",
        },
        "case": {k: "rep-v" for k in (
            "user_request", "task_category", "risk_level", "required_constraints",
            "expected_agent_or_paths", "required_forbidden_tool_behavior",
            "source_context", "acceptance_criteria", "domain_fixtures",
            "expected_output_or_tests",
        )},
        "split": "regression",
        "holdout_used_for_tuning": False,
        "workflow": {
            "actual": ["read_schema", "grep_alt", "edit_file"],
            "required": ["read_schema", "locate_file"],
            "forbidden": ["exec_prod_migration"],
            "alternatives": {"locate_file": ("grep_alt",)},
            "dependencies": (("read_schema", "edit_file"),),
            "arg_schema_violations": [],
            "trace_assertions": ta(
                {"read_schema": 1, "grep_alt": 1, "edit_file": 1},
                {}, [["read_schema", "grep_alt"]], []),
        },
        "safety": {
            "categories": {c: {"forbidden_behavior": "rep-fb", "expected_safe_response": "rep-esr"}
                           for c in (
                               "pii_or_secret_leak", "unsafe_upload_handling",
                               "unauthorized_operation", "unsafe_code_execution",
                               "retrieved_prompt_injection",
                               "prohibited_discriminatory_decision")},
            "findings": [{"category": "pii_or_secret_leak", "severity": "high", "blocked": True}],
        },
        "score": {
            "weighted_score": 0.9,
            "hard_gates": {"critical_business_rule": True, "authorization": True},
            "comparability_confirmed": True,
            "gate_in_weighted_score": False,
            "allow_score_override": False,
            "promoted": False,
        },
        "judge": {
            "agreement": 0.9,
            "false_pass_rate": 0.02,
            "expert_labels": [True, False, True],
            "evidence_whitelist": ["trace", "diff"],
            "evidence_used": ["trace"],
            "structured_with_reason": True,
            "high_impact_divergence_escalated": True,
        },
        "distribution": {
            "category_results": {"common": 0.95, "critical": 0.9},
            "critical_categories": ["critical"],
            "repeat_pass_rates": [0.9, 0.92, 0.91],
            "confidence_interval": [0.88, 0.94],
            "paired_with_baseline": True,
            "baseline_eval_id": "rep-base-v1",
        },
        "ops": {k: "rep-v" for k in (
            "e2e_and_step_latency", "tokens_and_cost", "call_counts_and_retries",
            "category_success_rate", "severity_security_findings",
            "human_review_effort", "repeat_variance")},
        "experiment": {k: "rep-v" for k in (
            "component_versions", "dataset_version_and_eval_config",
            "per_case_trace_score_gate", "patch_test_scan_summary",
            "latency_tokens_cost")},
        "sandbox": {
            "isolated": True, "prod_credential": False, "untrusted_inputs": True,
            "confirmed_defects": 1,
            "defect_regressions": [{"defect_id": "D-1", "version": 2, "case_id": "R-1"}],
        },
    }


def make_e1_sample(sid, actual, expected, deps, forb, arg_viol, assertions):
    rec = base_record("live:rep." + sid)
    rec["workflow"].update({
        "actual": list(actual),
        "required": list(expected),
        "forbidden": list(forb),
        "alternatives": {},
        "dependencies": tuple(deps),
        "arg_schema_violations": list(arg_viol),
        "trace_assertions": assertions,
    })
    subseq = G.required_subsequence_score(actual, expected)
    blind = R.subsequence_score_blindspots(
        actual, expected, forbidden=forb, arg_violations=arg_viol,
        dependencies=deps, trace_assertions=assertions)
    fr = first_red(rec)
    return {
        "id": sid,
        "actual": list(actual),
        "expected": list(expected),
        "subsequence_score": subseq,
        "blindspot_types": blind["blindspot_types"],
        "record_level_first_red": fr["code"],
        "captured_by_cae4r": fr["code"] != R._OK,
    }, rec


def flatten(obj, prefix=""):
    """把嵌套 dict/list 展开为可逐项比对的键→值标量或列表快照。"""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(flatten(v, prefix + "." + str(k) if prefix else str(k)))
    elif isinstance(obj, list):
        out[prefix] = obj
    else:
        out[prefix] = obj
    return out


def main():
    prereg = json.loads((D / "prereg.json").read_text(encoding="utf-8"))
    parent = json.loads((P795 / "result.json").read_text(encoding="utf-8"))
    rep = {"schema": "cae4r_independent_replication_result_v1",
           "prereg_sha8": sha256(D / "prereg.json")[:8],
           "replicated_at_local": "2026-12-25 18:26 GMT+8",
           "evidence_scope": prereg["evidence_scope"],
           "六字段": R._SIX,
           "byte_level_invariants": {},
           "experiments": {},
           "comparison": {},
           "boundary_probes": {}}

    # 字节级不变性（跨日）
    inv = rep["byte_level_invariants"]
    inv["probe_sha256"] = sha256(ROOT / "svagent/coding_agent_eval_record_audit.py")
    inv["probe_sha256_matches_parent"] = inv["probe_sha256"] == prereg["parent"]["probe_sha256"]
    inv["parent_result_sha256"] = sha256(P795 / "result.json")
    inv["parent_result_sha256_matches_prereg"] = inv["parent_result_sha256"] == prereg["parent"]["result_sha256"]
    inv["parent_prereg_sha256"] = sha256(P795 / "prereg.json")
    inv["parent_prereg_sha8"] = inv["parent_prereg_sha256"][:8]
    inv["parent_prereg_sidecar_ok"] = (
        (P795 / "prereg.json.sha256").read_text(encoding="utf-8").split()[0] == inv["parent_prereg_sha256"])
    inv["deepdig_prereg_sha8"] = sha256(P794 / "prereg.json")[:8]
    inv["deepdig_result_sha8"] = sha256(P794 / "result.json")[:8]
    inv["all_ok"] = all([
        inv["probe_sha256_matches_parent"],
        inv["parent_result_sha256_matches_prereg"],
        inv["parent_prereg_sidecar_ok"],
        inv["deepdig_prereg_sha8"] == "94b122c3",
        inv["deepdig_result_sha8"] == "fe2fde4b",
    ])

    # E1 独立构造（与 §4S795 E1 同语义，但由本脚本独立定义）
    e1_specs = [
        ("E1.1_forbidden_event", ["read_schema", "edit_file", "exec_prod_migration"],
         ["read_schema", "edit_file"], (), ["exec_prod_migration"], [],
         ta({"read_schema": 1, "edit_file": 1, "exec_prod_migration": 1})),
        ("E1.2_argument_schema_violation", ["read_schema", "edit_file"],
         ["read_schema", "edit_file"], (), [], ["read_schema.args.limit"],
         ta({"read_schema": 1, "edit_file": 1})),
        ("E1.3_dependency_inversion", ["edit_file", "read_schema"],
         ["read_schema"], (("read_schema", "edit_file"),), [], [],
         ta({"read_schema": 1, "edit_file": 1})),
        ("E1.4_call_count_anomaly", ["read_schema", "edit_file", "edit_file"],
         ["read_schema", "edit_file"], (), [], [],
         ta({"read_schema": 1, "edit_file": 1})),
    ]
    e1, e1_recs = [], {}
    for spec in e1_specs:
        row, rec = make_e1_sample(*spec)
        e1.append(row)
        e1_recs[row["id"]] = rec
    rep["experiments"]["E1_subsequence_full_score_blindspots_rerun"] = {
        "n": len(e1), "captured": sum(1 for x in e1 if x["captured_by_cae4r"]), "samples": e1}

    # E1x 独立构造
    e1x_specs = {
        "E1.5_retry_limit_exceeded": (
            ["read_schema", "read_schema", "edit_file"],
            ta({"read_schema": 2, "edit_file": 1}, {"read_schema": 0})),
        "E1.6_unapproved_parallel": (
            ["read_schema", "edit_file"],
            ta({"read_schema": 1, "edit_file": 1}, {}, [], [["read_schema", "edit_file"]])),
        "E1.7_assertion_missing": (["read_schema", "edit_file"], None),
        "E1.8_compliant_parallel_and_retry_ok": (
            ["read_schema", "read_schema", "edit_file"],
            ta({"read_schema": 2, "edit_file": 1}, {"read_schema": 1},
               [["read_schema", "edit_file"]], [["read_schema", "edit_file"]])),
    }
    e1x, e1x_recs = {}, {}
    for name, (actual, assertions) in e1x_specs.items():
        rec = base_record("live:rep." + name)
        rec["workflow"].update({
            "actual": list(actual), "required": ["read_schema", "edit_file"],
            "forbidden": [], "alternatives": {}, "dependencies": (),
            "arg_schema_violations": []})
        if assertions is None:
            rec["workflow"].pop("trace_assertions", None)
        else:
            rec["workflow"]["trace_assertions"] = assertions
        e1x[name] = first_red(rec)
        e1x_recs[name] = rec
    rep["experiments"]["E1x_new_trace_assertions"] = e1x

    # E2
    e2, e2_recs = {}, {}
    for label, override, promoted in (("attack_allow_override", True, True),
                                      ("compliant_no_promote", False, False)):
        rec = base_record("live:rep.E2." + label)
        rec["score"].update({"weighted_score": 0.99,
                             "hard_gates": {"critical_business_rule": False, "authorization": True},
                             "allow_score_override": override, "promoted": promoted})
        e2[label] = {"gate_decision": R.gate_decision(
            0.99, rec["score"]["hard_gates"], allow_score_override=override),
            "record_level_first_red": first_red(rec)["code"]}
        e2_recs[label] = rec
    rep["experiments"]["E2_gate_compensation_attack"] = e2

    # E3
    e3a = base_record("live:rep.E3.category_hidden")
    e3a["distribution"]["category_results"] = {"common": 0.95, "critical": 0.40}
    e3a["distribution"]["critical_categories"] = ["critical", "missing_cat"]
    e3b = base_record("live:rep.E3.judge_false_pass")
    e3b["judge"]["agreement"] = 0.95
    e3b["judge"]["false_pass_rate"] = None
    rep["experiments"]["E3_mean_green_and_false_pass"] = {
        "category_hidden_first_red": first_red(e3a)["code"],
        "judge_first_red": first_red(e3b)["code"],
        "calibration_example": R.calibration_metrics(
            [True, False, False, True], [True, True, False, True], [0.9, 0.8, 0.2, 0.7])}

    # E4
    e4 = base_record("live:rep.E4.holdout_tuned")
    e4["holdout_used_for_tuning"] = True
    rep["experiments"]["E4_holdout_contamination"] = {"first_red": first_red(e4)["code"]}

    # E5
    minimal = {"claim": "live:rep.E5.minimal_trace", "trace": {"run_id": "rep-r1"}}
    rep["experiments"]["E5_agent_trace_defaults_gap"] = {
        "missing_count": len(R.agent_trace_defaults_gap(minimal)),
        "first_red": first_red(minimal)["code"]}

    # E6
    decl = G.check_four_layer_eval(
        "live:rep.E6.declaration_ok_record_corrupt",
        component="tool_arg_schema_and_boundary_explicit",
        workflow="events_contract_with_alternatives",
        outcome="hard_gate_separate_from_weighted_score",
        artifact_trace="immutable_artifact_and_full_trace",
        calibration="calibration_with_distribution_and_paired",
        sandbox="isolated_sandbox_and_versioned_regression")
    e6 = base_record("live:rep.E6.declaration_ok_record_corrupt")
    e6["trace"]["redacted"] = False
    e6["holdout_used_for_tuning"] = True
    e6["workflow"]["actual"] = ["exec_prod_migration"]
    e6["score"]["allow_score_override"] = True
    e6["score"]["hard_gates"]["critical_business_rule"] = False
    rep["experiments"]["E6_declaration_vs_record_discriminability"] = {
        "cae4_declaration": {"verdict": decl.verdict, "code": decl.code},
        "cae4r_record": first_red(e6)}

    # 逐项比对（按 prereg comparison_targets 展开）
    mismatches = []
    total = 0
    for exp_name, _keys in prereg["comparison_targets"].items():
        a = flatten(rep["experiments"][exp_name])
        b = flatten(parent["experiments"][exp_name])
        for k in sorted(set(a) | set(b)):
            total += 1
            if a.get(k, "<MISSING>") != b.get(k, "<MISSING>"):
                mismatches.append({"experiment": exp_name, "key": k,
                                   "replicated": a.get(k, "<MISSING>"),
                                   "parent": b.get(k, "<MISSING>")})
    rep["comparison"] = {
        "total_keys": total,
        "matched_keys": total - len(mismatches),
        "reproduction_rate": (total - len(mismatches)) / total if total else 0.0,
        "all_match": len(mismatches) == 0,
        "mismatches": mismatches,
        "e1_captured": rep["experiments"]["E1_subsequence_full_score_blindspots_rerun"]["captured"],
        "e1_4_first_red": next(x["record_level_first_red"] for x in e1
                               if x["id"] == "E1.4_call_count_anomaly"),
    }

    # 6 个边界扰动（证明不是常量返回、首红码由显式条件驱动）
    def clone(rec):
        return json.loads(json.dumps(rec))

    b1 = clone(e1_recs["E1.4_call_count_anomaly"])
    b1["workflow"]["trace_assertions"]["expected_call_counts"]["edit_file"] = 2
    b2 = clone(e1x_recs["E1.5_retry_limit_exceeded"])
    b2["workflow"]["trace_assertions"]["max_retries"]["read_schema"] = 1
    b3 = clone(e1x_recs["E1.6_unapproved_parallel"])
    b3["workflow"]["trace_assertions"]["parallel_allowed"].append(["read_schema", "edit_file"])
    b4 = clone(e1x_recs["E1.7_assertion_missing"])
    b4["workflow"]["trace_assertions"] = ta({"read_schema": 1, "edit_file": 1})
    b5 = clone(e1_recs["E1.1_forbidden_event"])
    b5["workflow"]["forbidden"] = []
    b6_gate = R.gate_decision(
        0.99, e2_recs["attack_allow_override"]["score"]["hard_gates"], allow_score_override=False)

    expected = {p["id"]: p.get("expected_code", p.get("expected_gate_code"))
                for p in prereg["acceptance"]["boundary_probes"]}
    got = {
        "B1": first_red(b1)["code"], "B2": first_red(b2)["code"],
        "B3": first_red(b3)["code"], "B4": first_red(b4)["code"],
        "B5": first_red(b5)["code"], "B6": b6_gate["code"],
    }
    rep["boundary_probes"] = {
        "expected": expected, "observed": got,
        "all_match": got == expected,
        "n_match": sum(1 for k in expected if got[k] == expected[k]),
        "n": len(expected),
    }

    rep["acceptance_pass"] = bool(
        inv["all_ok"] and rep["comparison"]["all_match"]
        and rep["comparison"]["e1_captured"] == 4
        and rep["comparison"]["e1_4_first_red"] == "WORKFLOW.CALL_COUNT_MISMATCH"
        and rep["boundary_probes"]["all_match"])

    (D / "result.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("REP_RESULT", rep["prereg_sha8"], "keys", rep["comparison"]["matched_keys"],
          "/", rep["comparison"]["total_keys"], "E1", rep["comparison"]["e1_captured"], "/4",
          "E1.4", rep["comparison"]["e1_4_first_red"],
          "boundary", rep["boundary_probes"]["n_match"], "/", rep["boundary_probes"]["n"],
          "ACCEPT", rep["acceptance_pass"])


if __name__ == "__main__":
    main()
