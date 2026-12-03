"""arXiv:2610.11464 自演化 verifier 坍缩探针回归测试（§4S304 RD-2）。"""
import pytest

from svagent.verifier_collapse_probe import (
    selfcheck, audit, _boundary_fields,
    check_verifier_evolvable, check_abstain_triad, check_anchor_guards,
    check_selection_independent, check_score_cannot_certify,
    check_locked_test_set, check_auditor_contract,
)


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == "VCP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


def test_boundary_fields_fixed():
    b = _boundary_fields()
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["ambient_still_zero"] is True
    assert "all_passed" not in b and "all_pass" not in b


@pytest.mark.parametrize("fn,args,expected", [
    (check_verifier_evolvable, ("s", False, True), "VCP.VERIFIER_STATIC"),
    (check_verifier_evolvable, ("s", True, True), "VCP.EVOLVABLE_OK"),
    (check_abstain_triad, ("s", True, "no"), "VCP.FORCED_BINARY"),
    (check_abstain_triad, ("s", True, "yes"), "VCP.ABSTAIN_TRIAD_OK"),
    (check_anchor_guards, ("s", False, True), "VCP.ANCHOR_STRIPPED"),
    (check_anchor_guards, ("s", True, True), "VCP.ANCHORS_INTACT"),
    (check_selection_independent, ("s", True, True), "VCP.SELECTED_BY_SCORE"),
    (check_selection_independent, ("s", True, False), "VCP.SELECTION_INDEPENDENT"),
    (check_score_cannot_certify, ("s", True, "yes"), "VCP.SCORE_AS_CERTIFICATE"),
    (check_score_cannot_certify, ("s", False, "yes"), "VCP.SCORE_NOT_CERTIFIED"),
    (check_locked_test_set, ("s", True, True), "VCP.TEST_LEAKED"),
    (check_locked_test_set, ("s", False, True), "VCP.TEST_LOCKED"),
    (check_auditor_contract, ("s", True, False), "VCP.AUDITOR_CONTRACT_MISSING"),
    (check_auditor_contract, ("s", True, True), "VCP.AUDITOR_CONTRACT_OK"),
])
def test_check_codes(fn, args, expected):
    assert fn(*args).vcp_code == expected


@pytest.mark.parametrize("fn,args", [
    (check_abstain_triad, ("s", True, "maybe")),
    (check_verifier_evolvable, ("s", 1, True)),
    (check_score_cannot_certify, ("s", False, "partial")),
    (check_anchor_guards, ("s", "yes", True)),
])
def test_literal_and_int_disguise_rejected(fn, args):
    assert fn(*args).vcp_code == "VCP.INVALID_INPUT"


def test_audit_clean_ok():
    r = audit("clean")
    assert r["flag"] == "VCP_SCORED"
    assert r["ok"] is True and r["gaps"] == []


def test_audit_each_gap_isolated():
    cases = [
        (dict(verifier_evolves=False), "V1_verifier_evolvable"),
        (dict(abstain_used_for_uncertain="no"), "V2_abstain_triad"),
        (dict(anchors_present=False), "V3_anchor_guards"),
        (dict(selected_by_agent_score=True), "V4_selection_independent"),
        (dict(verdict_claimed_by_downstream_score=True), "V5_score_cannot_certify"),
        (dict(test_read_by_verifier_loop=True), "V6_locked_test"),
        (dict(auditor_given_task_contract=False), "V7_auditor_contract"),
    ]
    for kw, gap in cases:
        r = audit("g", **kw)
        assert r["ok"] is False, kw
        assert gap in r["gaps"], (gap, r["gaps"])


def test_collapsed_verifier_still_drives_score_but_is_flagged():
    """论文核心：坍缩 verifier 仍能把技能训好(score ok)，但探针必须拦——score 不可认证。"""
    # 下游分数看起来不错，但 verifier 已被剥锚、按 score 选择
    r = audit("collapsed", anchors_present=False, selected_by_agent_score=True,
              verdict_claimed_by_downstream_score=True)
    assert r["ok"] is False
    assert "V3_anchor_guards" in r["gaps"]
    assert "V5_score_cannot_certify" in r["gaps"]


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import verifier_collapse_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "VCP_PROBE_SCORED"
