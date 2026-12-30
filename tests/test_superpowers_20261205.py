"""obra/superpowers 一手精研后代码化缺项的反向用例（2026-12-05）。

一手：github.com/obra/superpowers（332k stars，MIT，15 skills）。
严格去重后三个真空缺（TDD/压缩信任账本/根因/严重度分级均已覆盖，不重建）：
- VGD verification_gate_discipline：完成声明前须本轮 fresh 完整跑验证+读全输出+数失败；
- RNS ruling_not_stall：遇歧义/冲突/计划缺陷须裁决并记入账本而非停车；仅四类正当停车；
- ARD agent_report_diff_guard：agent 自报成功须独立核 VCS diff + 两阶段评审才采信。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出（反向用例，非同义反复）；
3. 字面串/整数伪装 bool/枚举 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))

import svagent as S
import svagent.verification_gate_discipline as VGD
import svagent.ruling_not_stall as RNS
import svagent.agent_report_diff_guard as ARD

BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in (VGD, RNS, ARD):
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in (VGD, RNS, ARD):
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- VGD 反向注入 ----------
def test_vgd_no_command():
    assert VGD.check_proof_command("t", has_proof_command=False)["vgd_code"] == "VGD.NO_PROOF_COMMAND"


def test_vgd_stale_run():
    assert VGD.check_fresh_run("t", run_in_this_turn=False)["vgd_code"] == "VGD.STALE_RUN"


def test_vgd_partial_run():
    assert VGD.check_fresh_run("t", full_command_run=False)["vgd_code"] == "VGD.PARTIAL_RUN"


def test_vgd_unread_output():
    assert VGD.check_output_read("t", full_output_read=False)["vgd_code"] == "VGD.UNREAD_OUTPUT"
    assert VGD.check_output_read("t", exit_code_checked=False)["vgd_code"] == "VGD.UNREAD_OUTPUT"


def test_vgd_failure_uncounted():
    assert VGD.check_output_read("t", failures_counted=False)["vgd_code"] == "VGD.FAILURE_UNCOUNTED"


def test_vgd_hedge_wording():
    assert VGD.check_claim_wording("t", uses_hedge=True)["vgd_code"] == "VGD.HEDGE_WORDING"


def test_vgd_audit_blocks_stale():
    assert VGD.audit("t", run_in_this_turn=False)["ok"] is False


def test_vgd_enum_and_bool_guard():
    assert VGD.check_proof_command("t", has_proof_command="yes")["vgd_code"] == "VGD.INVALID_INPUT"
    assert VGD.check_fresh_run("t", full_command_run=1)["vgd_code"] == "VGD.INVALID_INPUT"


# ---------- RNS 反向注入 ----------
def test_rns_stall_on_ambiguity():
    assert RNS.check_stall("t", decided=False)["rns_code"] == "RNS.STALL_ON_AMBIGUITY"


def test_rns_ruling_not_recorded():
    assert RNS.check_stall("t", recorded_in_ledger=False)["rns_code"] == "RNS.RULING_NOT_RECORDED"


def test_rns_ruling_incomplete():
    assert RNS.check_ruling_fields("t", has_cost_if_wrong=False)["rns_code"] == "RNS.RULING_INCOMPLETE"
    assert RNS.check_ruling_fields("t", has_why=False)["rns_code"] == "RNS.RULING_INCOMPLETE"


def test_rns_four_justified_stops():
    for reason in ("destructive", "security_sensitive", "outside_worktree", "broken_plan"):
        assert RNS.check_stop_justification("t", stop_reason=reason)["rns_code"] == "RNS.JUSTIFIED_STOP"
        assert RNS.audit("t", stop_reason=reason)["ok"] is True


def test_rns_unjustified_stop_rejected():
    assert RNS.check_stop_justification("t", stop_reason="tired")["rns_code"] == "RNS.INVALID_INPUT"


def test_rns_ledger_authority():
    assert RNS.check_ledger_authority("t", trust_ledger_over_memory=False)["rns_code"] == "RNS.LEDGER_NOT_AUTHORITY"
    assert RNS.check_ledger_authority("t", ledger_has_identity=False)["rns_code"] == "RNS.LEDGER_NOT_AUTHORITY"


def test_rns_enum_and_bool_guard():
    assert RNS.check_stall("t", encounter="whatever")["rns_code"] == "RNS.INVALID_INPUT"
    assert RNS.check_stall("t", decided=1)["rns_code"] == "RNS.INVALID_INPUT"


# ---------- ARD 反向注入 ----------
def test_ard_no_diff_check():
    assert ARD.check_diff_evidence("t", vcs_diff_checked=False)["ard_code"] == "ARD.NO_DIFF_CHECK"
    assert ARD.check_diff_evidence("t", changes_verified=False)["ard_code"] == "ARD.NO_DIFF_CHECK"


def test_ard_no_independent_review():
    assert ARD.check_independent_review("t", reviewer_is_author=True)["ard_code"] == "ARD.NO_INDEPENDENT_REVIEW"


def test_ard_two_stage_review():
    assert ARD.check_independent_review("t", spec_compliance_checked=False)["ard_code"] == "ARD.SPEC_NOT_CHECKED"
    assert ARD.check_independent_review("t", code_quality_checked=False)["ard_code"] == "ARD.QUALITY_NOT_CHECKED"


def test_ard_claim_accepted():
    assert ARD.check_claim_adoption("t", claim_accepted_as_is=True)["ard_code"] == "ARD.CLAIM_ACCEPTED_UNVERIFIED"
    assert ARD.check_claim_adoption("t", actual_state_reported=False)["ard_code"] == "ARD.CLAIM_ACCEPTED_UNVERIFIED"


def test_ard_audit_blocks():
    assert ARD.audit("t", vcs_diff_checked=False)["ok"] is False
    assert ARD.audit("t", reviewer_is_author=True)["ok"] is False
    assert ARD.audit("t", claim_accepted_as_is=True)["ok"] is False


def test_ard_enum_and_bool_guard():
    assert ARD.check_independent_review("t", spec_compliance_checked="yes")["ard_code"] == "ARD.INVALID_INPUT"
    assert ARD.check_diff_evidence("t", vcs_diff_checked=1)["ard_code"] == "ARD.INVALID_INPUT"


# ---------- 边界 / 纪律 ----------
@pytest.mark.parametrize("mod", [VGD, RNS, ARD])
def test_boundary_fields_constant(mod):
    assert mod._boundary_fields() == BORDER


@pytest.mark.parametrize("mod", [VGD, RNS, ARD])
def test_flags_not_self_green(mod):
    s = mod.selfcheck()
    assert s["flag"] not in ("GREEN", "L5", "LIVE_SELFCHECK_GREEN")
    assert "SCORED" in s["flag"]


def test_modules_not_registered():
    for name in ("verification_gate_discipline", "ruling_not_stall", "agent_report_diff_guard"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("verification_gate_discipline", "ruling_not_stall", "agent_report_diff_guard"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_blindspot_and_selfcheck_unchanged():
    import svagent.mechanism_selfcheck as M
    b = M.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    v = M.run_mechanism_selfcheck()
    assert (v.total, v.n_no_contract) == (100, 2)  # §4S855：4 例登记契约，2 例自指豁免保留
    assert tuple(v.boundary_violations) == ()


def test_frozen_anchors_unchanged():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/baselines.json") == "8f24873e"
    assert sha8("svagent/evidence_quality_audit.py") == "5a0fe45e"
    assert sha8("svagent/adversarial_criteria_audit.py") == "23d0109a"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_superpowers_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6571
