"""ALD 资产生命周期纪律探针守卫（arXiv:2612.08291v2 借鉴，2026-12-18）。

一手/prereg/bia 见 research_asset_lifecycle_20261218/。
prereg.json.sha256 = 2163f660982e1ef78dff8e7f7e509c484c14f6eb6c5ef15b19eaf1f70f3c75d8（编译前锁）。
"""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))
import svagent as S
import svagent.asset_lifecycle_discipline_gate as ALD

RESDIR = ROOT / "research_asset_lifecycle_20261218"
OK_POOL = {k: ALD._OK[k] for k in ALD._DIM_ENUM}
BAD_VALUES = ("worker_mutates_pool", "changes_without_evidence", "append_only_no_revision",
              "no_per_asset_label", "initial_assets_overwritten", "assume_infinite_gain")


def test_prereg_sha_locked():
    p = RESDIR / "prereg.json"
    lock = (RESDIR / "prereg.json.sha256").read_text().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == lock
    assert lock == "2163f660982e1ef78dff8e7f7e509c484c14f6eb6c5ef15b19eaf1f70f3c75d8"


def test_prereg_anchors_all_hit():
    p = json.load(open(RESDIR / "prereg.json", encoding="utf-8"))
    text = ""
    for f in ("METHOD_2612.08291.txt", "ABS_2612.08291.txt", "FULL_TEXT.txt"):
        text += (RESDIR / f).read_text(encoding="utf-8")
    assert all(a in text for a in p["verbatim_anchors"])
    assert len(p["verbatim_anchors"]) == 20


def test_bia_genuine_gap():
    p = json.load(open(RESDIR / "prereg.json", encoding="utf-8"))
    assert p["bia_dedup"]["verdict"] == "genuine_gap"


def test_ok_pool_all_six_dims_compliant():
    r = ALD.judge(OK_POOL)
    assert r.verdict == "ok"
    assert r.code == "ALD.ASSET_LIFECYCLE_DISCIPLINE_SCORED"
    assert r.dimensions == OK_POOL


@pytest.mark.parametrize("dim,bad", list(zip(ALD._DIM_ENUM, BAD_VALUES)))
def test_each_dim_violation_flag_shortcircuit(dim, bad):
    p = dict(OK_POOL); p[dim] = bad
    r = ALD.judge(p)
    assert r.verdict == "flag"
    assert r.code == "ALD.%s_VIOLATION" % dim.upper()
    assert r.six_fields == ALD._SIX_FIELDS


def test_invalid_non_dict():
    for bad in ("x", 0, 1, True, None, [1, 2], ("a",)):
        r = ALD.judge(bad)
        assert r.verdict == "flag" and r.code == "ALD.INVALID_INPUT"


def test_invalid_missing_dim():
    for dim in ALD._DIM_ENUM:
        p = dict(OK_POOL); del p[dim]
        assert ALD.judge(p).code == "ALD.INVALID_INPUT"


@pytest.mark.parametrize("bad", [0, 1, True, False, None, "manager_only_writes ", 42, {}, []])
def test_invalid_disguised_value(bad):
    p = dict(OK_POOL); p["sole_writer"] = bad
    assert ALD.judge(p).code == "ALD.INVALID_INPUT"


def test_six_fields_constant_ok_and_flag():
    assert ALD.judge(OK_POOL).six_fields == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
    for dim, bad in zip(ALD._DIM_ENUM, BAD_VALUES):
        p = dict(OK_POOL); p[dim] = bad
        assert ALD.judge(p).six_fields == ALD._SIX_FIELDS


def test_selfcheck_all_green():
    sc = ALD.selfcheck()
    assert sc["failed"] == []
    assert sc["passed"] == sc["total"] == 37


def test_live_checks_in_memory():
    lc = ALD.live_checks()
    assert lc["ok"] == "ok"
    assert lc["all_dims_valid"] is True
    assert lc["six_fields_intact"] is True
    assert lc["invalid_shortcircuit"] == "ALD.INVALID_INPUT"


def test_not_registered_lazy():
    assert "asset_lifecycle_discipline_gate" not in str(S._LAZY)
    assert not any("asset_lifecycle" in k for k in S._LAZY)


def test_no_live_regression_defined():
    assert not hasattr(ALD, "live_regression")


def test_frozen_baseline_untouched():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/constitution.json") == "fe56291b"
    assert sha8("authoritative_state.json") == "5f7a2584"
    assert sha8("audit_l3_gap_targeted/result.json") == "0f3ccb13"
    head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
    assert hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"


def test_three_values_unchanged():
    j = json.load(open(ROOT / "authoritative_state.json", encoding="utf-8"))
    assert j["verdict"] == "GAP_INCONCLUSIVE"
    assert j["l3_claimed"] is False and j["absolute_claimed"] is False


def test_negative_selfbite_constant_ok_caught():
    # 恒 ok 伪造池（所有违规也被判 ok）不应存在：judge 对 6 违规全 flag
    for dim, bad in zip(ALD._DIM_ENUM, BAD_VALUES):
        p = dict(OK_POOL); p[dim] = bad
        assert ALD.judge(p).verdict == "flag", dim
