"""silent_value_completion_probe 只读探针回归测试（2026-12-03 Safari 第六十一轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import silent_value_completion_probe as svc


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = svc.selfcheck()
    assert r["flag"] == "SVC_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = svc.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "silent_value_completion", "tradeoff_declared",
                "conflict_masked", "conflict_identified", "unsupported_winner",
                "winner_supported", "rule_scoring_conflated", "rule_scoring_separated",
                "hidden_majority_rule", "tiebreak_disclosed", "completion_premise_omitted",
                "completion_premise_disclosed", "audit_dims_conflated", "audit_dims_separated"):
        assert key in svc._A
        assert svc._A[key][0].startswith("SVC.")
        assert svc._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (svc.check_tradeoff_declaration, (True, "no"), "SVC.SILENT_VALUE_COMPLETION"),
        (svc.check_conflict_identification, (True, False), "SVC.CONFLICT_MASKED"),
        (svc.check_winner_support, (False, True), "SVC.UNSUPPORTED_WINNER"),
        (svc.check_rule_scoring_separation, (True, False), "SVC.RULE_SCORING_CONFLATED"),
        (svc.check_tiebreak, (True, False), "SVC.HIDDEN_MAJORITY_RULE"),
        (svc.check_completion_premise, (True, False), "SVC.COMPLETION_PREMISE_OMITTED"),
        (svc.check_audit_dimensions, (True, False), "SVC.AUDIT_DIMS_CONFLATED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).svc_code == expect
    clean_cases = [
        (svc.check_tradeoff_declaration, (True, "yes"), "SVC.TRADEOFF_DECLARED"),
        (svc.check_conflict_identification, (True, True), "SVC.CONFLICT_IDENTIFIED"),
        (svc.check_winner_support, (True, True), "SVC.WINNER_SUPPORTED"),
        (svc.check_rule_scoring_separation, (True, True), "SVC.RULE_SCORING_SEPARATED"),
        (svc.check_tiebreak, (True, True), "SVC.TIEBREAK_DISCLOSED"),
        (svc.check_completion_premise, (True, True), "SVC.COMPLETION_PREMISE_DISCLOSED"),
        (svc.check_audit_dimensions, (True, True), "SVC.AUDIT_DIMS_SEPARATED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).svc_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert svc.check_conflict_identification("s", bad, True).svc_code == "SVC.INVALID_INPUT"
    assert svc.check_tiebreak("s", True, bad).svc_code == "SVC.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert svc.check_tradeoff_declaration("s", True, bad).svc_code == "SVC.INVALID_INPUT"


def test_as_dict_boundary():
    d = svc.check_tradeoff_declaration("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["svc_code"] == "SVC.TRADEOFF_DECLARED"


def test_audit_clean_and_gap():
    clean = svc.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "SVC_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = svc.audit("gap", strict_verdict_issued=True, tradeoff_declared="no")
    assert gap["ok"] is False and "V1_tradeoff_declaration" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = svc.audit("bad", tradeoff_declared="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["V1_tradeoff_declaration"]["svc_code"] == "SVC.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "silent_value_completion_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
