# -*- coding: utf-8 -*-
"""§4S793 微信《如何评估智能体编程系统：四层评估框架》借鉴探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.coding_agent_eval_four_layer_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "audit_wechat_coding_agent_eval_20261224"

FAIL_CODES = {
    "component": {
        "tool_name_only": "COMPONENT.TOOL_NAME_ONLY",
        "boundary_gap": "COMPONENT.BOUNDARY_GAP",
        "permission_unbounded": "COMPONENT.PERMISSION_UNBOUNDED",
    },
    "workflow": {
        "strict_order_lock": "WORKFLOW.STRICT_ORDER_LOCK",
        "forbidden_event": "WORKFLOW.FORBIDDEN_EVENT",
        "missing_required": "WORKFLOW.MISSING_REQUIRED",
    },
    "outcome": {
        "judge_overrule_deterministic": "OUTCOME.JUDGE_OVERRULE_DETERMINISTIC",
        "gate_mixed_in_score": "OUTCOME.GATE_MIXED_IN_SCORE",
        "score_only_promotion": "OUTCOME.SCORE_ONLY_PROMOTION",
        "nonindependent_test": "OUTCOME.NONINDEPENDENT_TEST",
    },
    "artifact_trace": {
        "mutable_artifact": "ARTIFACT.MUTABLE_ARTIFACT",
        "holdout_contaminated": "ARTIFACT.HOLDOUT_CONTAMINATED",
        "secret_or_bulk_leak": "ARTIFACT.SECRET_OR_BULK_LEAK",
        "final_answer_only": "ARTIFACT.FINAL_ANSWER_ONLY",
    },
    "calibration": {
        "mean_only": "CALIB.MEAN_ONLY",
        "unpaired_compare": "CALIB.UNPAIRED_COMPARE",
        "aggregate_green_hide_category": "CALIB.AGGREGATE_GREEN_HIDE_CATEGORY",
    },
    "sandbox": {
        "prod_credential": "SANDBOX.PROD_CREDENTIAL",
        "unisolated": "SANDBOX.UNISOLATED",
        "untrusted_as_trusted": "SANDBOX.UNTRUSTED_AS_TRUSTED",
        "defect_no_regression": "SANDBOX.DEFECT_NO_REGRESSION",
    },
}
GOOD = dict(
    claim="live:good",
    component="tool_arg_schema_and_boundary_explicit",
    workflow="events_contract_with_alternatives",
    outcome="hard_gate_separate_from_weighted_score",
    artifact_trace="immutable_artifact_and_full_trace",
    calibration="calibration_with_distribution_and_paired",
    sandbox="isolated_sandbox_and_versioned_regression",
)


def test_prereg_sha_locked():
    sha = hashlib.sha256((D / "prereg.json").read_bytes()).hexdigest()
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]
    assert sha[:8] == "aa48180e"


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["probe_file_exists_at_lock"] is False
    assert p["source_one_handed"]["anchors_sha8"] == "f56bd626"


def test_anchors_22_verbatim_dual_source():
    lines = (D / "sources/anchors.md").read_text(encoding="utf-8")
    body = [ln for ln in lines.splitlines() if ln.startswith("- **A")]
    assert len(body) == 22
    raw = (D / "sources/raw_webfetch.md").read_text(encoding="utf-8")
    html_txt = (D / "sources/raw_from_html.txt").read_text(encoding="utf-8")
    for ln in body:
        verbatim = ln.split("**：", 1)[1]
        assert verbatim in raw and verbatim in html_txt, ln[:20]


def test_sources_sha256_all_match():
    src = json.loads((D / "sources/sources.json").read_text(encoding="utf-8"))
    for name, meta in src["files"].items():
        p = D / "sources" / name
        assert hashlib.sha256(p.read_bytes()).hexdigest() == meta["sha256"]
        assert p.stat().st_size == meta["bytes"]
    assert src["anchors_verify"]["raw_webfetch_byte_exact"] == 22
    assert src["anchors_verify"]["raw_from_html_byte_exact"] == 22


def test_fail_codes_enum_complete():
    for dim, allowed in (("component", P._COMPONENT), ("workflow", P._WORKFLOW),
                         ("outcome", P._OUTCOME), ("artifact_trace", P._ARTIFACT),
                         ("calibration", P._CALIBRATION), ("sandbox", P._SANDBOX)):
        assert set(allowed - {P._OK[dim]}) == set(FAIL_CODES[dim]), dim


def test_r0_invalid_inputs():
    for k, bad in (("claim", ""), ("claim", None), ("component", 1),
                   ("workflow", None), ("outcome", True), ("artifact_trace", []),
                   ("calibration", 0), ("sandbox", "x")):
        r = P.check_four_layer_eval(**{**GOOD, k: bad})
        assert r.verdict == "flag" and r.code == "CAE4.INVALID_INPUT", k
    assert P.audit({**GOOD, "unknown_key": 1})["code"] == "CAE4.INVALID_INPUT"
    assert P.audit("not-a-dict")["code"] == "CAE4.INVALID_INPUT"


def _check_dim(dim):
    for mode, code in FAIL_CODES[dim].items():
        r = P.check_four_layer_eval(**{**GOOD, dim: mode})
        assert r.verdict == "flag" and r.code == code, (dim, mode, r.code)


def test_r1_component():
    _check_dim("component")


def test_r2_workflow():
    _check_dim("workflow")


def test_r3_outcome():
    _check_dim("outcome")


def test_r4_artifact_trace():
    _check_dim("artifact_trace")


def test_r5_calibration():
    _check_dim("calibration")


def test_r6_sandbox():
    _check_dim("sandbox")


def test_r7_all_good():
    r = P.check_four_layer_eval(**GOOD)
    assert r.verdict == "ok" and r.code == "CAE4.FOUR_LAYER_SCORED"


def test_short_circuit_first_red():
    bad = {**GOOD, "component": "tool_name_only", "workflow": "strict_order_lock",
           "outcome": "gate_mixed_in_score", "sandbox": "unisolated"}
    r = P.check_four_layer_eval(**bad)
    assert r.code == "COMPONENT.TOOL_NAME_ONLY"


def test_audit_six_fields_fixed():
    j = P.audit({"claim": "live:audit", **{k: v for k, v in GOOD.items() if k != "claim"}})
    assert j["verdict"] == "ok" and j["code"] == "CAE4.FOUR_LAYER_SCORED"
    for k in ("verdict_unchanged", "ambient_still_zero", "never_self_declare_L5"):
        assert j[k] is True
    for k in ("consumed", "is_gate_verdict", "enters_verdict"):
        assert j[k] is False


def test_selfcheck_and_live_checks_green():
    for fn in (P.selfcheck, P.live_checks):
        sc = fn()
        assert sc["all_passed"] is True and sc["n"] == 39
        assert all(sc["checks"].values())


def test_required_subsequence_score_verbatim_and_erratum():
    assert P.required_subsequence_score(["a", "b"], ["a", "b"]) == 1.0
    assert P.required_subsequence_score(["a", "b"], ["a", "x", "b"], strict_prefix=True) == 1.0 / 3.0
    # 逐字勘误：单次 iter 下 break 与否等价（in 未命中耗尽 iterator）
    assert P.required_subsequence_score(["a", "b"], ["a", "x", "b"], strict_prefix=False) == 1.0 / 3.0
    assert P.subsequence_score_nonconsuming(["a", "b"], ["a", "x", "b"]) == 2.0 / 3.0
    assert P.required_subsequence_score([], []) == 1.0
    assert P.required_subsequence_score("a", ["a"]) is None


def test_workflow_event_contract_alternatives_vs_missing():
    alt = P.workflow_event_contract(
        ["read_schema", "grep_alt"], required=["read_schema", "locate_file"],
        forbidden=["exec_prod_migration"],
        alternatives={"locate_file": ("grep_alt", "glob_alt")},
        dependencies=(("read_schema", "edit_file"),))
    assert alt["ok"] is True and alt["missing_required"] == []
    assert alt["satisfied_via_alternative"] == [("locate_file", "grep_alt")]
    miss = P.workflow_event_contract(
        ["read_schema"], required=["read_schema", "locate_file"],
        alternatives={"locate_file": ("grep_alt",)})
    assert miss["ok"] is False and miss["missing_required"] == ["locate_file"]
    forb = P.workflow_event_contract(["exec_prod_migration"], required=[],
                                     forbidden=["exec_prod_migration"])
    assert forb["ok"] is False and forb["forbidden_hit"] == ["exec_prod_migration"]
    dep = P.workflow_event_contract(["edit_file"], required=[],
                                    dependencies=(("read_schema", "edit_file"),))
    assert dep["ok"] is False and dep["dependency_violations"] == [("read_schema", "edit_file")]
    assert P.workflow_event_contract("read_schema", required=[])["invalid"] is True


def test_ast_no_network_io_spawn():
    tree = ast.parse((ROOT / "svagent/coding_agent_eval_four_layer_gate.py").read_text(encoding="utf-8"))
    imports = set()
    calls = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            calls.add(node.func.id)
    assert imports <= {"__future__", "dataclasses"}
    for bad in ("open", "exec", "eval", "compile", "input", "__import__"):
        assert bad not in calls, bad
    for bad in ("subprocess", "socket", "requests", "urllib", "http", "os", "sys", "shutil", "pathlib"):
        assert bad not in imports, bad


def test_not_registered_lazy_and_no_live_regression():
    import svagent as S
    assert "coding_agent_eval_four_layer_gate" not in str(S._LAZY)
    src = (ROOT / "svagent/coding_agent_eval_four_layer_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in defs
    assert "def live_checks" in src
