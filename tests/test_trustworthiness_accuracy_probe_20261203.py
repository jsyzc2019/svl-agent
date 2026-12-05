"""trustworthiness_accuracy_probe 只读探针回归测试（2026-12-03 Safari 第五十八轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import trustworthiness_accuracy_probe as twa


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = twa.selfcheck()
    assert r["flag"] == "TWA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = twa.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "accuracy_as_trust", "trustworthiness_measured",
                "accuracy_equivalence_hides", "accuracy_equivalence_tested",
                "evidence_inapplicable", "evidence_integrity_checked", "unsafe_answer",
                "decision_safety_checked", "hard_failures_hidden", "hard_failures_tracked",
                "correct_wrong_basis", "basis_validated", "collapsed_single_score",
                "multi_dim_profile"):
        assert key in twa._A
        assert twa._A[key][0].startswith("TWA.")
        assert twa._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (twa.check_accuracy_vs_trust, (True, "no"), "TWA.ACCURACY_AS_TRUST"),
        (twa.check_accuracy_equivalence, (True, False), "TWA.ACCURACY_EQUIVALENCE_HIDES"),
        (twa.check_evidence_integrity, (True, False), "TWA.EVIDENCE_INAPPLICABLE"),
        (twa.check_decision_safety, (True, False), "TWA.UNSAFE_ANSWER"),
        (twa.check_hard_failures, (True, False), "TWA.HARD_FAILURES_HIDDEN"),
        (twa.check_basis_validity, (True, False), "TWA.CORRECT_WRONG_BASIS"),
        (twa.check_multi_dim, (True, True), "TWA.COLLAPSED_SINGLE_SCORE"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).tw_code == expect
    clean_cases = [
        (twa.check_accuracy_vs_trust, (True, "yes"), "TWA.TRUSTWORTHINESS_MEASURED"),
        (twa.check_accuracy_equivalence, (True, True), "TWA.ACCURACY_EQUIVALENCE_TESTED"),
        (twa.check_evidence_integrity, (True, True), "TWA.EVIDENCE_INTEGRITY_CHECKED"),
        (twa.check_decision_safety, (True, True), "TWA.DECISION_SAFETY_CHECKED"),
        (twa.check_hard_failures, (True, True), "TWA.HARD_FAILURES_TRACKED"),
        (twa.check_basis_validity, (True, True), "TWA.BASIS_VALIDATED"),
        (twa.check_multi_dim, (True, False), "TWA.MULTI_DIM_PROFILE"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).tw_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert twa.check_evidence_integrity("s", bad, True).tw_code == "TWA.INVALID_INPUT"
    assert twa.check_hard_failures("s", True, bad).tw_code == "TWA.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert twa.check_accuracy_vs_trust("s", True, bad).tw_code == "TWA.INVALID_INPUT"


def test_as_dict_boundary():
    d = twa.check_accuracy_vs_trust("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["tw_code"] == "TWA.TRUSTWORTHINESS_MEASURED"


def test_audit_clean_and_gap():
    clean = twa.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "TWA_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = twa.audit("gap", reports_answer_accuracy=True, trustworthiness_measured="no")
    assert gap["ok"] is False and "T1_accuracy_trust" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = twa.audit("bad", trustworthiness_measured="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["T1_accuracy_trust"]["tw_code"] == "TWA.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "trustworthiness_accuracy_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
