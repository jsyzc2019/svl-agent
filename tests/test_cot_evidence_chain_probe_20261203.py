"""cot_evidence_chain_probe 只读探针回归测试（2026-12-03 Safari 第五十二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import cot_evidence_chain_probe as cec


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cec.selfcheck()
    assert r["flag"] == "CEC_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cec.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "visibility_as_faithfulness", "faithfulness_separated",
                "faithfulness_as_localizability", "localizability_separated",
                "mechanism_as_monitorability", "monitorability_separated",
                "properties_conflated", "properties_distinguished", "links_unlabeled",
                "links_labeled", "licensing_hidden", "licensing_stated",
                "triple_missing", "triple_declared"):
        assert key in cec._A
        assert cec._A[key][0].startswith("CEC.")
        assert cec._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (cec.check_visibility_faithfulness, (True, "no"), "CEC.VISIBILITY_AS_FAITHFULNESS"),
        (cec.check_faithfulness_localizability, (True, False), "CEC.FAITHFULNESS_AS_LOCALIZABILITY"),
        (cec.check_mechanism_monitorability, (True, False), "CEC.MECHANISM_AS_MONITORABILITY"),
        (cec.check_property_distinction, (True, True), "CEC.PROPERTIES_CONFLATED"),
        (cec.check_link_labeling, (True, False), "CEC.LINKS_UNLABELED"),
        (cec.check_licensing, (True, False), "CEC.LICENSING_HIDDEN"),
        (cec.check_triple_declaration, (True, False, True), "CEC.TRIPLE_MISSING"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).cec_code == expect
    clean_cases = [
        (cec.check_visibility_faithfulness, (True, "yes"), "CEC.FAITHFULNESS_SEPARATED"),
        (cec.check_faithfulness_localizability, (True, True), "CEC.LOCALIZABILITY_SEPARATED"),
        (cec.check_mechanism_monitorability, (True, True), "CEC.MONITORABILITY_SEPARATED"),
        (cec.check_property_distinction, (True, False), "CEC.PROPERTIES_DISTINGUISHED"),
        (cec.check_link_labeling, (True, True), "CEC.LINKS_LABELED"),
        (cec.check_licensing, (True, True), "CEC.LICENSING_STATED"),
        (cec.check_triple_declaration, (True, True, True), "CEC.TRIPLE_DECLARED"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).cec_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert cec.check_faithfulness_localizability("s", bad, True).cec_code == "CEC.INVALID_INPUT"
    assert cec.check_licensing("s", True, bad).cec_code == "CEC.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert cec.check_visibility_faithfulness("s", True, bad).cec_code == "CEC.INVALID_INPUT"


def test_as_dict_boundary():
    d = cec.check_visibility_faithfulness("s", True, "yes").as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["cec_code"] == "CEC.FAITHFULNESS_SEPARATED"


def test_audit_clean_and_gap():
    clean = cec.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "CEC_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = cec.audit("gap", trace_visible=True, faithfulness_tested="no")
    assert gap["ok"] is False and "C1_visibility_faithfulness" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = cec.audit("bad", faithfulness_tested="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["C1_visibility_faithfulness"]["cec_code"] == "CEC.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "cot_evidence_chain_probe.py").read_text()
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
        "import cot_evidence_chain_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "CEC_PROBE_SCORED"
