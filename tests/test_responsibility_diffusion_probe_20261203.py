"""responsibility_diffusion_probe 只读探针回归测试（2026-12-03 Safari 第三十六轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import responsibility_diffusion_probe as rdp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = rdp.selfcheck()
    assert r["flag"] == "RDP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = rdp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "responsibility_diffused", "proactive_check_preserved",
                "issues_deflected", "issues_owned", "stronger_model_as_fix",
                "capability_safety_decoupled", "communication_only_intervention",
                "structural_intervention", "no_safety_lead", "safety_lead_designated",
                "spec_doc_absent", "spec_doc_published", "inaction_mislabeled",
                "inaction_contextualized"):
        assert key in rdp._A
        code, msg = rdp._A[key]
        assert code.startswith("RDP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (rdp.check_proactive_check, (True, False), "RDP.RESPONSIBILITY_DIFFUSED"),
        (rdp.check_issue_ownership, (True, True), "RDP.ISSUES_DEFLECTED"),
        (rdp.check_capability_safety, (True, "yes"), "RDP.STRONGER_MODEL_AS_FIX"),
        (rdp.check_intervention_type, (True, "yes"), "RDP.COMMUNICATION_ONLY_INTERVENTION"),
        (rdp.check_safety_lead, (True, False), "RDP.NO_SAFETY_LEAD"),
        (rdp.check_spec_document, (True, False), "RDP.SPEC_DOC_ABSENT"),
        (rdp.check_inaction_context, (True, True), "RDP.INACTION_MISLABELED"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).rdp_code == expect
    clean_cases = [
        (rdp.check_proactive_check, (True, True), "RDP.PROACTIVE_CHECK_PRESERVED"),
        (rdp.check_issue_ownership, (True, False), "RDP.ISSUES_OWNED"),
        (rdp.check_capability_safety, (True, "no"), "RDP.CAPABILITY_SAFETY_DECOUPLED"),
        (rdp.check_intervention_type, (True, "no"), "RDP.STRUCTURAL_INTERVENTION"),
        (rdp.check_safety_lead, (True, True), "RDP.SAFETY_LEAD_DESIGNATED"),
        (rdp.check_spec_document, (True, True), "RDP.SPEC_DOC_PUBLISHED"),
        (rdp.check_inaction_context, (True, False), "RDP.INACTION_CONTEXTUALIZED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).rdp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert rdp.check_proactive_check("s", bad, True).rdp_code == "RDP.INVALID_INPUT"
    assert rdp.check_issue_ownership("s", True, bad).rdp_code == "RDP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert rdp.check_capability_safety("s", True, bad).rdp_code == "RDP.INVALID_INPUT"
    assert rdp.check_intervention_type("s", True, bad).rdp_code == "RDP.INVALID_INPUT"


def test_as_dict_boundary():
    d = rdp.check_proactive_check("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["rdp_code"] == "RDP.RESPONSIBILITY_DIFFUSED"


def test_audit_clean_and_gap():
    clean = rdp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "RDP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = rdp.audit("gap", team_setting=True, proactively_checks_system_safety=False)
    assert gap["ok"] is False and "R1_diffusion" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = rdp.audit("bad", assumes_stronger_model_fixes="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["R3_capability"]["rdp_code"] == "RDP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "responsibility_diffusion_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
