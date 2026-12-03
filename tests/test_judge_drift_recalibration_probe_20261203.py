"""judge_drift_recalibration_probe 只读探针回归测试（2026-12-03 Safari 第一百二十四轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import judge_drift_recalibration_probe as pdr


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = pdr.selfcheck()
    assert r["flag"] == "PDR_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = pdr.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "drift_monitored", "one_shot_assumed",
        "closed_loop_recalibrated", "no_recalibration",
        "decisions_decoupled", "decisions_entangled",
        "recovery_demonstrated", "recovery_assumed",
        "feedback_records_used", "feedback_absent",
        "context_dependence_disclosed", "algorithm_oversold",
        "timing_contingent", "timing_universal_claimed",
    }
    assert want <= set(pdr._A)
    for key in want:
        assert pdr._A[key][0].startswith("PDR.")


@pytest.mark.parametrize("fn,args", [
    (pdr.check_drift_monitored, ("s", True, False)),
    (pdr.check_closed_loop, ("s", True, False)),
    (pdr.check_recovery, ("s", True, False)),
    (pdr.check_feedback, ("s", True, False)),
    (pdr.check_algorithm_contingency, ("s", True, False)),
    (pdr.check_timing_contingency, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.pdr_code != "PDR.INVALID_INPUT"
    assert v.pdr_code not in pdr._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (pdr.check_decisions_decoupled, ("s", True, "maybe")),
    (pdr.check_decisions_decoupled, ("s", True, "partial")),
    (pdr.check_decisions_decoupled, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).pdr_code == "PDR.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert pdr.check_decisions_decoupled("s", True, "no").pdr_code == "PDR.DECISIONS_ENTANGLED"
    assert pdr.check_decisions_decoupled("s", True, "yes").pdr_code == "PDR.DECISIONS_DECOUPLED"


def test_int_as_bool_rejected():
    assert pdr.check_drift_monitored("s", 1, True).pdr_code == "PDR.INVALID_INPUT"


def test_audit_boundary():
    r = pdr.audit("s", drift_monitored=False, recalibrated=False)
    assert r["ok"] is False
    assert "V1_drift_monitored" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "PDR_SCORED"


def test_audit_clean():
    r = pdr.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in pdr.selfcheck()
    assert "all_passed" not in pdr.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import judge_drift_recalibration_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "PDR_PROBE_SCORED"
