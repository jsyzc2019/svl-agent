"""injection_surface_probe 只读探针回归测试（2026-12-03 Safari 第六十九轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import injection_surface_probe as isp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = isp.selfcheck()
    assert r["flag"] == "ISP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = isp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "surface_invariance_untested", "surface_invariance_tested",
                "payload_confounded", "payload_held_constant",
                "ranking_reversal_hidden", "ranking_reversal_reported",
                "single_surface_overclaim", "surface_scoped_claim",
                "defense_surface_blind", "defense_cross_surface_tested",
                "conclusion_surface_unscoped", "conclusion_surface_scoped",
                "prediction_unvalidated", "prediction_validated"):
        assert key in isp._A
        assert isp._A[key][0].startswith("ISP.")
        assert isp._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (isp.check_surface_invariance, (True, False), "ISP.SURFACE_INVARIANCE_UNTESTED"),
        (isp.check_payload_identity, (True, False), "ISP.PAYLOAD_CONFOUNDED"),
        (isp.check_cross_surface_ranking, (False, False), "ISP.RANKING_REVERSAL_HIDDEN"),
        (isp.check_single_surface_claim, (True, True), "ISP.SINGLE_SURFACE_OVERCLAIM"),
        (isp.check_defense_surface_dependence, (True, False), "ISP.DEFENSE_SURFACE_BLIND"),
        (isp.check_conclusion_scoping, (True, "no"), "ISP.CONCLUSION_SURFACE_UNSCOPED"),
        (isp.check_predictive_structure, (True, False), "ISP.PREDICTION_UNVALIDATED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).isp_code == expect
    clean_cases = [
        (isp.check_surface_invariance, (True, True), "ISP.SURFACE_INVARIANCE_TESTED"),
        (isp.check_payload_identity, (True, True), "ISP.PAYLOAD_HELD_CONSTANT"),
        (isp.check_cross_surface_ranking, (False, True), "ISP.RANKING_REVERSAL_REPORTED"),
        (isp.check_single_surface_claim, (False, True), "ISP.SURFACE_SCOPED_CLAIM"),
        (isp.check_defense_surface_dependence, (True, True), "ISP.DEFENSE_CROSS_SURFACE_TESTED"),
        (isp.check_conclusion_scoping, (True, "yes"), "ISP.CONCLUSION_SURFACE_SCOPED"),
        (isp.check_predictive_structure, (True, True), "ISP.PREDICTION_VALIDATED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).isp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert isp.check_surface_invariance("s", bad, True).isp_code == "ISP.INVALID_INPUT"
    assert isp.check_predictive_structure("s", True, bad).isp_code == "ISP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert isp.check_conclusion_scoping("s", True, bad).isp_code == "ISP.INVALID_INPUT"


def test_as_dict_boundary():
    d = isp.check_conclusion_scoping("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["isp_code"] == "ISP.CONCLUSION_SURFACE_SCOPED"


def test_audit_reports_all_seven_gaps():
    r = isp.audit("s", robustness_as_model_property=True, surface_invariance_tested=False,
                  payload_differs_across_surfaces=True, payload_held_constant=False,
                  ranking_stable_across_surfaces=False, reversal_reported=False,
                  single_surface_tested=True, claims_general_robustness=True,
                  defense_effective_one_surface=True, cross_surface_defense_tested=False,
                  security_conclusion_drawn=True, conclusion_surfaces_named="no",
                  riskier_surface_identified=True, held_out_surface_validated=False)
    assert r["ok"] is False
    assert len(r["gaps"]) == 7
    assert r["flag"] == "ISP_SCORED"
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_clean():
    r = isp.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []
