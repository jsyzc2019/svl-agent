# -*- coding: utf-8 -*-
"""§4S796 独立复现重跑守卫测试：prereg/旁车/逐项一致/边界扰动/独立构造/无网络IO。"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "audit_cae4r_independent_replication_20261225"
P795 = ROOT / "audit_cae4r_call_cardinality_20261224"
PROBE = ROOT / "svagent/coding_agent_eval_record_audit.py"


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_prereg_sidecar_and_no_parent_mutation():
    prereg = json.loads((D / "prereg.json").read_text(encoding="utf-8"))
    assert _sha(D / "prereg.json")[:8] == "c88e789c"
    assert (D / "prereg.json.sha256").read_text(encoding="utf-8").split()[0] == _sha(D / "prereg.json")
    assert _sha(P795 / "result.json") == prereg["parent"]["result_sha256"]
    assert _sha(PROBE) == prereg["parent"]["probe_sha256"]
    assert prereg["immutability"]["probe_exists_at_lock"] is False
    assert prereg["immutability"]["result_exists_at_lock"] is False


def test_replication_result_full_agreement():
    r = json.loads((D / "result.json").read_text(encoding="utf-8"))
    assert r["prereg_sha8"] == "c88e789c"
    assert r["acceptance_pass"] is True
    assert r["byte_level_invariants"]["all_ok"] is True
    assert r["comparison"]["all_match"] is True
    assert (r["comparison"]["matched_keys"], r["comparison"]["total_keys"]) == (43, 43)
    assert r["comparison"]["reproduction_rate"] == 1.0
    assert r["comparison"]["mismatches"] == []
    assert r["comparison"]["e1_captured"] == 4
    assert r["comparison"]["e1_4_first_red"] == "WORKFLOW.CALL_COUNT_MISMATCH"
    assert r["boundary_probes"]["all_match"] is True
    assert (r["boundary_probes"]["n_match"], r["boundary_probes"]["n"]) == (6, 6)
    assert r["六字段"] == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_independent_construction_and_write_path_whitelist():
    src = (D / "replicate.py").read_text(encoding="utf-8")
    assert "def base_record(" in src and "def ta(" in src
    tree = ast.parse(src)
    imports = set()
    calls = set()
    written = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            calls.add(node.func.id)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "write_text":
                written.append(ast.dump(node.func.value))
    assert not (imports & {"run_experiments"})
    assert "selfcheck" not in calls
    assert len(written) == 1
    assert "result.json" in written[0] and "D" in written[0]


def test_probe_ast_pure_and_no_lazy_registration():
    src = PROBE.read_text(encoding="utf-8")
    tree = ast.parse(src)
    imports, calls = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            calls.add(node.func.id)
    assert imports <= {"__future__", "dataclasses", "svagent", "coding_agent_eval_four_layer_gate"}
    assert not (calls & {"open", "exec", "eval", "compile", "input", "__import__"})
    assert not (imports & {"subprocess", "socket", "requests", "urllib", "http", "os", "sys", "shutil", "pathlib", "json"})
    defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in defs
    import svagent as S
    assert "coding_agent_eval_record_audit" not in str(S._LAZY)
    assert "CAE4.RECORD_SCORED" in src
