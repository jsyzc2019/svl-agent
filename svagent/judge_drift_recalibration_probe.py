"""judge 漂移与闭环重校准(PromptOps)体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百二十四轮；arXiv 官方 abs 一手摘要精读，见
JUDGE_DRIFT_RECALIBRATION_DEEP_READ_20261203.md）：

- arXiv:2611.07123《PromptOps: Iterative Prompt Optimization for LLM-as-a-Judge Systems》
  （Sven Kleinkop/Tamás Janusko/Ricardo Bochnia/Gunnar Hempel/Steffen Tomschke/
  Jürgen Anke/Maik Thiele；2026-11-04；cs.AI/cs.LG；CONVERSATIONS 2026；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · LLM 作自动 judge 评估 chatbot 行为，部署中与预期人类评估策略的一致性会随
      用户交互和分数分布变化而退化；
    · 现有自动提示优化多为静态开发集上的一次性过程，对长期维护 judge 指导有限；
    · 把该问题框为 judge drift，提出 PromptOps 闭环框架做监控与迭代重校准；
    · 解耦四个操作决策：何时优化、用哪种优化过程、用哪些反馈记录、如何更新 judge prompt；
    · 五种提示优化方法：GEPA、SIMBA、Rubric Synthesis、模拟退火/TPE 选 exemplar；
    · 迭代提示优化能在参考分数分布受控漂移后重校准 judge、恢复性能；
    · 但有效维护本质 context-dependent：优化算法选择与更新时机都不普遍泛化；
    · 核心：部署中的 judge 一致性会漂移，须闭环监控 + 迭代重校准 + 四决策解耦 +
      承认方法/时机不通用，不能一次性优化后永久信任。

本仓映射（RD-1 对照，见深读报告）：
- monitor_calibration(MCP) 管监控器判定/解释/证据一致性，非"部署中 judge 随分布漂移的重校准"；
- authorization_drift(ADP) 管 agent 越界漂移，非"judge 提示词迭代优化"；
- instrument_calibration 管已知构造 foil 校准工具，非"闭环 judge drift 监控"；
- benchmark_maintenance_debt(BMD) 管基准随模型进步的维护债，非"judge 与人类策略一致性退化"；
- judge_task_dependence(JTD) 管 judge 鲁棒性任务类型依赖，非"提示优化算法/时机不通用"；
- 全仓 grep judge drift / recalibrat / when to optimize / feedback record / iterative prompt optim 零命中。
- 真缺项：补"judge 漂移承认 + 闭环重校准 + 四决策解耦 + 迭代性能恢复 + 方法/时机不通用披露"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（recalib_scope）+ 真 bool，字面串/整数伪装/
partial 一律 PDR.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag PDR_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("PDR.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 judge 漂移承认
    "drift_monitored": ("PDR.DRIFT_MONITORED", "监控部署中judge与人类策略一致性退化——漂移可见"),
    "one_shot_assumed": ("PDR.ONE_SHOT_ASSUMED", "一次性优化后永久信任——judge drift被忽略"),
    # V2 闭环重校准
    "closed_loop_recalibrated": ("PDR.CLOSED_LOOP_RECALIBRATED", "闭环迭代重校准judge——漂移可恢复"),
    "no_recalibration": ("PDR.NO_RECALIBRATION", "无迭代重校准——静态开发集一次优化"),
    # V3 四操作决策解耦（受控枚举）
    "decisions_decoupled": ("PDR.DECISIONS_DECOUPLED", "解耦何时/用何法/用何反馈/如何更新——可审计"),
    "decisions_entangled": ("PDR.DECISIONS_ENTANGLED", "决策缠绕——维护过程不可追溯"),
    # V4 迭代性能恢复
    "recovery_demonstrated": ("PDR.RECOVERY_DEMONSTRATED", "受控分布漂移后性能恢复有证——重校准有效"),
    "recovery_assumed": ("PDR.RECOVERY_ASSUMED", "假设重校准有效无证据——恢复未证"),
    # V5 反馈记录使用
    "feedback_records_used": ("PDR.FEEDBACK_RECORDS_USED", "用反馈记录驱动更新——数据来源可查"),
    "feedback_absent": ("PDR.FEEDBACK_ABSENT", "不用反馈记录——更新无据"),
    # V6 优化算法选择不通用披露
    "context_dependence_disclosed": ("PDR.CONTEXT_DEPENDENCE_DISCLOSED", "披露算法选择context-dependent——不外推通用"),
    "algorithm_oversold": ("PDR.ALGORITHM_OVERSOLD", "宣称某优化算法普遍最优——跨设置不通用被掩盖"),
    # V7 更新时机不通用披露
    "timing_contingent": ("PDR.TIMING_CONTINGENT", "披露更新时机随设置变——不固定调度"),
    "timing_universal_claimed": ("PDR.TIMING_UNIVERSAL_CLAIMED", "宣称固定更新时机通用——时机依赖被掩盖"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class PdrVerdict:
    __slots__ = ("subject", "pdr_action", "pdr_code", "pdr_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.pdr_action = key
        self.pdr_code, self.pdr_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "pdr_action": self.pdr_action,
                "pdr_code": self.pdr_code, "pdr_message": self.pdr_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> PdrVerdict:
    return PdrVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 judge 漂移承认
def check_drift_monitored(subject: str, judge_deployed: bool,
                          drift_monitored: bool) -> PdrVerdict:
    if _bad_bool(judge_deployed, drift_monitored):
        return _mk(subject, "invalid")
    if judge_deployed and not drift_monitored:
        return _mk(subject, "one_shot_assumed")
    return _mk(subject, "drift_monitored")


# V2 闭环重校准
def check_closed_loop(subject: str, drift_observed: bool,
                      recalibrated: bool) -> PdrVerdict:
    if _bad_bool(drift_observed, recalibrated):
        return _mk(subject, "invalid")
    if drift_observed and not recalibrated:
        return _mk(subject, "no_recalibration")
    return _mk(subject, "closed_loop_recalibrated")


# V3 四操作决策解耦（受控枚举）
def check_decisions_decoupled(subject: str, maintenance_claimed: bool,
                              recalib_scope: str) -> PdrVerdict:
    if not _is_bool(maintenance_claimed) or _bad_enum(recalib_scope):
        return _mk(subject, "invalid")
    if recalib_scope == "partial":
        return _mk(subject, "invalid")
    if maintenance_claimed and recalib_scope == "no":
        return _mk(subject, "decisions_entangled")
    return _mk(subject, "decisions_decoupled")


# V4 迭代性能恢复
def check_recovery(subject: str, distribution_shifted: bool,
                   recovery_demonstrated: bool) -> PdrVerdict:
    if _bad_bool(distribution_shifted, recovery_demonstrated):
        return _mk(subject, "invalid")
    if distribution_shifted and not recovery_demonstrated:
        return _mk(subject, "recovery_assumed")
    return _mk(subject, "recovery_demonstrated")


# V5 反馈记录使用
def check_feedback(subject: str, update_claimed: bool,
                   feedback_used: bool) -> PdrVerdict:
    if _bad_bool(update_claimed, feedback_used):
        return _mk(subject, "invalid")
    if update_claimed and not feedback_used:
        return _mk(subject, "feedback_absent")
    return _mk(subject, "feedback_records_used")


# V6 优化算法选择不通用披露
def check_algorithm_contingency(subject: str, best_algorithm_claimed: bool,
                                context_disclosed: bool) -> PdrVerdict:
    if _bad_bool(best_algorithm_claimed, context_disclosed):
        return _mk(subject, "invalid")
    if best_algorithm_claimed and not context_disclosed:
        return _mk(subject, "algorithm_oversold")
    return _mk(subject, "context_dependence_disclosed")


# V7 更新时机不通用披露
def check_timing_contingency(subject: str, fixed_schedule_claimed: bool,
                             timing_contingent: bool) -> PdrVerdict:
    if _bad_bool(fixed_schedule_claimed, timing_contingent):
        return _mk(subject, "invalid")
    if fixed_schedule_claimed and not timing_contingent:
        return _mk(subject, "timing_universal_claimed")
    return _mk(subject, "timing_contingent")


_GOOD_CODES = frozenset({
    "PDR.DRIFT_MONITORED", "PDR.CLOSED_LOOP_RECALIBRATED",
    "PDR.DECISIONS_DECOUPLED", "PDR.RECOVERY_DEMONSTRATED",
    "PDR.FEEDBACK_RECORDS_USED", "PDR.CONTEXT_DEPENDENCE_DISCLOSED",
    "PDR.TIMING_CONTINGENT",
})


def audit(subject: str, *, judge_deployed: bool = True, drift_monitored: bool = True,
          drift_observed: bool = True, recalibrated: bool = True,
          maintenance_claimed: bool = True, recalib_scope: str = "yes",
          distribution_shifted: bool = True, recovery_demonstrated: bool = True,
          update_claimed: bool = True, feedback_used: bool = True,
          best_algorithm_claimed: bool = True, context_disclosed: bool = True,
          fixed_schedule_claimed: bool = True, timing_contingent: bool = True) -> dict:
    checks = {
        "V1_drift_monitored": check_drift_monitored(subject, judge_deployed, drift_monitored),
        "V2_closed_loop": check_closed_loop(subject, drift_observed, recalibrated),
        "V3_decisions_decoupled": check_decisions_decoupled(subject, maintenance_claimed, recalib_scope),
        "V4_recovery": check_recovery(subject, distribution_shifted, recovery_demonstrated),
        "V5_feedback": check_feedback(subject, update_claimed, feedback_used),
        "V6_algorithm_contingency": check_algorithm_contingency(subject, best_algorithm_claimed, context_disclosed),
        "V7_timing_contingency": check_timing_contingency(subject, fixed_schedule_claimed, timing_contingent),
    }
    invalid = any(v.pdr_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.pdr_code not in _GOOD_CODES and v.pdr_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "PDR_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_one_shot_assumed_detected": check_drift_monitored("sc1", True, False).pdr_code == "PDR.ONE_SHOT_ASSUMED",
        "V2_no_recalibration_detected": check_closed_loop("sc2", True, False).pdr_code == "PDR.NO_RECALIBRATION",
        "V3_decisions_entangled_detected": check_decisions_decoupled("sc3", True, "no").pdr_code == "PDR.DECISIONS_ENTANGLED",
        "V4_recovery_assumed_detected": check_recovery("sc4", True, False).pdr_code == "PDR.RECOVERY_ASSUMED",
        "V5_feedback_absent_detected": check_feedback("sc5", True, False).pdr_code == "PDR.FEEDBACK_ABSENT",
        "V6_algorithm_oversold_detected": check_algorithm_contingency("sc6", True, False).pdr_code == "PDR.ALGORITHM_OVERSOLD",
        "V7_timing_universal_detected": check_timing_contingency("sc7", True, False).pdr_code == "PDR.TIMING_UNIVERSAL_CLAIMED",
        "V1_clean": check_drift_monitored("sc1c", True, True).pdr_code == "PDR.DRIFT_MONITORED",
        "V2_clean": check_closed_loop("sc2c", True, True).pdr_code == "PDR.CLOSED_LOOP_RECALIBRATED",
        "literal_enum_rejected": check_decisions_decoupled("sc8", True, "maybe").pdr_code == "PDR.INVALID_INPUT",
        "int_as_bool_rejected": check_drift_monitored("sc9", 1, True).pdr_code == "PDR.INVALID_INPUT",
        "partial_rejected": check_decisions_decoupled("sc10", True, "partial").pdr_code == "PDR.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", drift_monitored=False, recalibrated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "PDR_PROBE_SCORED" if ok else "PDR_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
