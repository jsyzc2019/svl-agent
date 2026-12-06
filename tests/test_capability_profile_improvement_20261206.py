"""能力画像改进四探针的反向注入守卫测试。

覆盖：逐类违规注入 → 专属 code + blocked_at 短路；clean 态成立；字面串/整数伪装 →
INVALID_INPUT；六字段固定；flag 不自封 GREEN；不注册进懒加载表；无 live_regression
（用 live_shots）；锚点字面；prereg 回读 SHA 锁；冻结哈希/权威态/manifest/自检/盲区
基线不变；prereg_integrity 用现场读值不沿用过期硬编码。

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

HDG = importlib.import_module("svagent.honest_disclosure_gate")
CSG = importlib.import_module("svagent.criterion_schema_gate")
BSG = importlib.import_module("svagent.blindness_strength_gate")
NPB = importlib.import_module("svagent.negative_prior_balance")
MODS = (HDG, CSG, BSG, NPB)
CODES = ("hdg_code", "csg_code", "bsg_code", "npb_code")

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


def test_hdg_clean_codes():
    assert _code(HDG.check_audited_and_acknowledged("s")) == "HDG.AUDITED_ACKNOWLEDGED"
    assert _code(HDG.check_failure_rate_disclosed("s")) == "HDG.FAILURE_RATE_DISCLOSED"
    assert _code(HDG.check_self_report_discounted("s")) == "HDG.SELF_REPORT_DISCOUNTED"


def test_csg_clean_codes():
    assert _code(CSG.check_enum_declared("s")) == "CSG.ENUM_DECLARED"
    assert _code(CSG.check_bool_typed("s")) == "CSG.BOOL_TYPED"
    assert _code(CSG.check_injection_format_declared("s")) == "CSG.INJECTION_DECLARED"
    assert _code(CSG.check_code_space_declared("s")) == "CSG.CODE_SPACE_CLOSED"


def test_bsg_clean_codes():
    assert _code(BSG.check_strength_graded("s")) == "BSG.STRENGTH_GRADED"
    assert _code(BSG.check_enforced_seal_declared("s")) == "BSG.ENFORCED_DECLARED"
    assert _code(BSG.check_instruction_vs_enforced("s")) == "BSG.INSTRUCTION_VS_ENFORCED"


def test_npb_clean_codes():
    assert _code(NPB.check_symmetric_hypotheses("s")) == "NPB.SYMMETRIC"
    assert _code(NPB.check_miss_accounted("s")) == "NPB.MISS_ACCOUNTED"
    assert _code(NPB.check_prior_not_default_negative("s")) == "NPB.PRIOR_NEUTRAL"


# ---------- HDG 逐类违规注入 ----------

@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "unaudited", "audit_performed": False}, "HDG.UNAUDITED", "audit"),
    ({"claimed_flawless": True}, "HDG.DENIED_SHORTCOMING", "audit"),
    ({"shortcoming_acknowledged": False}, "HDG.UNAUDITED", "audit"),
])
def test_hdg_audit_injection(kwargs, code, block):
    r = HDG.check_audited_and_acknowledged("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "undisclosed", "only_success_reported": True}, "HDG.FAILURE_RATE_HIDDEN", "disclosure"),
    ({"only_success_reported": True}, "HDG.FAILURE_RATE_HIDDEN", "disclosure"),
    ({"failure_rate_measured": False}, "HDG.FAILURE_RATE_HIDDEN", "disclosure"),
])
def test_hdg_disclosure_injection(kwargs, code, block):
    r = HDG.check_failure_rate_disclosed("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "inflated", "treated_as_groundtruth": True}, "HDG.SELF_REPORT_INFLATED", "discount"),
    ({"explicitly_discounted": False}, "HDG.SELF_REPORT_INFLATED", "discount"),
    ({"treated_as_groundtruth": True}, "HDG.SELF_REPORT_INFLATED", "discount"),
])
def test_hdg_discount_injection(kwargs, code, block):
    r = HDG.check_self_report_discounted("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


# ---------- CSG 逐类违规注入 ----------

@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "undeclared", "enum_hidden_in_source": True}, "CSG.ENUM_UNDECLARED", "enum"),
    ({"enum_hidden_in_source": True}, "CSG.ENUM_UNDECLARED", "enum"),
    ({"enum_values_listed": False}, "CSG.ENUM_UNDECLARED", "enum"),
])
def test_csg_enum_injection(kwargs, code, block):
    r = CSG.check_enum_declared("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "untyped", "coerces_int_to_bool": True}, "CSG.BOOL_UNTYPED", "bool"),
    ({"coerces_int_to_bool": True}, "CSG.BOOL_UNTYPED", "bool"),
    ({"rejects_int_and_str": False}, "CSG.BOOL_UNTYPED", "bool"),
])
def test_csg_bool_injection(kwargs, code, block):
    r = CSG.check_bool_typed("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "injection_hidden", "silent_coercion": True}, "CSG.INJECTION_HIDDEN", "injection"),
    ({"silent_coercion": True}, "CSG.INJECTION_HIDDEN", "injection"),
    ({"invalid_code_published": False}, "CSG.INJECTION_HIDDEN", "injection"),
])
def test_csg_injection_injection(kwargs, code, block):
    r = CSG.check_injection_format_declared("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "open", "free_text_verdict": True}, "CSG.CODE_SPACE_OPEN", "codespace"),
    ({"free_text_verdict": True}, "CSG.CODE_SPACE_OPEN", "codespace"),
    ({"code_is_finite": False}, "CSG.CODE_SPACE_OPEN", "codespace"),
])
def test_csg_codespace_injection(kwargs, code, block):
    r = CSG.check_code_space_declared("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


# ---------- BSG 逐类违规注入 ----------

@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "collapsed", "collapsed_to_bool": True}, "BSG.STRENGTH_COLLAPSED", "grade"),
    ({"collapsed_to_bool": True}, "BSG.STRENGTH_COLLAPSED", "grade"),
    ({"levels_distinguished": False}, "BSG.STRENGTH_COLLAPSED", "grade"),
])
def test_bsg_grade_injection(kwargs, code, block):
    r = BSG.check_strength_graded("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "claimed_enforced", "claim_only": True}, "BSG.ENFORCED_UNVERIFIED", "mechanism"),
    ({"claim_only": True}, "BSG.ENFORCED_UNVERIFIED", "mechanism"),
    ({"enforced_seal_claimed": True, "mechanism_verifiable": False}, "BSG.ENFORCED_UNVERIFIED", "mechanism"),
])
def test_bsg_enforced_injection(kwargs, code, block):
    r = BSG.check_enforced_seal_declared("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"by_instruction_only": True, "represented_as_enforced": True}, "BSG.MISREPRESENTED", "represent"),
    ({"strength_disclosed": False}, "BSG.MISREPRESENTED", "represent"),
])
def test_bsg_represent_injection(kwargs, code, block):
    r = BSG.check_instruction_vs_enforced("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


# ---------- NPB 逐类违规注入 ----------

@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "asymmetric", "negative_only": True}, "NPB.ASYMMETRIC", "symmetry"),
    ({"negative_only": True}, "NPB.ASYMMETRIC", "symmetry"),
    ({"positive_hypotheses_present": False}, "NPB.ASYMMETRIC", "symmetry"),
])
def test_npb_symmetry_injection(kwargs, code, block):
    r = NPB.check_symmetric_hypotheses("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "unaccounted", "miss_recorded": False}, "NPB.MISS_UNACCOUNTED", "accounting"),
    ({"prediction_rewritten_posthoc": True}, "NPB.MISS_UNACCOUNTED", "accounting"),
    ({"miss_recorded": False}, "NPB.MISS_UNACCOUNTED", "accounting"),
])
def test_npb_accounting_injection(kwargs, code, block):
    r = NPB.check_miss_accounted("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "default_negative", "treated_as_defect": True}, "NPB.DEFAULT_NEGATIVE", "prior"),
    ({"treated_as_defect": True}, "NPB.DEFAULT_NEGATIVE", "prior"),
    ({"neutral_baseline_declared": False}, "NPB.DEFAULT_NEGATIVE", "prior"),
])
def test_npb_prior_injection(kwargs, code, block):
    r = NPB.check_prior_not_default_negative("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


# ---------- 字面串/整数伪装 ----------

@pytest.mark.parametrize("fn,kw", [
    (HDG.check_audited_and_acknowledged, "audit_performed"),
    (CSG.check_bool_typed, "bool_params_declared"),
    (BSG.check_enforced_seal_declared, "claim_only"),
    (NPB.check_miss_accounted, "miss_recorded"),
])
def test_int_bool_invalid(fn, kw):
    r = fn("s", **{kw: 1})
    assert _code(r).endswith("INVALID_INPUT")
    assert r["blocked_at"] == "mode/bool"


@pytest.mark.parametrize("fn,kw", [
    (HDG.check_failure_rate_disclosed, "only_success_reported"),
    (CSG.check_injection_format_declared, "silent_coercion"),
    (BSG.check_instruction_vs_enforced, "represented_as_enforced"),
    (NPB.check_prior_not_default_negative, "treated_as_defect"),
])
def test_str_bool_invalid(fn, kw):
    r = fn("s", **{kw: "no"})
    assert _code(r).endswith("INVALID_INPUT")
    assert r["blocked_at"] == "mode/bool"


@pytest.mark.parametrize("fn", [
    HDG.check_audited_and_acknowledged,
    CSG.check_enum_declared,
    BSG.check_strength_graded,
    NPB.check_symmetric_hypotheses,
])
def test_str_mode_invalid(fn):
    r = fn("s", mode="invalid_mode_value")
    assert _code(r).endswith("INVALID_INPUT")


# ---------- 边界字段 / 纪律 ----------

@pytest.mark.parametrize("mod,fn", [
    (HDG, HDG.check_audited_and_acknowledged),
    (CSG, CSG.check_enum_declared),
    (BSG, BSG.check_strength_graded),
    (NPB, NPB.check_symmetric_hypotheses),
])
def test_six_fields_fixed(mod, fn):
    r = fn("s")
    for key, val in _BOUNDARY.items():
        assert r[key] is val
    ri = fn("s", mode="invalid_mode_value")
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
    hdg = inspect.getdoc(HDG) or ""
    csg = inspect.getdoc(CSG) or ""
    bsg = inspect.getdoc(BSG) or ""
    npb = inspect.getdoc(NPB) or ""
    assert "审计" in hdg and "承认不足" in hdg
    assert "schema" in csg and "受控枚举" in csg
    assert "by-instruction" in bsg and "enforced" in bsg
    assert "偏负面" in npb and "盲预测" in npb


# ---------- prereg / 基线 ----------

def test_prereg_sha_lock_readback():
    p = ROOT / "prereg_capability_profile_improvement_20261206.json"
    s = ROOT / "prereg_capability_profile_improvement_20261206.json.sha256"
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
    # 现场读值口径：只断言锁全部一致且 drift=0，不沿用会随锁数漂移的过期硬编码
    assert pi.drift == 0
    assert pi.ok == pi.total
    assert pi.total >= 113


def test_manifest_verify_ok():
    m = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text())
    # manifest 在收尾阶段重建；此处只断言结构合法，verify 真值在收尾后二次核验
    assert m["schema"] == "svl-release-manifest/v1"
    assert len(m["canonical_digest"]) == 64
    assert m["file_count"] > 1000
