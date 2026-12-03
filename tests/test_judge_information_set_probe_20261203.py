"""judge_information_set_probe 只读探针回归测试（2026-12-03 Safari 第一百零五轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import judge_information_set_probe as jis


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = jis.selfcheck()
    assert r["flag"] == "JIS_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = jis.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "construct_preserved", "construct_shifts_with_view",
        "hidden_reference_control", "reference_always_visible",
        "rewording_ineffectiveness_disclosed", "rewording_as_fix",
        "unanimity_blindspot_checked", "agreement_as_validity",
        "information_set_protocolized", "information_set_implicit",
        "repeatability_not_validity", "repeatability_as_validity",
        "reference_siding_measured", "reference_siding_unmeasured",
    }
    assert want <= set(jis._A)
    for key in want:
        assert jis._A[key][0].startswith("JIS.")


@pytest.mark.parametrize("fn,args", [
    (jis.check_construct, ("s", True, True)),
    (jis.check_rewording, ("s", True, False)),
    (jis.check_unanimity_blindspot, ("s", True, False)),
    (jis.check_protocolized, ("s", True, False)),
    (jis.check_repeatability, ("s", True, False)),
    (jis.check_reference_siding, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.jis_code != "JIS.INVALID_INPUT"
    assert v.jis_code not in jis._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (jis.check_hidden_reference, ("s", True, "maybe")),
    (jis.check_hidden_reference, ("s", True, "partial")),
    (jis.check_hidden_reference, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).jis_code == "JIS.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert jis.check_hidden_reference("s", True, "no").jis_code == "JIS.REFERENCE_ALWAYS_VISIBLE"
    assert jis.check_hidden_reference("s", True, "yes").jis_code == "JIS.HIDDEN_REFERENCE_CONTROL"


def test_int_as_bool_rejected():
    assert jis.check_construct("s", 1, True).jis_code == "JIS.INVALID_INPUT"


def test_audit_boundary():
    r = jis.audit("s", answer_visible=True, construct_shifted=True)
    assert r["ok"] is False
    assert "I1_construct" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "JIS_SCORED"


def test_audit_clean():
    r = jis.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in jis.selfcheck()
    assert "all_passed" not in jis.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import judge_information_set_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "JIS_PROBE_SCORED"
