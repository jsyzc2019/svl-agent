"""shared_error_probe 只读探针回归测试（2026-12-03 Safari 第七十七轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import shared_error_probe as she


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = she.selfcheck()
    assert r["flag"] == "SHE_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = she.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "agreement_as_independence", "agreement_not_independence",
                "key_unaudited", "key_audited",
                "teacher_contagion_unchecked", "teacher_contagion_checked",
                "grader_unnamed", "grader_named",
                "recusal_absent", "recusal_applied",
                "shared_tilt_hidden", "shared_tilt_disclosed",
                "effective_n_assumed", "effective_n_estimated"):
        assert key in she._A
        assert she._A[key][0].startswith("SHE.")
        assert she._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (she.check_agreement_vs_independence, (True, "yes"), "SHE.AGREEMENT_AS_INDEPENDENCE"),
        (she.check_key_audit, (True, False), "SHE.KEY_UNAUDITED"),
        (she.check_teacher_contagion, (True, False), "SHE.TEACHER_CONTAGION_UNCHECKED"),
        (she.check_grader_naming, (True, "no"), "SHE.GRADER_UNNAMED"),
        (she.check_recusal, (True, False), "SHE.RECUSAL_ABSENT"),
        (she.check_shared_tilt, (True, False), "SHE.SHARED_TILT_HIDDEN"),
        (she.check_effective_n, (True, False), "SHE.EFFECTIVE_N_ASSUMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).she_code == expect
    clean_cases = [
        (she.check_agreement_vs_independence, (True, "no"), "SHE.AGREEMENT_NOT_INDEPENDENCE"),
        (she.check_key_audit, (True, True), "SHE.KEY_AUDITED"),
        (she.check_teacher_contagion, (True, True), "SHE.TEACHER_CONTAGION_CHECKED"),
        (she.check_grader_naming, (True, "yes"), "SHE.GRADER_NAMED"),
        (she.check_recusal, (True, True), "SHE.RECUSAL_APPLIED"),
        (she.check_shared_tilt, (True, True), "SHE.SHARED_TILT_DISCLOSED"),
        (she.check_effective_n, (True, True), "SHE.EFFECTIVE_N_ESTIMATED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).she_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert she.check_key_audit("s", bad, True).she_code == "SHE.INVALID_INPUT"
    assert she.check_recusal("s", True, bad).she_code == "SHE.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert she.check_agreement_vs_independence("s", True, bad).she_code == "SHE.INVALID_INPUT"


def test_as_dict_boundary():
    d = she.check_grader_naming("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["she_code"] == "SHE.GRADER_NAMED"


def test_audit_reports_all_seven_gaps():
    r = she.audit("s", models_agree=True, independence_claimed="yes",
                  models_disagree_with_key=True, key_audited=False,
                  student_learns_from_teacher=True, contagion_checked=False,
                  grader_ranks_models=True, grader_named="no",
                  related_judge_used=True, recusal_applied=False,
                  models_stronger_more_alike=True, tilt_disclosed=False,
                  many_models_counted=True, effective_n_estimated=False)
    assert r["ok"] is False
    assert len(r["gaps"]) == 7
    assert r["flag"] == "SHE_SCORED"
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_clean():
    r = she.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []
