"""Trajectory 分析文章一手精研后代码化真缺项的反向用例(2026-12-06)。

一手：微信《别只盯着Reward：RL训练的真相藏在Trajectory里》(青稞AI/Jiaqi Wang,
2026-12-06, MLNLP转载)全文精读。作者个人 RL post-training 实习经验分享,非对照实验,
无自报性能数字;按 KB-RSI07/KB-META01 不采信为普遍规律、不承诺真有 RL 训练在跑。

严格去重后三个真空缺：
- RLQ rl_loop_quality_gate：token/tool-level loop 分类 + token-level entropy≠entropy collapse
  + GRPO 组内全同 reward 致 advantage≈0 + 并非所有 loop 有害(频率/持续/信息增益/趋势)；
- TAT trajectory_audit_trigger_gate：metric 只判'该不该看' + 触发指标声明 + 触发后轨迹留痕
  + reward 上涨也查 shortcut + 异常→可能原因非因果结论；
- OEA open_ended_audit_gate：先验假设 blindspot 披露 + 保留 open-ended 通道 + 归因回到证据
  + 人决策 agent 只扩范围 + 不自封门禁。

已覆盖不重建：shortcut_supervision/trajectory_paired_discrimination/goodhart_internalization/
skill_shaping_fidelity/efficiency_penalty_ordering(稀疏reward行为不可见)；plan_step_conflation/
evidence_acquisition/diagnose_intervene/loop_closure(四阶段部分重叠)；failure_causal_identifiability/
safeguard_scope_misread/error_first_attribution(归因非因果部分重叠)；taxonomy_grounded_hypothesis
(hypothesis-driven一侧)；rsi_claim_audit_honesty/recursive_gain_probe(RSI 声明审计极密)。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；2. 每类注入被对应检查检出；3. 字面串/整数伪装→INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；5. 不注册 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读。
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
import svagent.rl_loop_quality_gate as RLQ
import svagent.trajectory_audit_trigger_gate as TAT
import svagent.open_ended_audit_gate as OEA

MODS = (RLQ, TAT, OEA)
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


# ---------- RLQ 反向注入 ----------
def test_rlq_level_conflated_detected():
    assert RLQ.check_loop_level("t", text_repeat_equals_entropy_collapse=True)["rlq_code"] == "RLQ.LEVEL_CONFLATED"
    assert RLQ.check_loop_level("t", loop_level_distinguished=False)["rlq_code"] == "RLQ.LEVEL_CONFLATED"
    assert RLQ.check_loop_level("t", mode="entropy_claim", text_repeat_equals_entropy_collapse=True)["rlq_code"] == "RLQ.LOOP_QUALITY_OK"


def test_rlq_entropy_unjustified_detected():
    assert RLQ.check_entropy_evidence("t", token_level_entropy_checked=False)["rlq_code"] == "RLQ.ENTROPY_UNJUSTIFIED"
    assert RLQ.check_entropy_evidence("t", generation_distribution_checked=False)["rlq_code"] == "RLQ.ENTROPY_UNJUSTIFIED"
    assert RLQ.check_entropy_evidence("t", text_repeat_alone_suffices=True)["rlq_code"] == "RLQ.ENTROPY_UNJUSTIFIED"


def test_rlq_advantage_collapse_detected():
    assert RLQ.check_advantage_collapse("t", group_all_same_loop_same_reward=True,
                                        advantage_near_zero_recognized=False)["rlq_code"] == "RLQ.ADVANTAGE_COLLAPSE_IGNORED"


def test_rlq_self_reinforce_detected():
    assert RLQ.check_self_reinforce("t", trend_checked=False)["rlq_code"] == "RLQ.SELF_REINFORCE_UNDISCLOSED"
    assert RLQ.check_self_reinforce("t", single_step_existence_suffices=True)["rlq_code"] == "RLQ.SELF_REINFORCE_UNDISCLOSED"


def test_rlq_all_harmful_detected():
    assert RLQ.check_not_all_harmful("t", existence_alone_harmful=True)["rlq_code"] == "RLQ.ALL_LOOPS_HARMFUL"
    assert RLQ.check_not_all_harmful("t", frequency_duration_information_gain_trend=False)["rlq_code"] == "RLQ.ALL_LOOPS_HARMFUL"
    assert RLQ.check_not_all_harmful("t", mode="all_harmful", existence_alone_harmful=True)["rlq_code"] == "RLQ.LOOP_QUALITY_OK"


def test_rlq_enum_bool_guard():
    assert RLQ.check_loop_level("t", mode="maybe")["rlq_code"] == "RLQ.INVALID_INPUT"
    assert RLQ.check_entropy_evidence("t", token_level_entropy_checked="yes")["rlq_code"] == "RLQ.INVALID_INPUT"
    assert RLQ.check_self_reinforce("t", trend_checked=1)["rlq_code"] == "RLQ.INVALID_INPUT"


def test_rlq_audit():
    assert RLQ.audit("t")["ok"] is True
    assert RLQ.audit("t", text_repeat_equals_entropy_collapse=True)["ok"] is False
    assert RLQ.audit("t", token_level_entropy_checked=False)["ok"] is False
    assert RLQ.audit("t", group_all_same_loop_same_reward=True, advantage_near_zero_recognized=False)["ok"] is False
    assert RLQ.audit("t", trend_checked=False)["ok"] is False
    assert RLQ.audit("t", existence_alone_harmful=True)["ok"] is False
    assert RLQ.audit("t", mode="entropy_claim", text_repeat_alone_suffices=True)["ok"] is True


# ---------- TAT 反向注入 ----------
def test_tat_metric_direct_diagnosis_detected():
    assert TAT.check_metric_only_triggers("t", metric_directly_diagnoses=True)["tat_code"] == "TAT.METRIC_DIRECT_DIAGNOSIS"
    assert TAT.check_metric_only_triggers("t", metric_only_decides_whether_to_look=False)["tat_code"] == "TAT.METRIC_DIRECT_DIAGNOSIS"


def test_tat_trigger_metrics_undeclared_detected():
    assert TAT.check_trigger_metrics_declared("t", declares_length_step_reward_error_think=False)["tat_code"] == "TAT.TRIGGER_METRICS_UNDECLARED"
    assert TAT.check_trigger_metrics_declared("t", no_trigger_metrics_declared=True)["tat_code"] == "TAT.TRIGGER_METRICS_UNDECLARED"


def test_tat_trajectory_not_followed_detected():
    assert TAT.check_trajectory_follows("t", stops_at_metric_layer=True)["tat_code"] == "TAT.TRAJECTORY_NOT_FOLLOWED"
    assert TAT.check_trajectory_follows("t", metric_anomaly_triggers_trajectory=False)["tat_code"] == "TAT.TRAJECTORY_NOT_FOLLOWED"


def test_tat_reward_up_not_audited_detected():
    assert TAT.check_reward_up_audited("t", only_audit_when_reward_down=True)["tat_code"] == "TAT.REWARD_UP_NOT_AUDITED"
    assert TAT.check_reward_up_audited("t", reward_up_also_checks_shortcut=False)["tat_code"] == "TAT.REWARD_UP_NOT_AUDITED"


def test_tat_trigger_as_causal_detected():
    assert TAT.check_trigger_not_causal("t", anomaly_is_causal_conclusion=True)["tat_code"] == "TAT.TRIGGER_AS_CAUSAL"
    assert TAT.check_trigger_not_causal("t", anomaly_to_possible_causes=False)["tat_code"] == "TAT.TRIGGER_AS_CAUSAL"


def test_tat_enum_bool_guard():
    assert TAT.check_metric_only_triggers("t", mode="maybe")["tat_code"] == "TAT.INVALID_INPUT"
    assert TAT.check_trigger_metrics_declared("t", declares_length_step_reward_error_think="yes")["tat_code"] == "TAT.INVALID_INPUT"
    assert TAT.check_trajectory_follows("t", stops_at_metric_layer=1)["tat_code"] == "TAT.INVALID_INPUT"


def test_tat_audit():
    assert TAT.audit("t")["ok"] is True
    assert TAT.audit("t", metric_directly_diagnoses=True)["ok"] is False
    assert TAT.audit("t", no_trigger_metrics_declared=True)["ok"] is False
    assert TAT.audit("t", stops_at_metric_layer=True)["ok"] is False
    assert TAT.audit("t", only_audit_when_reward_down=True)["ok"] is False
    assert TAT.audit("t", anomaly_is_causal_conclusion=True)["ok"] is False
    assert TAT.audit("t", mode="diagnosis_claim", metric_directly_diagnoses=True)["ok"] is True


# ---------- OEA 反向注入 ----------
def test_oea_prior_blindspot_detected():
    assert OEA.check_prior_blindspot("t", only_expected_problems_searched=True)["oea_code"] == "OEA.PRIOR_BLINDSPOT_UNDISCLOSED"
    assert OEA.check_prior_blindspot("t", prior_hypothesis_blindspot_disclosed=False)["oea_code"] == "OEA.PRIOR_BLINDSPOT_UNDISCLOSED"
    assert OEA.check_prior_blindspot("t", mode="open_only", only_expected_problems_searched=True)["oea_code"] == "OEA.AUDIT_CHANNEL_OK"


def test_oea_open_channel_missing_detected():
    assert OEA.check_open_channel("t", open_ended_audit_kept=False)["oea_code"] == "OEA.OPEN_CHANNEL_MISSING"
    assert OEA.check_open_channel("t", hypothesis_only_single_channel=True)["oea_code"] == "OEA.OPEN_CHANNEL_MISSING"


def test_oea_agent_unverified_detected():
    assert OEA.check_attribution_evidence("t", accepts_agent_explanation_directly=True)["oea_code"] == "OEA.AGENT_UNVERIFIED_ATTRIBUTION"
    assert OEA.check_attribution_evidence("t", attribution_backed_by_evidence=False)["oea_code"] == "OEA.AGENT_UNVERIFIED_ATTRIBUTION"


def test_oea_human_decision_usurped_detected():
    assert OEA.check_human_decides("t", human_asks_judges_decides=False)["oea_code"] == "OEA.HUMAN_DECISION_USURPED"
    assert OEA.check_human_decides("t", agent_expands_scope_only=False)["oea_code"] == "OEA.HUMAN_DECISION_USURPED"
    assert OEA.check_human_decides("t", agent_self_declares_attribution=True)["oea_code"] == "OEA.HUMAN_DECISION_USURPED"


def test_oea_self_gate_detected():
    assert OEA.check_no_self_declare_gate("t", probe_declares_gate=True)["oea_code"] == "OEA.SELF_DECLARED_GATE"
    assert OEA.check_no_self_declare_gate("t", probe_announces_production=True)["oea_code"] == "OEA.SELF_DECLARED_GATE"


def test_oea_enum_bool_guard():
    assert OEA.check_prior_blindspot("t", mode="maybe")["oea_code"] == "OEA.INVALID_INPUT"
    assert OEA.check_open_channel("t", open_ended_audit_kept="yes")["oea_code"] == "OEA.INVALID_INPUT"
    assert OEA.check_no_self_declare_gate("t", probe_declares_gate=1)["oea_code"] == "OEA.INVALID_INPUT"


def test_oea_audit():
    assert OEA.audit("t")["ok"] is True
    assert OEA.audit("t", only_expected_problems_searched=True)["ok"] is False
    assert OEA.audit("t", open_ended_audit_kept=False)["ok"] is False
    assert OEA.audit("t", accepts_agent_explanation_directly=True)["ok"] is False
    assert OEA.audit("t", agent_self_declares_attribution=True)["ok"] is False
    assert OEA.audit("t", probe_declares_gate=True)["ok"] is False
    assert OEA.audit("t", mode="hypothesis_only", hypothesis_only_single_channel=True)["ok"] is True


# ---------- 边界/注册/锚点 ----------
def test_six_fields_always_fixed():
    for mod in MODS:
        r = mod.audit("t")
        for k, v in BORDER.items():
            assert r[k] is v, (mod.__name__, k, r[k])


def test_flag_not_self_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert "GREEN" not in s["flag"]


def test_new_modules_not_in_lazy():
    src = (ROOT / "svagent" / "__init__.py").read_text(encoding="utf-8")
    for name in ("rl_loop_quality_gate", "trajectory_audit_trigger_gate", "open_ended_audit_gate"):
        assert name not in src


def test_no_live_regression_defined():
    for name in ("rl_loop_quality_gate", "trajectory_audit_trigger_gate", "open_ended_audit_gate"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_lazy_count_unchanged():
    assert len(S._LAZY) == 279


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


def test_frozen_ledger_hash_unchanged():
    raw = (ROOT / "SESSION_HANDOFF.md").read_bytes()
    first2400 = b"".join(raw.splitlines(keepends=True)[:2400])
    assert hashlib.sha256(first2400).hexdigest().startswith("b7a34ffd")


def test_prereg_locked_fields():
    d = json.loads((ROOT / "prereg_trajectory_audit_20261206.json").read_text(encoding="utf-8"))
    b = d["baseline_locked"]
    assert b["lazy"] == 279
    assert b["blindspot"] == "98/98/98"
    assert b["selfcheck"] == "100/6/0"
    assert b["collected_before"] == 7058
    assert b["prereg_integrity_before"] == "100/100/0"
    assert b["first_2400_sha256_12"].startswith("b7a34ffd")
    assert b["new_modules_absent"] is True
    assert set(d["three_probes"].keys()) == {
        "rl_loop_quality_gate.py", "trajectory_audit_trigger_gate.py", "open_ended_audit_gate.py",
    }


def test_prereg_sha_lock():
    p = ROOT / "prereg_trajectory_audit_20261206.json"
    want = (ROOT / "prereg_trajectory_audit_20261206.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
