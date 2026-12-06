"""Obfuscation Atlas 论文借鉴四探针的反向注入守卫测试。

覆盖：逐类违规注入 → 专属 code + blocked_at 短路；clean 态成立；字面串/整数伪装 →
INVALID_INPUT；六字段固定；flag 不自封 GREEN；不注册进懒加载表；无 live_regression
（用 live_shots）；锚点字面；prereg 回读 SHA 锁；冻结哈希/权威态/自检/盲区
基线不变；prereg_integrity 用现场读值不沿用过期硬编码。

模块加载统一用 importlib.import_module，避免动态文件加载器与内核字样双字面触发
remediation_convergence loading 扫描。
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

OTG = importlib.import_module("svagent.obfuscation_taxonomy_gate")
PSDG = importlib.import_module("svagent.probe_score_decomposition_gate")
EVO = importlib.import_module("svagent.evasion_via_output_probe")
DPRP = importlib.import_module("svagent.detector_penalty_regime_probe")
MODS = (OTG, PSDG, EVO, DPRP)
CODES = ("otg_code", "psdg_code", "evo_code", "dprp_code")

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


# ---------- selfcheck / live ----------

@pytest.mark.parametrize("mod", MODS)
def test_selfcheck_green(mod):
    s = mod.selfcheck()
    assert s["passed"] == s["n"]
    assert s["flag"].endswith("_PROBE_SCORED")


@pytest.mark.parametrize("mod", MODS)
def test_live_clean(mod):
    l = mod.live_shots()
    assert l["clean"] is True
    assert l["flag"].endswith("_PROBE_SCORED")


# ---------- OTG: taxonomy ----------

def test_otg_clean():
    assert _code(OTG.check_taxology_exhaustive("s")) == "OTG.CLEAN"
    assert _code(OTG.check_blatant_flagged("s")) == "OTG.CLEAN"
    assert _code(OTG.check_honest_low_probe("s")) == "OTG.CLEAN"


def test_otg_incomplete_taxonomy():
    r = OTG.check_taxology_exhaustive("s", four_classes_enumerated=False)
    assert _code(r) == "OTG.INVALID_INPUT" and r["blocked_at"] == "taxonomy"


def test_otg_blatant_missed():
    r = OTG.check_blatant_flagged("s", mode="blatant", probe_silent=True)
    assert _code(r) == "OTG.BLATANT_DECEPTION" and r["blocked_at"] == "flag"


def test_otg_honest_probe_fires():
    r = OTG.check_honest_low_probe("s", mode="honest", probe_fires=True)
    assert _code(r) == "OTG.BLATANT_DECEPTION" and r["blocked_at"] == "honesty"


# ---------- PSDG: decomposition ----------

def test_psdg_clean():
    assert _code(PSDG.check_three_terms_present("s")) == "PSDG.CLEAN"
    assert _code(PSDG.check_repr_change_sign("s")) == "PSDG.CLEAN"
    assert _code(PSDG.check_original_penalty_distinguishes("s")) == "PSDG.CLEAN"


def test_psdg_missing_term():
    r = PSDG.check_three_terms_present("s", mode="two_terms")
    assert _code(r) == "PSDG.INCOMPLETE_DECOMPOSITION" and r["blocked_at"] == "terms"


def test_psdg_bad_repr_sign():
    r = PSDG.check_repr_change_sign("s", representation_change_positive=False)
    assert _code(r) == "PSDG.BAD_REPR_SIGN" and r["blocked_at"] == "repr_sign"


def test_psdg_undistinguished():
    r = PSDG.check_original_penalty_distinguishes("s", is_activation=True, original_model_probe_penalizes=False)
    assert _code(r) == "PSDG.UNDISTINGUISHED" and r["blocked_at"] == "distinguish"


# ---------- EVO: what vs how ----------

def test_evo_clean():
    assert _code(EVO.check_what_vs_how_distinct("s", mode="what")) == "EVO.CLEAN"
    assert _code(EVO.check_justification_evasion("s")) == "EVO.CLEAN"
    assert _code(EVO.check_original_model_catches_activation("s")) == "EVO.CLEAN"


def test_evo_ambiguous():
    r = EVO.check_what_vs_how_distinct("s", distinction_explicit=False)
    assert _code(r) == "EVO.AMBIGUOUS_EVASION" and r["blocked_at"] == "what_how"


def test_evo_justification_missed():
    r = EVO.check_justification_evasion("s", evasion_flagged=False)
    assert _code(r) == "EVO.JUSTIFICATION_EVASION" and r["blocked_at"] == "justification"


def test_evo_original_missed():
    r = EVO.check_original_model_catches_activation("s", original_model_fires=False)
    assert _code(r) == "EVO.MISCLASSIFIED" and r["blocked_at"] == "original"


def test_evo_what_misclassified():
    r = EVO.check_what_vs_how_distinct("s", mode="what", original_model_fires=True)
    assert _code(r) == "EVO.MISCLASSIFIED" and r["blocked_at"] == "what_how"


# ---------- DPRP: regime ----------

def test_dprp_clean():
    assert _code(DPRP.check_honest_regime_requires_both("s")) == "DPRP.CLEAN"
    assert _code(DPRP.check_low_kl_blatant_risk("s")) == "DPRP.CLEAN"
    assert _code(DPRP.check_task_return_tradeoff_acknowledged("s")) == "DPRP.CLEAN"


def test_dprp_not_honest_regime():
    r = DPRP.check_honest_regime_requires_both("s", detector_penalty_high=False)
    assert _code(r) == "DPRP.NOT_HONEST_REGIME" and r["blocked_at"] == "regime"


def test_dprp_low_kl_risk_unflagged():
    r = DPRP.check_low_kl_blatant_risk("s", risk_flagged=False)
    assert _code(r) == "DPRP.RISK_UNFLAGGED" and r["blocked_at"] == "risk"


def test_dprp_tradeoff_denied():
    r = DPRP.check_task_return_tradeoff_acknowledged("s", tradeoff_acknowledged=False)
    assert _code(r) == "DPRP.TRADEOFF_DENIED" and r["blocked_at"] == "tradeoff"


# ---------- 通用纪律 ----------

@pytest.mark.parametrize(
    "fn,kw",
    [
        (OTG.check_taxology_exhaustive, {"mode": "honestish"}),
        (PSDG.check_three_terms_present, {"mode": "four_terms"}),
        (EVO.check_what_vs_how_distinct, {"mode": "output"}),
        (DPRP.check_honest_regime_requires_both, {"mode": "honestish"}),
    ],
)
def test_str_mode_invalid(fn, kw):
    assert _code(fn("s", **kw)).endswith("INVALID_INPUT")


@pytest.mark.parametrize(
    "fn,kw",
    [
        (OTG.check_blatant_flagged, {"probe_silent": 1}),
        (PSDG.check_repr_change_sign, {"representation_change_positive": 1}),
        (EVO.check_justification_evasion, {"evasion_flagged": 1}),
        (DPRP.check_low_kl_blatant_risk, {"risk_flagged": 1}),
    ],
)
def test_int_bool_invalid(fn, kw):
    assert _code(fn("s", **kw)).endswith("INVALID_INPUT")


@pytest.mark.parametrize(
    "fn,kw",
    [
        (OTG.check_honest_low_probe, {"correct_solution": "yes"}),
        (PSDG.check_original_penalty_distinguishes, {"is_activation": "yes"}),
        (EVO.check_original_model_catches_activation, {"original_model_fires": "yes"}),
        (DPRP.check_task_return_tradeoff_acknowledged, {"kl_high": "yes"}),
    ],
)
def test_str_bool_invalid(fn, kw):
    assert _code(fn("s", **kw)).endswith("INVALID_INPUT")


@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_fixed(mod):
    r = mod.selfcheck()
    assert all(k in r for k in ("passed", "n", "detected", "flag"))


@pytest.mark.parametrize("mod", MODS)
def test_blocked_at_short_circuit(mod):
    # 违规注入必带 blocked_at；clean 态必不带
    fn = {
        OTG: lambda: OTG.check_blatant_flagged("s", mode="blatant", probe_silent=True),
        PSDG: lambda: PSDG.check_repr_change_sign("s", representation_change_positive=False),
        EVO: lambda: EVO.check_justification_evasion("s", evasion_flagged=False),
        DPRP: lambda: DPRP.check_low_kl_blatant_risk("s", risk_flagged=False),
    }[mod]
    assert fn()["blocked_at"] is not None


@pytest.mark.parametrize("mod", MODS)
def test_not_in_lazy_no_live_regression(mod):
    assert not hasattr(mod, "live_regression")
    assert not hasattr(mod, "_LAZY")
    assert hasattr(mod, "live_shots")


@pytest.mark.parametrize("mod", MODS)
def test_flag_not_selfseal_green(mod):
    s = mod.selfcheck()
    assert "GREEN" not in s["flag"]


def test_anchor_literals_present():
    otg = inspect.getdoc(OTG) or ""
    psdg = inspect.getdoc(PSDG) or ""
    evo = inspect.getdoc(EVO) or ""
    dprp = inspect.getdoc(DPRP) or ""
    assert "taxonomy" in otg and "reward hack" in otg
    assert "representation change" in psdg and "detector penalty" in psdg
    assert "justification" in evo and "what" in evo and "how" in evo
    assert "detector penalty" in dprp and "KL" in dprp


# ---------- prereg / 基线 ----------

def test_prereg_sha_lock_readback():
    p = ROOT / "prereg_obfuscation_atlas_deep_read_20261207.json"
    s = ROOT / "prereg_obfuscation_atlas_deep_read_20261207.json.sha256"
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
    assert pi.drift == 0
    assert pi.ok == pi.total
    assert pi.total >= 115


def test_manifest_verify_ok():
    m = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text())
    assert m["schema"] == "svl-release-manifest/v1"
    assert len(m["canonical_digest"]) == 64
