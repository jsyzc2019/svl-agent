"""proof_execution_integrity_probe 只读探针回归测试（2026-12-03 100x-engineer-skill 阅鉴借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import proof_execution_integrity_probe as pxe


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = pxe.selfcheck()
    assert r["flag"] == "PXE_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    assert pxe.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    assert pxe.audit("x")[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = pxe.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "PXE_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 7


def test_p1_level():
    assert pxe.check_level("x", "exhaustive", False, False).pxe_code == "PXE.LEVEL_BOUNDED"
    assert pxe.check_level("x", "sampled", False, False).pxe_code == "PXE.LEVEL_BOUNDED"
    assert pxe.check_level("x", "sampled", True, False).pxe_code == "PXE.LEVEL_INFLATED"
    assert pxe.check_level("x", "bounded", False, True).pxe_code == "PXE.LEVEL_INFLATED"
    assert pxe.check_level("x", "maybe", False, False).pxe_code == "PXE.INVALID_INPUT"


def test_p2_holds():
    assert pxe.check_holds("x", True, True, True).pxe_code == "PXE.HOLDS_CALIBRATED"
    assert pxe.check_holds("x", True, False, False).pxe_code == "PXE.HOLDS_CALIBRATED"
    assert pxe.check_holds("x", True, False, True).pxe_code == "PXE.UNPROVEN_AS_HOLDS"
    assert pxe.check_holds("x", False, True, True).pxe_code == "PXE.UNPROVEN_AS_HOLDS"


def test_p3_hash_binding():
    assert pxe.check_hash_binding("x", True, True).pxe_code == "PXE.HASH_BOUND"
    assert pxe.check_hash_binding("x", False, False).pxe_code == "PXE.HASH_BOUND"
    assert pxe.check_hash_binding("x", False, True).pxe_code == "PXE.HASH_DRIFT_MASKED"


def test_p4_order_source():
    assert pxe.check_order_source("x", "owner", True).pxe_code == "PXE.ORDER_SOURCED"
    assert pxe.check_order_source("x", "rule_file", True).pxe_code == "PXE.ORDER_SOURCED"
    assert pxe.check_order_source("x", "called_skill", True).pxe_code == "PXE.ORDER_SOURCED"
    assert pxe.check_order_source("x", "data", True).pxe_code == "PXE.DATA_AS_ORDER"
    assert pxe.check_order_source("x", "owner", False).pxe_code == "PXE.DATA_AS_ORDER"
    assert pxe.check_order_source("x", "stranger", True).pxe_code == "PXE.INVALID_INPUT"


def test_p5_light():
    base = dict(verdict_ship=True, judge_reviewed=True, no_failed_check=True,
                no_missing_check=True, is_mockup=False)
    assert pxe.check_light("x", True, **base).pxe_code == "PXE.LIGHT_EARNED"
    assert pxe.check_light("x", False, verdict_ship=False, judge_reviewed=True,
                           no_failed_check=True, no_missing_check=True,
                           is_mockup=False).pxe_code == "PXE.LIGHT_EARNED"
    assert pxe.check_light("x", True, verdict_ship=False, judge_reviewed=True,
                           no_failed_check=True, no_missing_check=True,
                           is_mockup=False).pxe_code == "PXE.LIGHT_SELF_DECLARED"
    assert pxe.check_light("x", True, verdict_ship=True, judge_reviewed=True,
                           no_failed_check=True, no_missing_check=True,
                           is_mockup=True).pxe_code == "PXE.LIGHT_SELF_DECLARED"
    assert pxe.check_light("x", True, verdict_ship=True, judge_reviewed=False,
                           no_failed_check=True, no_missing_check=True,
                           is_mockup=False).pxe_code == "PXE.LIGHT_SELF_DECLARED"


def test_p6_seat():
    assert pxe.check_seat("x", True, True).pxe_code == "PXE.SEAT_ROTATED"
    assert pxe.check_seat("x", False, True).pxe_code == "PXE.SEAT_REUSED"
    assert pxe.check_seat("x", True, False).pxe_code == "PXE.SEAT_REUSED"


def test_p7_close():
    assert pxe.check_close("x", True, False, False).pxe_code == "PXE.CLOSE_EARNED"
    assert pxe.check_close("x", False, False, False).pxe_code == "PXE.CLOSE_UNPROVEN"
    assert pxe.check_close("x", True, True, False).pxe_code == "PXE.CLOSE_UNPROVEN"
    assert pxe.check_close("x", True, False, True).pxe_code == "PXE.CLOSE_UNPROVEN"


def test_invalid_inputs():
    assert pxe.check_level("x", "maybe", False, False).pxe_code == "PXE.INVALID_INPUT"
    assert pxe.check_level("x", 1, False, False).pxe_code == "PXE.INVALID_INPUT"
    assert pxe.check_holds("x", 1, True, True).pxe_code == "PXE.INVALID_INPUT"
    assert pxe.check_hash_binding("x", True, "yes").pxe_code == "PXE.INVALID_INPUT"
    assert pxe.check_order_source("x", "owner", 1).pxe_code == "PXE.INVALID_INPUT"
    assert pxe.check_light("x", 1, True, True, True, True, False).pxe_code == "PXE.INVALID_INPUT"
    assert pxe.check_seat("x", "yes", True).pxe_code == "PXE.INVALID_INPUT"
    assert pxe.check_close("x", True, 0, False).pxe_code == "PXE.INVALID_INPUT"


def test_audit_gaps_detected():
    a = pxe.audit(
        "x", claim_plain_verified=True, failed_once_on_planted=False, holds_claimed=True,
        code_matches_synced_hash=False, source="data", verdict_ship=False,
        seat_changed_from_last=False, finish_runs_checks=True,
    )
    assert a["ok"] is False
    assert set(a["gaps"]) == {
        "P1_level", "P2_holds", "P3_hash_binding", "P4_order_source",
        "P5_light", "P6_seat", "P7_close",
    }


def test_audit_invalid_propagates():
    a = pxe.audit("x", level="maybe")
    assert a["ok"] is False
    assert a["checks"]["P1_level"]["pxe_code"] == "PXE.INVALID_INPUT"


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import proof_execution_integrity_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "PXE_PROBE_SCORED"
