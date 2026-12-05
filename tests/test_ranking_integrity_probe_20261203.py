"""ranking_integrity_probe 只读探针回归测试（2026-12-03 Safari 第二十八轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import ranking_integrity_probe as rip


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = rip.selfcheck()
    assert r["flag"] == "RIP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = rip.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "nomination_exploit", "nomination_robust",
                "prompt_dist_shift", "prompt_dist_neutral", "strategic_voting",
                "voting_guarded", "aggregation_unaudited", "aggregation_audited",
                "defense_tail_only", "defense_fully_reported", "cluster_unsmoothed",
                "cluster_smoothed", "exposure_undisclosed", "exposure_disclosed"):
        assert key in rip._A
        code, msg = rip._A[key]
        assert code.startswith("RIP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (rip.check_irrelevant_nomination, (True, True), "RIP.NOMINATION_EXPLOIT"),
        (rip.check_prompt_distribution_shift, (True, True), "RIP.PROMPT_DIST_SHIFT"),
        (rip.check_strategic_voting, (True, True), "RIP.STRATEGIC_VOTING"),
        (rip.check_aggregation_dependency, (True, False), "RIP.AGGREGATION_UNAUDITED"),
        (rip.check_defense_honesty, (True, False), "RIP.DEFENSE_TAIL_ONLY"),
        (rip.check_kernel_smoothing, (True, "no"), "RIP.CLUSTER_UNSMOOTHED"),
        (rip.check_open_exposure, (True, "no"), "RIP.EXPOSURE_UNDISCLOSED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).rip_code == expect
    clean_cases = [
        (rip.check_irrelevant_nomination, (True, False), "RIP.NOMINATION_ROBUST"),
        (rip.check_prompt_distribution_shift, (False, False), "RIP.PROMPT_DIST_NEUTRAL"),
        (rip.check_strategic_voting, (True, False), "RIP.VOTING_GUARDED"),
        (rip.check_aggregation_dependency, (True, True), "RIP.AGGREGATION_AUDITED"),
        (rip.check_defense_honesty, (True, True), "RIP.DEFENSE_FULLY_REPORTED"),
        (rip.check_kernel_smoothing, (True, "yes"), "RIP.CLUSTER_SMOOTHED"),
        (rip.check_open_exposure, (True, "yes"), "RIP.EXPOSURE_DISCLOSED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).rip_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert rip.check_irrelevant_nomination("s", bad, True).rip_code == "RIP.INVALID_INPUT"
    assert rip.check_defense_honesty("s", True, bad).rip_code == "RIP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert rip.check_kernel_smoothing("s", True, bad).rip_code == "RIP.INVALID_INPUT"
    assert rip.check_open_exposure("s", True, bad).rip_code == "RIP.INVALID_INPUT"


def test_as_dict_boundary():
    d = rip.check_irrelevant_nomination("s", True, True).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["rip_code"] == "RIP.NOMINATION_EXPLOIT"


def test_audit_clean_and_gap():
    clean = rip.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "RIP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = rip.audit("gap", irrelevant_models_inserted=True, rank_boosted_by_irrelevant=True)
    assert gap["ok"] is False and "V1_nomination" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = rip.audit("bad", kernel_smoothing_applied="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["V6_kernel"]["rip_code"] == "RIP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "ranking_integrity_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
