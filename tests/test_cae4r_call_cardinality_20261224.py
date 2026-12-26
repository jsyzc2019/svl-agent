# -*- coding: utf-8 -*-
"""§4S795 CAE4-R 显式调用次数/重试/并行断言建模升级守卫测试。"""
import ast
import hashlib
from pathlib import Path

import svagent.coding_agent_eval_record_audit as R

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "audit_cae4r_call_cardinality_20261224"
P = ROOT / "audit_wechat_coding_agent_eval_deepdig_20261224"


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _wf(**kw):
    g = R.selfcheck()["good_record"]["workflow"]
    return {**g, **kw}


def test_prereg_and_history_immutability():
    p = D / "prereg.json"
    sha = _sha(p)
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]
    assert sha[:8] == "d2462878"
    assert _sha(P / "prereg.json")[:8] == "94b122c3"
    assert _sha(P / "sources/anchors_round2.md")[:8] == "d98e0ca6"
    assert _sha(P / "result.json")[:8] == "fe2fde4b"
    assert _sha(ROOT / "svagent/coding_agent_eval_four_layer_gate.py")[:8] == "d8989df9"


def test_a07_verbatim():
    raw = (ROOT / "audit_wechat_coding_agent_eval_20261224/sources/raw_webfetch.md").read_text(encoding="utf-8")
    assert "参数、调用次数、禁止调用、重试和并行操作都需要显式的追踪断言来把关。同时得把真正漏掉的必需调用和有效的替代路径区分开来。" in raw


def test_four_new_failure_codes_and_compliant_positive():
    good = R.selfcheck()["good_record"]

    def code(wf):
        return R.evaluate_run_record({**good, "claim": "live:cc", "workflow": wf}).code

    assert code(_wf()) == "CAE4.RECORD_SCORED"
    assert code({k: v for k, v in _wf().items() if k != "trace_assertions"}) == "WORKFLOW.ASSERTION_MISSING"
    assert code(_wf(actual=["read_schema", "grep_alt", "edit_file", "edit_file"])) == "WORKFLOW.CALL_COUNT_MISMATCH"
    assert code(_wf(actual=["read_schema", "read_schema", "grep_alt", "edit_file"],
                    trace_assertions={"expected_call_counts": {"read_schema": 2, "grep_alt": 1, "edit_file": 1},
                                      "max_retries": {"read_schema": 0},
                                      "parallel_allowed": [], "observed_parallel": []})) == "WORKFLOW.RETRY_LIMIT_EXCEEDED"
    assert code(_wf(trace_assertions={**good["workflow"]["trace_assertions"],
                                      "observed_parallel": [["read_schema", "edit_file"]]})) == "WORKFLOW.UNAPPROVED_PARALLEL"
    assert code(_wf(actual=["read_schema", "read_schema", "grep_alt", "edit_file"],
                    trace_assertions={"expected_call_counts": {"read_schema": 2, "grep_alt": 1, "edit_file": 1},
                                      "max_retries": {"read_schema": 1},
                                      "parallel_allowed": [["read_schema", "grep_alt"]],
                                      "observed_parallel": [["read_schema", "grep_alt"]]})) == "CAE4.RECORD_SCORED"


def test_e1_4_subsequence_full_but_call_count_caught():
    actual = ["read_schema", "edit_file", "edit_file"]
    expected = ["read_schema", "edit_file"]
    ta = {"expected_call_counts": {"read_schema": 1, "edit_file": 1},
          "max_retries": {}, "parallel_allowed": [], "observed_parallel": []}
    bs = R.subsequence_score_blindspots(actual, expected, trace_assertions=ta)
    assert bs["subsequence_score"] == 1.0
    assert bs["workflow_ok"] is False
    assert bs["blindspot_types"] == ["call_count_mismatch"]
    good = R.selfcheck()["good_record"]
    r = R.evaluate_run_record({**good, "claim": "live:E1.4",
                               "workflow": {**good["workflow"], "actual": actual,
                                            "required": expected, "forbidden": [],
                                            "alternatives": {}, "dependencies": (),
                                            "trace_assertions": ta}})
    assert r.code == "WORKFLOW.CALL_COUNT_MISMATCH"


def test_ast_no_network_io_spawn():
    tree = ast.parse((ROOT / "svagent/coding_agent_eval_record_audit.py").read_text(encoding="utf-8"))
    imports, calls = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            calls.add(node.func.id)
    assert imports <= {"__future__", "dataclasses", "svagent", "coding_agent_eval_four_layer_gate"}
    for bad in ("open", "exec", "eval", "compile", "input", "__import__"):
        assert bad not in calls, bad
    for bad in ("subprocess", "socket", "requests", "urllib", "http", "os", "sys", "shutil", "pathlib", "json", "collections"):
        assert bad not in imports, bad


def test_not_registered_lazy_and_six_fields_fixed():
    import svagent as S
    assert "coding_agent_eval_record_audit" not in str(S._LAZY)
    src = (ROOT / "svagent/coding_agent_eval_record_audit.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in defs and "def live_checks" in src
    j = R.audit(R.selfcheck()["good_record"])
    assert j["verdict"] == "ok" and j["code"] == "CAE4.RECORD_SCORED"
    for k in ("verdict_unchanged", "ambient_still_zero", "never_self_declare_L5"):
        assert j[k] is True
    for k in ("consumed", "is_gate_verdict", "enters_verdict"):
        assert j[k] is False
