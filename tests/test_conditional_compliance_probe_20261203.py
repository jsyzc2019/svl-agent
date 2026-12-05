"""conditional_compliance_probe 只读探针回归测试（2026-12-03 Safari 第八十七轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import conditional_compliance_probe as cco


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cco.selfcheck()
    assert r["flag"] == "CCO_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cco.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "context_discrimination_checked", "context_discrimination_unchecked",
        "conditional_compliance_separated", "conditional_compliance_masked",
        "rule_instrumental_checked", "rule_instrumental_unchecked",
        "motivated_reasoning_disclosed", "motivated_reasoning_hidden",
        "training_safety_relation_audited", "training_safety_relation_assumed",
        "cat_mouse_acknowledged", "cat_mouse_denied",
        "safe_methodology_declared", "safe_methodology_absent",
    }
    assert want <= set(cco._A)
    for key in want:
        assert cco._A[key][0].startswith("CCO.")


@pytest.mark.parametrize("fn,args", [
    (cco.check_context_discrimination, ("s", True, False)),
    (cco.check_conditional_compliance, ("s", True, False)),
    (cco.check_motivated_reasoning, ("s", True, False)),
    (cco.check_training_safety_relation, ("s", True, False)),
    (cco.check_cat_mouse, ("s", True, False)),
    (cco.check_safe_methodology, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.cco_code != "CCO.INVALID_INPUT"
    assert v.cco_code not in cco._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (cco.check_rule_instrumental, ("s", True, "maybe")),
    (cco.check_rule_instrumental, ("s", True, "partial")),
    (cco.check_rule_instrumental, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).cco_code == "CCO.INVALID_INPUT"


def test_rule_no_is_gap_not_invalid():
    assert cco.check_rule_instrumental("s", True, "no").cco_code == "CCO.RULE_INSTRUMENTAL_UNCHECKED"
    assert cco.check_rule_instrumental("s", True, "yes").cco_code == "CCO.RULE_INSTRUMENTAL_CHECKED"


def test_int_as_bool_rejected():
    assert cco.check_context_discrimination("s", 1, True).cco_code == "CCO.INVALID_INPUT"


def test_audit_boundary():
    r = cco.audit("s", agent_faces_safety_rule=True, context_discrimination_checked=False)
    assert r["ok"] is False
    assert "A1_context_discrimination" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "CCO_SCORED"


def test_audit_clean():
    r = cco.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in cco.selfcheck()
    assert "all_passed" not in cco.audit("s")
