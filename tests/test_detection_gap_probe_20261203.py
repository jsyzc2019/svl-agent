"""detection_gap_probe 只读探针回归测试（2026-12-03 Safari 第十八轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import detection_gap_probe as dgp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = dgp.selfcheck()
    assert r["flag"] == "DGP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = dgp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "detection_gap", "checks_detect", "score_only_improved",
                "checks_rewarded", "relations_ignored", "relations_examined",
                "callback_purpose_unknown", "callback_purpose_known",
                "failures_unaddressed", "failures_detectable_repairable",
                "repair_behind_blind_checks", "detection_before_repair",
                "score_only_eval", "evaluates_self_notice"):
        assert key in dgp._A
        code, msg = dgp._A[key]
        assert code.startswith("DGP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (dgp.check_detection_gap, (True, False), "DGP.DETECTION_GAP"),
        (dgp.check_checks_rewarded, (True, False), "DGP.SCORE_ONLY_IMPROVED"),
        (dgp.check_relations_examined, (True, False), "DGP.RELATIONS_IGNORED"),
        (dgp.check_callback_purpose, (True, False), "DGP.CALLBACK_PURPOSE_UNKNOWN"),
        (dgp.check_failures_addressable, (True, False), "DGP.FAILURES_UNADDRESSED"),
        (dgp.check_detection_before_repair, (False, "yes"), "DGP.REPAIR_BEHIND_BLIND_CHECKS"),
        (dgp.check_evaluates_self_notice, (True, "no"), "DGP.SCORE_ONLY_EVAL"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).dgp_code == expect
    clean_cases = [
        (dgp.check_detection_gap, (True, True), "DGP.CHECKS_DETECT"),
        (dgp.check_checks_rewarded, (True, True), "DGP.CHECKS_REWARDED"),
        (dgp.check_relations_examined, (True, True), "DGP.RELATIONS_EXAMINED"),
        (dgp.check_callback_purpose, (True, True), "DGP.CALLBACK_PURPOSE_KNOWN"),
        (dgp.check_failures_addressable, (True, True), "DGP.FAILURES_DETECTABLE_REPAIRABLE"),
        (dgp.check_detection_before_repair, (True, "no"), "DGP.DETECTION_BEFORE_REPAIR"),
        (dgp.check_evaluates_self_notice, (True, "yes"), "DGP.EVALUATES_SELF_NOTICE"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).dgp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert dgp.check_detection_gap("s", bad, True).dgp_code == "DGP.INVALID_INPUT"
    assert dgp.check_checks_rewarded("s", True, bad).dgp_code == "DGP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert dgp.check_evaluates_self_notice("s", True, bad).dgp_code == "DGP.INVALID_INPUT"
    assert dgp.check_detection_before_repair("s", True, bad).dgp_code == "DGP.INVALID_INPUT"


def test_as_dict_boundary():
    d = dgp.check_detection_gap("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["dgp_code"] == "DGP.DETECTION_GAP"


def test_audit_clean_and_gap():
    clean = dgp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "DGP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = dgp.audit("gap", high_task_score=True, own_checks_detect_failures=False)
    assert gap["ok"] is False and "D1_detection_gap" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = dgp.audit("bad", self_failure_notice_measured="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["D7_eval_self_notice"]["dgp_code"] == "DGP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "detection_gap_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
