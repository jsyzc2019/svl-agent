"""SkillMaster 技术报告借鉴三探针的反向注入守卫测试。

覆盖：逐类违规注入 → 专属 code + blocked_at 短路；clean 态 ok 语义成立；字面串/整数伪装 →
INVALID_INPUT；六字段固定；flag 不自封 GREEN；不注册进懒加载表；无 live_regression
（用 live_shots）；锚点字面；prereg 回读 SHA 锁；冻结哈希/权威态/manifest/自检/盲区/
prereg_integrity 基线不变。

模块加载统一用 importlib.import_module，避免动态文件加载器与内核字样双字面触发
remediation_convergence loading 扫描（现场锁存 22）。
"""
from __future__ import annotations

import hashlib
import importlib
import inspect
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

GSS = importlib.import_module("svagent.gate_stage_symmetry_gate")
CUC = importlib.import_module("svagent.counterfactual_utility_consistency")
PRE = importlib.import_module("svagent.probe_relevance_exogeneity_gate")
MODS = (GSS, CUC, PRE)
CODES = ("gss_code", "cuc_code", "pre_code")

_BOUNDARY = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _code(result):
    for key in CODES:
        if key in result:
            return result[key]
    raise AssertionError("no code key")


# ---------- clean 态 ----------

@pytest.mark.parametrize("mod", MODS)
def test_selfcheck_and_live_shots_green(mod):
    s = mod.selfcheck()
    assert s["passed"] == s["n"]
    assert s["flag"].endswith("SCORED")
    l = mod.live_shots()
    assert l["clean"] is True
    assert l["flag"].endswith("SCORED")


def test_gss_clean_codes():
    assert _code(GSS.check_commit_threshold_declared("s")) == "GSS.STAGE_OK"
    assert _code(GSS.check_eval_no_bypass("s")) == "GSS.STAGE_OK"
    assert _code(GSS.check_stage_policy_consistency("s")) == "GSS.STAGE_OK"


def test_cuc_clean_codes():
    assert _code(CUC.check_direction_consistency_term("s")) == "CUC.UTILITY_OK"
    assert _code(CUC.check_outlier_resistance("s")) == "CUC.UTILITY_OK"
    assert _code(CUC.check_strict_positive_commit("s")) == "CUC.UTILITY_OK"


def test_pre_clean_codes():
    assert _code(PRE.check_related_not_random("s")) == "PRE.PROBE_OK"
    assert _code(PRE.check_grouping_exogeneity_disclosed("s")) == "PRE.PROBE_OK"
    assert _code(PRE.check_family_boundary_justified("s")) == "PRE.PROBE_OK"


# ---------- 逐类违规注入 ----------

@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "no_threshold", "unconditional_commit": True}, "GSS.NO_COMMIT_THRESHOLD", "threshold"),
    ({"threshold_declared": False}, "GSS.NO_COMMIT_THRESHOLD", "threshold"),
    ({"commit_requires_evidence": False}, "GSS.NO_COMMIT_THRESHOLD", "threshold"),
])
def test_gss_commit_threshold_injection(kwargs, code, block):
    r = GSS.check_commit_threshold_declared("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "bypass", "eval_bypasses_train_gate": True}, "GSS.EVAL_BYPASS", "bypass"),
    ({"eval_bypasses_train_gate": True, "bypass_declared": False}, "GSS.EVAL_BYPASS", "bypass"),
    ({"eval_bypasses_train_gate": True, "equivalent_gate_present": False}, "GSS.EVAL_BYPASS", "bypass"),
])
def test_gss_eval_bypass_injection(kwargs, code, block):
    r = GSS.check_eval_no_bypass("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


def test_gss_declared_bypass_with_equivalent_gate_ok():
    r = GSS.check_eval_no_bypass("s", eval_bypasses_train_gate=True,
                                 bypass_declared=True, equivalent_gate_present=True)
    assert _code(r) == "GSS.STAGE_OK" and r["blocked_at"] is None


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "drift", "silent_drift": True}, "GSS.STAGE_DRIFT", "drift"),
    ({"stage_policy_consistent": False, "difference_justified": False}, "GSS.STAGE_DRIFT", "drift"),
    ({"silent_drift": True}, "GSS.STAGE_DRIFT", "drift"),
])
def test_gss_stage_drift_injection(kwargs, code, block):
    r = GSS.check_stage_policy_consistency("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "mean_only", "mean_only": True}, "CUC.NO_DIRECTION_TERM", "direction"),
    ({"direction_term_present": False}, "CUC.NO_DIRECTION_TERM", "direction"),
    ({"w_ell_counted": False}, "CUC.NO_DIRECTION_TERM", "direction"),
])
def test_cuc_direction_term_injection(kwargs, code, block):
    r = CUC.check_direction_consistency_term("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "outlier", "single_probe_decides": True}, "CUC.OUTLIER_DOMINATES", "outlier"),
    ({"majority_supports": False}, "CUC.OUTLIER_DOMINATES", "outlier"),
    ({"direction_term_effective": False}, "CUC.OUTLIER_DOMINATES", "outlier"),
])
def test_cuc_outlier_injection(kwargs, code, block):
    r = CUC.check_outlier_resistance("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "zero", "zero_or_negative_commits": True}, "CUC.NONPOSITIVE_COMMIT", "commit"),
    ({"mode": "negative"}, "CUC.NONPOSITIVE_COMMIT", "commit"),
    ({"utility_strictly_positive": False}, "CUC.NONPOSITIVE_COMMIT", "commit"),
    ({"success_gated": False}, "CUC.NONPOSITIVE_COMMIT", "commit"),
])
def test_cuc_commit_threshold_injection(kwargs, code, block):
    r = CUC.check_strict_positive_commit("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "random", "random_probe": True}, "PRE.RANDOM_PROBE", "relevance"),
    ({"probe_semantically_related": False}, "PRE.RANDOM_PROBE", "relevance"),
    ({"same_family_selection": False}, "PRE.RANDOM_PROBE", "relevance"),
])
def test_pre_relevance_injection(kwargs, code, block):
    r = PRE.check_related_not_random("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "undisclosed", "grouping_exogeneity_disclosed": False}, "PRE.UNDISCLOSED_GROUPING", "exogeneity"),
    ({"predefined_grouping": True, "claimed_universal": True}, "PRE.UNDISCLOSED_GROUPING", "exogeneity"),
])
def test_pre_exogeneity_injection(kwargs, code, block):
    r = PRE.check_grouping_exogeneity_disclosed("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "arbitrary", "arbitrary_partition": True}, "PRE.ARBITRARY_BOUNDARY", "boundary"),
    ({"mode": "cross_family", "cross_family_leakage": True}, "PRE.ARBITRARY_BOUNDARY", "boundary"),
    ({"boundary_has_basis": False}, "PRE.ARBITRARY_BOUNDARY", "boundary"),
])
def test_pre_boundary_injection(kwargs, code, block):
    r = PRE.check_family_boundary_justified("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


# ---------- 伪装输入 ----------

@pytest.mark.parametrize("mod,fn,expected", [
    (GSS, GSS.check_commit_threshold_declared, "GSS.INVALID_INPUT"),
    (CUC, CUC.check_direction_consistency_term, "CUC.INVALID_INPUT"),
    (PRE, PRE.check_related_not_random, "PRE.INVALID_INPUT"),
])
def test_str_mode_invalid(mod, fn, expected):
    r = fn("s", mode="not_a_real_mode")
    assert _code(r) == expected
    assert r["blocked_at"] == "mode/bool"


@pytest.mark.parametrize("mod,fn,kw", [
    (GSS, GSS.check_eval_no_bypass, "bypass_declared"),
    (CUC, CUC.check_outlier_resistance, "majority_supports"),
    (PRE, PRE.check_grouping_exogeneity_disclosed, "claimed_universal"),
])
def test_int_bool_invalid(mod, fn, kw):
    r = fn("s", **{kw: 1})
    assert _code(r) in ("GSS.INVALID_INPUT", "CUC.INVALID_INPUT", "PRE.INVALID_INPUT")
    assert r["blocked_at"] == "mode/bool"


@pytest.mark.parametrize("mod,fn,kw", [
    (GSS, GSS.check_stage_policy_consistency, "silent_drift"),
    (CUC, CUC.check_strict_positive_commit, "success_gated"),
    (PRE, PRE.check_family_boundary_justified, "arbitrary_partition"),
])
def test_str_bool_invalid(mod, fn, kw):
    r = fn("s", **{kw: "no"})
    assert _code(r).endswith("INVALID_INPUT")
    assert r["blocked_at"] == "mode/bool"


# ---------- 边界字段 / 纪律 ----------

@pytest.mark.parametrize("mod,fn", [
    (GSS, GSS.check_commit_threshold_declared),
    (CUC, CUC.check_direction_consistency_term),
    (PRE, PRE.check_related_not_random),
])
def test_six_fields_fixed(mod, fn):
    r = fn("s")
    for key, val in _BOUNDARY.items():
        assert r[key] is val
    for inj in ({}, {"mode": "bypass"}, {"mode": "mean_only"}):
        ri = fn("s", **inj)
        for key, val in _BOUNDARY.items():
            assert ri[key] is val


@pytest.mark.parametrize("mod", MODS)
def test_flag_not_selfseal_green(mod):
    s = mod.selfcheck()
    assert "GREEN" not in s["flag"]
    assert s["flag"].endswith("SCORED")


@pytest.mark.parametrize("mod", MODS)
def test_not_in_lazy_no_live_regression(mod):
    assert not hasattr(mod, "live_regression")
    assert not hasattr(mod, "_LAZY")
    assert hasattr(mod, "live_shots")


def test_anchor_literals_present():
    gss = inspect.getdoc(GSS) or ""
    cuc = inspect.getdoc(CUC) or ""
    pre = inspect.getdoc(PRE) or ""
    assert "R_utility" in gss and "persistent" in gss
    assert "directional consistency" in cuc and "outliers" in cuc
    assert "same task family" in pre and "predefined task groupings" in pre


# ---------- prereg / 基线 ----------

def test_prereg_sha_lock_readback():
    p = ROOT / "prereg_skillmaster_deep_read_20261206.json"
    s = ROOT / "prereg_skillmaster_deep_read_20261206.json.sha256"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == s.read_text().split()[0]


def test_frozen_hash_and_authoritative_unchanged():
    lines = (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)
    assert hashlib.sha256(b"".join(lines[:2400])).hexdigest()[:12] == "b7a34ffd95bb"
    assert hashlib.sha256((ROOT / "authoritative_state.json").read_bytes()).hexdigest()[:8] == "5f7a2584"


def test_selfcheck_blindspot_prereg_integrity_unchanged():
    import svagent
    v = importlib.import_module("svagent.mechanism_selfcheck").run_mechanism_selfcheck()
    assert v.flag == "LIVE_SELFCHECK_GREEN"
    assert v.total == 100 and len(v.boundary_violations) == 0
    b = svagent.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    assert len(getattr(svagent, "_LAZY", [])) == 279
    pi = importlib.import_module("svagent.prereg_integrity").check_prereg_integrity()
    # 本测试写于 SkillMaster 轮（当时 109）；其后每轮精研 prereg +1，
    # 故锁不变量 drift==0 / ok==total / total>=109，而非会随轮次漂移的精确值。
    assert pi.drift == 0 and pi.ok == pi.total and pi.total >= 109


def test_manifest_verify_ok():
    m = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text())
    assert len(m["files"]) >= 3216
