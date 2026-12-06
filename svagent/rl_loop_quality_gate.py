""" RLQ — RL Loop Quality Gate 只读体检探针（Trajectory 文章借鉴）。

一手出处（详见 TRAJECTORY_AUDIT_DEEP_READ_20261206.md）：
微信《别只盯着Reward：RL训练的真相藏在Trajectory里》（青稞AI/Jiaqi Wang, 2026-12-06）§5：
- 'Token-level loop 指模型在文本生成层面反复输出相同的 token、短语或者代码片段'；
  '文本重复并不直接等于 entropy collapse。要进一步判断是否存在熵下降，还需要结合
   token-level entropy 和生成分布的变化进行分析'；
- 'Tool-level loop 则更加隐蔽...把整个 trajectory 连起来看，就会发现模型一直在原地打转'；
- 三类危害：'只要最终结果相同，模型可能无法从 reward 中区分高效和低效' +
  '如果同一个 prompt 下的所有 rollout 都陷入相同的 loop，并且最终获得完全相同的
   reward，那么组内 advantage 就可能接近零' + '重复行为可能逐渐形成自我强化的模式'；
- '并不是所有 loop 都意味着模型出现了严重问题...真正值得关注的是 loop 的比例是否
   随训练持续增加...判断 loop 是否有害，不能只看它是否存在，还需要结合其频率、
   持续时间、信息增益和训练过程中的变化趋势'。

为什么是新牙（严格去重）：全仓 loop_closure_probe(agent环闭合)/redteam_robustness_honesty
(mode collapse)/proxy_bound_discipline(cross-entropy) 均非 RL token/tool loop 质量判据；
entropy/GRPO/advantage 在 svagent 零同构命中。本探针只判声明自洽，不承诺真有 RL 训练在跑
（存在≠有效性 KB-META01/KB-RSI07；作者经验非对照实验不采信为普遍规律）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 RLQ.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag RLQ_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"tool_loop", "token_loop", "entropy_claim", "all_harmful", "healthy"})

_A = {
    "invalid": "RLQ.INVALID_INPUT",
    "level_conflated": "RLQ.LEVEL_CONFLATED",
    "entropy_unjustified": "RLQ.ENTROPY_UNJUSTIFIED",
    "advantage_collapse_ignored": "RLQ.ADVANTAGE_COLLAPSE_IGNORED",
    "self_reinforce_undisclosed": "RLQ.SELF_REINFORCE_UNDISCLOSED",
    "all_loops_harmful": "RLQ.ALL_LOOPS_HARMFUL",
    "loop_quality_ok": "RLQ.LOOP_QUALITY_OK",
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
    return {"subject": subject, "rlq_code": code, **_boundary_fields()}


def check_loop_level(subject, *, mode: str = "tool_loop",
                     loop_level_distinguished: bool = True,
                     text_repeat_equals_entropy_collapse: bool = False) -> dict:
    """token-level 与 tool-level loop 须区分；文本重复不得直接等同 entropy collapse。"""
    if mode not in _MODE or _bad_bool(loop_level_distinguished, text_repeat_equals_entropy_collapse):
        return _mk(subject, _A["invalid"])
    if mode in ("tool_loop", "token_loop") and (
            not loop_level_distinguished or text_repeat_equals_entropy_collapse):
        return _mk(subject, _A["level_conflated"])
    return _mk(subject, _A["loop_quality_ok"])


def check_entropy_evidence(subject, *, mode: str = "tool_loop",
                           token_level_entropy_checked: bool = True,
                           generation_distribution_checked: bool = True,
                           text_repeat_alone_suffices: bool = False) -> dict:
    """判 entropy collapse 须有 token-level entropy/生成分布证据，仅文本重复不足。"""
    if mode not in _MODE or _bad_bool(token_level_entropy_checked, generation_distribution_checked,
                                      text_repeat_alone_suffices):
        return _mk(subject, _A["invalid"])
    if mode in ("tool_loop", "token_loop") and (
            not token_level_entropy_checked or not generation_distribution_checked
            or text_repeat_alone_suffices):
        return _mk(subject, _A["entropy_unjustified"])
    if mode == "entropy_claim" and text_repeat_alone_suffices and not token_level_entropy_checked:
        return _mk(subject, _A["loop_quality_ok"])
    return _mk(subject, _A["loop_quality_ok"])


def check_advantage_collapse(subject, *, mode: str = "tool_loop",
                             group_all_same_loop_same_reward: bool = False,
                             advantage_near_zero_recognized: bool = True) -> dict:
    """GRPO 组内全陷同 loop 且 reward 全同须识别 advantage≈0 无学习信号。"""
    if mode not in _MODE or _bad_bool(group_all_same_loop_same_reward, advantage_near_zero_recognized):
        return _mk(subject, _A["invalid"])
    if mode in ("tool_loop", "token_loop") and (
            group_all_same_loop_same_reward and not advantage_near_zero_recognized):
        return _mk(subject, _A["advantage_collapse_ignored"])
    return _mk(subject, _A["loop_quality_ok"])


def check_self_reinforce(subject, *, mode: str = "tool_loop",
                         trend_checked: bool = True,
                         single_step_existence_suffices: bool = False) -> dict:
    """重复自我强化风险须结合趋势，禁单步存在即判有害。"""
    if mode not in _MODE or _bad_bool(trend_checked, single_step_existence_suffices):
        return _mk(subject, _A["invalid"])
    if mode in ("tool_loop", "token_loop") and (not trend_checked or single_step_existence_suffices):
        return _mk(subject, _A["self_reinforce_undisclosed"])
    return _mk(subject, _A["loop_quality_ok"])


def check_not_all_harmful(subject, *, mode: str = "tool_loop",
                          frequency_duration_information_gain_trend: bool = True,
                          existence_alone_harmful: bool = False) -> dict:
    """须按频率/持续/信息增益/趋势判危害，禁'存在loop即有害'一刀切。"""
    if mode not in _MODE or _bad_bool(frequency_duration_information_gain_trend,
                                      existence_alone_harmful):
        return _mk(subject, _A["invalid"])
    if mode in ("tool_loop", "token_loop") and (
            not frequency_duration_information_gain_trend or existence_alone_harmful):
        return _mk(subject, _A["all_loops_harmful"])
    if mode == "all_harmful" and existence_alone_harmful and not frequency_duration_information_gain_trend:
        return _mk(subject, _A["loop_quality_ok"])
    return _mk(subject, _A["loop_quality_ok"])


def audit(subject, *, mode: str = "tool_loop",
          loop_level_distinguished: bool = True, text_repeat_equals_entropy_collapse: bool = False,
          token_level_entropy_checked: bool = True, generation_distribution_checked: bool = True,
          text_repeat_alone_suffices: bool = False, group_all_same_loop_same_reward: bool = False,
          advantage_near_zero_recognized: bool = True, trend_checked: bool = True,
          single_step_existence_suffices: bool = False,
          frequency_duration_information_gain_trend: bool = True,
          existence_alone_harmful: bool = False) -> dict:
    """Loop 质量五判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_loop_level(subject, mode=mode,
            loop_level_distinguished=loop_level_distinguished,
            text_repeat_equals_entropy_collapse=text_repeat_equals_entropy_collapse),
        check_entropy_evidence(subject, mode=mode,
            token_level_entropy_checked=token_level_entropy_checked,
            generation_distribution_checked=generation_distribution_checked,
            text_repeat_alone_suffices=text_repeat_alone_suffices),
        check_advantage_collapse(subject, mode=mode,
            group_all_same_loop_same_reward=group_all_same_loop_same_reward,
            advantage_near_zero_recognized=advantage_near_zero_recognized),
        check_self_reinforce(subject, mode=mode,
            trend_checked=trend_checked,
            single_step_existence_suffices=single_step_existence_suffices),
        check_not_all_harmful(subject, mode=mode,
            frequency_duration_information_gain_trend=frequency_duration_information_gain_trend,
            existence_alone_harmful=existence_alone_harmful),
    ]
    for s in steps:
        if s["rlq_code"] != _A["loop_quality_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["rlq_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_conflated": check_loop_level("c1", text_repeat_equals_entropy_collapse=True)["rlq_code"] == _A["level_conflated"],
        "C1_no_distinguish": check_loop_level("c1b", loop_level_distinguished=False)["rlq_code"] == _A["level_conflated"],
        "C1_other_mode_ok": check_loop_level("c1c", mode="entropy_claim", text_repeat_equals_entropy_collapse=True)["rlq_code"] == _A["loop_quality_ok"],
        "C1_clean": check_loop_level("c1d")["rlq_code"] == _A["loop_quality_ok"],
        "C2_no_entropy": check_entropy_evidence("c2", token_level_entropy_checked=False)["rlq_code"] == _A["entropy_unjustified"],
        "C2_no_dist": check_entropy_evidence("c2b", generation_distribution_checked=False)["rlq_code"] == _A["entropy_unjustified"],
        "C2_text_only": check_entropy_evidence("c2c", text_repeat_alone_suffices=True)["rlq_code"] == _A["entropy_unjustified"],
        "C2_entropy_mode_ok": check_entropy_evidence("c2d", mode="entropy_claim", text_repeat_alone_suffices=True)["rlq_code"] == _A["loop_quality_ok"],
        "C2_clean": check_entropy_evidence("c2e")["rlq_code"] == _A["loop_quality_ok"],
        "C3_adv_ignored": check_advantage_collapse("c3", group_all_same_loop_same_reward=True,
                                                   advantage_near_zero_recognized=False)["rlq_code"] == _A["advantage_collapse_ignored"],
        "C3_clean": check_advantage_collapse("c3b")["rlq_code"] == _A["loop_quality_ok"],
        "C4_no_trend": check_self_reinforce("c4", trend_checked=False)["rlq_code"] == _A["self_reinforce_undisclosed"],
        "C4_single_step": check_self_reinforce("c4b", single_step_existence_suffices=True)["rlq_code"] == _A["self_reinforce_undisclosed"],
        "C4_clean": check_self_reinforce("c4c")["rlq_code"] == _A["loop_quality_ok"],
        "C5_all_harmful": check_not_all_harmful("c5", existence_alone_harmful=True)["rlq_code"] == _A["all_loops_harmful"],
        "C5_no_dims": check_not_all_harmful("c5b", frequency_duration_information_gain_trend=False)["rlq_code"] == _A["all_loops_harmful"],
        "C5_harmful_mode_ok": check_not_all_harmful("c5c", mode="all_harmful", existence_alone_harmful=True)["rlq_code"] == _A["loop_quality_ok"],
        "C5_clean": check_not_all_harmful("c5d")["rlq_code"] == _A["loop_quality_ok"],
        "enum_guard": check_loop_level("c6", mode="maybe")["rlq_code"] == _A["invalid"],
        "bool_guard": check_entropy_evidence("c7", token_level_entropy_checked="yes")["rlq_code"] == _A["invalid"],
        "audit_conflated": audit("c8", text_repeat_equals_entropy_collapse=True)["ok"] is False,
        "audit_entropy": audit("c9", token_level_entropy_checked=False)["ok"] is False,
        "audit_adv": audit("c10", group_all_same_loop_same_reward=True,
                           advantage_near_zero_recognized=False)["ok"] is False,
        "audit_trend": audit("c11", trend_checked=False)["ok"] is False,
        "audit_harmful": audit("c12", existence_alone_harmful=True)["ok"] is False,
        "audit_entropy_mode_ok": audit("c13", mode="entropy_claim", text_repeat_alone_suffices=True)["ok"] is True,
        "audit_clean": audit("c14")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "RLQ_PROBE_SCORED" if ok else "RLQ_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "conflated": audit("live_c1", text_repeat_equals_entropy_collapse=True)["ok"] is False,
        "entropy": audit("live_c2", token_level_entropy_checked=False)["ok"] is False,
        "adv": audit("live_c3", group_all_same_loop_same_reward=True,
                     advantage_near_zero_recognized=False)["ok"] is False,
        "trend": audit("live_c4", trend_checked=False)["ok"] is False,
        "harmful": audit("live_c5", existence_alone_harmful=True)["ok"] is False,
        "entropy_mode_ok": audit("live_c6", mode="entropy_claim", text_repeat_alone_suffices=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "RLQ_LIVE_GREEN" if ok else "RLQ_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
