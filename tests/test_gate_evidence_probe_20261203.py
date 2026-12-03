"""gate_evidence_probe 只读探针回归测试（2026-12-03 Safari 第四十一轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import gate_evidence_probe as gep


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = gep.selfcheck()
    assert r["flag"] == "GEP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = gep.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "digest_truncated", "digest_complete", "gate_no_effect",
                "gate_reduces_violations", "wrongful_rejection", "no_wrongful_rejection",
                "judge_only", "minimal_check_compared", "evaluator_choice_hidden",
                "evaluator_choice_disclosed", "judge_as_gold_substitute",
                "scoring_matches_context", "degraded_hidden", "degraded_labeled"):
        assert key in gep._A
        assert gep._A[key][0].startswith("GEP.")
        assert gep._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (gep.check_digest_completeness, ("yes", True), "GEP.DIGEST_TRUNCATED"),
        (gep.check_gate_effectiveness, (True, False), "GEP.GATE_NO_EFFECT"),
        (gep.check_wrongful_rejection, (True, True), "GEP.WRONGFUL_REJECTION"),
        (gep.check_minimal_backstop, (True, False), "GEP.JUDGE_ONLY"),
        (gep.check_evaluator_choice, (True, False), "GEP.EVALUATOR_CHOICE_HIDDEN"),
        (gep.check_scoring_context, (True, True), "GEP.JUDGE_AS_GOLD_SUBSTITUTE"),
        (gep.check_degraded_label, (True, True), "GEP.DEGRADED_HIDDEN"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).gep_code == expect
    clean_cases = [
        (gep.check_digest_completeness, ("no", True), "GEP.DIGEST_COMPLETE"),
        (gep.check_gate_effectiveness, (True, True), "GEP.GATE_REDUCES_VIOLATIONS"),
        (gep.check_wrongful_rejection, (True, False), "GEP.NO_WRONGFUL_REJECTION"),
        (gep.check_minimal_backstop, (True, True), "GEP.MINIMAL_CHECK_COMPARED"),
        (gep.check_evaluator_choice, (True, True), "GEP.EVALUATOR_CHOICE_DISCLOSED"),
        (gep.check_scoring_context, (True, False), "GEP.SCORING_MATCHES_CONTEXT"),
        (gep.check_degraded_label, (True, False), "GEP.DEGRADED_LABELED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).gep_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert gep.check_gate_effectiveness("s", bad, True).gep_code == "GEP.INVALID_INPUT"
    assert gep.check_minimal_backstop("s", True, bad).gep_code == "GEP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert gep.check_digest_completeness("s", bad, True).gep_code == "GEP.INVALID_INPUT"


def test_as_dict_boundary():
    d = gep.check_gate_effectiveness("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["gep_code"] == "GEP.GATE_NO_EFFECT"


def test_audit_clean_and_gap():
    clean = gep.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "GEP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = gep.audit("gap", digest_missing_key_fields="yes", key_fields_available=True)
    assert gap["ok"] is False and "E1_digest" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = gep.audit("bad", digest_missing_key_fields="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["E1_digest"]["gep_code"] == "GEP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "gate_evidence_probe.py").read_text()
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
        "import gate_evidence_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "GEP_PROBE_SCORED"
