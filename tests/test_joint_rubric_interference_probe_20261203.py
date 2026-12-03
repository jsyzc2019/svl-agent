"""joint_rubric_interference_probe 只读探针回归测试（2026-12-03 Safari 第九十五轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import joint_rubric_interference_probe as rif


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = rif.selfcheck()
    assert r["flag"] == "RIF_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = rif.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "verdict_copresent_stable", "verdict_copresent_drift",
        "operations_complete", "operations_incomplete",
        "consistency_disclosed", "consistency_undisclosed",
        "self_anchor_used", "anchor_external_only",
        "anchor_isolation_clean", "anchor_joint_contaminated",
        "consistency_transfers", "dataset_specific_fit",
        "reference_agreement_kept", "reference_agreement_lost",
    }
    assert want <= set(rif._A)
    for key in want:
        assert rif._A[key][0].startswith("RIF.")


@pytest.mark.parametrize("fn,args", [
    (rif.check_joint_isolation_stability, ("s", True, True)),
    (rif.check_consistency_disclosed, ("s", True, False)),
    (rif.check_self_anchor, ("s", True, False)),
    (rif.check_anchor_purity, ("s", True, True)),
    (rif.check_cross_dataset_transfer, ("s", True, False)),
    (rif.check_reference_agreement, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.rif_code != "RIF.INVALID_INPUT"
    assert v.rif_code not in rif._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (rif.check_operations_coverage, ("s", True, "maybe")),
    (rif.check_operations_coverage, ("s", True, "partial")),
    (rif.check_operations_coverage, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).rif_code == "RIF.INVALID_INPUT"


def test_operations_no_is_gap_not_invalid():
    assert rif.check_operations_coverage("s", True, "no").rif_code == "RIF.OPERATIONS_INCOMPLETE"
    assert rif.check_operations_coverage("s", True, "yes").rif_code == "RIF.OPERATIONS_COMPLETE"


def test_int_as_bool_rejected():
    assert rif.check_consistency_disclosed("s", 1, True).rif_code == "RIF.INVALID_INPUT"


def test_audit_boundary():
    r = rif.audit("s", multi_rubric_pass=True, verdict_drifts_with_copresent=True)
    assert r["ok"] is False
    assert "R1_copresent" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "RIF_SCORED"


def test_audit_clean():
    r = rif.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in rif.selfcheck()
    assert "all_passed" not in rif.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import joint_rubric_interference_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "RIF_PROBE_SCORED"
