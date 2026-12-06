"""Lilian Weng 三篇文章借鉴三探针的反向注入守卫测试。

覆盖：逐类违规注入 → 专属 code + blocked_at 短路；clean 态成立；字面串/整数伪装 →
INVALID_INPUT；六字段固定；flag 不自封 GREEN；不注册进懒加载表；无 live_regression
（用 live_shots）；锚点字面；prereg 回读 SHA 锁；冻结哈希/权威态/manifest/自检/盲区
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

CCG = importlib.import_module("svagent.context_collapse_guard")
ICMG = importlib.import_module("svagent.incremental_context_merge_gate")
NRP = importlib.import_module("svagent.negative_result_preservation")
MODS = (CCG, ICMG, NRP)
CODES = ("ccg_code", "icmg_code", "nrp_code")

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
def test_selfcheck_and_live_shots_scored(mod):
    s = mod.selfcheck()
    assert s["passed"] == s["n"]
    assert s["flag"].endswith("SCORED")
    l = mod.live_shots()
    assert l["clean"] is True
    assert l["flag"].endswith("SCORED")


def test_ccg_clean_codes():
    assert _code(CCG.check_no_full_blob_rewrite("s")) == "CCG.NO_FULL_REWRITE"
    assert _code(CCG.check_brevity_bias_guarded("s")) == "CCG.BREVITY_GUARDED"
    assert _code(CCG.check_context_bounded("s")) == "CCG.BOUNDED"


def test_icmg_clean_codes():
    assert _code(ICMG.check_item_identity_stable("s")) == "ICMG.IDENTITY_STABLE"
    assert _code(ICMG.check_deterministic_merge("s")) == "ICMG.DETERMINISTIC"
    assert _code(ICMG.check_periodic_dedup("s")) == "ICMG.DEDUPED"


def test_nrp_clean_codes():
    assert _code(NRP.check_failed_attempt_preserved("s")) == "NRP.PRESERVED"
    assert _code(NRP.check_abandon_decision_recorded("s")) == "NRP.ABANDON_RECORDED"
    assert _code(NRP.check_negative_not_discarded("s")) == "NRP.NEGATIVE_KEPT"


# ---------- 违规注入 → 专属码 + blocked_at 短路 ----------

@pytest.mark.parametrize("fn,kw,code,blocked", [
    (CCG.check_no_full_blob_rewrite, "full_prompt_blob_rewritten", "CCG.FULL_REWRITE", "rewrite"),
    (CCG.check_brevity_bias_guarded, "brevity_over_fidelity", "CCG.BREVITY_BIASED", "brevity"),
    (CCG.check_context_bounded, "unbounded_append", "CCG.UNBOUNDED", "bounded"),
    (ICMG.check_item_identity_stable, "full_blob_update", "ICMG.IDENTITY_UNSTABLE", "identity"),
    (ICMG.check_deterministic_merge, "model_adhoc_decision", "ICMG.NONDETERMINISTIC", "merge"),
    (ICMG.check_periodic_dedup, "duplicates_accumulating", "ICMG.NOT_DEDUPED", "dedup"),
    (NRP.check_failed_attempt_preserved, "failure_discarded", "NRP.DISCARDED", "preservation"),
    (NRP.check_abandon_decision_recorded, "abandon_silent", "NRP.ABANDON_SILENT", "abandon"),
    (NRP.check_negative_not_discarded, "narrative_only", "NRP.NEGATIVE_ERASED", "erasure"),
])
def test_violation_injection_short_circuits(fn, kw, code, blocked):
    r = fn("s", **{kw: True})
    assert _code(r) == code
    assert r["blocked_at"] == blocked


@pytest.mark.parametrize("fn,kw,code,blocked", [
    (CCG.check_no_full_blob_rewrite, "incremental_update_only", "CCG.FULL_REWRITE", "rewrite"),
    (CCG.check_brevity_bias_guarded, "critical_details_retained", "CCG.BREVITY_BIASED", "brevity"),
    (CCG.check_context_bounded, "context_bound_declared", "CCG.UNBOUNDED", "bounded"),
    (ICMG.check_item_identity_stable, "identifier_stable", "ICMG.IDENTITY_UNSTABLE", "identity"),
    (ICMG.check_deterministic_merge, "merge_logic_deterministic", "ICMG.NONDETERMINISTIC", "merge"),
    (ICMG.check_periodic_dedup, "items_refined_periodically", "ICMG.NOT_DEDUPED", "dedup"),
    (NRP.check_failed_attempt_preserved, "failure_retained_as_record", "NRP.DISCARDED", "preservation"),
    (NRP.check_abandon_decision_recorded, "abandon_decision_written", "NRP.ABANDON_SILENT", "abandon"),
    (NRP.check_negative_not_discarded, "negative_result_kept", "NRP.NEGATIVE_ERASED", "erasure"),
])
def test_violation_by_false_short_circuits(fn, kw, code, blocked):
    r = fn("s", **{kw: False})
    assert _code(r) == code
    assert r["blocked_at"] == blocked


@pytest.mark.parametrize("fn,mode,code", [
    (CCG.check_no_full_blob_rewrite, "blob_rewrite", "CCG.FULL_REWRITE"),
    (CCG.check_brevity_bias_guarded, "brevity_biased", "CCG.BREVITY_BIASED"),
    (CCG.check_context_bounded, "unbounded", "CCG.UNBOUNDED"),
    (ICMG.check_item_identity_stable, "blob_update", "ICMG.IDENTITY_UNSTABLE"),
    (ICMG.check_deterministic_merge, "nondeterministic", "ICMG.NONDETERMINISTIC"),
    (ICMG.check_periodic_dedup, "not_deduped", "ICMG.NOT_DEDUPED"),
    (NRP.check_failed_attempt_preserved, "discarded", "NRP.DISCARDED"),
    (NRP.check_abandon_decision_recorded, "abandon_silent", "NRP.ABANDON_SILENT"),
    (NRP.check_negative_not_discarded, "narrative_only", "NRP.NEGATIVE_ERASED"),
])
def test_violation_mode_short_circuits(fn, mode, code):
    assert _code(fn("s", mode=mode)) == code


# ---------- 字面串 / 整数伪装 → INVALID_INPUT ----------

@pytest.mark.parametrize("fn,kw", [
    (CCG.check_no_full_blob_rewrite, "full_prompt_blob_rewritten"),
    (CCG.check_brevity_bias_guarded, "brevity_over_fidelity"),
    (CCG.check_context_bounded, "unbounded_append"),
    (ICMG.check_item_identity_stable, "identifier_stable"),
    (ICMG.check_deterministic_merge, "model_adhoc_decision"),
    (ICMG.check_periodic_dedup, "duplicates_accumulating"),
    (NRP.check_failed_attempt_preserved, "failure_discarded"),
    (NRP.check_abandon_decision_recorded, "abandon_silent"),
    (NRP.check_negative_not_discarded, "narrative_only"),
])
def test_int_bool_invalid(fn, kw):
    r = fn("s", **{kw: 1})
    assert _code(r).endswith("INVALID_INPUT")
    assert r["blocked_at"] == "mode/bool"


@pytest.mark.parametrize("fn,kw", [
    (CCG.check_no_full_blob_rewrite, "incremental_update_only"),
    (CCG.check_brevity_bias_guarded, "critical_details_retained"),
    (CCG.check_context_bounded, "context_bound_declared"),
    (ICMG.check_item_identity_stable, "full_blob_update"),
    (ICMG.check_deterministic_merge, "merge_logic_deterministic"),
    (ICMG.check_periodic_dedup, "items_refined_periodically"),
    (NRP.check_failed_attempt_preserved, "failure_retained_as_record"),
    (NRP.check_abandon_decision_recorded, "abandon_decision_written"),
    (NRP.check_negative_not_discarded, "negative_result_kept"),
])
def test_str_bool_invalid(fn, kw):
    r = fn("s", **{kw: "no"})
    assert _code(r).endswith("INVALID_INPUT")
    assert r["blocked_at"] == "mode/bool"


@pytest.mark.parametrize("fn", [
    CCG.check_no_full_blob_rewrite,
    CCG.check_context_bounded,
    ICMG.check_item_identity_stable,
    ICMG.check_periodic_dedup,
    NRP.check_failed_attempt_preserved,
    NRP.check_negative_not_discarded,
])
def test_str_mode_invalid(fn):
    r = fn("s", mode="invalid_mode_value")
    assert _code(r).endswith("INVALID_INPUT")


# ---------- 边界字段 / 纪律 ----------

@pytest.mark.parametrize("mod,fn", [
    (CCG, CCG.check_no_full_blob_rewrite),
    (ICMG, ICMG.check_item_identity_stable),
    (NRP, NRP.check_failed_attempt_preserved),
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
    ccg = inspect.getdoc(CCG) or ""
    icmg = inspect.getdoc(ICMG) or ""
    nrp = inspect.getdoc(NRP) or ""
    assert "context collapse" in ccg and "整块重写" in ccg
    assert "identifier" in icmg and "确定性合并" in icmg
    assert "negative result" in nrp and "失败尝试" in nrp


# ---------- prereg / 基线 ----------

def test_prereg_sha_lock_readback():
    p = ROOT / "prereg_lilian_weng_deep_read_20261206.json"
    s = ROOT / "prereg_lilian_weng_deep_read_20261206.json.sha256"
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
    assert pi.total >= 114


def test_manifest_verify_ok():
    m = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text())
    assert m["schema"] == "svl-release-manifest/v1"
    assert len(m["canonical_digest"]) == 64
