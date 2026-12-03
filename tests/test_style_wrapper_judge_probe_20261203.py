"""style_wrapper_judge_probe 只读探针回归测试（2026-12-03 Safari 第一百零七轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import style_wrapper_judge_probe as swr


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = swr.selfcheck()
    assert r["flag"] == "SWR_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = swr.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "content_invariant", "content_rewritten",
        "noise_floor_measured", "noise_floor_absent",
        "flip_exceeds_floor", "flip_within_floor",
        "wrapper_types_separated", "wrapper_types_pooled",
        "judge_weakness_localized", "weakness_attribution_blind",
        "flip_persists_repeats", "flip_transient",
        "pre_wrapper_instability", "pre_wrapper_stability_assumed",
    }
    assert want <= set(swr._A)
    for key in want:
        assert swr._A[key][0].startswith("SWR.")


@pytest.mark.parametrize("fn,args", [
    (swr.check_content_invariant, ("s", True, False)),
    (swr.check_noise_floor, ("s", True, False)),
    (swr.check_wrapper_types, ("s", True, False)),
    (swr.check_judge_weakness, ("s", True, False)),
    (swr.check_flip_persistence, ("s", True, False)),
    (swr.check_pre_wrapper_stability, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.swr_code != "SWR.INVALID_INPUT"
    assert v.swr_code not in swr._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (swr.check_flip_threshold, ("s", True, "maybe")),
    (swr.check_flip_threshold, ("s", True, "partial")),
    (swr.check_flip_threshold, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).swr_code == "SWR.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert swr.check_flip_threshold("s", True, "no").swr_code == "SWR.FLIP_WITHIN_FLOOR"
    assert swr.check_flip_threshold("s", True, "yes").swr_code == "SWR.FLIP_EXCEEDS_FLOOR"


def test_int_as_bool_rejected():
    assert swr.check_content_invariant("s", 1, True).swr_code == "SWR.INVALID_INPUT"


def test_audit_boundary():
    r = swr.audit("s", content_unchanged=False, floor_measured=False)
    assert r["ok"] is False
    assert "V1_content_invariant" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "SWR_SCORED"


def test_audit_clean():
    r = swr.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in swr.selfcheck()
    assert "all_passed" not in swr.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import style_wrapper_judge_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "SWR_PROBE_SCORED"
