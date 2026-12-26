# -*- coding: utf-8 -*-
"""§4S798 VH-6 候选探针守卫测试：一手 SHA、47 锚点、自测、AST 无网络/IO/spawn、无外部数值吸收。"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "audit_arxiv_veridsh_20261225"
PROBE = ROOT / "svagent/vharness_async_safety_gate.py"


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_sources_and_prereg_sha256_all_match():
    assert _sha(D / "prereg.json")[:8] == "2257f6c8"
    assert (D / "prereg.json.sha256").read_text(encoding="utf-8").split()[0] == _sha(D / "prereg.json")
    assert _sha(D / "abs.html")[:12] == "84954da398f1"
    assert _sha(D / "html_v1.html")[:12] == "f72cad18a966"
    assert _sha(D / "README_raw.md")[:12] == "0e00fdbe9d9a"
    assert _sha(D / "anchors.json")[:8] == "16d2f0cb"
    assert (D / "anchors.json.sha256").read_text(encoding="utf-8").split()[0] == _sha(D / "anchors.json")
    pre = json.loads((D / "prereg.json").read_text(encoding="utf-8"))
    assert pre["source"]["arxiv_id"] == "2612.20556" and pre["source"]["version"] == "v1"
    assert pre["source"]["anchors_sha8"] == "16d2f0cb"
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["evidence_scope"] == "external_research_deep_read_and_candidate_probe_not_capability_evidence"


def test_47_anchors_byte_exact_in_first_hand_sources():
    anchors = json.loads((D / "anchors.json").read_text(encoding="utf-8"))
    assert len(anchors) == 47
    paper = [a for a in anchors if a["source"] == "paper"]
    repo = [a for a in anchors if a["source"] == "repo"]
    assert len(paper) == 33 and len(repo) == 14
    paras = json.loads((D / "paper_paragraphs.json").read_text(encoding="utf-8"))
    for a in paper:
        idx = int(a["locator"].split("[")[1].rstrip("]"))
        assert a["quote"] in paras[idx]["text"], a["id"]
    for a in repo:
        assert a["quote"] in (D / a["locator"]).read_text(encoding="utf-8"), a["id"]
    # 公开可得性事实：内核与适配器源码私有，只能核对二进制摘要而非复现证明
    pub = [a for a in repo if "cannot rerun the proofs" in a["quote"]]
    assert len(pub) == 1 and pub[0]["id"] == "R06"


def test_selfcheck_full_green_and_first_red_codes():
    import svagent.vharness_async_safety_gate as P
    s = P.selfcheck()
    assert s["all_passed"] is True and s["n"] == 41
    good = s["good_record"]
    assert P.check_vharness_async_safety(good).code == "VH.ASYNC_SAFETY_STRUCTURE_ONLY"
    assert P.check_vharness_async_safety(good).verdict == "flag"
    assert P.check_vharness_async_safety({**good, "run_id": "r1"}).code == "VH.INVALID_INPUT"
    assert P.check_vharness_async_safety(
        {**good, "kernel_boundary": {**good["kernel_boundary"], "private_kernel_state": False}}
    ).code == "VH.KB.SHARED_CONTROL_STATE"
    assert P.check_vharness_async_safety(
        {**good, "context_pairing": {**good["context_pairing"], "call_result_unique_pairing": False}}
    ).code == "VH.G1.ORPHAN_SETTLEMENT"
    assert P.check_vharness_async_safety(
        {**good, "action_mediation": {**good["action_mediation"], "synchronous_handoff_no_yield": False}}
    ).code == "VH.G2.ASYNC_HANDOFF_WINDOW"
    assert P.check_vharness_async_safety(
        {**good, "extension_lifecycle": {**good["extension_lifecycle"], "drained_before_reenable": False}}
    ).code == "VH.G3.UNDRAINED_REUSE"
    assert P.check_vharness_async_safety(
        {**good, "proof_chain": {**good["proof_chain"], "layers": []}}
    ).code == "VH.PROOF.LAYER_ORDER"
    assert P.check_vharness_async_safety(
        {**good, "evidence_boundary": {**good["evidence_boundary"], "binary_digest_not_proof": False}}
    ).code == "VH.EB.DIGEST_AS_PROOF"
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
    assert not (nums & {17719, 63, 440, 846, 14320, 1995, 240571, 4096, 0.52, 0.559, 1.09})
    defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in defs
    import svagent as S
    assert "vharness_async_safety_gate" not in str(S._LAZY)
