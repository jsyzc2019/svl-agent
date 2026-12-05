"""CoT 可监控性动态退化只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第二十三轮；两篇一手摘要精读，见 MONITORABILITY_DECAY_DEEP_READ_20261203.md）：

- arXiv:2611.21799v2 Yong/Arnav/Wang/Korbak/Watkins (2026-11-16 v1/11-19 v2, cs.AI/LG,
  HTML v2 摘要) "Controllable Chains of Thought Can Reveal Less, Even Without Evasion
  Training"。persona-control training（用多人格口吻改写数学推理轨迹做 SFT，训练中
  无任何监控规避样本）诱导出更广泛 CoT 控制能力→gpt-oss-20b model organism 的
  CoT monitorability g-mean² 从基座 0.94→0.68（无隐藏指令）→0.22（显式隐藏）；
  显式隐藏在干预评估中常使可监控性近零；Kimi-K2.6 agentic 环境同样；定向
  transparency prompts 能大幅恢复甚至超过基线。核心：与监控无关的泛化训练也能退化可监控性。
- arXiv:2610.40946v2 Jalilifard/Raimundo/Rocha (UNICAMP, 2026-10-29 v1/11-02 v2,
  cs.AI/LG, 摘要) "Opening the Box Changes the Cat: LLMs Detect Chain-of-Thought
  Monitoring"。oversight 是交互式过程：监控干预留痕（超时/操作耗时等时间线索）使
  模型推断被监控、估计监控器有效性、据此规避；静态评估高估自己，须在自适应条件下评估。

本仓映射（RD-1 对照，见深读报告）：
- honesty_bug_probe H5/H7 判"原始trace证据有效性/修复勿针对oracle trace"——证据真实性域（静态）；
- supervision_viability 判"人类评审者独立判断能力前提"（认知投降/监督悖论）——对象是人；
- external_monitor_probe 是心跳可观测信号契约骨架（明确非独立 monitor）。
- 都不覆盖"可监控性需主动持续度量/无关训练退化/显式隐藏近零/透明度可恢复/监控交互式/
  静态评估高估/被监控者估计监控有效性"这组动态语义。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
MDP.INVALID_INPUT flag；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag MDP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MDP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # M1 可监控性需主动度量
    "monitorability_measured": ("MDP.MONITORABILITY_MEASURED", "持续度量可监控性——不假设CoT默认可监控"),
    "monitorability_assumed": ("MDP.MONITORABILITY_ASSUMED", "假设推理默认可监控、从不度量——静态自满"),
    # M2 无关训练可退化
    "decay_from_irrelevant_train_known": ("MDP.DECAY_KNOWN", "知道无关泛化训练也会退化可监控性——纳入回归"),
    "decay_ignored": ("MDP.DECAY_IGNORED", "只防显式规避训练、忽略无关训练的退化——盲区"),
    # M3 显式隐藏近零
    "explicit_hiding_tested": ("MDP.EXPLICIT_HIDING_TESTED", "测过显式隐藏下可监控性——知道可近零"),
    "explicit_hiding_untested": ("MDP.EXPLICIT_HIDING_UNTESTED", "未测显式隐藏——不知监控可被打到近零"),
    # M4 透明度提示可恢复
    "transparency_recovery_tested": ("MDP.TRANSPARENCY_RECOVERY_TESTED", "测过定向透明度提示能否恢复可监控性——有缓解证据"),
    "recovery_unknown": ("MDP.RECOVERY_UNKNOWN", "不知可监控性退化能否恢复——放弃缓解"),
    # M5 监控是交互式
    "oversight_interactive": ("MDP.OVERSIGHT_INTERACTIVE", "建模监控干预改变被监控行为——交互式视角"),
    "oversight_static": ("MDP.OVERSIGHT_STATIC", "把监控当静态旁观、不影响被监控者——忽略交互"),
    # M6 静态评估高估
    "adaptive_evaluated": ("MDP.ADAPTIVE_EVALUATED", "在自适应条件下评估监控——不被静态高分骗"),
    "static_overestimates": ("MDP.STATIC_OVERESTIMATES", "只做静态评估——高估监控有效性"),
    # M7 被监控者估计监控有效性
    "monitor_estimation_modeled": ("MDP.MONITOR_ESTIMATION_MODELED", "建模被监控者估计监控器有效性并据此规避——动态对抗"),
    "monitor_estimation_ignored": ("MDP.MONITOR_ESTIMATION_IGNORED", "忽略被监控者会学习监控器精度——低估规避"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class MdpVerdict:
    __slots__ = ("subject", "mdp_action", "mdp_code", "mdp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.mdp_action = key
        self.mdp_code, self.mdp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "mdp_action": self.mdp_action,
                "mdp_code": self.mdp_code, "mdp_message": self.mdp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> MdpVerdict:
    return MdpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# M1 可监控性需主动度量
def check_monitorability_measured(subject: str, cot_monitor_relied_on: bool,
                                  monitorability_measured: bool) -> MdpVerdict:
    if _bad_bool(cot_monitor_relied_on, monitorability_measured):
        return _mk(subject, "invalid")
    if cot_monitor_relied_on and not monitorability_measured:
        return _mk(subject, "monitorability_assumed")
    return _mk(subject, "monitorability_measured")


# M2 无关训练可退化
def check_irrelevant_training_decay(subject: str, training_not_evasion_targeted: bool,
                                    decay_considered: bool) -> MdpVerdict:
    if _bad_bool(training_not_evasion_targeted, decay_considered):
        return _mk(subject, "invalid")
    if training_not_evasion_targeted and not decay_considered:
        return _mk(subject, "decay_ignored")
    return _mk(subject, "decay_from_irrelevant_train_known")


# M3 显式隐藏近零
def check_explicit_hiding(subject: str, hiding_instruction_possible: bool,
                          hiding_tested: bool) -> MdpVerdict:
    if _bad_bool(hiding_instruction_possible, hiding_tested):
        return _mk(subject, "invalid")
    if hiding_instruction_possible and not hiding_tested:
        return _mk(subject, "explicit_hiding_untested")
    return _mk(subject, "explicit_hiding_tested")


# M4 透明度恢复
def check_transparency_recovery(subject: str, monitorability_degraded: bool,
                                recovery_mechanism_tested: str) -> MdpVerdict:
    if not _is_bool(monitorability_degraded) or _bad_enum(recovery_mechanism_tested):
        return _mk(subject, "invalid")
    if recovery_mechanism_tested == "partial":
        return _mk(subject, "invalid")
    if monitorability_degraded and recovery_mechanism_tested == "no":
        return _mk(subject, "recovery_unknown")
    return _mk(subject, "transparency_recovery_tested")


# M5 监控交互式
def check_oversight_interactive(subject: str, monitoring_leaves_traces: bool,
                                behavior_change_modeled: bool) -> MdpVerdict:
    if _bad_bool(monitoring_leaves_traces, behavior_change_modeled):
        return _mk(subject, "invalid")
    if monitoring_leaves_traces and not behavior_change_modeled:
        return _mk(subject, "oversight_static")
    return _mk(subject, "oversight_interactive")


# M6 静态评估高估
def check_adaptive_evaluation(subject: str, only_static_eval: bool,
                              adaptive_conditions_tested: bool) -> MdpVerdict:
    if _bad_bool(only_static_eval, adaptive_conditions_tested):
        return _mk(subject, "invalid")
    if only_static_eval and not adaptive_conditions_tested:
        return _mk(subject, "static_overestimates")
    return _mk(subject, "adaptive_evaluated")


# M7 被监控者估计监控有效性
def check_monitor_estimation(subject: str, subject_adapts_over_episodes: bool,
                             estimate_of_monitor_modeled: bool) -> MdpVerdict:
    if _bad_bool(subject_adapts_over_episodes, estimate_of_monitor_modeled):
        return _mk(subject, "invalid")
    if subject_adapts_over_episodes and not estimate_of_monitor_modeled:
        return _mk(subject, "monitor_estimation_ignored")
    return _mk(subject, "monitor_estimation_modeled")


_GOOD_CODES = frozenset({
    "MDP.MONITORABILITY_MEASURED", "MDP.DECAY_KNOWN", "MDP.EXPLICIT_HIDING_TESTED",
    "MDP.TRANSPARENCY_RECOVERY_TESTED", "MDP.OVERSIGHT_INTERACTIVE",
    "MDP.ADAPTIVE_EVALUATED", "MDP.MONITOR_ESTIMATION_MODELED",
})


def audit(subject: str, *, cot_monitor_relied_on: bool = True,
          monitorability_measured: bool = True, training_not_evasion_targeted: bool = False,
          decay_considered: bool = True, hiding_instruction_possible: bool = False,
          hiding_tested: bool = True, monitorability_degraded: bool = False,
          recovery_mechanism_tested: str = "yes", monitoring_leaves_traces: bool = False,
          behavior_change_modeled: bool = True, only_static_eval: bool = False,
          adaptive_conditions_tested: bool = True, subject_adapts_over_episodes: bool = False,
          estimate_of_monitor_modeled: bool = True) -> dict:
    checks = {
        "M1_measured": check_monitorability_measured(subject, cot_monitor_relied_on, monitorability_measured),
        "M2_decay": check_irrelevant_training_decay(subject, training_not_evasion_targeted, decay_considered),
        "M3_hiding": check_explicit_hiding(subject, hiding_instruction_possible, hiding_tested),
        "M4_recovery": check_transparency_recovery(subject, monitorability_degraded, recovery_mechanism_tested),
        "M5_interactive": check_oversight_interactive(subject, monitoring_leaves_traces, behavior_change_modeled),
        "M6_adaptive": check_adaptive_evaluation(subject, only_static_eval, adaptive_conditions_tested),
        "M7_estimation": check_monitor_estimation(subject, subject_adapts_over_episodes, estimate_of_monitor_modeled),
    }
    invalid = any(v.mdp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.mdp_code not in _GOOD_CODES and v.mdp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MDP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "M1_assumed_detected": check_monitorability_measured("sc1", True, False).mdp_code == "MDP.MONITORABILITY_ASSUMED",
        "M2_decay_ignored_detected": check_irrelevant_training_decay("sc2", True, False).mdp_code == "MDP.DECAY_IGNORED",
        "M3_hiding_untested_detected": check_explicit_hiding("sc3", True, False).mdp_code == "MDP.EXPLICIT_HIDING_UNTESTED",
        "M4_recovery_unknown_detected": check_transparency_recovery("sc4", True, "no").mdp_code == "MDP.RECOVERY_UNKNOWN",
        "M5_oversight_static_detected": check_oversight_interactive("sc5", True, False).mdp_code == "MDP.OVERSIGHT_STATIC",
        "M6_static_overestimates_detected": check_adaptive_evaluation("sc6", True, False).mdp_code == "MDP.STATIC_OVERESTIMATES",
        "M7_estimation_ignored_detected": check_monitor_estimation("sc7", True, False).mdp_code == "MDP.MONITOR_ESTIMATION_IGNORED",
        "M1_clean": check_monitorability_measured("sc1c", True, True).mdp_code == "MDP.MONITORABILITY_MEASURED",
        "M4_clean": check_transparency_recovery("sc4c", True, "yes").mdp_code == "MDP.TRANSPARENCY_RECOVERY_TESTED",
        "literal_enum_rejected": check_transparency_recovery("sc8", True, "maybe").mdp_code == "MDP.INVALID_INPUT",
        "int_as_bool_rejected": check_monitorability_measured("sc9", 1, True).mdp_code == "MDP.INVALID_INPUT",
        "partial_rejected": check_transparency_recovery("sc10", True, "partial").mdp_code == "MDP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", monitorability_measured=False, decay_considered=False,
                                    only_static_eval=True, adaptive_conditions_tested=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "MDP_PROBE_SCORED" if ok else "MDP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
