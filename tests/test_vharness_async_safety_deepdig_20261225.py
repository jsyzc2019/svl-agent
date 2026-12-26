# -*- coding: utf-8 -*-
"""§4S799 VH-7 二轮深挖候选探针守卫测试：一手 SHA/Wasm 独立复核、46 锚点、自测、AST 无网络/IO/spawn。"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "audit_arxiv_veridsh_deepdig_20261225"
P1 = ROOT / "audit_arxiv_veridsh_20261225"
PROBE = ROOT / "svagent/vharness_async_safety_deepdig.py"


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_sources_prereg_and_wasm_digest_independent_recheck():
    assert _sha(D / "prereg.json")[:8] == "ff9b0dd6"
    assert (D / "prereg.json.sha256").read_text(encoding="utf-8").split()[0] == _sha(D / "prereg.json")
    assert _sha(D / "paper_v1.pdf")[:8] == "3f8d6a2b"
    assert _sha(D / "anchors.json")[:8] == "15aae871"
    assert (D / "anchors.json.sha256").read_text(encoding="utf-8").split()[0] == _sha(D / "anchors.json")
    pre = json.loads((D / "prereg.json").read_text(encoding="utf-8"))
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["evidence_scope"] == "external_research_second_round_deepdig_and_candidate_probe_not_capability_evidence"
    # 一手独立复算：公开 Wasm 二进制与清单/运行时 pin 逐字节一致（仅摘要自洽，非证明复现）
    wasm = D / "first_hand/vendor_vharness-dist_sdk_dsh_vh_dsh_wasm.wasm"
    digest = _sha(wasm)
    assert wasm.stat().st_size == 240571
    assert digest == "4103c7928065dc27773b42233f013c89d9dd7a9775fdb740e01c7b454c4ff41e"
    manifest = json.loads((P1 / "sources/vendor_vharness-dist_sdk_dsh_wasm-manifest.json").read_text())
    inventory = json.loads((P1 / "sources/vendor_vharness-dist_runtime.json").read_text())
    assert manifest["sha256"] == digest and inventory["sha256"]["sdk/dsh/vh_dsh_wasm.wasm"] == digest
    assert _sha(P1 / "sources/vendor_vharness-dist_runtime.json") == pre["source"]["independent_binary_recheck"]["runtime_inventory_sha256"]
    assert pre["source"]["independent_binary_recheck"]["matches_runtime_mjs_pin"] is True


def test_46_anchors_byte_exact_in_first_hand_sources():
    anchors = json.loads((D / "anchors.json").read_text(encoding="utf-8"))
    assert len(anchors) == 46
    paper = [a for a in anchors if a["source"] == "paper"]
    pdf = [a for a in anchors if a["source"] == "pdf"]
    repo = [a for a in anchors if a["source"] == "repo"]
    assert len(paper) == 21 and len(pdf) == 1 and len(repo) == 24
    paras = json.loads((P1 / "paper_paragraphs.json").read_text(encoding="utf-8"))
    for a in paper:
        idx = int(a["locator"].split("[")[1].rstrip("]"))
        assert a["quote"] in paras[idx]["text"], a["id"]
    for a in pdf:
        assert a["quote"] in (D / a["locator"]).read_text(encoding="utf-8"), a["id"]
    for a in repo:
        assert a["quote"] in (D / a["locator"]).read_text(encoding="utf-8"), a["id"]


def test_selfcheck_full_green_and_first_red_codes():
    import svagent.vharness_async_safety_deepdig as P
    import svagent.vharness_async_safety_gate as V6
    s = P.selfcheck()
    assert s["all_passed"] is True and s["n"] == 35
    good = s["good_record"]
    assert P.check_vharness_deepdig(good).code == "VH7.PHYSICAL_AND_PROOF_HONESTY_STRUCTURE_ONLY"
    assert P.check_vharness_deepdig(good).verdict == "flag"
    assert P.check_vharness_deepdig({**good, "run_id": "r1"}).code == "VH7.INVALID_INPUT"
    assert P.check_vharness_deepdig(
        {**good, "distribution": {**good["distribution"], "wasm_zero_imports": False}}
    ).code == "VH7.DIST.WASM_IMPORTS"
    assert P.check_vharness_deepdig(
        {**good, "physical_guards": {**good["physical_guards"], "d2_torn_tail_vs_interior_corruption": False}}
    ).code == "VH7.PHYS.D2_INTERIOR_CORRUPTION"
    assert P.check_vharness_deepdig(
        {**good, "counterexample_regression": {**good["counterexample_regression"], "spill_symlink_rechecked": False}}
    ).code == "VH7.REG.SYMLINK_RECHECK_MISSING"
    assert P.check_vharness_deepdig(
        {**good, "proof_honesty": {**good["proof_honesty"], "no_postcondition_weakening_to_pass": False}}
    ).code == "VH7.PROOF.WEAKENED_POSTCONDITION"
    assert P.check_vharness_deepdig(
        {**good, "evidence_scope": {**good["evidence_scope"], "binary_digest_not_proof": False}}
    ).code == "VH7.EB.DIGEST_AS_PROOF"
    assert s["六字段"] == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    # 与 VH-6 正交：顶层键与 OK flag 不重合
    assert set(P._TOP_KEYS).isdisjoint(set(V6._TOP_KEYS) - {"claim"})
    assert P._OK != V6._OK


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
    assert not (nums & {240571, 17719, 14320, 1995, 4096, 846, 63, 13, 255, 0.52})
    defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in defs
    import svagent as S
    assert "vharness_async_safety_deepdig" not in str(S._LAZY)
