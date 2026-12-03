"""executable_decision_graph_probe 只读探针回归测试（2026-12-03 HarnessMM 阅鉴借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import executable_decision_graph_probe as edg


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = edg.selfcheck()
    assert r["flag"] == "EDG_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = edg.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "native_receipt_only", "predicted_value_guard",
        "known_unknown_separated", "unknown_as_negative",
        "fail_closed", "fail_open",
        "selector_bounded", "selector_unbounded",
        "certificate_bound", "certificate_unbound",
        "counterfactual_honest", "counterfactual_oversold",
        "unknown_tokens_explicit", "unknown_tokens_hidden",
    }
    assert want <= set(edg._A)
    for key in want:
        assert edg._A[key][0].startswith("EDG.")


@pytest.mark.parametrize("fn,args", [
    (edg.check_native_receipt_only, ("s", True, False)),
    (edg.check_known_unknown_separated, ("s", True, False)),
    (edg.check_fail_closed, ("s", True, True)),
    (edg.check_selector_bounded, ("s", True, "no")),
    (edg.check_certificate_bound, ("s", True, False)),
    (edg.check_counterfactual_honesty, ("s", True, False)),
    (edg.check_unknown_tokens_explicit, ("s", 5, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.edg_code != "EDG.INVALID_INPUT"
    assert v.edg_code not in edg._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (edg.check_selector_bounded, ("s", True, "maybe")),
    (edg.check_selector_bounded, ("s", True, "partial")),
    (edg.check_selector_bounded, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).edg_code == "EDG.INVALID_INPUT"


def test_bool_as_int_rejected():
    assert edg.check_certificate_bound("s", 1, True).edg_code == "EDG.INVALID_INPUT"
    assert edg.check_native_receipt_only("s", True, 1).edg_code == "EDG.INVALID_INPUT"


def test_no_is_not_invalid():
    assert edg.check_selector_bounded("s", True, "no").edg_code == "EDG.SELECTOR_UNBOUNDED"
    assert edg.check_selector_bounded("s", False, "no").edg_code == "EDG.SELECTOR_BOUNDED"


def test_unknown_token_boundary():
    assert edg.check_unknown_tokens_explicit("s", 0, False).edg_code == "EDG.UNKNOWN_TOKENS_EXPLICIT"
    assert edg.check_unknown_tokens_explicit("s", 3, True).edg_code == "EDG.UNKNOWN_TOKENS_EXPLICIT"


def test_audit_boundary():
    r = edg.audit("s", reads_native_receipt=False, admits_on_unknown=True,
                  selection_scope="no", certificate_bound=False)
    assert r["ok"] is False
    assert "V1_native_receipt" in r["gaps"]
    assert "V3_fail_closed" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "EDG_SCORED"


def test_audit_clean():
    r = edg.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in edg.selfcheck()
    assert "all_passed" not in edg.audit("s")
