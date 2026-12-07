"""R4-R6 三轮试水改进三探针的反向注入守卫测试。

覆盖：逐类违规注入 → 专属 code + blocked_at 短路；clean 态成立；字面串/整数伪装 →
INVALID_INPUT；六字段固定；flag 不自封 GREEN；不注册进懒加载表；无 live_regression
（用 live_shots）；中文锚点；prereg 回读 SHA 锁；冻结哈希/权威态/自检/盲区基线不变；
prereg_integrity 用现场读值不沿用过期硬编码。

一手出处：R4(特异性1.000)/R5(填表可操纵+vacuous pass)/R6(灵敏度1.000+判据检索缺失)。
三探针均只读声明自洽，不承诺真有服务在跑(KB-META01)。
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

PDG = importlib.import_module("svagent.probe_discovery_gate")
EPF = importlib.import_module("svagent.evidence_param_fidelity_gate")
VPG = importlib.import_module("svagent.vacuous_pass_gate")
MODS = (PDG, EPF, VPG)
CODES = ("pdg_code", "epf_code", "vpg_code")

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


def test_pdg_clean_codes():
    assert _code(PDG.check_category_indexed("s")) == "PDG.CATEGORY_INDEXED"
    assert _code(PDG.check_best_match_reachable("s")) == "PDG.BEST_MATCH_REACHABLE"
    assert _code(PDG.check_signature_retrievable("s")) == "PDG.SIGNATURE_RETRIEVABLE"
    assert _code(PDG.check_miss_reported("s")) == "PDG.MISS_REPORTED"


def test_epf_clean_codes():
    assert _code(EPF.check_mapping_declared("s")) == "EPF.MAPPING_DECLARED"
    assert _code(EPF.check_traceable("s")) == "EPF.TRACEABLE"
    assert _code(EPF.check_unmapped_flagged("s")) == "EPF.UNMAPPED_FLAGGED"
    assert _code(EPF.check_auditable("s")) == "EPF.AUDITABLE"


def test_vpg_clean_codes():
    assert _code(VPG.check_self_vacuity_declared("s")) == "VPG.VACUITY_CHECK_DECLARED"
    assert _code(VPG.check_no_evidence_no_pass("s")) == "VPG.NO_EVIDENCE_NO_PASS"
    assert _code(VPG.check_vacuity_code_dedicated("s")) == "VPG.CODE_DEDICATED"
    assert _code(VPG.check_flip_sample_traceable("s")) == "VPG.FLIP_TRACEABLE"


# ---------- PDG 逐类违规注入 ----------

@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "unindexed", "category_hidden": True}, "PDG.CATEGORY_UNINDEXED", "index"),
    ({"category_hidden": True}, "PDG.CATEGORY_UNINDEXED", "index"),
    ({"index_published": False}, "PDG.CATEGORY_UNINDEXED", "index"),
])
def test_pdg_index_injection(kwargs, code, block):
    r = PDG.check_category_indexed("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "generic_only", "only_generic_found": True}, "PDG.GENERIC_ONLY_MATCH", "match"),
    ({"match_undisclosed": True}, "PDG.GENERIC_ONLY_MATCH", "match"),
    ({"best_match_declared": False}, "PDG.GENERIC_ONLY_MATCH", "match"),
])
def test_pdg_match_injection(kwargs, code, block):
    r = PDG.check_best_match_reachable("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "buried", "param_count_known": False}, "PDG.SIGNATURE_BURIED", "signature"),
    ({"mode": "unknown_arity"}, "PDG.SIGNATURE_BURIED", "signature"),
    ({"signature_buried_in_source": True}, "PDG.SIGNATURE_BURIED", "signature"),
])
def test_pdg_sig_injection(kwargs, code, block):
    r = PDG.check_signature_retrievable("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "silent_fallback", "silent_fallback": True}, "PDG.MISS_SILENT_FALLBACK", "miss"),
    ({"false_match_claimed": True}, "PDG.MISS_SILENT_FALLBACK", "miss"),
    ({"no_match_declared": False}, "PDG.MISS_SILENT_FALLBACK", "miss"),
])
def test_pdg_miss_injection(kwargs, code, block):
    r = PDG.check_miss_reported("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


# ---------- EPF 逐类违规注入 ----------

@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "free_fill", "caller_free_fill": True}, "EPF.CALLER_FREE_FILL", "mapping"),
    ({"mapping_hidden": True}, "EPF.CALLER_FREE_FILL", "mapping"),
    ({"mapping_declared": False}, "EPF.CALLER_FREE_FILL", "mapping"),
])
def test_epf_mapping_injection(kwargs, code, block):
    r = EPF.check_mapping_declared("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "anchor_absent", "anchor_absent": True}, "EPF.ANCHOR_ABSENT", "trace"),
    ({"anchor_fabricated": True}, "EPF.ANCHOR_ABSENT", "trace"),
    ({"evidence_anchor_cited": False}, "EPF.ANCHOR_ABSENT", "trace"),
])
def test_epf_trace_injection(kwargs, code, block):
    r = EPF.check_traceable("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "silent_default", "silent_default": True}, "EPF.SILENT_DEFAULT", "unmapped"),
    ({"unmapped_claimed_mapped": True}, "EPF.SILENT_DEFAULT", "unmapped"),
    ({"unmapped_flagged": False}, "EPF.SILENT_DEFAULT", "unmapped"),
])
def test_epf_unmapped_injection(kwargs, code, block):
    r = EPF.check_unmapped_flagged("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "private", "trace_private": True}, "EPF.TRACE_PRIVATE", "audit"),
    ({"trace_forged": True}, "EPF.TRACE_PRIVATE", "audit"),
    ({"trace_published": False}, "EPF.TRACE_PRIVATE", "audit"),
])
def test_epf_audit_injection(kwargs, code, block):
    r = EPF.check_auditable("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


# ---------- VPG 逐类违规注入 ----------

@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "absent", "vacuity_check_absent": True}, "VPG.VACUITY_CHECK_ABSENT", "vacuity"),
    ({"vacuity_hidden": True}, "VPG.VACUITY_CHECK_ABSENT", "vacuity"),
    ({"vacuity_check_declared": False}, "VPG.VACUITY_CHECK_ABSENT", "vacuity"),
])
def test_vpg_vacuity_injection(kwargs, code, block):
    r = VPG.check_self_vacuity_declared("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "evidence_free_pass", "evidence_free_pass": True}, "VPG.EVIDENCE_FREE_PASS", "no_pass"),
    ({"blank_pass_disguised": True}, "VPG.EVIDENCE_FREE_PASS", "no_pass"),
    ({"no_evidence_no_pass": False}, "VPG.EVIDENCE_FREE_PASS", "no_pass"),
])
def test_vpg_nopass_injection(kwargs, code, block):
    r = VPG.check_no_evidence_no_pass("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "folded", "folded_into_ok": True}, "VPG.CODE_FOLDED_OK", "code"),
    ({"code_free_text": True}, "VPG.CODE_FOLDED_OK", "code"),
    ({"code_dedicated": False}, "VPG.CODE_FOLDED_OK", "code"),
])
def test_vpg_code_injection(kwargs, code, block):
    r = VPG.check_vacuity_code_dedicated("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


@pytest.mark.parametrize("kwargs,code,block", [
    ({"mode": "dropped", "flip_samples_dropped": True}, "VPG.FLIP_SAMPLES_DROPPED", "flip"),
    ({"flip_fabricated": True}, "VPG.FLIP_SAMPLES_DROPPED", "flip"),
    ({"flip_samples_kept": False}, "VPG.FLIP_SAMPLES_DROPPED", "flip"),
])
def test_vpg_flip_injection(kwargs, code, block):
    r = VPG.check_flip_sample_traceable("s", **kwargs)
    assert _code(r) == code and r["blocked_at"] == block


# ---------- 字面串/整数伪装 → INVALID_INPUT ----------

@pytest.mark.parametrize("mod,fn,kw", [
    (PDG, PDG.check_category_indexed, {"mode": "indexed"}),
    (EPF, EPF.check_mapping_declared, {"mode": "declared"}),
    (VPG, VPG.check_no_evidence_no_pass, {"mode": "no_pass"}),
])
def test_str_mode_invalid(mod, fn, kw):
    kw["mode"] = "indexe" if mod is PDG else ("declare" if mod is EPF else "no_pas")
    assert _code(fn("s", **kw)).endswith("INVALID_INPUT")


@pytest.mark.parametrize("fn,kw", [
    (PDG.check_best_match_reachable, {"best_match_declared": 1}),
    (EPF.check_mapping_declared, {"mapping_declared": 1}),
    (VPG.check_no_evidence_no_pass, {"no_evidence_no_pass": 1}),
])
def test_int_bool_invalid(fn, kw):
    assert _code(fn("s", **kw)).endswith("INVALID_INPUT")


@pytest.mark.parametrize("fn,kw", [
    (PDG.check_signature_retrievable, {"param_count_known": "no"}),
    (EPF.check_auditable, {"trace_published": "yes"}),
    (VPG.check_vacuity_code_dedicated, {"code_dedicated": "yes"}),
])
def test_str_bool_invalid(fn, kw):
    assert _code(fn("s", **kw)).endswith("INVALID_INPUT")


# ---------- 六字段 / flag / 懒加载 ----------

@pytest.mark.parametrize("mod", MODS)
def test_six_fields_fixed(mod):
    fn = mod.check_category_indexed if mod is PDG else (mod.check_mapping_declared if mod is EPF else mod.check_self_vacuity_declared)
    for r in (fn("s"), fn("s", mode="not_a_mode")):
        for key, val in _BOUNDARY.items():
            assert r[key] is val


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
    pdg = inspect.getdoc(PDG) or ""
    epf = inspect.getdoc(EPF) or ""
    vpg = inspect.getdoc(VPG) or ""
    assert "判据" in pdg and "检索" in pdg
    assert "映射" in epf and "撒谎" in epf
    assert "恒定放行" in vpg and "heldout" in vpg


# ---------- prereg / 基线 ----------

def test_prereg_sha_lock_readback():
    p = ROOT / "prereg_safari_improvement_20261207.json"
    s = ROOT / "prereg_safari_improvement_20261207.json.sha256"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == s.read_text().split()[0]


def test_frozen_hash_and_authoritative_unchanged():
    lines = (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)
    assert hashlib.sha256(b"".join(lines[:2400])).hexdigest()[:12] == "b7a34ffd95bb"
    assert hashlib.sha256((ROOT / "authoritative_state.json").read_bytes()).hexdigest()[:8] == "5f7a2584"


def test_selfcheck_blindspot_prereg_integrity_unchanged():
    v = importlib.import_module("svagent.mechanism_selfcheck").run_mechanism_selfcheck()
    assert v.flag == "LIVE_SELFCHECK_GREEN"
    assert v.total == 100 and len(v.boundary_violations) == 0
    import svagent
    b = svagent.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    assert len(getattr(svagent, "_LAZY", [])) == 279
    pi = importlib.import_module("svagent.prereg_integrity").check_prereg_integrity()
    assert pi.drift == 0
    assert pi.ok == pi.total
    assert pi.total >= 118


def test_existing_bad_probe_untouched():
    """既有 vacuous-pass 盲区判据一字不改（本轮只加新探针）。"""
    gda = importlib.import_module("svagent.gain_attribution_probe")
    v = gda.check_heldout_plus_attribution("x", False, False)
    # 保持 R5 记录的真实行为，不偷偷修复
    assert any(k.endswith("_code") and str(val) == "GDA.HELDOUT_PLUS_ATTRIBUTION"
               for k, val in v.as_dict().items())
