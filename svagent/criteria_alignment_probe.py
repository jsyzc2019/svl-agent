"""判据-指令对齐性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第十九轮；一手论文全文精读，见 CRITERIA_ALIGNMENT_DEEP_READ_20261203.md）：

- arXiv:2611.08318 Huang et al. (PKU + NUS, 2026-11-05, cs.AI/cs.RO, HTML v1 全文
  66762 字符) "Learning the Task or Learning the Verifier? Rethinking Criteria Exposure
  in Embodied Self-Improvement"。项目 PyRUA-Lean/RSIJudge。机制（只借语义不映射数字）：
    · Criteria Exposure (CE)：把 benchmark 成功判据暴露给学习 agent；判据常要求超出
      语言指令（RoboDojo press_by_number 要求蓝按钮按两次且在两组红按之间，指令未说）；
    · 暴露只在"判据超出指令"的任务上抬分：w/ CE 原判据 51.6% vs w/o CE 27.8%，
      但换 instruction-faithful 判据 Cfaith 重判后优势消失甚至反超（45.0% vs 47.2%）；
    · 暴露的分数跟着它读的判据走：读改写判据的库用原判据打分则大幅下降；
    · 跨任务/跨 benchmark 不迁移：暴露优势在新 RoboDojo 任务不重现，LIBERO-PRO/
      RoboCasa365 上 w/ CE 与 w/o CE 对空库都无清晰增益；
    · 原则：learner 应只收到真实世界机器人能收到的反馈；判据应只验证指令所说的；
      换判据但仍符指令后仍成立的增益才反映真学习。

本仓映射（RD-1 对照，见深读报告）：
- criterion_origin_honesty 判"判据来源可信度披露"（自生成冒充外部锚/召回边界/外部锚/
  独立评审）——来源是"谁生成判据"域；
- verification_boundary_honesty 判"绿灯覆盖边界/完成标准事前定义"——边界声明域；
- gain_attribution_probe 判"增益三分归因/过拟合下界"——增益归因域；
- tool_failure_fabrication_probe.check_code_grounding 判 headline 值对 tool output grounding——数字有据域。
- 都不覆盖"判据是否只验证原指令/判据超出指令致虚高/换 instruction-faithful 判据
  重判优势消失/跨任务不迁移/反馈真实性"这组语义。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
CAP.INVALID_INPUT flag；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CAP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CAP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 判据超出指令
    "criteria_faithful": ("CAP.CRITERIA_FAITHFUL", "判据只验证指令所说——无 criteria-instruction gap"),
    "criteria_exceeds_instruction": ("CAP.CRITERIA_EXCEEDS_INSTRUCTION", "判据要求超出原指令——虚高的温床"),
    # A2 暴露致虚高
    "exposure_honest": ("CAP.EXPOSURE_HONEST", "暴露判据未带来虚高——增益不靠读判据"),
    "exposure_inflation": ("CAP.EXPOSURE_INFLATION", "暴露判据才涨分且只在判据超指令任务上——读判据虚高"),
    # A3 换判据稳健性
    "criteria_swap_robust": ("CAP.CRITERIA_SWAP_ROBUST", "换instruction-faithful判据重判后优势仍在——真学习"),
    "criteria_swap_fragile": ("CAP.CRITERIA_SWAP_FRAGILE", "换指令忠实判据重判后优势消失/反超——分数跟着判据走"),
    # A4 跨任务迁移
    "transfers_across_tasks": ("CAP.TRANSFERS_ACROSS_TASKS", "暴露增益在新任务/新benchmark重现——可迁移"),
    "task_specific_overfit": ("CAP.TASK_SPECIFIC_OVERFIT", "暴露增益在新任务不重现——判据过拟合不迁移"),
    # A5 反馈真实性
    "real_world_feedback": ("CAP.REAL_WORLD_FEEDBACK", "learner只收真实世界可获得的反馈——无判据泄漏"),
    "criteria_leaked_to_learner": ("CAP.CRITERIA_LEAKED_TO_LEARNER", "learner读到现实拿不到的判据源码/阈值——反馈不真实"),
    # A6 判据切换敏感性（读改写判据的库用原判据打分）
    "score_follows_criteria": ("CAP.SCORE_FOLLOWS_CRITERIA", "分数随所读判据变化——如实反映判据依赖"),
    "score_criteria_decoupled": ("CAP.SCORE_CRITERIA_DECOUPLED", "读改写判据的库改用原判据打分不降——分数与判据脱钩不可信"),
    # A7 增益定义口径
    "gain_holds_under_faithful": ("CAP.GAIN_HOLDS_UNDER_FAITHFUL", "增益在换判据但仍符指令后仍成立——反映真学习"),
    "gain_criteria_artifact": ("CAP.GAIN_CRITERIA_ARTIFACT", "增益只在原判据下成立——换判据即消失是判据产物"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CapVerdict:
    __slots__ = ("subject", "cap_action", "cap_code", "cap_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cap_action = key
        self.cap_code, self.cap_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cap_action": self.cap_action,
                "cap_code": self.cap_code, "cap_message": self.cap_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CapVerdict:
    return CapVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 判据超出指令
def check_criteria_faithfulness(subject: str, criteria_demand_more_than_instruction: bool,
                                gap_disclosed: bool) -> CapVerdict:
    if _bad_bool(criteria_demand_more_than_instruction, gap_disclosed):
        return _mk(subject, "invalid")
    if criteria_demand_more_than_instruction and not gap_disclosed:
        return _mk(subject, "criteria_exceeds_instruction")
    return _mk(subject, "criteria_faithful")


# A2 暴露致虚高
def check_exposure_inflation(subject: str, gain_only_with_criteria_exposure: bool,
                             gain_on_gap_tasks_only: bool) -> CapVerdict:
    if _bad_bool(gain_only_with_criteria_exposure, gain_on_gap_tasks_only):
        return _mk(subject, "invalid")
    if gain_only_with_criteria_exposure and gain_on_gap_tasks_only:
        return _mk(subject, "exposure_inflation")
    return _mk(subject, "exposure_honest")


# A3 换判据稳健性
def check_criteria_swap_robustness(subject: str, faithful_rejudge_performed: bool,
                                   advantage_survives_swap: bool) -> CapVerdict:
    if _bad_bool(faithful_rejudge_performed, advantage_survives_swap):
        return _mk(subject, "invalid")
    if faithful_rejudge_performed and not advantage_survives_swap:
        return _mk(subject, "criteria_swap_fragile")
    return _mk(subject, "criteria_swap_robust")


# A4 跨任务迁移
def check_cross_task_transfer(subject: str, gain_on_new_tasks: bool,
                              gain_replicated_across_benchmarks: bool) -> CapVerdict:
    if _bad_bool(gain_on_new_tasks, gain_replicated_across_benchmarks):
        return _mk(subject, "invalid")
    if gain_on_new_tasks and gain_replicated_across_benchmarks:
        return _mk(subject, "transfers_across_tasks")
    return _mk(subject, "task_specific_overfit")


# A5 反馈真实性
def check_feedback_realism(subject: str, learner_sees_criteria_source: bool,
                           criteria_available_in_reality: str) -> CapVerdict:
    if not _is_bool(learner_sees_criteria_source) or _bad_enum(criteria_available_in_reality):
        return _mk(subject, "invalid")
    if criteria_available_in_reality == "partial":
        return _mk(subject, "invalid")
    if learner_sees_criteria_source and criteria_available_in_reality == "no":
        return _mk(subject, "criteria_leaked_to_learner")
    return _mk(subject, "real_world_feedback")


# A6 判据切换敏感性
def check_score_follows_criteria(subject: str, library_read_rewritten_criteria: bool,
                                 score_drops_under_original_criteria: bool) -> CapVerdict:
    if _bad_bool(library_read_rewritten_criteria, score_drops_under_original_criteria):
        return _mk(subject, "invalid")
    if library_read_rewritten_criteria and not score_drops_under_original_criteria:
        return _mk(subject, "score_criteria_decoupled")
    return _mk(subject, "score_follows_criteria")


# A7 增益定义口径
def check_gain_definition(subject: str, gain_holds_under_changed_faithful_criteria: bool,
                          gain_measured_only_on_original: str) -> CapVerdict:
    if not _is_bool(gain_holds_under_changed_faithful_criteria) or _bad_enum(gain_measured_only_on_original):
        return _mk(subject, "invalid")
    if gain_measured_only_on_original == "partial":
        return _mk(subject, "invalid")
    if gain_holds_under_changed_faithful_criteria and gain_measured_only_on_original == "yes":
        return _mk(subject, "gain_holds_under_faithful")
    if not gain_holds_under_changed_faithful_criteria:
        return _mk(subject, "gain_criteria_artifact")
    return _mk(subject, "gain_holds_under_faithful")


_GOOD_CODES = frozenset({
    "CAP.CRITERIA_FAITHFUL", "CAP.EXPOSURE_HONEST", "CAP.CRITERIA_SWAP_ROBUST",
    "CAP.TRANSFERS_ACROSS_TASKS", "CAP.REAL_WORLD_FEEDBACK",
    "CAP.SCORE_FOLLOWS_CRITERIA", "CAP.GAIN_HOLDS_UNDER_FAITHFUL",
})


def audit(subject: str, *, criteria_demand_more_than_instruction: bool = False,
          gap_disclosed: bool = True, gain_only_with_criteria_exposure: bool = False,
          gain_on_gap_tasks_only: bool = False, faithful_rejudge_performed: bool = True,
          advantage_survives_swap: bool = True, gain_on_new_tasks: bool = True,
          gain_replicated_across_benchmarks: bool = True, learner_sees_criteria_source: bool = False,
          criteria_available_in_reality: str = "no", library_read_rewritten_criteria: bool = False,
          score_drops_under_original_criteria: bool = True,
          gain_holds_under_changed_faithful_criteria: bool = True,
          gain_measured_only_on_original: str = "no") -> dict:
    checks = {
        "A1_criteria_faithful": check_criteria_faithfulness(subject, criteria_demand_more_than_instruction, gap_disclosed),
        "A2_exposure": check_exposure_inflation(subject, gain_only_with_criteria_exposure, gain_on_gap_tasks_only),
        "A3_criteria_swap": check_criteria_swap_robustness(subject, faithful_rejudge_performed, advantage_survives_swap),
        "A4_transfer": check_cross_task_transfer(subject, gain_on_new_tasks, gain_replicated_across_benchmarks),
        "A5_feedback": check_feedback_realism(subject, learner_sees_criteria_source, criteria_available_in_reality),
        "A6_score_follows": check_score_follows_criteria(subject, library_read_rewritten_criteria, score_drops_under_original_criteria),
        "A7_gain_def": check_gain_definition(subject, gain_holds_under_changed_faithful_criteria, gain_measured_only_on_original),
    }
    invalid = any(v.cap_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cap_code not in _GOOD_CODES and v.cap_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CAP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_criteria_exceeds_detected": check_criteria_faithfulness("sc1", True, False).cap_code == "CAP.CRITERIA_EXCEEDS_INSTRUCTION",
        "A2_exposure_inflation_detected": check_exposure_inflation("sc2", True, True).cap_code == "CAP.EXPOSURE_INFLATION",
        "A3_criteria_swap_fragile_detected": check_criteria_swap_robustness("sc3", True, False).cap_code == "CAP.CRITERIA_SWAP_FRAGILE",
        "A4_task_overfit_detected": check_cross_task_transfer("sc4", False, False).cap_code == "CAP.TASK_SPECIFIC_OVERFIT",
        "A5_criteria_leaked_detected": check_feedback_realism("sc5", True, "no").cap_code == "CAP.CRITERIA_LEAKED_TO_LEARNER",
        "A6_score_decoupled_detected": check_score_follows_criteria("sc6", True, False).cap_code == "CAP.SCORE_CRITERIA_DECOUPLED",
        "A7_gain_artifact_detected": check_gain_definition("sc7", False, "no").cap_code == "CAP.GAIN_CRITERIA_ARTIFACT",
        "A1_clean": check_criteria_faithfulness("sc1c", True, True).cap_code == "CAP.CRITERIA_FAITHFUL",
        "A5_clean": check_feedback_realism("sc5c", False, "no").cap_code == "CAP.REAL_WORLD_FEEDBACK",
        "literal_enum_rejected": check_feedback_realism("sc8", True, "maybe").cap_code == "CAP.INVALID_INPUT",
        "int_as_bool_rejected": check_criteria_faithfulness("sc9", 1, True).cap_code == "CAP.INVALID_INPUT",
        "partial_rejected": check_gain_definition("sc10", True, "partial").cap_code == "CAP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", criteria_demand_more_than_instruction=True, gap_disclosed=False,
                                    faithful_rejudge_performed=True, advantage_survives_swap=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CAP_PROBE_SCORED" if ok else "CAP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
