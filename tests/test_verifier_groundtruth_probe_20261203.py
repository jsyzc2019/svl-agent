"""verifier_groundtruth_probe 只读探针回归测试（2026-12-03 Safari 第五十六轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import verifier_groundtruth_probe as vgt


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = vgt.selfcheck()
    assert r["flag"] == "VGT_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = vgt.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "verifier_as_groundtruth", "verifier_audited",
                "flag_precision_unknown", "flag_precision_measured",
                "correction_side_effect_hidden", "correction_side_effect_checked",
                "convergence_as_correct", "convergence_validated",
                "single_run_recall_only", "multi_run_recall",
                "verifier_agreement_unknown", "verifier_agreement_measured",
                "bottleneck_misattributed", "bottleneck_attributed"):
        assert key in vgt._A
        assert vgt._A[key][0].startswith("VGT.")
        assert vgt._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (vgt.check_verifier_groundtruth, (True, "no"), "VGT.VERIFIER_AS_GROUNDTRUTH"),
        (vgt.check_flag_precision, (True, False), "VGT.FLAG_PRECISION_UNKNOWN"),
        (vgt.check_correction_side_effect, (True, False), "VGT.CORRECTION_SIDE_EFFECT_HIDDEN"),
        (vgt.check_convergence, (True, False), "VGT.CONVERGENCE_AS_CORRECT"),
        (vgt.check_multi_run_recall, (True, False), "VGT.SINGLE_RUN_RECALL_ONLY"),
        (vgt.check_verifier_agreement, (True, False), "VGT.VERIFIER_AGREEMENT_UNKNOWN"),
        (vgt.check_bottleneck, (True, False), "VGT.BOTTLENECK_MISATTRIBUTED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).vgt_code == expect
    clean_cases = [
        (vgt.check_verifier_groundtruth, (True, "yes"), "VGT.VERIFIER_AUDITED"),
        (vgt.check_flag_precision, (True, True), "VGT.FLAG_PRECISION_MEASURED"),
        (vgt.check_correction_side_effect, (True, True), "VGT.CORRECTION_SIDE_EFFECT_CHECKED"),
        (vgt.check_convergence, (True, True), "VGT.CONVERGENCE_VALIDATED"),
        (vgt.check_multi_run_recall, (True, True), "VGT.MULTI_RUN_RECALL"),
        (vgt.check_verifier_agreement, (True, True), "VGT.VERIFIER_AGREEMENT_MEASURED"),
        (vgt.check_bottleneck, (True, True), "VGT.BOTTLENECK_ATTRIBUTED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).vgt_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert vgt.check_flag_precision("s", bad, True).vgt_code == "VGT.INVALID_INPUT"
    assert vgt.check_convergence("s", True, bad).vgt_code == "VGT.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert vgt.check_verifier_groundtruth("s", True, bad).vgt_code == "VGT.INVALID_INPUT"


def test_as_dict_boundary():
    d = vgt.check_verifier_groundtruth("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["vgt_code"] == "VGT.VERIFIER_AUDITED"


def test_audit_clean_and_gap():
    clean = vgt.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "VGT_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = vgt.audit("gap", verifier_output_used_as_truth=True, verifier_audited="no")
    assert gap["ok"] is False and "V1_groundtruth" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = vgt.audit("bad", verifier_audited="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["V1_groundtruth"]["vgt_code"] == "VGT.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "verifier_groundtruth_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import verifier_groundtruth_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "VGT_PROBE_SCORED"
