"""IAP 候选探针守卫测试（DeepSeek-V4.1-Flash-1214 模型卡借鉴, 2026-12-14）。

prereg: research_deepseek_v41flash_1214/prereg.json (SHA 76b365d1)
一手: README SHA fed75f7c, 12/12 逐字锚点连续命中
边界: 候选探针代码化≠采用(§9c); 不进 verdict/门禁; 不改冻结面; 终裁权在用户。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from svagent.implementation_authority_probe import (
    _A, _AUTHORITY, _boundary_fields,
    check_authority_declared, check_conflict_rule,
    check_executable_has_tests, check_scope_boundary,
    audit, selfcheck, live_shots,
)

ROOT = Path(__file__).resolve().parents[1]


# ---------- 一手取证守卫 ----------

def test_evidence_files_exist():
    d = ROOT / "research_deepseek_v41flash_1214"
    assert (d / "downloads/README.md").is_file()
    assert (d / "downloads/model_meta.json").is_file()
    assert (d / "anchors.json").is_file()
    assert (d / "sources.json").is_file()
    assert (d / "prereg.json").is_file()
    assert (d / "prereg.json.sha256").is_file()


def test_readme_sha_matches_prereg():
    raw = (ROOT / "research_deepseek_v41flash_1214/downloads/README.md").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "fed75f7ccafa1dc4cc7f0a4ffe75c5747efe252ff4ff16f9ac09ed75256125cb"


def test_prereg_sha_matches_sidecar():
    d = ROOT / "research_deepseek_v41flash_1214"
    raw = (d / "prereg.json").read_bytes()
    sidecar = (d / "prereg.json.sha256").read_text().split()[0]
    assert hashlib.sha256(raw).hexdigest() == sidecar == "76b365d11bb5de87e83a23a81f853bd04893aaf5e432595747b7de9935eb8fbf"


def test_all_anchors_byte_continuous():
    import json
    d = ROOT / "research_deepseek_v41flash_1214"
    txt = (d / "downloads/README.md").read_text(encoding="utf-8")
    anchors = json.loads((d / "anchors.json").read_text())["anchors"]
    assert len(anchors) == 12
    assert all(a in txt for a in anchors)


def test_authority_anchor_present():
    txt = (ROOT / "research_deepseek_v41flash_1214/downloads/README.md").read_text(encoding="utf-8")
    assert "in case of any discrepancy, the `encoding` implementation is authoritative" in txt
    assert "for reference only" in txt


# ---------- C1 权威性声明 ----------

def test_c1_undeclared_detected():
    r = check_authority_declared("x", authority_declared=False)
    assert r["iap_code"] == _A["authority_undeclared"]


def test_c1_misplaced_detected():
    r = check_authority_declared("x", authority_target="declarative")
    assert r["iap_code"] == _A["authority_misplaced"]


def test_c1_none_target_detected():
    r = check_authority_declared("x", authority_target="none")
    assert r["iap_code"] == _A["authority_undeclared"]


def test_c1_single_representation_needs_no_declaration():
    assert check_authority_declared("x", declarative_ref_exists=False)["iap_code"] == _A["authority_ok"]
    assert check_authority_declared("x", executable_ref_exists=False)["iap_code"] == _A["authority_ok"]


def test_c1_clean():
    assert check_authority_declared("x")["iap_code"] == _A["authority_ok"]


def test_c1_enum_guard():
    assert check_authority_declared("x", authority_target="template")["iap_code"] == _A["invalid"]


def test_c1_bool_guard():
    assert check_authority_declared("x", authority_declared="yes")["iap_code"] == _A["invalid"]
    assert check_authority_declared("x", authority_declared=1)["iap_code"] == _A["invalid"]


# ---------- C2 冲突规则 ----------

def test_c2_rule_missing_detected():
    assert check_conflict_rule("x", discrepancy_rule_declared=False)["iap_code"] == _A["conflict_rule_missing"]


def test_c2_tie_wrong_detected():
    assert check_conflict_rule("x", tie_goes_to_executable=False)["iap_code"] == _A["conflict_tie_wrong"]


def test_c2_clean():
    assert check_conflict_rule("x")["iap_code"] == _A["authority_ok"]


def test_c2_int_disguise_guard():
    assert check_conflict_rule("x", tie_goes_to_executable=1)["iap_code"] == _A["invalid"]


# ---------- C3 权威实现的测试覆盖 ----------

def test_c3_tests_missing_detected():
    assert check_executable_has_tests("x", implementation_has_tests=False)["iap_code"] == _A["tests_missing"]


def test_c3_edge_coverage_partial_detected():
    assert check_executable_has_tests("x", edge_cases_covered=False)["iap_code"] == _A["edge_coverage_partial"]


def test_c3_nonauthority_no_tests_clean():
    r = check_executable_has_tests("x", executable_is_authoritative=False, implementation_has_tests=False)
    assert r["iap_code"] == _A["authority_ok"]


def test_c3_clean():
    assert check_executable_has_tests("x")["iap_code"] == _A["authority_ok"]


# ---------- C4 职责边界 ----------

@pytest.mark.parametrize("kw", [
    {"inference_left_to_caller": False},
    {"tool_exec_left_to_caller": False},
    {"transport_left_to_caller": False},
])
def test_c4_scope_overreach_detected(kw):
    assert check_scope_boundary("x", **kw)["iap_code"] == _A["scope_overreach"]


def test_c4_clean():
    assert check_scope_boundary("x")["iap_code"] == _A["authority_ok"]


def test_c4_bool_guard():
    assert check_scope_boundary("x", transport_left_to_caller="no")["iap_code"] == _A["invalid"]


# ---------- audit 短路与边界 ----------

@pytest.mark.parametrize("kw,expect", [
    ({"authority_declared": False}, _A["authority_undeclared"]),
    ({"authority_target": "declarative"}, _A["authority_misplaced"]),
    ({"tie_goes_to_executable": False}, _A["conflict_tie_wrong"]),
    ({"discrepancy_rule_declared": False}, _A["conflict_rule_missing"]),
    ({"implementation_has_tests": False}, _A["tests_missing"]),
    ({"edge_cases_covered": False}, _A["edge_coverage_partial"]),
    ({"inference_left_to_caller": False}, _A["scope_overreach"]),
])
def test_audit_short_circuits(kw, expect):
    r = audit("x", **kw)
    assert r["ok"] is False
    assert r["blocked_at"] == expect


def test_audit_clean():
    r = audit("x")
    assert r["ok"] is True
    assert r["blocked_at"] is None


def test_audit_invalid_input():
    r = audit("x", authority_target=42)
    assert r["ok"] is False
    assert r["blocked_at"] == _A["invalid"]


def test_boundary_fields_fixed():
    assert _boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_every_return_carries_boundary_fields():
    for r in (check_authority_declared("x"), check_conflict_rule("x"),
              check_executable_has_tests("x"), check_scope_boundary("x"),
              audit("x"), selfcheck(), live_shots()):
        for k, v in _boundary_fields().items():
            assert r[k] is v


# ---------- selfcheck / live ----------

def test_selfcheck_all_green():
    s = selfcheck()
    assert s["flag"] == "IAP_PROBE_SCORED"
    assert s["n"] == s["passed"]
    assert all(s["detected"].values())


def test_live_all_green():
    s = live_shots()
    assert s["flag"] == "IAP_LIVE_GREEN"
    assert s["clean"] is True
    assert all(s["shots"].values())


# ---------- BIA 非同构断言（§9c/§9h） ----------

def test_bia_prior_probes_exist_and_not_replaced():
    """本探针不替代已有探针；逐一确认它们仍在仓内且职责不同。"""
    for rel in (
        "svagent/session_continuity.py",
        "svagent/proxy_bound_discipline.py",
        "svagent/hook_dispatch_governance_probe.py",
        "svagent/efficiency_penalty_ordering.py",
        "svagent/equal_budget_band.py",
        "svagent/kv_compression_discipline_probe.py",
    ):
        assert (ROOT / rel).is_file(), rel


def test_bia_own_code_namespace():
    """IAP 使用独立码族，不复用 EPO/ECA/EBB/KVCD 码。"""
    assert all(v.startswith("IAP.") for v in _A.values())
    assert _AUTHORITY == frozenset({"executable", "declarative", "none"})
    assert "IAP.INVALID_INPUT" in _A.values()


def test_module_has_no_live_regression():
    src = (ROOT / "svagent/implementation_authority_probe.py").read_text()
    assert "def live_regression" not in src
    assert "def live_shots" in src
