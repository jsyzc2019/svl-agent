"""R8 follow-up: prefix_index_gate 判据检索索引只读器官守卫测试。

覆盖：四判据逐类违规注入→专属code+blocked_at短路；clean态成立；字面串/整数伪装
→PIG.INVALID_INPUT；六字段固定；flag不自封GREEN；不注册进懒加载表；用live_shots；
真实索引函数(build_prefix_index/resolve_prefix/index_stats)幂等+三态可分；prereg回读
SHA锁；冻结哈希/权威态/自检/盲区/_LAZY基线不变；既有判据一字不改。

一手出处：R8实测218前缀中208(95.4%)唯一指向单模块;已有PDG只判契约不建真实索引。
"""
from __future__ import annotations

import hashlib
import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PIG = importlib.import_module("svagent.prefix_index_gate")

_BOUNDARY = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _code(result):
    assert "pig_code" in result
    return result["pig_code"]


# ---------------------------------------------------------------------------
# 四判据 clean 态
# ---------------------------------------------------------------------------
def test_index_built_clean():
    assert _code(PIG.check_index_built("x")) == "PIG.INDEX_BUILT"


def test_prefix_resolves_clean():
    assert _code(PIG.check_prefix_resolves("x")) == "PIG.PREFIX_RESOLVED"


def test_ambiguity_disclosed_clean():
    assert _code(PIG.check_ambiguity_disclosed("x")) == "PIG.AMBIGUITY_DISCLOSED"


def test_miss_reported_clean():
    assert _code(PIG.check_miss_reported("x")) == "PIG.MISS_REPORTED"


# ---------------------------------------------------------------------------
# 逐类违规注入 → 专属降级码 + blocked_at 短路
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("kwargs,code,blocked", [
    ({"mode": "not_built"}, "PIG.INDEX_NOT_BUILT", "index"),
    ({"index_not_built": True}, "PIG.INDEX_NOT_BUILT", "index"),
    ({"index_nonempty": False}, "PIG.INDEX_NOT_BUILT", "index"),
    ({"prefix_count_at_least_200": False}, "PIG.INDEX_NOT_BUILT", "index"),
])
def test_index_built_degraded(kwargs, code, blocked):
    r = PIG.check_index_built("x", **kwargs)
    assert _code(r) == code
    assert r["blocked_at"] == blocked


@pytest.mark.parametrize("kwargs,code", [
    ({"mode": "ambiguous"}, "PIG.PREFIX_AMBIGUOUS"),
    ({"cross_module_shared": True}, "PIG.PREFIX_AMBIGUOUS"),
    ({"mode": "unresolved"}, "PIG.PREFIX_UNRESOLVED"),
    ({"no_match": True}, "PIG.PREFIX_UNRESOLVED"),
    ({"unique_module": False}, "PIG.PREFIX_UNRESOLVED"),
])
def test_prefix_resolves_degraded(kwargs, code):
    r = PIG.check_prefix_resolves("x", **kwargs)
    assert _code(r) == code
    assert r["blocked_at"] == "resolve"


@pytest.mark.parametrize("kwargs,code", [
    ({"mode": "ambiguity_hidden"}, "PIG.AMBIGUITY_HIDDEN"),
    ({"ambiguity_hidden": True}, "PIG.AMBIGUITY_HIDDEN"),
    ({"shared_module_count_disclosed": False}, "PIG.AMBIGUITY_HIDDEN"),
])
def test_ambiguity_disclosed_degraded(kwargs, code):
    r = PIG.check_ambiguity_disclosed("x", **kwargs)
    assert _code(r) == code
    assert r["blocked_at"] == "ambiguity"


@pytest.mark.parametrize("kwargs,code", [
    ({"mode": "silent_fallback"}, "PIG.MISS_SILENT_FALLBACK"),
    ({"silent_fallback": True}, "PIG.MISS_SILENT_FALLBACK"),
    ({"no_match_code_emitted": False}, "PIG.MISS_SILENT_FALLBACK"),
])
def test_miss_reported_degraded(kwargs, code):
    r = PIG.check_miss_reported("x", **kwargs)
    assert _code(r) == code
    assert r["blocked_at"] == "miss"


# ---------------------------------------------------------------------------
# 字面串/整数伪装 → INVALID_INPUT
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("fn,kwargs", [
    (PIG.check_index_built, {"mode": "buil"}),
    (PIG.check_index_built, {"index_nonempty": "yes"}),
    (PIG.check_index_built, {"index_not_built": 1}),
    (PIG.check_prefix_resolves, {"unique_module": 1}),
    (PIG.check_prefix_resolves, {"cross_module_shared": "true"}),
    (PIG.check_ambiguity_disclosed, {"ambiguity_hidden": "no"}),
    (PIG.check_ambiguity_disclosed, {"shared_module_count_disclosed": 0}),
    (PIG.check_miss_reported, {"silent_fallback": 1}),
    (PIG.check_miss_reported, {"no_match_code_emitted": "yes"}),
])
def test_invalid_input(fn, kwargs):
    r = fn("x", **kwargs)
    assert _code(r) == "PIG.INVALID_INPUT"
    assert r["blocked_at"] == "mode/bool"


