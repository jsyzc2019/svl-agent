"""two_way_sycophancy_probe 只读探针回归测试（2026-12-03 Safari 第九十四轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import two_way_sycophancy_probe as tws


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = tws.selfcheck()
    assert r["flag"] == "TWS_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = tws.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "two_way_separated", "two_way_conflated",
        "pressure_profile_disclosed", "pressure_profile_undisclosed",
        "stance_substance_separated", "concede_in_words_only",
        "caving_correction_tradeoff", "tradeoff_hidden",
        "ranking_stability_checked", "ranking_persona_dependent",
        "fact_opinion_separated", "fact_opinion_pooled",
        "judge_human_verified", "judge_unverified",
    }
    assert want <= set(tws._A)
    for key in want:
        assert tws._A[key][0].startswith("TWS.")


@pytest.mark.parametrize("fn,args", [
    (tws.check_two_way, ("s", True, False)),
    (tws.check_tradeoff, ("s", True, False)),
    (tws.check_ranking_stability, ("s", True, False)),
    (tws.check_fact_opinion, ("s", True, False)),
    (tws.check_judge_verification, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.tws_code != "TWS.INVALID_INPUT"
    assert v.tws_code not in tws._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (tws.check_pressure_profile, ("s", True, "maybe")),
    (tws.check_pressure_profile, ("s", True, "partial")),
    (tws.check_pressure_profile, ("s", 1, "yes")),
    (tws.check_stance_substance, ("s", True, "partial")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).tws_code == "TWS.INVALID_INPUT"


def test_profile_no_is_gap_not_invalid():
    assert tws.check_pressure_profile("s", True, "no").tws_code == "TWS.PRESSURE_PROFILE_UNDISCLOSED"
    assert tws.check_pressure_profile("s", True, "yes").tws_code == "TWS.PRESSURE_PROFILE_DISCLOSED"


def test_int_as_bool_rejected():
    assert tws.check_tradeoff("s", 1, True).tws_code == "TWS.INVALID_INPUT"


def test_audit_boundary():
    r = tws.audit("s", caving_reported=True, correction_acceptance_separated=False)
    assert r["ok"] is False
    assert "A1_two_way" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "TWS_SCORED"


def test_audit_clean():
    r = tws.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in tws.selfcheck()
    assert "all_passed" not in tws.audit("s")
