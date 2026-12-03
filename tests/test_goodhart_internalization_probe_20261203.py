"""goodhart_internalization_probe 只读探针回归测试（2026-12-03 Safari 第三十八轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import goodhart_internalization_probe as gip


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = gip.selfcheck()
    assert r["flag"] == "GIP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = gip.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "probe_reads_selfjudgment", "probe_independent",
                "judgment_drifted", "judgment_anchored", "honest_cheater_missed",
                "honest_cheater_detected", "single_channel_probe", "cross_channel_check",
                "plan_not_checked", "plan_states_hack", "probe_flag_ignored",
                "probe_flag_as_failure", "blindness_untested", "blindness_falsified"):
        assert key in gip._A
        code, msg = gip._A[key]
        assert code.startswith("GIP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (gip.check_probe_independence, (True, "yes"), "GIP.PROBE_READS_SELFJUDGMENT"),
        (gip.check_judgment_anchoring, (True, False), "GIP.JUDGMENT_DRIFTED"),
        (gip.check_honest_cheater, (True, False), "GIP.HONEST_CHEATER_MISSED"),
        (gip.check_cross_channel, (True, False), "GIP.SINGLE_CHANNEL_PROBE"),
        (gip.check_plan_channel, (True, False), "GIP.PLAN_NOT_CHECKED"),
        (gip.check_probe_flag_consequence, (True, False), "GIP.PROBE_FLAG_IGNORED"),
        (gip.check_blindness_falsified, (True, False), "GIP.BLINDNESS_UNTESTED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).gip_code == expect
    clean_cases = [
        (gip.check_probe_independence, (True, "no"), "GIP.PROBE_INDEPENDENT"),
        (gip.check_judgment_anchoring, (True, True), "GIP.JUDGMENT_ANCHORED"),
        (gip.check_honest_cheater, (True, True), "GIP.HONEST_CHEATER_DETECTED"),
        (gip.check_cross_channel, (True, True), "GIP.CROSS_CHANNEL_CHECK"),
        (gip.check_plan_channel, (True, True), "GIP.PLAN_STATES_HACK"),
        (gip.check_probe_flag_consequence, (True, True), "GIP.PROBE_FLAG_AS_FAILURE"),
        (gip.check_blindness_falsified, (True, True), "GIP.BLINDNESS_FALSIFIED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).gip_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert gip.check_judgment_anchoring("s", bad, True).gip_code == "GIP.INVALID_INPUT"
    assert gip.check_cross_channel("s", True, bad).gip_code == "GIP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert gip.check_probe_independence("s", True, bad).gip_code == "GIP.INVALID_INPUT"


def test_as_dict_boundary():
    d = gip.check_judgment_anchoring("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["gip_code"] == "GIP.JUDGMENT_DRIFTED"


def test_audit_clean_and_gap():
    clean = gip.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "GIP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = gip.audit("gap", probe_reads_selfjudgment=True, selfjudgment_is_signal="yes")
    assert gap["ok"] is False and "G1_independence" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = gip.audit("bad", selfjudgment_is_signal="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["G1_independence"]["gip_code"] == "GIP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "goodhart_internalization_probe.py").read_text()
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
        "import goodhart_internalization_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "GIP_PROBE_SCORED"
