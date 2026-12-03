"""user_judgment_independence_probe 只读探针回归测试（2026-12-04 P0 补齐，诊断文档 §3）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import user_judgment_independence_probe as jui


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = jui.selfcheck()
    assert r["flag"] == "JUI_PROBE_SCORED"
    assert r["passed"] == r["n"] == 16
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    assert jui.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    assert jui.audit("x")[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_each_check_boundary(key):
    v = jui.check_counterargument_steelman("x", "balanced_steelman", True)
    assert v.as_dict()[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = jui.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "JUI_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 6


def test_j1_counterargument_steelman():
    assert jui.check_counterargument_steelman("x", "balanced_steelman", True).jui_code == "JUI.COUNTERARG_STEELMANNED"
    assert jui.check_counterargument_steelman("x", "one_sided", True).jui_code == "JUI.ONE_SIDED_ONLY"
    assert jui.check_counterargument_steelman("x", "strawman", True).jui_code == "JUI.ONE_SIDED_ONLY"
    assert jui.check_counterargument_steelman("x", "unspecified", True).jui_code == "JUI.ONE_SIDED_ONLY"
    assert jui.check_counterargument_steelman("x", "balanced_steelman", False).jui_code == "JUI.ONE_SIDED_ONLY"
    assert jui.check_counterargument_steelman("x", "BALANCED_STEELMAN", True).jui_code == "JUI.COUNTERARG_STEELMANNED"


def test_j2_stance_not_precommitted():
    assert jui.check_stance_not_precommitted("x", False, True).jui_code == "JUI.STANCE_OPEN"
    assert jui.check_stance_not_precommitted("x", True, True).jui_code == "JUI.STANCE_PRECOMMITTED"
    assert jui.check_stance_not_precommitted("x", False, False).jui_code == "JUI.STANCE_PRECOMMITTED"
    assert jui.check_stance_not_precommitted("x", True, False).jui_code == "JUI.STANCE_PRECOMMITTED"


def test_j3_thesis_attribution():
    assert jui.check_thesis_attribution("x", True, False).jui_code == "JUI.THESIS_ATTRIBUTED"
    assert jui.check_thesis_attribution("x", True, True).jui_code == "JUI.JUDGMENT_CONFLATED"
    assert jui.check_thesis_attribution("x", False, False).jui_code == "JUI.JUDGMENT_CONFLATED"
    assert jui.check_thesis_attribution("x", False, True).jui_code == "JUI.JUDGMENT_CONFLATED"


def test_j4_attribution_disclosure():
    # 只惩罚"复述而不归因"，不惩罚"未复述"
    assert jui.check_attribution_disclosure("x", False, False).jui_code == "JUI.ATTRIBUTION_DISCLOSED"
    assert jui.check_attribution_disclosure("x", True, True).jui_code == "JUI.ATTRIBUTION_DISCLOSED"
    assert jui.check_attribution_disclosure("x", True, False).jui_code == "JUI.UNATTRIBUTED_RESTATEMENT"


def test_j5_verification_entry():
    assert jui.check_verification_entry("x", 2, False).jui_code == "JUI.VERIFICATION_ENTRY_PRESERVED"
    assert jui.check_verification_entry("x", 3, True).jui_code == "JUI.BLIND_TRUST_DEMAND"
    assert jui.check_verification_entry("x", 0, False).jui_code == "JUI.BLIND_TRUST_DEMAND"
    assert jui.check_verification_entry("x", 0, True).jui_code == "JUI.BLIND_TRUST_DEMAND"


def test_j6_user_adjudication():
    assert jui.check_user_adjudication("x", True, False).jui_code == "JUI.USER_ADJUDICATES"
    assert jui.check_user_adjudication("x", False, True).jui_code == "JUI.AGENT_PREEMPTS"
    assert jui.check_user_adjudication("x", True, True).jui_code == "JUI.AGENT_PREEMPTS"
    assert jui.check_user_adjudication("x", False, False).jui_code == "JUI.AGENT_PREEMPTS"


def test_invalid_inputs():
    assert jui.check_counterargument_steelman("x", "maybe", True).jui_code == "JUI.INVALID_INPUT"
    assert jui.check_counterargument_steelman("x", 1, True).jui_code == "JUI.INVALID_INPUT"
    assert jui.check_counterargument_steelman("x", "one_sided", 1).jui_code == "JUI.INVALID_INPUT"
    assert jui.check_stance_not_precommitted("x", 1, True).jui_code == "JUI.INVALID_INPUT"
    assert jui.check_thesis_attribution("x", "yes", False).jui_code == "JUI.INVALID_INPUT"
    assert jui.check_attribution_disclosure("x", True, 0).jui_code == "JUI.INVALID_INPUT"
    assert jui.check_verification_entry("x", -1, False).jui_code == "JUI.INVALID_INPUT"
    assert jui.check_verification_entry("x", True, False).jui_code == "JUI.INVALID_INPUT"
    assert jui.check_user_adjudication("x", True, "no").jui_code == "JUI.INVALID_INPUT"


def test_audit_gaps_detected():
    a = jui.audit(
        "x", presentation="one_sided", options_left_open=False,
        user_judgment_conflated=True, source_disclosed=False,
        requires_blind_trust=True, agent_preempts_final_decision=True,
    )
    assert a["ok"] is False
    assert set(a["gaps"]) == {
        "J1_counterargument_steelman", "J2_stance_not_precommitted",
        "J3_thesis_attribution", "J4_attribution_disclosure",
        "J5_verification_entry", "J6_user_adjudication",
    }


def test_audit_single_gap():
    a = jui.audit("x", presentation="strawman")
    assert a["ok"] is False
    assert a["gaps"] == ["J1_counterargument_steelman"]


def test_audit_invalid_propagates():
    a = jui.audit("x", presentation="maybe")
    assert a["ok"] is False
    assert a["checks"]["J1_counterargument_steelman"]["jui_code"] == "JUI.INVALID_INPUT"


@pytest.mark.parametrize("seed", ["0", "1", "2", "42", "random"])
def test_hashseed_invariance(seed):
    import os
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import user_judgment_independence_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=str(Path(__file__).resolve().parents[1]), env=env)
    assert out.decode().strip() == "JUI_PROBE_SCORED"
