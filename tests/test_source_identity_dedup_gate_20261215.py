"""SID 候选探针守卫测试（本轮二次精研涌现缺口, 2026-12-15）。

sid_prereg: research_org_intel_20261215/sid_prereg.json (SHA 9f0c1c57)
主 prereg: research_org_intel_20261215/prereg.json (SHA d9e69350, 追加H7+relock note)
一手: 本轮真实踩坑(Dedup不认DOI/PARTIAL取源/仓内已有PoW全文+CFR)
边界: 候选探针代码化≠采用(§9c); 不进 verdict/门禁; 不改冻结面; 终裁权在用户。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent.source_identity_dedup_gate import (
    _A, _IDENTITY, _GRADE, _boundary_fields,
    check_identity_resolved, check_prior_reuse, check_no_source_downgrade,
    check_no_isomorphic_rebuild, audit, selfcheck, live_shots,
)

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "research_org_intel_20261215"
SID_SHA = "9f0c1c5772d7a852c495f55da5c752283be5bc8e4865d739b0a47110dac03722"
MAIN_SHA = "d9e693508281"


# ---------- 取证与 prereg 守卫 ----------

def test_evidence_files_exist():
    for f in ("prereg.json", "prereg.json.sha256", "sid_prereg.json",
              "sid_prereg.json.sha256", "sources.json", "anchors.json"):
        assert (D / f).is_file()
    for f in ("landing.html", "survey_text.txt"):
        assert (D / "downloads" / f).is_file()


def test_sid_prereg_sha_matches():
    raw = (D / "sid_prereg.json").read_bytes()
    sidecar = (D / "sid_prereg.json.sha256").read_text().split()[0]
    assert hashlib.sha256(raw).hexdigest() == sidecar == SID_SHA


def test_sid_prereg_locked_before_code():
    p = json.loads((D / "sid_prereg.json").read_text())
    assert p["pre_registered_hypotheses"][0]["id"] == "S1"
    assert len(p["pre_registered_hypotheses"]) == 4


def test_main_prereg_h7_relock_documented():
    p = json.loads((D / "prereg.json").read_text())
    assert any(h["id"] == "H7" for h in p["pre_registered_hypotheses"])
    assert "relock_note" in p and "H1-H6" in p["relock_note"]
    assert hashlib.sha256((D / "prereg.json").read_bytes()).hexdigest().startswith(MAIN_SHA)


def test_thirdparty_source_shas_match():
    idx = {s["file"]: s["sha256"] for s in json.loads((D / "sources.json").read_text())["sources"]}
    assert len(idx) == 2
    for f, sha in idx.items():
        assert hashlib.sha256((D / f).read_bytes()).hexdigest() == sha, f


def test_existing_fulltext_elsewhere():
    # 关键事实：仓内已有一手完整全文(PoW直取1.29MB)与CFR探针，本轮重复请求不应重造
    full = ROOT / "audit_org_intel_survey_20261213" / "downloads" / "orgintel_text.txt"
    assert full.is_file()
    assert full.stat().st_size == 229754
    assert (ROOT / "svagent" / "cross_functional_reliability_gate.py").is_file()
    assert (ROOT / "SAFARI_ORG_INTELLIGENCE_CFR_20261213.md").is_file()


def test_enums_frozen():
    assert _IDENTITY == frozenset({"single", "multi_consistent", "multi_conflict", "unresolvable"})
    assert _GRADE == frozenset({"full_primary", "partial_primary", "secondary", "none"})


# ---------- S1 身份归一化 ----------

def test_s1_conflict():
    assert check_identity_resolved("s", identity_status="multi_conflict")["sid_code"] == _A["identity_unresolved"]


def test_s1_unresolvable():
    assert check_identity_resolved("s", identity_status="unresolvable")["sid_code"] == _A["identity_unresolved"]


def test_s1_multi_ok():
    assert check_identity_resolved("s", identity_status="multi_consistent")["sid_code"] == _A["discipline_ok"]


def test_s1_clean():
    assert check_identity_resolved("s")["sid_code"] == _A["discipline_ok"]


# ---------- S2 存量复用 ----------

def test_s2_no_index():
    assert check_prior_reuse("s", prior_index_checked=False)["sid_code"] == _A["duplicate_acquisition"]


def test_s2_found_reacquired():
    assert check_prior_reuse("s", prior_source_found=True, reacquired_anyway=True)["sid_code"] == _A["duplicate_acquisition"]


def test_s2_found_reused():
    assert check_prior_reuse("s", prior_source_found=True, reacquired_anyway=False)["sid_code"] == _A["discipline_ok"]


def test_s2_clean():
    assert check_prior_reuse("s")["sid_code"] == _A["discipline_ok"]


# ---------- S3 禁源降级 ----------

def test_s3_partial_over_full():
    assert check_no_source_downgrade("s", existing_grade="full_primary", acquired_grade="partial_primary")["sid_code"] == _A["source_downgrade"]


def test_s3_secondary_over_partial():
    assert check_no_source_downgrade("s", existing_grade="partial_primary", acquired_grade="secondary")["sid_code"] == _A["source_downgrade"]


def test_s3_upgrade_ok():
    assert check_no_source_downgrade("s", existing_grade="partial_primary", acquired_grade="full_primary")["sid_code"] == _A["discipline_ok"]


def test_s3_clean():
    assert check_no_source_downgrade("s")["sid_code"] == _A["discipline_ok"]


# ---------- S4 禁同构重造 ----------

def test_s4_no_check():
    assert check_no_isomorphic_rebuild("s", existing_probe_checked=False)["sid_code"] == _A["isomorphic_rebuild"]


def test_s4_rebuilt():
    assert check_no_isomorphic_rebuild("s", new_probe_isomorphic=True)["sid_code"] == _A["isomorphic_rebuild"]


def test_s4_reused():
    assert check_no_isomorphic_rebuild("s", existing_probe_checked=True, new_probe_isomorphic=False)["sid_code"] == _A["discipline_ok"]


def test_s4_clean():
    assert check_no_isomorphic_rebuild("s")["sid_code"] == _A["discipline_ok"]


# ---------- 类型守卫 ----------

def test_enum_guard():
    assert check_identity_resolved("s", identity_status="consistent")["sid_code"] == _A["invalid"]


def test_grade_guard():
    assert check_no_source_downgrade("s", acquired_grade="FULL")["sid_code"] == _A["invalid"]


def test_bool_guard():
    assert check_prior_reuse("s", prior_source_found="yes")["sid_code"] == _A["invalid"]


def test_int_guard():
    assert check_no_isomorphic_rebuild("s", new_probe_isomorphic=1)["sid_code"] == _A["invalid"]


# ---------- audit 首红 ----------

def test_audit_blocked_s1():
    r = audit("s", identity_status="multi_conflict")
    assert r["ok"] is False and r["blocked_at"] == _A["identity_unresolved"]


def test_audit_blocked_s2():
    r = audit("s", prior_source_found=True, reacquired_anyway=True)
    assert r["ok"] is False and r["blocked_at"] == _A["duplicate_acquisition"]


def test_audit_blocked_s3():
    r = audit("s", existing_grade="full_primary", acquired_grade="secondary")
    assert r["ok"] is False and r["blocked_at"] == _A["source_downgrade"]


def test_audit_blocked_s4():
    r = audit("s", new_probe_isomorphic=True)
    assert r["ok"] is False and r["blocked_at"] == _A["isomorphic_rebuild"]


def test_audit_first_red():
    r = audit("s", identity_status="multi_conflict", new_probe_isomorphic=True)
    assert r["blocked_at"] == _A["identity_unresolved"]


def test_audit_clean():
    r = audit("s")
    assert r["ok"] is True and r["blocked_at"] is None


# ---------- 六字段 ----------

@pytest.mark.parametrize("fn", [
    lambda: check_identity_resolved("s"),
    lambda: check_prior_reuse("s"),
    lambda: check_no_source_downgrade("s"),
    lambda: check_no_isomorphic_rebuild("s"),
    lambda: audit("s"),
])
def test_boundary(fn):
    r = fn()
    for k, v in _boundary_fields().items():
        assert r[k] is v


def test_boundary_lock():
    assert _boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_selfcheck_green():
    s = selfcheck()
    assert s["flag"] == "SID_PROBE_SCORED" and s["passed"] == s["n"] and all(s["detected"].values())


def test_live_green():
    s = live_shots()
    assert s["flag"] == "SID_LIVE_GREEN" and s["clean"] and all(s["shots"].values())


def test_no_live_regression():
    import svagent.source_identity_dedup_gate as m
    assert not hasattr(m, "live_regression")
