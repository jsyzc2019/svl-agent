"""evidence_acquisition_probe 只读探针回归测试（2026-12-03 Safari 第八十九轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import evidence_acquisition_probe as eac


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = eac.selfcheck()
    assert r["flag"] == "EAC_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = eac.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "discovery_acquisition_separated", "discovery_acquisition_conflated",
        "reached_correct_source", "wrong_source",
        "required_views_inspected", "required_views_missed",
        "observation_coverage_audited", "observation_coverage_ignored",
        "acquisition_and_answer_checked", "answer_only_eval",
        "failure_source_localized", "failure_source_ambiguous",
        "coverage_gap_disclosed", "coverage_gap_hidden",
    }
    assert want <= set(eac._A)
    for key in want:
        assert eac._A[key][0].startswith("EAC.")


@pytest.mark.parametrize("fn,args", [
    (eac.check_discovery_acquisition, ("s", True, False)),
    (eac.check_correct_source, ("s", True, False)),
    (eac.check_observation_coverage, ("s", True, False)),
    (eac.check_acquisition_and_answer, ("s", True, False)),
    (eac.check_failure_source, ("s", True, False)),
    (eac.check_coverage_gap, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.eac_code != "EAC.INVALID_INPUT"
    assert v.eac_code not in eac._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (eac.check_required_views, ("s", True, "maybe")),
    (eac.check_required_views, ("s", True, "partial")),
    (eac.check_required_views, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).eac_code == "EAC.INVALID_INPUT"


def test_views_no_is_gap_not_invalid():
    assert eac.check_required_views("s", True, "no").eac_code == "EAC.REQUIRED_VIEWS_MISSED"
    assert eac.check_required_views("s", True, "yes").eac_code == "EAC.REQUIRED_VIEWS_INSPECT"


def test_int_as_bool_rejected():
    assert eac.check_observation_coverage("s", 1, True).eac_code == "EAC.INVALID_INPUT"


def test_audit_boundary():
    r = eac.audit("s", end_to_end_eval=True, sources_separated=False)
    assert r["ok"] is False
    assert "A1_discovery_acquisition" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "EAC_SCORED"


def test_audit_clean():
    r = eac.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in eac.selfcheck()
    assert "all_passed" not in eac.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import evidence_acquisition_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "EAC_PROBE_SCORED"
