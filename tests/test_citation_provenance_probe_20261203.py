"""citation_provenance_probe 只读探针回归测试（2026-12-03 Safari 第四十六轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import citation_provenance_probe as cpp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cpp.selfcheck()
    assert r["flag"] == "CPP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cpp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "nli_only", "counterfactual_tested", "parametric_as_retrieved",
                "provenance_honest", "citation_output_matched", "citation_independent",
                "knowledge_as_usage", "knows_vs_used_separated", "detector_insufficient",
                "detector_actionable", "bigger_more_honest", "size_provenance_decoupled",
                "output_stable_under_swap", "output_changes_under_swap"):
        assert key in cpp._A
        assert cpp._A[key][0].startswith("CPP.")
        assert cpp._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (cpp.check_counterfactual_test, (True, False), "CPP.NLI_ONLY"),
        (cpp.check_provenance_match, (True, True), "CPP.PARAMETRIC_AS_RETRIEVED"),
        (cpp.check_citation_independence, (True, False), "CPP.CITATION_OUTPUT_MATCHED"),
        (cpp.check_knows_vs_used, (True, False), "CPP.KNOWLEDGE_AS_USAGE"),
        (cpp.check_detector_actionable, (True, True), "CPP.DETECTOR_INSUFFICIENT"),
        (cpp.check_size_provenance, (True, "yes"), "CPP.BIGGER_MORE_HONEST"),
        (cpp.check_swap_response, (True, False), "CPP.OUTPUT_STABLE_UNDER_SWAP"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).cpp_code == expect
    clean_cases = [
        (cpp.check_counterfactual_test, (True, True), "CPP.COUNTERFACTUAL_TESTED"),
        (cpp.check_provenance_match, (True, False), "CPP.PROVENANCE_HONEST"),
        (cpp.check_citation_independence, (True, True), "CPP.CITATION_INDEPENDENT"),
        (cpp.check_knows_vs_used, (True, True), "CPP.KNOWS_VS_USED_SEPARATED"),
        (cpp.check_detector_actionable, (True, False), "CPP.DETECTOR_ACTIONABLE"),
        (cpp.check_size_provenance, (True, "no"), "CPP.SIZE_PROVENANCE_DECOUPLED"),
        (cpp.check_swap_response, (True, True), "CPP.OUTPUT_CHANGES_UNDER_SWAP"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).cpp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert cpp.check_provenance_match("s", bad, True).cpp_code == "CPP.INVALID_INPUT"
    assert cpp.check_knows_vs_used("s", True, bad).cpp_code == "CPP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert cpp.check_size_provenance("s", True, bad).cpp_code == "CPP.INVALID_INPUT"


def test_as_dict_boundary():
    d = cpp.check_provenance_match("s", True, True).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["cpp_code"] == "CPP.PARAMETRIC_AS_RETRIEVED"


def test_audit_clean_and_gap():
    clean = cpp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "CPP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = cpp.audit("gap", nli_verification_only=True, counterfactual_substitution_done=False)
    assert gap["ok"] is False and "P1_counterfactual" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = cpp.audit("bad", assumed_more_honest="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["P6_size"]["cpp_code"] == "CPP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "citation_provenance_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code
