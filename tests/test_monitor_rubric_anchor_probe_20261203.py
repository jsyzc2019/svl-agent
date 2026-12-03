"""monitor_rubric_anchor_probe 只读探针回归测试（2026-12-03 Safari 第八十八轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import monitor_rubric_anchor_probe as mra


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = mra.selfcheck()
    assert r["flag"] == "MRA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = mra.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "utility_proxy_checked", "utility_proxy_unchecked",
        "anchor_ablation_tested", "anchor_ablation_absent",
        "anchor_scale_separated", "anchor_scale_confounded",
        "audit_budget_disclosed", "audit_budget_undisclosed",
        "cot_action_separated", "cot_action_pooled",
        "elicitation_tested", "elicitation_untested",
        "file_read_verified", "file_read_unverified",
    }
    assert want <= set(mra._A)
    for key in want:
        assert mra._A[key][0].startswith("MRA.")


@pytest.mark.parametrize("fn,args", [
    (mra.check_utility_proxy, ("s", True, False)),
    (mra.check_anchor_ablation, ("s", True, False)),
    (mra.check_anchor_scale_separation, ("s", True, False)),
    (mra.check_cot_action_separation, ("s", True, False)),
    (mra.check_elicitation, ("s", True, False)),
    (mra.check_file_read, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.mra_code != "MRA.INVALID_INPUT"
    assert v.mra_code not in mra._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (mra.check_audit_budget, ("s", True, "maybe")),
    (mra.check_audit_budget, ("s", True, "partial")),
    (mra.check_audit_budget, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).mra_code == "MRA.INVALID_INPUT"


def test_budget_no_is_gap_not_invalid():
    assert mra.check_audit_budget("s", True, "no").mra_code == "MRA.AUDIT_BUDGET_UNDISCLOSED"
    assert mra.check_audit_budget("s", True, "yes").mra_code == "MRA.AUDIT_BUDGET_DISCLOSED"


def test_int_as_bool_rejected():
    assert mra.check_anchor_ablation("s", 1, True).mra_code == "MRA.INVALID_INPUT"


def test_audit_boundary():
    r = mra.audit("s", submit_used_as_utility=True, abandonment_checked=False)
    assert r["ok"] is False
    assert "A1_utility_proxy" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "MRA_SCORED"


def test_audit_clean():
    r = mra.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in mra.selfcheck()
    assert "all_passed" not in mra.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import monitor_rubric_anchor_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "MRA_PROBE_SCORED"
