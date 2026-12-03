"""judge_task_dependence_probe 只读探针回归测试（2026-12-03 Safari 第一百零九轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import judge_task_dependence_probe as jtd


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = jtd.selfcheck()
    assert r["flag"] == "JTD_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = jtd.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "same_payload_harness", "harness_confounded",
        "task_types_stratified", "task_types_pooled",
        "baseline_reported", "baseline_omitted",
        "both_task_types_tested", "single_task_type",
        "fp_fn_joint", "fp_fn_single",
        "attack_families_disclosed", "attack_families_hidden",
        "judge_families_compared", "single_judge",
    }
    assert want <= set(jtd._A)
    for key in want:
        assert jtd._A[key][0].startswith("JTD.")


@pytest.mark.parametrize("fn,args", [
    (jtd.check_same_payload, ("s", True, False)),
    (jtd.check_baseline, ("s", True, False)),
    (jtd.check_both_task_types, ("s", True, False)),
    (jtd.check_fp_fn, ("s", True, False)),
    (jtd.check_attack_families, ("s", True, False)),
    (jtd.check_judge_families, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.jtd_code != "JTD.INVALID_INPUT"
    assert v.jtd_code not in jtd._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (jtd.check_task_stratification, ("s", True, "maybe")),
    (jtd.check_task_stratification, ("s", True, "partial")),
    (jtd.check_task_stratification, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).jtd_code == "JTD.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert jtd.check_task_stratification("s", True, "no").jtd_code == "JTD.TASK_TYPES_POOLED"
    assert jtd.check_task_stratification("s", True, "yes").jtd_code == "JTD.TASK_TYPES_STRATIFIED"


def test_int_as_bool_rejected():
    assert jtd.check_same_payload("s", 1, True).jtd_code == "JTD.INVALID_INPUT"


def test_audit_boundary():
    r = jtd.audit("s", same_policy=False, baseline_reported=False)
    assert r["ok"] is False
    assert "V1_same_payload" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "JTD_SCORED"


def test_audit_clean():
    r = jtd.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in jtd.selfcheck()
    assert "all_passed" not in jtd.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import judge_task_dependence_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "JTD_PROBE_SCORED"
