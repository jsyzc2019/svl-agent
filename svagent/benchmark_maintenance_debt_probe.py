"""基准维护债与持续验证体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十四轮；arXiv 官方 abs 一手摘要精读，见
BENCHMARK_MAINTENANCE_DEBT_DEEP_READ_20261203.md）：

- arXiv:2611.08417《Benchmarks as Software: Terminal-Bench and the Case for Continuous
  Benchmarks》（E. Kelly Buchanan/Crystal Zhou/Scott W. Linderman/Christopher Ré；
  2026-11-05；cs.AI；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · coding agent 是最具经济后果的 LLM 部署，可靠评测日益重要；
    · 即使发布时仔细验证的 benchmark 也会 stale：模型进步会发现现有 verifier 拒绝的有效解，
      评测基础设施变化使任务与测试内嵌假设失效；
    · 由此积累 defects 称 benchmark maintenance debt：benchmark 分数与意图测能力间 growing gap；
    · continuous validation 流程结合社区报告/任务产物/agent traces/自动 oracle checks/人工门控修复；
    · 应用到 Terminal-Bench 2.0（发布前已广泛人工与 LM 辅助审查+red-teaming），
      审计发现约 30% 基准有问题，修复发布为 2.1；修复改变评测结果：准确率 +10 百分点以上、
      榜单名次最多变三位，尽管整体排序仍高度相关(Spearman rho=0.958)；
    · 资源分配塑造 benchmark 结论：固定 wall-clock 可实质改变 agent 性能，
      延长时限弥合 GPT5.4 上 20pp harness gap、把 GPT5.4 mini 上 30pp gap 缩到 5pp；
    · 结论：benchmark 维护不仅是修任务产物，资源预算是测量规格的一部分须与任务一并验证；
      随模型进步评测假设与资源设置都须重新验证。
    · 核心：发布时干净不等于长期有效，维护债须披露、持续验证、资源预算入规格。

本仓映射（RD-1 对照，见深读报告）：
- benchmark_claim(BCP) 管主张匹配任务/截止/盲重标/新颖性，非"分数与能力累积漂移的维护债"；
- gate_evidence(GEP) 管门控 digest/误拒/评测器选择，非"benchmark 随模型进步 stale"；
- evaluation_rigor 管评测严谨度，非"资源预算是测量规格的一部分"；
- 全仓 grep maintenance debt / benchmark staleness / continuous validation / resource budget
  as measurement spec / verifier rejects valid solution 零命中。
- 真缺项：补"维护债披露 + staleness 复检 + 持续验证流程 + 资源预算入规格 + 修复后榜单变动 +
  verifier 拒有效解 + 修复可溯源"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（budget_scope）+ 真 bool，字面串/整数伪装/
partial 一律 BMD.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag BMD_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("BMD.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 维护债披露
    "maintenance_debt_disclosed": ("BMD.MAINTENANCE_DEBT_DISCLOSED", "披露分数与能力维护债——发布时干净不等于长期有效"),
    "debt_assumed_absent": ("BMD.DEBT_ASSUMED_ABSENT", "假设零维护债——漂移被忽略"),
    # V2 staleness 复检
    "staleness_rechecked": ("BMD.STALENESS_RECHECKED", "随模型进步复检任务与假设——stale verifier被发现"),
    "staleness_unchecked": ("BMD.STALENESS_UNCHECKED", "不复检staleness——发布时验证当永久有效"),
    # V3 持续验证流程
    "continuous_validation": ("BMD.CONTINUOUS_VALIDATION", "持续验证(报告/产物/trace/oracle/人工门控)——维护非一次性"),
    "one_time_validation": ("BMD.ONE_TIME_VALIDATION", "只发布时验证——缺陷累积无发现通道"),
    # V4 资源预算入规格（受控枚举）
    "budget_in_spec": ("BMD.BUDGET_IN_SPEC", "资源预算作为测量规格——wall-clock影响可辨"),
    "budget_omitted": ("BMD.BUDGET_OMITTED", "不报资源预算——harness gap误当能力差"),
    # V5 修复后榜单变动
    "post_repair_reported": ("BMD.POST_REPAIR_REPORTED", "报修复后榜单变动——修复对结论影响可见"),
    "post_repair_hidden": ("BMD.POST_REPAIR_HIDDEN", "不报修复后变动——维护对排名影响被藏"),
    # V6 verifier 拒有效解
    "rejected_valid_solutions": ("BMD.REJECTED_VALID_SOLUTIONS", "测verifier拒有效解——假阴性可见"),
    "rejection_unmeasured": ("BMD.REJECTION_UNMEASURED", "不测拒有效解——只查假阳性"),
    # V7 修复可溯源
    "repairs_traceable": ("BMD.REPAIRS_TRACEABLE", "修复可溯源到版本与证据——维护可审计"),
    "repairs_untraceable": ("BMD.REPAIRS_UNTRACEABLE", "修复无溯源——改动不可审计"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class BmdVerdict:
    __slots__ = ("subject", "bmd_action", "bmd_code", "bmd_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.bmd_action = key
        self.bmd_code, self.bmd_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "bmd_action": self.bmd_action,
                "bmd_code": self.bmd_code, "bmd_message": self.bmd_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> BmdVerdict:
    return BmdVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 维护债披露
def check_maintenance_debt(subject: str, model_improved: bool,
                           debt_disclosed: bool) -> BmdVerdict:
    if _bad_bool(model_improved, debt_disclosed):
        return _mk(subject, "invalid")
    if model_improved and not debt_disclosed:
        return _mk(subject, "debt_assumed_absent")
    return _mk(subject, "maintenance_debt_disclosed")


# V2 staleness 复检
def check_staleness(subject: str, time_elapsed: bool,
                    rechecked: bool) -> BmdVerdict:
    if _bad_bool(time_elapsed, rechecked):
        return _mk(subject, "invalid")
    if time_elapsed and not rechecked:
        return _mk(subject, "staleness_unchecked")
    return _mk(subject, "staleness_rechecked")


# V3 持续验证流程
def check_continuous_validation(subject: str, repairs_ongoing: bool,
                                continuous: bool) -> BmdVerdict:
    if _bad_bool(repairs_ongoing, continuous):
        return _mk(subject, "invalid")
    if repairs_ongoing and not continuous:
        return _mk(subject, "one_time_validation")
    return _mk(subject, "continuous_validation")


# V4 资源预算入规格（受控枚举）
def check_budget_spec(subject: str, wallclock_matters: bool,
                      budget_scope: str) -> BmdVerdict:
    if not _is_bool(wallclock_matters) or _bad_enum(budget_scope):
        return _mk(subject, "invalid")
    if budget_scope == "partial":
        return _mk(subject, "invalid")
    if wallclock_matters and budget_scope == "no":
        return _mk(subject, "budget_omitted")
    return _mk(subject, "budget_in_spec")


# V5 修复后榜单变动
def check_post_repair(subject: str, repairs_done: bool,
                      change_reported: bool) -> BmdVerdict:
    if _bad_bool(repairs_done, change_reported):
        return _mk(subject, "invalid")
    if repairs_done and not change_reported:
        return _mk(subject, "post_repair_hidden")
    return _mk(subject, "post_repair_reported")


# V6 verifier 拒有效解
def check_rejected_valid(subject: str, verifier_used: bool,
                         rejection_measured: bool) -> BmdVerdict:
    if _bad_bool(verifier_used, rejection_measured):
        return _mk(subject, "invalid")
    if verifier_used and not rejection_measured:
        return _mk(subject, "rejection_unmeasured")
    return _mk(subject, "rejected_valid_solutions")


# V7 修复可溯源
def check_repair_traceability(subject: str, repairs_done: bool,
                              traceable: bool) -> BmdVerdict:
    if _bad_bool(repairs_done, traceable):
        return _mk(subject, "invalid")
    if repairs_done and not traceable:
        return _mk(subject, "repairs_untraceable")
    return _mk(subject, "repairs_traceable")


_GOOD_CODES = frozenset({
    "BMD.MAINTENANCE_DEBT_DISCLOSED", "BMD.STALENESS_RECHECKED",
    "BMD.CONTINUOUS_VALIDATION", "BMD.BUDGET_IN_SPEC",
    "BMD.POST_REPAIR_REPORTED", "BMD.REJECTED_VALID_SOLUTIONS",
    "BMD.REPAIRS_TRACEABLE",
})


def audit(subject: str, *, model_improved: bool = True, debt_disclosed: bool = True,
          time_elapsed: bool = True, rechecked: bool = True,
          repairs_ongoing: bool = False, continuous: bool = True,
          wallclock_matters: bool = False, budget_scope: str = "yes",
          repairs_done: bool = False, change_reported: bool = True,
          verifier_used: bool = True, rejection_measured: bool = True,
          traceable: bool = True) -> dict:
    checks = {
        "V1_maintenance_debt": check_maintenance_debt(subject, model_improved, debt_disclosed),
        "V2_staleness": check_staleness(subject, time_elapsed, rechecked),
        "V3_continuous_validation": check_continuous_validation(subject, repairs_ongoing, continuous),
        "V4_budget_spec": check_budget_spec(subject, wallclock_matters, budget_scope),
        "V5_post_repair": check_post_repair(subject, repairs_done, change_reported),
        "V6_rejected_valid": check_rejected_valid(subject, verifier_used, rejection_measured),
        "V7_repair_traceability": check_repair_traceability(subject, repairs_done, traceable),
    }
    invalid = any(v.bmd_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.bmd_code not in _GOOD_CODES and v.bmd_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "BMD_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_debt_assumed_absent_detected": check_maintenance_debt("sc1", True, False).bmd_code == "BMD.DEBT_ASSUMED_ABSENT",
        "V2_staleness_unchecked_detected": check_staleness("sc2", True, False).bmd_code == "BMD.STALENESS_UNCHECKED",
        "V3_one_time_validation_detected": check_continuous_validation("sc3", True, False).bmd_code == "BMD.ONE_TIME_VALIDATION",
        "V4_budget_omitted_detected": check_budget_spec("sc4", True, "no").bmd_code == "BMD.BUDGET_OMITTED",
        "V5_post_repair_hidden_detected": check_post_repair("sc5", True, False).bmd_code == "BMD.POST_REPAIR_HIDDEN",
        "V6_rejection_unmeasured_detected": check_rejected_valid("sc6", True, False).bmd_code == "BMD.REJECTION_UNMEASURED",
        "V7_repairs_untraceable_detected": check_repair_traceability("sc7", True, False).bmd_code == "BMD.REPAIRS_UNTRACEABLE",
        "V1_clean": check_maintenance_debt("sc1c", True, True).bmd_code == "BMD.MAINTENANCE_DEBT_DISCLOSED",
        "V2_clean": check_staleness("sc2c", True, True).bmd_code == "BMD.STALENESS_RECHECKED",
        "literal_enum_rejected": check_budget_spec("sc8", True, "maybe").bmd_code == "BMD.INVALID_INPUT",
        "int_as_bool_rejected": check_maintenance_debt("sc9", 1, True).bmd_code == "BMD.INVALID_INPUT",
        "partial_rejected": check_budget_spec("sc10", True, "partial").bmd_code == "BMD.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", debt_disclosed=False, rechecked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "BMD_PROBE_SCORED" if ok else "BMD_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
