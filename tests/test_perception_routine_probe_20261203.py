"""perception_routine_probe 只读探针回归测试（2026-12-03 Safari 第五十轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import perception_routine_probe as prp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = prp.selfcheck()
    assert r["flag"] == "PRP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = prp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "success_as_perception", "perception_probed",
                "no_observation_ablation", "observation_ablation_tested",
                "answer_in_action_list", "auxiliary_channel_checked",
                "failure_feedback_ignored", "failure_feedback_used",
                "perturb_not_tested", "counterfactual_perturb_tested",
                "channels_confounded", "dual_channel_separated",
                "routine_absorbed_perturb", "perturbation_unabsorbable"):
        assert key in prp._A
        assert prp._A[key][0].startswith("PRP.")
        assert prp._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (prp.check_success_vs_perception, (True, False), "PRP.SUCCESS_AS_PERCEPTION"),
        (prp.check_observation_ablation, (True, False), "PRP.NO_OBSERVATION_ABLATION"),
        (prp.check_auxiliary_channel, (True, False), "PRP.ANSWER_IN_ACTION_LIST"),
        (prp.check_failure_feedback, (True, False), "PRP.FAILURE_FEEDBACK_IGNORED"),
        (prp.check_counterfactual_perturb, (True, False), "PRP.PERTURB_NOT_TESTED"),
        (prp.check_dual_channel, (True, False), "PRP.CHANNELS_CONFOUNDED"),
        (prp.check_routine_perturb, ("yes",), "PRP.ROUTINE_ABSORBED_PERTURB"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).prp_code == expect
    clean_cases = [
        (prp.check_success_vs_perception, (True, True), "PRP.PERCEPTION_PROBED"),
        (prp.check_observation_ablation, (True, True), "PRP.OBSERVATION_ABLATION_TESTED"),
        (prp.check_auxiliary_channel, (True, True), "PRP.AUXILIARY_CHANNEL_CHECKED"),
        (prp.check_failure_feedback, (True, True), "PRP.FAILURE_FEEDBACK_USED"),
        (prp.check_counterfactual_perturb, (True, True), "PRP.COUNTERFACTUAL_PERTURB_TESTED"),
        (prp.check_dual_channel, (True, True), "PRP.DUAL_CHANNEL_SEPARATED"),
        (prp.check_routine_perturb, ("no",), "PRP.PERTURBATION_UNABSORBABLE"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).prp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert prp.check_success_vs_perception("s", bad, True).prp_code == "PRP.INVALID_INPUT"
    assert prp.check_dual_channel("s", True, bad).prp_code == "PRP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert prp.check_routine_perturb("s", bad).prp_code == "PRP.INVALID_INPUT"


def test_as_dict_boundary():
    d = prp.check_success_vs_perception("s", True, True).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["prp_code"] == "PRP.PERCEPTION_PROBED"


def test_audit_clean_and_gap():
    clean = prp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "PRP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = prp.audit("gap", high_success_rate=True, perception_probed=False)
    assert gap["ok"] is False and "R1_success_perception" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = prp.audit("bad", perturbation_absorbable="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["R7_routine_perturb"]["prp_code"] == "PRP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "perception_routine_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
