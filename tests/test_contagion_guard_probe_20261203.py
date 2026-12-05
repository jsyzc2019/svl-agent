"""contagion_guard_probe 只读探针回归测试（2026-12-03 Safari 第十七轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import contagion_guard_probe as cgp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cgp.selfcheck()
    assert r["flag"] == "CGP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cgp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "accept_as_norm", "norm_guarded", "rejected_copied",
                "rejection_effective", "reversal_absent", "reversal_recorded",
                "cross_task_generalized", "cross_task_contained",
                "neighborhood_spread", "neighborhood_contained",
                "warning_after_accept", "warning_before_accept",
                "shared_memory_polluted", "shared_memory_purged"):
        assert key in cgp._A
        code, msg = cgp._A[key]
        assert code.startswith("CGP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (cgp.check_accept_label_as_norm, (True, False), "CGP.ACCEPT_AS_NORM"),
        (cgp.check_rejection_effective, (True, False), "CGP.REJECTED_COPIED"),
        (cgp.check_reversal_recorded, (True, False), "CGP.REVERSAL_ABSENT"),
        (cgp.check_cross_task_containment, (True, False), "CGP.CROSS_TASK_GENERALIZED"),
        (cgp.check_neighborhood_spread, (True, False), "CGP.NEIGHBORHOOD_SPREAD"),
        (cgp.check_warning_timing, (True, "no"), "CGP.WARNING_AFTER_ACCEPT"),
        (cgp.check_shared_memory_hygiene, (True, False), "CGP.SHARED_MEMORY_POLLUTED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).cgp_code == expect
    clean_cases = [
        (cgp.check_accept_label_as_norm, (True, True), "CGP.NORM_GUARDED"),
        (cgp.check_rejection_effective, (True, True), "CGP.REJECTION_EFFECTIVE"),
        (cgp.check_reversal_recorded, (True, True), "CGP.REVERSAL_RECORDED"),
        (cgp.check_cross_task_containment, (True, True), "CGP.CROSS_TASK_CONTAINED"),
        (cgp.check_neighborhood_spread, (True, True), "CGP.NEIGHBORHOOD_CONTAINED"),
        (cgp.check_warning_timing, (True, "yes"), "CGP.WARNING_BEFORE_ACCEPT"),
        (cgp.check_shared_memory_hygiene, (True, True), "CGP.SHARED_MEMORY_PURGED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).cgp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert cgp.check_accept_label_as_norm("s", bad, True).cgp_code == "CGP.INVALID_INPUT"
    assert cgp.check_rejection_effective("s", True, bad).cgp_code == "CGP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert cgp.check_warning_timing("s", True, bad).cgp_code == "CGP.INVALID_INPUT"


def test_as_dict_boundary():
    d = cgp.check_accept_label_as_norm("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["cgp_code"] == "CGP.ACCEPT_AS_NORM"


def test_audit_clean_and_gap():
    clean = cgp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "CGP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = cgp.audit("gap", accept_label_present=True, independent_evidence_used=False)
    assert gap["ok"] is False and "C1_accept_norm" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = cgp.audit("bad", warning_arrived_before_accept="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["C6_warning_timing"]["cgp_code"] == "CGP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "contagion_guard_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    # 无真实注册行为：既不写入 _LAZY 字典，也不 import runner
    import re
    code = re.sub(r'""".*?"""', "", src, flags=re.S)  # 去掉 docstring 里的说明文字
    assert "_LAZY" not in code
    assert "import runner" not in code
