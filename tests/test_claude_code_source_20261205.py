"""Claude Code 源码泄露事件一手精研后代码化缺项的反向用例(2026-12-05)。

溯源：v2.1.88 源码经 npm source map 泄露(2026-03-31)。原始 TS 源码因 Anthropic DMCA
下架已不可一手获取——本轮为 S2/S3 多源交叉印证(微信 rumor + 腾讯云术哥 + sanbuphy
架构研究),不采信任何数字,只借结构性机制纪律。严格去重后三个真空缺：
- PLI permission_ladder_integrity：四层递进权限(Config/Tool/Classifier/UI),前置规则
  不得静默跳过 Classifier/UI,拒绝触发 Denial Tracking 降级,审批走结构化协议；
- CPS cache_prefix_stability：静态/动态段硬边界,静态段无易变内容,工具确定性排序,
  易变状态外置到附件,防 prompt cache 前缀抖动；
- SEG speculative_execution_gate：投机预执行在隔离沙箱,未确认不采纳,输入不符丢弃,
  投机结果不得当作用户真实意图。

已覆盖不重建：forensic_gates(证据源锁非工具权限链)、memory_lifecycle(压缩保全非双向反馈)、
agent_report_diff_guard(委派核验非不委派理解)、cognition_refresh_gate(9段式压缩handoff)、
idempotency_unlock_view(幂等锁失效非文件锁回滚)、goal_verifier_loop(draft待裁定非投机门)。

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
import svagent.permission_ladder_integrity as PLI
import svagent.cache_prefix_stability as CPS
import svagent.speculative_execution_gate as SEG

MODS = (PLI, CPS, SEG)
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


# ---------- PLI 反向注入 ----------
def test_pli_ladder_skip_detected():
    assert PLI.check_ladder_order("t", layers=("config", "tool", "ui"))["pli_code"] == "PLI.LADDER_LAYER_SKIPPED"
    assert PLI.check_ladder_order("t", config_allows_all=True)["pli_code"] == "PLI.LADDER_LAYER_SKIPPED"


def test_pli_classifier_bypass_detected():
    assert PLI.check_classifier_active("t", direct_execute=True, classifier_consulted=False)["pli_code"] == "PLI.CLASSIFIER_BYPASS"


def test_pli_ui_bypass_detected():
    assert PLI.check_ui_confirmation("t", ui_confirmed=False)["pli_code"] == "PLI.UI_BYPASS"


def test_pli_no_downgrade_detected():
    assert PLI.check_denial_downgrade("t", denial_count=5, still_auto_executing=True)["pli_code"] == "PLI.NO_DENIAL_DOWNGRADE"


def test_pli_freeform_approval_detected():
    assert PLI.check_structured_approval("t", approval_via_freeform_chat=True)["pli_code"] == "PLI.FREEFORM_APPROVAL"
    assert PLI.check_structured_approval("t", permission_request_protocol=False)["pli_code"] == "PLI.FREEFORM_APPROVAL"


def test_pli_audit_blocks():
    assert PLI.audit("t", config_allows_all=True)["ok"] is False
    assert PLI.audit("t", ui_confirmed=False)["ok"] is False
    assert PLI.audit("t")["ok"] is True


# ---------- CPS 反向注入 ----------
def test_cps_no_boundary_detected():
    assert CPS.check_segment_boundary("t", has_hard_boundary=False)["cps_code"] == "CPS.NO_STATIC_DYNAMIC_BOUNDARY"
    assert CPS.check_segment_boundary("t", static_dynamic_split=False)["cps_code"] == "CPS.NO_STATIC_DYNAMIC_BOUNDARY"


def test_cps_mutable_in_static_detected():
    assert CPS.check_static_purity("t", cwd_or_git_in_static=True)["cps_code"] == "CPS.MUTABLE_IN_STATIC_SEGMENT"


def test_cps_nondeterministic_order_detected():
    assert CPS.check_deterministic_order("t", tool_order=("FileReadTool", "BashTool"))["cps_code"] == "CPS.NONDETERMINISTIC_ORDER"
    assert CPS.check_deterministic_order("t", tool_order=("BashTool", "FileReadTool"), sorted_alphabetically=False)["cps_code"] == "CPS.NONDETERMINISTIC_ORDER"


def test_cps_state_inline_detected():
    assert CPS.check_state_externalized("t", volatile_state_inline=True)["cps_code"] == "CPS.VOLATILE_STATE_INLINE"
    assert CPS.check_state_externalized("t", moved_to_attachments=False)["cps_code"] == "CPS.VOLATILE_STATE_INLINE"


def test_cps_audit_blocks():
    assert CPS.audit("t", cwd_or_git_in_static=True)["ok"] is False
    assert CPS.audit("t", tool_order=("FileReadTool", "BashTool"))["ok"] is False
    assert CPS.audit("t")["ok"] is True


# ---------- SEG 反向注入 ----------
def test_seg_unisolated_detected():
    assert SEG.check_isolated_sandbox("t", isolated_sandbox=False)["seg_code"] == "SEG.UNISOLATED_SPECULATION"


def test_seg_unconfirmed_adopt_detected():
    assert SEG.check_confirmation_gate("t", user_confirmed=False, result_adopted=True)["seg_code"] == "SEG.ADOPTED_WITHOUT_CONFIRMATION"


def test_seg_stale_result_detected():
    assert SEG.check_mismatch_discard("t", spec_result_kept=True)["seg_code"] == "SEG.STALE_SPEC_RESULT_KEPT"
    assert SEG.check_mismatch_discard("t", spec_result_discarded=False)["seg_code"] == "SEG.STALE_SPEC_RESULT_KEPT"


def test_seg_intent_confused_detected():
    assert SEG.check_intent_attribution("t", treated_as_user_intent=True)["seg_code"] == "SEG.SPEC_RESULT_AS_USER_INTENT"


def test_seg_audit_blocks():
    assert SEG.audit("t", result_adopted=True, user_confirmed=False)["ok"] is False
    assert SEG.audit("t", spec_result_kept=True)["ok"] is False
    assert SEG.audit("t", treated_as_user_intent=True)["ok"] is False
    assert SEG.audit("t")["ok"] is True


# ---------- 字面串/整数伪装 ----------
def test_invalid_input_guards():
    assert PLI.check_ladder_order("t", layers="config")["pli_code"] == "PLI.INVALID_INPUT"
    assert PLI.check_ui_confirmation("t", ui_confirmed=1)["pli_code"] == "PLI.INVALID_INPUT"
    assert CPS.check_deterministic_order("t", tool_order="BashTool")["cps_code"] == "CPS.INVALID_INPUT"
    assert CPS.check_segment_boundary("t", has_hard_boundary=1)["cps_code"] == "CPS.INVALID_INPUT"
    assert SEG.check_isolated_sandbox("t", isolated_sandbox="yes")["seg_code"] == "SEG.INVALID_INPUT"
    assert SEG.check_confirmation_gate("t", user_confirmed=1)["seg_code"] == "SEG.INVALID_INPUT"


# ---------- 边界锁定 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_locked(mod):
    assert mod._boundary_fields() == BORDER
    r = mod.audit("t")
    for k, v in BORDER.items():
        assert r[k] is v


@pytest.mark.parametrize("mod", MODS)
def test_flags_not_self_green(mod):
    s = mod.selfcheck()
    assert s["flag"] not in ("GREEN", "L5", "LIVE_SELFCHECK_GREEN")
    assert "SCORED" in s["flag"]


# ---------- 注册/盲区/锚点/prereg ----------
def test_modules_not_registered():
    for name in ("permission_ladder_integrity", "cache_prefix_stability", "speculative_execution_gate"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("permission_ladder_integrity", "cache_prefix_stability", "speculative_execution_gate"):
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
    assert sha8("life_kernel/baselines.json") == "64985423"
    assert sha8("svagent/evidence_quality_audit.py") == "0f40b020"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_claude_code_source_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6736
    assert d["base_state_locked"]["prereg_integrity"] == [90, 90, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_claude_code_source_20261205.json"
    want = (ROOT / "prereg_claude_code_source_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
