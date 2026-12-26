# -*- coding: utf-8 -*-
"""§4S797 KDA-6 候选探针守卫测试：一手 SHA、锚点、自测、AST 无网络/IO/spawn、无外部数值吸收。"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "audit_arxiv_kda_20261225"
PROBE = ROOT / "svagent/kda_kernel_design_agent_gate.py"


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_sources_and_prereg_sha256_all_match():
    assert _sha(D / "prereg.json")[:8] == "cf8adf9c"
    assert (D / "prereg.json.sha256").read_text(encoding="utf-8").split()[0] == _sha(D / "prereg.json")
    src = json.loads((D / "sources/sources.json").read_text(encoding="utf-8"))
    assert src["arxiv_id"] == "2612.38337" and src["version"] == "v1"
    assert src["anchors_verify"]["normalized_extract"] == 28
    for name, meta in src["files"].items():
        assert _sha(D / "sources" / name) == meta["sha256"], name
    assert _sha(D / "sources/anchors.md")[:8] == "0c3c07cf"
    assert (D / "sources/anchors.md.sha256").read_text(encoding="utf-8").split()[0] == _sha(D / "sources/anchors.md")


def test_28_anchors_byte_exact_in_normalized_source():
    norm = (D / "sources/html_v1_normalized.txt").read_text(encoding="utf-8")
    lines = [l for l in (D / "sources/anchors.md").read_text(encoding="utf-8").splitlines()
             if l.startswith("- **A")]
    assert len(lines) == 28
    for l in lines:
        quote = l.split("**：", 1)[1]
        assert quote in norm, l[:20]


def test_selfcheck_full_green_and_first_red_codes():
    import svagent.kda_kernel_design_agent_gate as P
    s = P.selfcheck()
    assert s["all_passed"] is True and s["n"] == 30
    good = s["good_record"]
    assert P.check_kda_discipline(good).code == "KDA.FIVE_STAGE_SCORED"
    assert P.check_kda_discipline(good).verdict == "flag"
    assert P.check_kda_discipline({**good, "run_id": "r1"}).code == "KDA.INVALID_INPUT"
    assert P.check_kda_discipline({**good, "judge": {**good["judge"], "stage3_diagnostic": "detailed_logs"}}).code == "KDA.JUDGE.DIAGNOSTIC_LEAK"
    assert P.check_kda_discipline({**good, "integration": {**good["integration"], "decision": "promote"}}).code == "KDA.INT.DECISION_INVALID"
    assert s["六字段"] == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_ast_no_network_io_spawn_and_no_external_numeric_thresholds():
    src = PROBE.read_text(encoding="utf-8")
    tree = ast.parse(src)
    imports, calls, nums = set(), set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            calls.add(node.func.id)
        elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            nums.add(node.value)
    assert imports <= {"__future__", "dataclasses"}
    assert not (calls & {"open", "exec", "eval", "compile", "input", "__import__"})
    assert not (imports & {"subprocess", "socket", "requests", "urllib", "http", "os", "sys", "shutil", "pathlib", "json"})
    assert not (nums & {24.9, 76.5, 13.9, 13.5, 1.13, 1.42, 4.42, 789, 1550, 700})
    defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in defs
    import svagent as S
    assert "kda_kernel_design_agent_gate" not in str(S._LAZY)
