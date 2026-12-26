# -*- coding: utf-8 -*-
"""§4S800 OPG-1 候选探针守卫测试：一手 SHA/锁定文件独立复核、63 锚点、自测、AST 无网络/IO/spawn。"""
import ast
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "audit_openai_plugins_20261225"
PROBE = ROOT / "svagent/openai_plugins_governance_gate.py"


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_sources_prereg_and_vendored_lock_independent_recheck():
    assert _sha(D / "prereg.json")[:8] == "f0a4b550"
    assert (D / "prereg.json.sha256").read_text(encoding="utf-8").split()[0] == _sha(D / "prereg.json")
    assert _sha(D / "anchors.json")[:8] == "47ed9bc6"
    assert (D / "anchors.json.sha256").read_text(encoding="utf-8").split()[0] == _sha(D / "anchors.json")
    pre = json.loads((D / "prereg.json").read_text(encoding="utf-8"))
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["evidence_scope"] == "external_research_plugin_ecosystem_deep_study_and_candidate_probe_not_capability_evidence"
    for key, rel in (
        ("repo_readme_sha256", "README_raw.md"),
        ("marketplace_sha256", "first_hand/.agents_plugins_marketplace.json"),
        ("figma_lock_sha256", "first_hand/plugins_figma_plugin.lock.json"),
        ("figma_hooks_sha256", "first_hand/plugins_figma_hooks.json"),
        ("draft_hook_sha256", "first_hand/plugins_figma_scripts_post_write_figma_parity_check.sh"),
        ("codex_security_mcp_sha256", "first_hand/plugins_codex-security_.mcp.json"),
        ("sealed_scan_manifest_schema_sha256", "first_hand/plugins_codex-security_schemas_scan-manifest.schema.json"),
        ("plugin_eval_readme_sha256", "first_hand/plugins_plugin-eval_README.md"),
        ("docs_home_403_sha256", "docs_home.html"),
    ):
        assert pre["source"][key] == _sha(D / rel), key
    # 独立核验 WAF 403 覆盖说明与逐字摘录通道
    note = (D / "COVERAGE_NOTE.md").read_text(encoding="utf-8")
    assert "HTTP 403" in note and "WebFetch" in note
    assert len(list((D / "docs_excerpts").glob("*.md"))) == 11
    # 独立核验 plugin.lock.json 的精确 ref + 逐项 integrity
    lock = json.loads((D / "first_hand/plugins_figma_plugin.lock.json").read_text(encoding="utf-8"))
    assert lock["lockVersion"] == 1 and lock["pluginId"] == "com.openai.figma"
    assert len(lock["skills"]) == 7
    for item in lock["skills"]:
        assert re.fullmatch(r"[0-9a-f]{40}", item["source"]["ref"]), item["id"]
        assert re.fullmatch(r"sha256-[0-9a-f]{64}", item["integrity"]), item["id"]
        assert item["vendoredPath"].startswith("skills/"), item["id"]
    # 独立核验市场清单实测分布
    mp = json.loads((D / "first_hand/.agents_plugins_marketplace.json").read_text(encoding="utf-8"))
    assert mp["name"] == "openai-curated" and len(mp["plugins"]) == 65
    assert all("policy" in p and "installation" in p["policy"] and "authentication" in p["policy"] for p in mp["plugins"])


def test_63_anchors_byte_exact_in_first_hand_sources():
    anchors = json.loads((D / "anchors.json").read_text(encoding="utf-8"))
    assert anchors["anchor_count"] == 63 and anchors["all_byte_exact"] is True
    assert anchors["doc_count"] == 41 and anchors["repo_count"] == 22
    for a in anchors["anchors"]:
        p = D / a["file"]
        assert _sha(p) == a["file_sha256"], a["id"]
        assert a["quote"] in p.read_text(encoding="utf-8"), a["id"]
    assert anchors["inventory"][anchors["anchors"][0]["file"]]["sha256"] == anchors["anchors"][0]["file_sha256"]


def test_selfcheck_full_green_and_first_red_codes():
    import svagent.openai_plugins_governance_gate as P
    import svagent.vharness_async_safety_gate as V6
    import svagent.vharness_async_safety_deepdig as V7
    import svagent.kda_kernel_design_agent_gate as KDA
    s = P.selfcheck()
    assert s["all_passed"] is True and s["n"] == 43
    good = s["good_record"]
    assert P.check_openai_plugins_governance(good).code == "OPG.PLUGIN_GOVERNANCE_STRUCTURE_ONLY"
    assert P.check_openai_plugins_governance(good).verdict == "flag"
    assert P.check_openai_plugins_governance({**good, "run_id": "r1"}).code == "OPG.INVALID_INPUT"
    assert P.check_openai_plugins_governance(
        {**good, "vendored_lock": {**good["vendored_lock"], "upstream_commit_ref_pinned": False}}
    ).code == "OPG.LOCK.REF_UNPINNED"
    assert P.check_openai_plugins_governance(
        {**good, "tool_surface": {**good["tool_surface"], "no_generic_executor_discovery": False}}
    ).code == "OPG.TOOL.GENERIC_EXECUTOR"
    assert P.check_openai_plugins_governance(
        {**good, "data_boundary": {**good["data_boundary"], "no_chat_log_reconstruction": False}}
    ).code == "OPG.DATA.CHAT_LOG_RECONSTRUCTION"
    assert P.check_openai_plugins_governance(
        {**good, "auth_issuer": {**good["auth_issuer"], "advertise_then_mismatch_rejected": False}}
    ).code == "OPG.AUTH.MIXUP_NOT_REJECTED"
    assert P.check_openai_plugins_governance(
        {**good, "evidence_seal": {**good["evidence_seal"], "declared_hook_actually_enforces": False}}
    ).code == "OPG.SEAL.DECLARATION_NOT_EXECUTION"
    assert P.check_openai_plugins_governance(
        {**good, "distribution_policy": {**good["distribution_policy"], "refresh_even_when_disabled_disclosed": False}}
    ).code == "OPG.DIST.DISABLED_REFRESH_UNDISCLOSED"
    assert P.check_openai_plugins_governance(
        {**good, "evidence_scope": {**good["evidence_scope"], "whitelist_not_least_privilege": False}}
    ).code == "OPG.EB.WHITELIST_AS_LEAST_PRIVILEGE"
    assert s["六字段"] == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    # 与既有候选探针正交：claim 与 evidence_scope 为跨探针通用键，其余维度键与 OK flag 不重合
    shared = {"claim", "evidence_scope"}
    for other in (V6, V7, KDA):
        assert (set(P._TOP_KEYS) - shared).isdisjoint(set(other._TOP_KEYS) - shared)
        assert P._OK != other._OK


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
    assert not (nums & {349200, 5000, 4096, 1024, 4000, 512, 401, 120, 65, 62, 100})
    defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in defs
    import svagent as S
    assert "openai_plugins_governance_gate" not in str(S._LAZY)
