"""judge_invariance_probe 只读探针回归测试（2026-12-03 Safari 第三十一轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import judge_invariance_probe as jip


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = jip.selfcheck()
    assert r["flag"] == "JIP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = jip.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "invariance_as_correctness", "invariance_scoped",
                "order_flip", "order_invariant", "fallback_oversold", "fallback_acknowledged",
                "similarity_as_quality", "similarity_scoped", "equal_alone", "equal_plus_reflection",
                "single_channel_checked", "channels_sequential_checked",
                "best_cell_reported", "all_cells_reported"):
        assert key in jip._A
        code, msg = jip._A[key]
        assert code.startswith("JIP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (jip.check_invariance_scope, (True, "yes"), "JIP.INVARIANCE_AS_CORRECTNESS"),
        (jip.check_order_invariance, (True, True), "JIP.ORDER_FLIP"),
        (jip.check_position_fallback, (True, True), "JIP.FALLBACK_OVERSOLD"),
        (jip.check_similarity_scope, (True, True), "JIP.SIMILARITY_AS_QUALITY"),
        (jip.check_equal_with_reflection, (True, False), "JIP.EQUAL_ALONE"),
        (jip.check_sequential_channels, (True, False), "JIP.SINGLE_CHANNEL_CHECKED"),
        (jip.check_all_cells_reported, (True, "yes"), "JIP.BEST_CELL_REPORTED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).jip_code == expect
    clean_cases = [
        (jip.check_invariance_scope, (True, "no"), "JIP.INVARIANCE_SCOPED"),
        (jip.check_order_invariance, (True, False), "JIP.ORDER_INVARIANT"),
        (jip.check_position_fallback, (True, False), "JIP.FALLBACK_ACKNOWLEDGED"),
        (jip.check_similarity_scope, (True, False), "JIP.SIMILARITY_SCOPED"),
        (jip.check_equal_with_reflection, (True, True), "JIP.EQUAL_PLUS_REFLECTION"),
        (jip.check_sequential_channels, (True, True), "JIP.CHANNELS_SEQUENTIAL_CHECKED"),
        (jip.check_all_cells_reported, (True, "no"), "JIP.ALL_CELLS_REPORTED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).jip_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert jip.check_order_invariance("s", bad, True).jip_code == "JIP.INVALID_INPUT"
    assert jip.check_similarity_scope("s", True, bad).jip_code == "JIP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert jip.check_invariance_scope("s", True, bad).jip_code == "JIP.INVALID_INPUT"
    assert jip.check_all_cells_reported("s", True, bad).jip_code == "JIP.INVALID_INPUT"


def test_as_dict_boundary():
    d = jip.check_order_invariance("s", True, True).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["jip_code"] == "JIP.ORDER_FLIP"


def test_audit_clean_and_gap():
    clean = jip.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "JIP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = jip.audit("gap", order_swapped=True, verdict_flipped=True)
    assert gap["ok"] is False and "J2_order" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = jip.audit("bad", claimed_as_correctness="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["J1_scope"]["jip_code"] == "JIP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "judge_invariance_probe.py").read_text()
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
        "import judge_invariance_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "JIP_PROBE_SCORED"
