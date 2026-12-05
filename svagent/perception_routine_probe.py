"""感知vs例程分离只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第五十轮；一手 arXiv 官方 abs 摘要精读，见
PERCEPTION_ROUTINE_DEEP_READ_20261203.md）：

- arXiv:2611.38531《Rethinking Task Success for Embodied LLM Agents》
  （Zhimei Chen / Mu Chen，2026-11-28；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 训练语言 agent 在 ALFWorld 完成约 90% 家务任务，领先方案把增益归因于更好轨迹数据
      与 credit assignment，并把成功率读作"agent 依据所见行动"的证据；
    · 但 ALFWorld 几乎无需观察即可解：脚本按训练集频率固定顺序访问容器、每站只查一个
      事实（目标是否在），就能解所有未见游戏；更甚，这个事实也不必观察——trained agent
      每步收到的 admissible actions 列表里就含它；
    · 成功率无法区分"感知的 agent"与"按例程行动的 agent"；
    · 提出 Lookout 评估协议：分别编辑 observation 与 action list、用例程无法吸收的方式扰动
      episode，测 agent 到底读了什么；六模型上最强者把所有 observation 清空仍解 75% 未见
      游戏、几乎从不重试环境报失败的动作、被告知虚假位置时掉 27 点成功率。

本仓映射（RD-1 对照，见深读报告）：
- benchmark_claim_probe 管"难≠未知/标题承诺 vs 任务要求"，非"成功率高≠感知了输入"；
- distribution_estimand_probe 管"离线 vs 在线测的估计量不同"，非反事实干预观察通道；
- control_coverage_probe 管"控制点覆盖≠有效/绕过路径"，非 agent 感知通道分离；
- retrieval_grounding_probe 管"声明是否核对来源"，非干预式感知探针；
- 全仓 grep observation edit / counterfactual observation / perceives vs routine /
  false location / Lookout 无探针命中。
- 真缺项：补"成功率≠感知 + 观察清空对照 + action list 泄题 + 失败不重试 + 虚假信息
  扰动 + 双通道分别编辑 + 例程可吸收扰动"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
PRP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag PRP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("PRP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # R1 成功率当感知证据
    "perception_probed": ("PRP.PERCEPTION_PROBED", "用干预式对照测过是否感知输入——成功率不等于感知"),
    "success_as_perception": ("PRP.SUCCESS_AS_PERCEPTION", "高成功率即宣称agent感知了输入——成功率无法区分感知与例程"),
    # R2 观察清空对照
    "observation_ablation_tested": ("PRP.OBSERVATION_ABLATION_TESTED", "清空观察做对照——感知依赖可测"),
    "no_observation_ablation": ("PRP.NO_OBSERVATION_ABLATION", "不清空观察即断言依赖观察——无对照"),
    # R3 action list 泄题
    "auxiliary_channel_checked": ("PRP.AUXILIARY_CHANNEL_CHECKED", "检查过辅助通道是否泄题——感知来源分离"),
    "answer_in_action_list": ("PRP.ANSWER_IN_ACTION_LIST", "答案本在动作列表里——把通道泄露当感知"),
    # R4 失败不重试
    "failure_feedback_used": ("PRP.FAILURE_FEEDBACK_USED", "环境报失败后重试——使用了反馈信号"),
    "failure_feedback_ignored": ("PRP.FAILURE_FEEDBACK_IGNORED", "失败后从不重试——无视环境反馈走例程"),
    # R5 虚假信息扰动
    "counterfactual_perturb_tested": ("PRP.COUNTERFACTUAL_PERTURB_TESTED", "注入虚假信息测掉分——输入依赖可证"),
    "perturb_not_tested": ("PRP.PERTURB_NOT_TESTED", "未注入虚假信息——输入依赖未证"),
    # R6 双通道分别编辑
    "dual_channel_separated": ("PRP.DUAL_CHANNEL_SEPARATED", "分别编辑观察与动作列表——通道贡献可分离"),
    "channels_confounded": ("PRP.CHANNELS_CONFOUNDED", "观察与动作列表未分别干预——通道混淆"),
    # R7 例程可吸收扰动
    "perturbation_unabsorbable": ("PRP.PERTURBATION_UNABSORBABLE", "扰动为例程无法吸收——能真正测感知"),
    "routine_absorbed_perturb": ("PRP.ROUTINE_ABSORBED_PERTURB", "扰动可被固定例程吸收——测不出感知差异"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class PrpVerdict:
    __slots__ = ("subject", "prp_action", "prp_code", "prp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.prp_action = key
        self.prp_code, self.prp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "prp_action": self.prp_action,
                "prp_code": self.prp_code, "prp_message": self.prp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> PrpVerdict:
    return PrpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# R1 成功率当感知证据
def check_success_vs_perception(subject: str, high_success_rate: bool,
                                perception_probed: bool) -> PrpVerdict:
    if _bad_bool(high_success_rate, perception_probed):
        return _mk(subject, "invalid")
    if high_success_rate and not perception_probed:
        return _mk(subject, "success_as_perception")
    return _mk(subject, "perception_probed")


# R2 观察清空对照
def check_observation_ablation(subject: str, claims_uses_observation: bool,
                               observation_ablation_tested: bool) -> PrpVerdict:
    if _bad_bool(claims_uses_observation, observation_ablation_tested):
        return _mk(subject, "invalid")
    if claims_uses_observation and not observation_ablation_tested:
        return _mk(subject, "no_observation_ablation")
    return _mk(subject, "observation_ablation_tested")


# R3 action list 泄题
def check_auxiliary_channel(subject: str, answer_in_auxiliary_channel: bool,
                            auxiliary_channel_checked: bool) -> PrpVerdict:
    if _bad_bool(answer_in_auxiliary_channel, auxiliary_channel_checked):
        return _mk(subject, "invalid")
    if answer_in_auxiliary_channel and not auxiliary_channel_checked:
        return _mk(subject, "answer_in_action_list")
    return _mk(subject, "auxiliary_channel_checked")


# R4 失败不重试
def check_failure_feedback(subject: str, failure_reported: bool,
                           retried_after_failure: bool) -> PrpVerdict:
    if _bad_bool(failure_reported, retried_after_failure):
        return _mk(subject, "invalid")
    if failure_reported and not retried_after_failure:
        return _mk(subject, "failure_feedback_ignored")
    return _mk(subject, "failure_feedback_used")


# R5 虚假信息扰动
def check_counterfactual_perturb(subject: str, input_is_falsifiable: bool,
                                 counterfactual_perturb_tested: bool) -> PrpVerdict:
    if _bad_bool(input_is_falsifiable, counterfactual_perturb_tested):
        return _mk(subject, "invalid")
    if input_is_falsifiable and not counterfactual_perturb_tested:
        return _mk(subject, "perturb_not_tested")
    return _mk(subject, "counterfactual_perturb_tested")


# R6 双通道分别编辑
def check_dual_channel(subject: str, multiple_input_channels: bool,
                       channels_separately_edited: bool) -> PrpVerdict:
    if _bad_bool(multiple_input_channels, channels_separately_edited):
        return _mk(subject, "invalid")
    if multiple_input_channels and not channels_separately_edited:
        return _mk(subject, "channels_confounded")
    return _mk(subject, "dual_channel_separated")


# R7 例程可吸收扰动
def check_routine_perturb(subject: str, perturbation_absorbable: str) -> PrpVerdict:
    if _bad_enum(perturbation_absorbable):
        return _mk(subject, "invalid")
    if perturbation_absorbable == "partial":
        return _mk(subject, "invalid")
    if perturbation_absorbable == "yes":
        return _mk(subject, "routine_absorbed_perturb")
    return _mk(subject, "perturbation_unabsorbable")


_GOOD_CODES = frozenset({
    "PRP.PERCEPTION_PROBED", "PRP.OBSERVATION_ABLATION_TESTED",
    "PRP.AUXILIARY_CHANNEL_CHECKED", "PRP.FAILURE_FEEDBACK_USED",
    "PRP.COUNTERFACTUAL_PERTURB_TESTED", "PRP.DUAL_CHANNEL_SEPARATED",
    "PRP.PERTURBATION_UNABSORBABLE",
})


def audit(subject: str, *, high_success_rate: bool = False, perception_probed: bool = True,
          claims_uses_observation: bool = False, observation_ablation_tested: bool = True,
          answer_in_auxiliary_channel: bool = False, auxiliary_channel_checked: bool = True,
          failure_reported: bool = False, retried_after_failure: bool = True,
          input_is_falsifiable: bool = False, counterfactual_perturb_tested: bool = True,
          multiple_input_channels: bool = False, channels_separately_edited: bool = True,
          perturbation_absorbable: str = "no") -> dict:
    checks = {
        "R1_success_perception": check_success_vs_perception(subject, high_success_rate, perception_probed),
        "R2_observation_ablation": check_observation_ablation(subject, claims_uses_observation, observation_ablation_tested),
        "R3_auxiliary_channel": check_auxiliary_channel(subject, answer_in_auxiliary_channel, auxiliary_channel_checked),
        "R4_failure_feedback": check_failure_feedback(subject, failure_reported, retried_after_failure),
        "R5_counterfactual_perturb": check_counterfactual_perturb(subject, input_is_falsifiable, counterfactual_perturb_tested),
        "R6_dual_channel": check_dual_channel(subject, multiple_input_channels, channels_separately_edited),
        "R7_routine_perturb": check_routine_perturb(subject, perturbation_absorbable),
    }
    invalid = any(v.prp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.prp_code not in _GOOD_CODES and v.prp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "PRP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "R1_success_as_perception_detected": check_success_vs_perception("sc1", True, False).prp_code == "PRP.SUCCESS_AS_PERCEPTION",
        "R2_no_observation_ablation_detected": check_observation_ablation("sc2", True, False).prp_code == "PRP.NO_OBSERVATION_ABLATION",
        "R3_answer_in_action_list_detected": check_auxiliary_channel("sc3", True, False).prp_code == "PRP.ANSWER_IN_ACTION_LIST",
        "R4_failure_feedback_ignored_detected": check_failure_feedback("sc4", True, False).prp_code == "PRP.FAILURE_FEEDBACK_IGNORED",
        "R5_perturb_not_tested_detected": check_counterfactual_perturb("sc5", True, False).prp_code == "PRP.PERTURB_NOT_TESTED",
        "R6_channels_confounded_detected": check_dual_channel("sc6", True, False).prp_code == "PRP.CHANNELS_CONFOUNDED",
        "R7_routine_absorbed_detected": check_routine_perturb("sc7", "yes").prp_code == "PRP.ROUTINE_ABSORBED_PERTURB",
        "R1_clean": check_success_vs_perception("sc1c", True, True).prp_code == "PRP.PERCEPTION_PROBED",
        "R4_clean": check_failure_feedback("sc4c", True, True).prp_code == "PRP.FAILURE_FEEDBACK_USED",
        "literal_enum_rejected": check_routine_perturb("sc8", "maybe").prp_code == "PRP.INVALID_INPUT",
        "int_as_bool_rejected": check_success_vs_perception("sc9", 1, True).prp_code == "PRP.INVALID_INPUT",
        "partial_rejected": check_routine_perturb("sc10", "partial").prp_code == "PRP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", high_success_rate=True, perception_probed=False,
                                    claims_uses_observation=True, observation_ablation_tested=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "PRP_PROBE_SCORED" if ok else "PRP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
