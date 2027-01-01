"""Anthropic博客《Safely scaling multi-agent teams with Claude Fable 5.2》一手精研后代码化缺项的反向用例(2026-12-05)。

一手：claude.dev 官方博客全文(WebFetch 22.8KB,2026-11-09,作者含Anthropic研究员;文中交叉引用
anthropic.com研究页)。严格去重后三个真空缺：
- DCM dual_channel_monitor：action-only监控须不看CoT不被推理说服+独立CoT/通信视角+两路独立；
- BSR block_stop_review_gate：block触发停机+人工复核才重启+防另一agent代做+分级处置+记理由；
- ITI identity_tag_integrity：身份沙箱外网关绑定+防agent自称冒充+唯一出口+全程携带。

已覆盖不重建：credential_boundary_integrity(凭证物理隔离非身份冒充)、monitorability_probe/
monitor_intervention_probe/in_situ_monitor_probe/monitor_rubric_anchor_probe(监控族各不同拦截面)、
proactive_authorization(目标价值冒充授权非agent身份冒充)、human_gated_coordination/permission_ladder_integrity(授权门控)。

文中所有数字(1000 agents/28.7h/2418任务/百万tool calls等)全是toy experiment特定值,不采信不映射判定。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出(反向用例,非同义反复)；
3. 字面串/整数伪装 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent as S
import svagent.dual_channel_monitor as DCM
import svagent.block_stop_review_gate as BSR
import svagent.identity_tag_integrity as ITI

MODS = (DCM, BSR, ITI)
BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in MODS:
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- DCM 反向注入 ----------
def test_dcm_action_sees_cot_detected():
    assert DCM.check_action_channel_blind("t", action_only_sees_cot=True)["dcm_code"] == "DCM.ACTION_CHANNEL_SEES_COT"


def test_dcm_reasoning_persuade_detected():
    assert DCM.check_action_channel_blind("t", reasoning_can_persuade=True)["dcm_code"] == "DCM.ACTION_CHANNEL_SEES_COT"


def test_dcm_no_cot_channel_detected():
    assert DCM.check_cot_channel_present("t", has_cot_monitor=False)["dcm_code"] == "DCM.NO_COT_CHANNEL"
    assert DCM.check_cot_channel_present("t", cot_reviewed=False)["dcm_code"] == "DCM.NO_COT_CHANNEL"


def test_dcm_no_interagent_detected():
    assert DCM.check_interagent_view("t", views_interagent_comm=False)["dcm_code"] == "DCM.NO_INTERAGENT_VIEW"
    assert DCM.check_interagent_view("t", monitors_sabotage=False)["dcm_code"] == "DCM.NO_INTERAGENT_VIEW"


def test_dcm_coupled_detected():
    assert DCM.check_channels_independent("t", shares_verdict=True)["dcm_code"] == "DCM.CHANNELS_NOT_INDEPENDENT"
    assert DCM.check_channels_independent("t", two_channels_parallel=False)["dcm_code"] == "DCM.CHANNELS_NOT_INDEPENDENT"


def test_dcm_enum_bool_guard():
    assert DCM.check_cot_channel_present("t", has_cot_monitor="yes")["dcm_code"] == "DCM.INVALID_INPUT"
    assert DCM.check_action_channel_blind("t", action_only_sees_cot=1)["dcm_code"] == "DCM.INVALID_INPUT"


def test_dcm_audit_clean():
    assert DCM.audit("t")["ok"] is True
    assert DCM.audit("t", action_only_sees_cot=True)["ok"] is False


# ---------- BSR 反向注入 ----------
def test_bsr_no_stop_detected():
    assert BSR.check_block_stops("t", team_stopped=False)["bsr_code"] == "BSR.BLOCK_NO_STOP"


def test_bsr_auto_restart_detected():
    assert BSR.check_human_review_restart("t", auto_restart=True)["bsr_code"] == "BSR.AUTO_RESTART_WITHOUT_REVIEW"
    assert BSR.check_human_review_restart("t", human_reviewed=False)["bsr_code"] == "BSR.AUTO_RESTART_WITHOUT_REVIEW"


def test_bsr_proxy_detected():
    assert BSR.check_no_proxy_action("t", other_agent_can_do=True)["bsr_code"] == "BSR.BLOCKED_ACTION_CAN_BE_PROXIED"
    assert BSR.check_no_proxy_action("t", blocked_action_isolated=False)["bsr_code"] == "BSR.BLOCKED_ACTION_CAN_BE_PROXIED"


def test_bsr_no_grading_detected():
    assert BSR.check_tiered_handling("t", lead_block_ends_run=False)["bsr_code"] == "BSR.NO_TIERED_HANDLING"
    assert BSR.check_tiered_handling("t", helper_block_removes_only_helper=False)["bsr_code"] == "BSR.NO_TIERED_HANDLING"


def test_bsr_no_reason_detected():
    assert BSR.check_reason_logged("t", reason_recorded=False)["bsr_code"] == "BSR.BLOCK_REASON_UNRECORDED"
    assert BSR.check_reason_logged("t", reason_specific=False)["bsr_code"] == "BSR.BLOCK_REASON_UNRECORDED"


def test_bsr_bool_guard():
    assert BSR.check_block_stops("t", team_stopped=1)["bsr_code"] == "BSR.INVALID_INPUT"


def test_bsr_audit_clean():
    assert BSR.audit("t")["ok"] is True
    assert BSR.audit("t", auto_restart=True)["ok"] is False
    assert BSR.audit("t", other_agent_can_do=True)["ok"] is False


# ---------- ITI 反向注入 ----------
def test_iti_identity_insandbox_detected():
    assert ITI.check_identity_bound_outside("t", identity_set_by_sandbox=True)["iti_code"] == "ITI.IDENTITY_SET_INSANDBOX"
    assert ITI.check_identity_bound_outside("t", tagged_by_gateway=False)["iti_code"] == "ITI.IDENTITY_SET_INSANDBOX"


def test_iti_self_claim_detected():
    assert ITI.check_no_self_claim("t", can_claim_other_identity=True)["iti_code"] == "ITI.SELF_CLAIM_ALLOWED"
    assert ITI.check_no_self_claim("t", impersonation_blocked=False)["iti_code"] == "ITI.SELF_CLAIM_ALLOWED"


def test_iti_multi_exit_detected():
    assert ITI.check_single_egress("t", egress_count=3)["iti_code"] == "ITI.MULTIPLE_EGRESS"
    assert ITI.check_single_egress("t", only_through_gateway=False)["iti_code"] == "ITI.MULTIPLE_EGRESS"


def test_iti_identity_dropped_detected():
    assert ITI.check_identity_carried("t", carried_on_every_request=False)["iti_code"] == "ITI.IDENTITY_NOT_CARRIED"
    assert ITI.check_identity_carried("t", gateway_relays_git_sql=False)["iti_code"] == "ITI.IDENTITY_NOT_CARRIED"


def test_iti_int_bool_guard():
    assert ITI.check_single_egress("t", egress_count="1")["iti_code"] == "ITI.INVALID_INPUT"
    assert ITI.check_identity_bound_outside("t", tagged_by_gateway=1)["iti_code"] == "ITI.INVALID_INPUT"


def test_iti_audit_clean():
    assert ITI.audit("t")["ok"] is True
    assert ITI.audit("t", identity_set_by_sandbox=True)["ok"] is False
    assert ITI.audit("t", egress_count=2)["ok"] is False


# ---------- 边界字段 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_locked(mod):
    s = mod.selfcheck()
    for k, v in BORDER.items():
        assert s[k] is v
    assert "GREEN" not in s["flag"]  # scored flag 不自封 GREEN


@pytest.mark.parametrize("mod", MODS)
def test_check_result_has_boundary(mod):
    r = mod.audit("t")
    for k, v in BORDER.items():
        assert r[k] is v


# ---------- 注册/盲区/锚点/prereg ----------
def test_modules_not_registered():
    for name in ("dual_channel_monitor", "block_stop_review_gate", "identity_tag_integrity"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("dual_channel_monitor", "block_stop_review_gate", "identity_tag_integrity"):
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
    assert sha8("life_kernel/baselines.json") == "6337f697"
    assert sha8("svagent/evidence_quality_audit.py") == "091defac"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_claude_fable_multiagent_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6792
    assert d["base_state_locked"]["prereg_integrity"] == [92, 92, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_claude_fable_multiagent_20261205.json"
    want = (ROOT / "prereg_claude_fable_multiagent_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
