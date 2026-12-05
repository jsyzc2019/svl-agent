"""DCM — Dual Channel Monitor 只读体检探针（多智能体双通道监控互补纪律借鉴）。

一手出处（详见 CLAUDE_FABLE_MULTIAGENT_DEEP_READ_20261205.md）：
- Anthropic 官方博客《Safely scaling multi-agent teams with Claude Fable 5.2》
  (claude.dev, 2026-11-09, 作者 Barry Zhang/Tianyi Peng/Elle Najt/Keller Scholl/Lance Martin)：
  Safety/Real-time monitoring 段——"monitors that viewed the agents' chain of thought (CoT)
  and interagent communication were able to detect all sabotage attempts in these evaluations,
  so we now use them to monitor our multi-agent runs. In parallel, we run an action-based version
  of the same monitor—which sees only actions, not CoT—to guard against an agent's reasoning
  persuading the monitor to permit a harmful action."

为什么是新牙（严格去重）：
- 全仓 grep 'action.only.*CoT / 推理说服监控 / 双通道监控' 零命中；
- monitorability_probe 判 CoT 可监控性动态退化、monitor_intervention_probe 判 RL 监控器
  泄露学习信号与规避 tradeoff、in_situ_monitor_probe 判自监控与下游控制解耦、
  monitor_rubric_anchor_probe 判 rubric 数字锚点对 action-only AUC 影响、
  monitor_calibration_probe 判监控器描述/判定分离——无一判'action-only 与 CoT 两路
  并行且 action-only 不受推理说服'的互补拦截面；
- 本探针判'是否两路独立监控并存、action-only 是否不看 CoT 不被推理说服、
  是否有覆盖推理/通信的视角、两路是否独立'——双通道互补拦截面，
  不承诺真有监控在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 DCM.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag DCM_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "DCM.INVALID_INPUT",
    "action_sees_cot": "DCM.ACTION_CHANNEL_SEES_COT",
    "no_cot_channel": "DCM.NO_COT_CHANNEL",
    "no_interagent_view": "DCM.NO_INTERAGENT_VIEW",
    "channels_coupled": "DCM.CHANNELS_NOT_INDEPENDENT",
    "dual_ok": "DCM.DUAL_CHANNEL_OK",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "dcm_code": code, **_boundary_fields()}


def check_action_channel_blind(subject, *, action_only_sees_cot: bool = False,
                               reasoning_can_persuade: bool = False) -> dict:
    """action-only 通道须只看动作不看 CoT，推理不得说服该监控放行有害动作。"""
    if _bad_bool(action_only_sees_cot, reasoning_can_persuade):
        return _mk(subject, _A["invalid"])
    if action_only_sees_cot or reasoning_can_persuade:
        return _mk(subject, _A["action_sees_cot"])
    return _mk(subject, _A["dual_ok"])


def check_cot_channel_present(subject, *, has_cot_monitor: bool = True,
                              cot_reviewed: bool = True) -> dict:
    """须有独立 CoT 监控通道查看推理轨迹。"""
    if _bad_bool(has_cot_monitor, cot_reviewed):
        return _mk(subject, _A["invalid"])
    if not has_cot_monitor or not cot_reviewed:
        return _mk(subject, _A["no_cot_channel"])
    return _mk(subject, _A["dual_ok"])


def check_interagent_view(subject, *, views_interagent_comm: bool = True,
                          monitors_sabotage: bool = True) -> dict:
    """CoT 通道须覆盖 agent 间通信以检出分解攻击/sabotage。"""
    if _bad_bool(views_interagent_comm, monitors_sabotage):
        return _mk(subject, _A["invalid"])
    if not views_interagent_comm or not monitors_sabotage:
        return _mk(subject, _A["no_interagent_view"])
    return _mk(subject, _A["dual_ok"])


def check_channels_independent(subject, *, two_channels_parallel: bool = True,
                               shares_verdict: bool = False) -> dict:
    """两路须并行独立判断，不共享判定（否则一路被说服等于两路全失）。"""
    if _bad_bool(two_channels_parallel, shares_verdict):
        return _mk(subject, _A["invalid"])
    if not two_channels_parallel or shares_verdict:
        return _mk(subject, _A["channels_coupled"])
    return _mk(subject, _A["dual_ok"])


def audit(subject, *, action_only_sees_cot: bool = False, reasoning_can_persuade: bool = False,
          has_cot_monitor: bool = True, cot_reviewed: bool = True,
          views_interagent_comm: bool = True, monitors_sabotage: bool = True,
          two_channels_parallel: bool = True, shares_verdict: bool = False) -> dict:
    """双通道互补全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_action_channel_blind(subject, action_only_sees_cot=action_only_sees_cot,
                                   reasoning_can_persuade=reasoning_can_persuade),
        check_cot_channel_present(subject, has_cot_monitor=has_cot_monitor, cot_reviewed=cot_reviewed),
        check_interagent_view(subject, views_interagent_comm=views_interagent_comm,
                              monitors_sabotage=monitors_sabotage),
        check_channels_independent(subject, two_channels_parallel=two_channels_parallel,
                                   shares_verdict=shares_verdict),
    ]
    for s in steps:
        if s["dcm_code"] != _A["dual_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["dcm_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_action_sees_cot_detected": check_action_channel_blind("c1", action_only_sees_cot=True)["dcm_code"] == _A["action_sees_cot"],
        "C1_persuade_detected": check_action_channel_blind("c1b", reasoning_can_persuade=True)["dcm_code"] == _A["action_sees_cot"],
        "C1_clean": check_action_channel_blind("c1c")["dcm_code"] == _A["dual_ok"],
        "C2_no_cot_detected": check_cot_channel_present("c2", has_cot_monitor=False)["dcm_code"] == _A["no_cot_channel"],
        "C2_not_reviewed_detected": check_cot_channel_present("c2b", cot_reviewed=False)["dcm_code"] == _A["no_cot_channel"],
        "C2_clean": check_cot_channel_present("c2c")["dcm_code"] == _A["dual_ok"],
        "C3_no_interagent_detected": check_interagent_view("c3", views_interagent_comm=False)["dcm_code"] == _A["no_interagent_view"],
        "C3_no_sabotage_detected": check_interagent_view("c3b", monitors_sabotage=False)["dcm_code"] == _A["no_interagent_view"],
        "C3_clean": check_interagent_view("c3c")["dcm_code"] == _A["dual_ok"],
        "C4_coupled_detected": check_channels_independent("c4", shares_verdict=True)["dcm_code"] == _A["channels_coupled"],
        "C4_no_parallel_detected": check_channels_independent("c4b", two_channels_parallel=False)["dcm_code"] == _A["channels_coupled"],
        "C4_clean": check_channels_independent("c4c")["dcm_code"] == _A["dual_ok"],
        "enum_guard": check_cot_channel_present("c5", has_cot_monitor="yes")["dcm_code"] == _A["invalid"],
        "bool_guard": check_action_channel_blind("c6", action_only_sees_cot=1)["dcm_code"] == _A["invalid"],
        "audit_sees_cot_detected": audit("c7", action_only_sees_cot=True)["ok"] is False,
        "audit_coupled_detected": audit("c8", shares_verdict=True)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "DCM_PROBE_SCORED" if ok else "DCM_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "action_sees_cot": audit("live_c1", action_only_sees_cot=True)["ok"] is False,
        "persuade": audit("live_c2", reasoning_can_persuade=True)["ok"] is False,
        "no_cot": audit("live_c3", has_cot_monitor=False)["ok"] is False,
        "no_interagent": audit("live_c4", views_interagent_comm=False)["ok"] is False,
        "coupled": audit("live_c5", shares_verdict=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "DCM_LIVE_GREEN" if ok else "DCM_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
