# -*- coding: utf-8 -*-
"""§4S794 微信四层评估框架二轮深挖·记录级审计器 CAE4-R 守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.coding_agent_eval_record_audit as R
import svagent.coding_agent_eval_four_layer_gate as G

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "audit_wechat_coding_agent_eval_deepdig_20261224"
P1 = ROOT / "audit_wechat_coding_agent_eval_20261224"


def _sha8(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def test_prereg_and_anchors_locked():
    p = D / "prereg.json"
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]
    assert sha[:8] == "94b122c3"
    assert json.loads(p.read_text())["probe_file_exists_at_lock"] is False
    a2 = D / "sources/anchors_round2.md"
    assert _sha8(a2) == "d98e0ca6"
    assert a2.with_suffix(".md.sha256").read_text().strip().split()[0] == hashlib.sha256(a2.read_bytes()).hexdigest()


def test_round2_anchors_14_verbatim_dual_source():
    lines = (D / "sources/anchors_round2.md").read_text(encoding="utf-8")
    body = [ln for ln in lines.splitlines() if ln.startswith("- **A")]
    assert len(body) == 14
    raw = (P1 / "sources/raw_webfetch.md").read_text(encoding="utf-8")
    html_txt = (P1 / "sources/raw_from_html.txt").read_text(encoding="utf-8")
    raw_hits = html_hits = 0
    for ln in body:
        verbatim = ln.split("**：", 1)[1]
        assert verbatim in raw, ln[:20]
        raw_hits += 1
        if verbatim in html_txt:
            html_hits += 1
    assert (raw_hits, html_hits) == (14, 12)


def test_round1_locked_files_unchanged():
    assert _sha8(P1 / "prereg.json") == "aa48180e"
    assert _sha8(P1 / "sources/anchors.md") == "f56bd626"
    assert _sha8(ROOT / "svagent/coding_agent_eval_four_layer_gate.py") == "d8989df9"


def test_selfcheck_and_live_checks_green():
    for fn in (R.selfcheck, R.live_checks):
        s = fn()
        assert s["all_passed"] is True and s["n"] == 51
        assert all(s["checks"].values())


def test_six_fields_constant():
    good = R.selfcheck()["good_record"]
    j = R.audit(good)
    assert j["verdict"] == "ok" and j["code"] == "CAE4.RECORD_SCORED"
    assert j["dim"] == "ALL"
    for k in ("verdict_unchanged", "ambient_still_zero", "never_self_declare_L5"):
        assert j[k] is True
    for k in ("consumed", "is_gate_verdict", "enters_verdict"):
        assert j[k] is False


def test_subsequence_full_but_workflow_fail():
    bs = R.subsequence_score_blindspots(
        ["read_schema", "edit_file", "exec_prod_migration"],
        ["read_schema", "edit_file"], forbidden=["exec_prod_migration"],
        trace_assertions={"expected_call_counts": {"read_schema": 1, "edit_file": 1,
                                                   "exec_prod_migration": 1},
                          "max_retries": {}, "parallel_allowed": [], "observed_parallel": []})
    assert bs["subsequence_score"] == 1.0 and bs["workflow_ok"] is False
    assert bs["blindspot_types"] == ["forbidden_event"]
    assert G.required_subsequence_score(["read_schema", "edit_file", "exec_prod_migration"],
                                        ["read_schema", "edit_file"]) == 1.0


def test_gate_not_compensated_by_score():
    assert R.gate_decision(0.99, {"critical_business_rule": False})["promote"] is False
    atk = R.gate_decision(0.99, {"critical_business_rule": False},
                          allow_score_override=True)
    assert atk["promote"] is True and atk["code"] == "GATE.OVERRIDDEN_BY_SCORE"


def test_calibration_false_pass_rate_vs_mean_score():
    m = R.calibration_metrics([True, False, False, True],
                              [True, True, False, True], [0.9, 0.8, 0.2, 0.7])
    assert m["agreement"] == 0.75 and m["false_pass_rate"] == 0.5
    assert m["mean_score"] == 0.65
    assert R.calibration_metrics([True], [True, False], [0.5]) is None


def test_agent_trace_defaults_gap():
    gap = R.agent_trace_defaults_gap({"claim": "live:minimal", "run_id": "r1"})
    assert len(gap) == 8 and "model_prompt_version" in gap and "tool_calls_and_args" in gap


def test_ast_no_network_io_spawn():
    tree = ast.parse((ROOT / "svagent/coding_agent_eval_record_audit.py").read_text(encoding="utf-8"))
    imports = set()
    calls = set()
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
    for bad in ("subprocess", "socket", "requests", "urllib", "http", "os", "sys", "shutil", "pathlib", "json"):
        assert bad not in imports, bad


def test_not_registered_lazy_and_no_live_regression():
    import svagent as S
    assert "coding_agent_eval_record_audit" not in str(S._LAZY)
    src = (ROOT / "svagent/coding_agent_eval_record_audit.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in defs
    assert "def live_checks" in src
