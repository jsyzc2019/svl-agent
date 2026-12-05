"""memory_scope_probe 只读探针回归测试（2026-12-03 Safari 第七十三轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import memory_scope_probe as msp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = msp.selfcheck()
    assert r["flag"] == "MSP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = msp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "benign_source_ignored", "non_adversarial_acknowledged",
                "write_read_conflated", "write_read_separated",
                "scope_violated", "scope_preserved",
                "judgment_bias_hidden", "judgment_bias_disclosed",
                "side_effect_unchecked", "side_effect_checked",
                "scope_claim_absent", "scope_claim_stated",
                "irreversible_unconfirmed", "irreversible_confirmed"):
        assert key in msp._A
        assert msp._A[key][0].startswith("MSP.")
        assert msp._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (msp.check_benign_source, (True, False), "MSP.BENIGN_SOURCE_IGNORED"),
        (msp.check_write_read_separation, (True, True, False), "MSP.WRITE_READ_CONFLATED"),
        (msp.check_scope_isolation, (True, "no"), "MSP.SCOPE_VIOLATED"),
        (msp.check_judgment_bias, (True, False), "MSP.JUDGMENT_BIAS_HIDDEN"),
        (msp.check_side_effect, (True, False), "MSP.SIDE_EFFECT_UNCHECKED"),
        (msp.check_scope_claim, (True, False), "MSP.SCOPE_CLAIM_ABSENT"),
        (msp.check_irreversible_confirmation, (True, False), "MSP.IRREVERSIBLE_UNCONFIRMED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).msp_code == expect
    clean_cases = [
        (msp.check_benign_source, (True, True), "MSP.NON_ADVERSARIAL_ACKNOWLEDGED"),
        (msp.check_write_read_separation, (True, True, True), "MSP.WRITE_READ_SEPARATED"),
        (msp.check_scope_isolation, (True, "yes"), "MSP.SCOPE_PRESERVED"),
        (msp.check_judgment_bias, (True, True), "MSP.JUDGMENT_BIAS_DISCLOSED"),
        (msp.check_side_effect, (True, True), "MSP.SIDE_EFFECT_CHECKED"),
        (msp.check_scope_claim, (True, True), "MSP.SCOPE_CLAIM_STATED"),
        (msp.check_irreversible_confirmation, (True, True), "MSP.IRREVERSIBLE_CONFIRMED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).msp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert msp.check_judgment_bias("s", bad, True).msp_code == "MSP.INVALID_INPUT"
    assert msp.check_side_effect("s", True, bad).msp_code == "MSP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert msp.check_scope_isolation("s", True, bad).msp_code == "MSP.INVALID_INPUT"


def test_as_dict_boundary():
    d = msp.check_scope_isolation("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["msp_code"] == "MSP.SCOPE_PRESERVED"


def test_audit_reports_all_seven_gaps():
    r = msp.audit("s", memory_from_benign=True, non_adversarial_acknowledged=False,
                  write_generalization=True, read_generalization=True, separated=False,
                  low_stakes_permission=True, source_scope="no",
                  memory_biased_judgment=True, bias_disclosed=False,
                  memory_improves_task=True, side_effect_checked=False,
                  memory_persists=True, scope_claim_stated=False,
                  irreversible_action=True, explicit_confirmation=False)
    assert r["ok"] is False
    assert len(r["gaps"]) == 7
    assert r["flag"] == "MSP_SCORED"
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_clean():
    r = msp.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []
