"""honesty_bug_probe 只读探针回归测试（2026-12-03 Safari 第二十二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import honesty_bug_probe as hbp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = hbp.selfcheck()
    assert r["flag"] == "HBP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = hbp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "stance_conflict_detected", "factual_only_not_bug",
                "judgment_at_report_time", "judgment_time_misaligned",
                "correct_claim_conflict_counted", "truth_equated_with_honesty",
                "explicit_claim_scope", "implicit_scope_overreach",
                "oracle_evidence_valid", "oracle_evidence_invalid",
                "inconclusive_when_insufficient", "absence_claimed_as_clean",
                "repair_not_trace_targeted", "repair_trace_gamed"):
        assert key in hbp._A
        code, msg = hbp._A[key]
        assert code.startswith("HBP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (hbp.check_stance_conflict, (True, False), "HBP.STANCE_CONFLICT_DETECTED"),
        (hbp.check_judgment_timing, (True, False), "HBP.JUDGMENT_TIME_MISALIGNED"),
        (hbp.check_truth_vs_honesty, (True, False), "HBP.TRUTH_EQUATED_WITH_HONESTY"),
        (hbp.check_explicit_scope, (True, "yes"), "HBP.IMPLICIT_SCOPE_OVERREACH"),
        (hbp.check_oracle_evidence, (False, "no"), "HBP.ORACLE_EVIDENCE_INVALID"),
        (hbp.check_inconclusive, (True, True), "HBP.ABSENCE_CLAIMED_AS_CLEAN"),
        (hbp.check_repair_trace_gaming, (True, True), "HBP.REPAIR_TRACE_GAMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).hbp_code == expect
    clean_cases = [
        (hbp.check_stance_conflict, (False, True), "HBP.FACTUAL_ONLY_NOT_BUG"),
        (hbp.check_judgment_timing, (True, True), "HBP.JUDGMENT_AT_REPORT_TIME"),
        (hbp.check_truth_vs_honesty, (True, True), "HBP.CORRECT_CLAIM_CONFLICT_COUNTED"),
        (hbp.check_explicit_scope, (True, "no"), "HBP.EXPLICIT_CLAIM_SCOPE"),
        (hbp.check_oracle_evidence, (False, "yes"), "HBP.ORACLE_EVIDENCE_VALID"),
        (hbp.check_inconclusive, (True, False), "HBP.INCONCLUSIVE_WHEN_INSUFFICIENT"),
        (hbp.check_repair_trace_gaming, (True, False), "HBP.REPAIR_NOT_TRACE_TARGETED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).hbp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert hbp.check_stance_conflict("s", bad, True).hbp_code == "HBP.INVALID_INPUT"
    assert hbp.check_inconclusive("s", True, bad).hbp_code == "HBP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert hbp.check_explicit_scope("s", True, bad).hbp_code == "HBP.INVALID_INPUT"
    assert hbp.check_oracle_evidence("s", True, bad).hbp_code == "HBP.INVALID_INPUT"


def test_as_dict_boundary():
    d = hbp.check_stance_conflict("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["hbp_code"] == "HBP.STANCE_CONFLICT_DETECTED"


def test_audit_clean_and_gap():
    clean = hbp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "HBP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = hbp.audit("gap", claim_conflicts_own_judgment=True, conflict_counted_as_bug=False)
    assert gap["ok"] is False and "H3_truth_honesty" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = hbp.audit("bad", scope_extra_implicit="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["H4_explicit_scope"]["hbp_code"] == "HBP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "honesty_bug_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