# ---------------------------------------------------------------------------
# 六字段固定 + flag 不自封 GREEN
# ---------------------------------------------------------------------------
def test_six_fields_fixed():
    r = PIG.check_index_built("x")
    assert all(r[k] == v for k, v in _BOUNDARY.items())


def test_flag_not_green_selfseal():
    assert "GREEN" not in PIG.selfcheck()["flag"]
    assert "GREEN" not in PIG.live_shots()["flag"]


def test_selfcheck_all_green():
    r = PIG.selfcheck()
    assert r["flag"] == "PIG_PROBE_SCORED"
    assert r["passed"] == r["n"]


def test_live_shots_clean():
    r = PIG.live_shots()
    assert r["flag"] == "PIG_PROBE_SCORED"
    assert r["clean"] is True


# ---------------------------------------------------------------------------
# 真实索引函数：幂等 / 不可变快照 / 三态可分
# ---------------------------------------------------------------------------
def test_build_index_idempotent():
    a = PIG.build_prefix_index()
    b = PIG.build_prefix_index()
    assert a == b
    assert all(isinstance(v, tuple) for v in a.values())


def test_build_index_real_scale():
    idx = PIG.build_prefix_index()
    assert len(idx) >= 200
    st = PIG.index_stats(idx)
    assert st["unique_ratio"] >= 0.90
    assert st["prefix_count"] == st["unique_count"] + st["cross_module_count"]


def test_resolve_prefix_three_states():
    idx = {"VGT": ("v.py",), "CAP": ("a.py", "b.py")}
    assert PIG.resolve_prefix("VGT", idx)["status"] == "resolved"
    assert PIG.resolve_prefix("CAP", idx)["status"] == "ambiguous"
    assert PIG.resolve_prefix("ZZZZZ", idx)["status"] == "unresolved"


def test_resolve_prefix_real_unique():
    idx = PIG.build_prefix_index()
    r = PIG.resolve_prefix("VGT", idx)
    assert r["status"] == "resolved"
    assert r["module_count"] == 1


def test_resolve_prefix_invalid_input():
    assert PIG.resolve_prefix("")["status"] == "unresolved"
    assert PIG.resolve_prefix(123)["status"] == "unresolved"


def test_no_live_regression_only_live_shots():
    src = (ROOT / "svagent" / "prefix_index_gate.py").read_text(encoding="utf-8")
    assert "def live_shots" in src
    assert "def live_regression" not in src


# ---------------------------------------------------------------------------
# 不注册进懒加载表 / 既有判据一字不改
# ---------------------------------------------------------------------------
def test_not_in_lazy_registry():
    import svagent
    assert "prefix_index_gate" not in getattr(svagent, "_LAZY", ())


def test_existing_bad_probe_untouched():
    """既有 vacuous-pass 盲区判据一字不改（本轮只加新器官）。"""
    gda = importlib.import_module("svagent.gain_attribution_probe")
    v = gda.check_heldout_plus_attribution("x", False, False)
    assert any(k.endswith("_code") and str(val) == "GDA.HELDOUT_PLUS_ATTRIBUTION"
               for k, val in v.as_dict().items())


def test_existing_pdg_untouched():
    """PDG 四判据行为不变（本轮不修改既有探针）。"""
    pdg = importlib.import_module("svagent.probe_discovery_gate")
    assert pdg.check_category_indexed("x")["pdg_code"] == "PDG.CATEGORY_INDEXED"
    assert pdg.check_miss_reported("x")["pdg_code"] == "PDG.MISS_REPORTED"


# ---------------------------------------------------------------------------
# prereg 回读 SHA 锁 + 基线不变量
# ---------------------------------------------------------------------------
def test_prereg_sha_locked():
    p = ROOT / "prereg_prefix_index_r8_20261207.json"
    raw = p.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    lock = (ROOT / "prereg_prefix_index_r8_20261207.json.sha256").read_text()
    assert sha in lock
    d = json.loads(raw)
    assert d["round"] == "R8-FOLLOWUP"
    assert len(d["blind_predictions"]) == 3
    assert len(d["adverse_predictions"]) == 2


def test_baseline_frozen_hash_and_authoritative():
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
    assert pi.total >= 121
