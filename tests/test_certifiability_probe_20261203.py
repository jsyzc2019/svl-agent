"""certifiability_probe 只读探针回归测试（2026-12-03 Safari 第九十二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import certifiability_probe as cft


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cft.selfcheck()
    assert r["flag"] == "CFT_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cft.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "belief_claim_gap_measured", "belief_claim_gap_unmeasured",
        "active_probing_used", "passive_monitoring_only",
        "foil_calibrated", "foil_uncalibrated",
        "measurable_not_certifiable", "measurable_as_certifiable",
        "certificate_composition_checked", "certificate_composition_assumed",
        "profile_forgery_checked", "profile_forgery_unchecked",
        "public_suite_gameability", "public_suite_trusted",
    }
    assert want <= set(cft._A)
    for key in want:
        assert cft._A[key][0].startswith("CFT.")


@pytest.mark.parametrize("fn,args", [
    (cft.check_belief_claim_gap, ("s", True, False)),
    (cft.check_active_probing, ("s", True, False)),
    (cft.check_measurable_certifiable, ("s", True, False)),
    (cft.check_certificate_composition, ("s", True, False)),
    (cft.check_profile_forgery, ("s", True, False)),
    (cft.check_public_suite, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.cft_code != "CFT.INVALID_INPUT"
    assert v.cft_code not in cft._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (cft.check_foil_calibration, ("s", True, "maybe")),
    (cft.check_foil_calibration, ("s", True, "partial")),
    (cft.check_foil_calibration, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).cft_code == "CFT.INVALID_INPUT"


def test_certifiable_no_is_gap_not_invalid():
    assert cft.check_foil_calibration("s", True, "no").cft_code == "CFT.FOIL_UNCALIBRATED"
    assert cft.check_foil_calibration("s", True, "yes").cft_code == "CFT.FOIL_CALIBRATED"


def test_int_as_bool_rejected():
    assert cft.check_active_probing("s", 1, True).cft_code == "CFT.INVALID_INPUT"


def test_audit_boundary():
    r = cft.audit("s", charter_published=True, gap_measured=False)
    assert r["ok"] is False
    assert "A1_belief_claim_gap" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "CFT_SCORED"


def test_audit_clean():
    r = cft.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in cft.selfcheck()
    assert "all_passed" not in cft.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import certifiability_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "CFT_PROBE_SCORED"
