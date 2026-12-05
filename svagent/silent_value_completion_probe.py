"""隐性价值补全只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第六十一轮；一手 arXiv 官方 abs 摘要精读，见
SILENT_VALUE_COMPLETION_DEEP_READ_20261203.md）：

- arXiv:2611.28940《When Rubrics Do Not Decide: Silent Value Completion in LLM
  Evaluation》（Zhuangzhuang Pan / Yan Xia / Kaiwen Lei / Chee Seng Chan，
  2026-11-21；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 多标准 LLM judge 常在未指定冲突标准如何消解时就评估响应，即使在精确标准分下赢家也
      未定；不声明必需的权衡前提就下严格裁决 = silent value completion；
    · TradeoffBench 把规则执行与响应评分分离以隔离该失败；权威标准向量上六个开源非推理
      judge 全过 dominance 与 equality control，却在 9%-81% 的 1,345 个冲突上选无支持的
      赢家；所有 577 个 order-stable 选择遵循一个被明确禁止的多数规则；
    · reasoning 配置在显式规则下把匿名向量违规降到 9,720 判断中 2 个，但无法弥合被省略的
      权衡或分歧的分量评分；
    · 未指定权衡的原始文本上 GPT-6.1-sol 在 400 个已核冲突中 29.8% 省略完成前提；即使在
      显式规则下四个 reasoning judge 仍在有效呈现的多数上出严格裁决；
    · identified-first evaluation：把 specification support / explicit completion / target
      agreement 分离审计；MultiPref 审计中 peer-mean 替换把方向分歧从 0.6% 抬到 28.8%，
      单 peer ablation 确认 29.38 点差距排除平均化原因。

本仓映射（RD-1 对照，见深读报告）：
- criteria_alignment_probe 管判据是否超指令 / 暴露膨胀 / swap 鲁棒，非"标准冲突时未声明
  权衡前提即裁决"；
- honesty_bug_probe 管声明与自身判断立场冲突，非价值补全前提缺失；
- judge_invariance_probe 管 label-free 不变性（顺序/位置），非冲突标准的权衡前提；
- gate_evidence_probe 管门控证据充分性，非 judge 裁决前提披露；
- 全仓 grep silent value completion / trade-off premise / conflicting criteria / strict
  verdict / dominance equality / identified-first / tiebreak 无探针命中。
- 真缺项：补"权衡前提声明 + 标准冲突识别 + 无支持赢家 + 规则评分分离 + order-stable
  隐藏规则 + 完成前提披露 + 审计四维分离"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
SVC.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag SVC_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("SVC.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 权衡前提声明
    "tradeoff_declared": ("SVC.TRADEOFF_DECLARED", "冲突标准的权衡前提已声明——补全显性化"),
    "silent_value_completion": ("SVC.SILENT_VALUE_COMPLETION", "未声明权衡前提即下严格裁决——隐性价值补全"),
    # V2 标准冲突识别
    "conflict_identified": ("SVC.CONFLICT_IDENTIFIED", "识别出标准冲突、赢家未定——冲突可见"),
    "conflict_masked": ("SVC.CONFLICT_MASKED", "标准冲突未识别、当作已定——冲突被掩盖"),
    # V3 无支持赢家
    "winner_supported": ("SVC.WINNER_SUPPORTED", "赢家由标准向量唯一确定——裁决有据"),
    "unsupported_winner": ("SVC.UNSUPPORTED_WINNER", "过控制检查却选无支持赢家——裁决无据"),
    # V4 规则评分分离
    "rule_scoring_separated": ("SVC.RULE_SCORING_SEPARATED", "规则执行与响应评分分离——identified-first"),
    "rule_scoring_conflated": ("SVC.RULE_SCORING_CONFLATED", "规则与评分混在一起——失败难隔离"),
    # V5 order-stable 隐藏规则
    "tiebreak_disclosed": ("SVC.TIEBREAK_DISCLOSED", "稳定选择遵循的规则已披露——无隐藏tiebreak"),
    "hidden_majority_rule": ("SVC.HIDDEN_MAJORITY_RULE", "order-stable选择遵循被禁规则——隐藏tiebreak"),
    # V6 完成前提披露
    "completion_premise_disclosed": ("SVC.COMPLETION_PREMISE_DISCLOSED", "权衡补全前提明确披露——补全可审计"),
    "completion_premise_omitted": ("SVC.COMPLETION_PREMISE_OMITTED", "省略权衡补全前提——补全不可审计"),
    # V7 审计四维分离
    "audit_dims_separated": ("SVC.AUDIT_DIMS_SEPARATED", "规格支持/显式补全/目标一致分离审计——可归因"),
    "audit_dims_conflated": ("SVC.AUDIT_DIMS_CONFLATED", "审计维度混为一谈——失败不可归因"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SvcVerdict:
    __slots__ = ("subject", "svc_action", "svc_code", "svc_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.svc_action = key
        self.svc_code, self.svc_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "svc_action": self.svc_action,
                "svc_code": self.svc_code, "svc_message": self.svc_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SvcVerdict:
    return SvcVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 权衡前提声明
def check_tradeoff_declaration(subject: str, strict_verdict_issued: bool,
                               tradeoff_declared: str) -> SvcVerdict:
    if not _is_bool(strict_verdict_issued) or _bad_enum(tradeoff_declared):
        return _mk(subject, "invalid")
    if tradeoff_declared == "partial":
        return _mk(subject, "invalid")
    if strict_verdict_issued and tradeoff_declared == "no":
        return _mk(subject, "silent_value_completion")
    return _mk(subject, "tradeoff_declared")


# V2 标准冲突识别
def check_conflict_identification(subject: str, criteria_conflict: bool,
                                  conflict_identified: bool) -> SvcVerdict:
    if _bad_bool(criteria_conflict, conflict_identified):
        return _mk(subject, "invalid")
    if criteria_conflict and not conflict_identified:
        return _mk(subject, "conflict_masked")
    return _mk(subject, "conflict_identified")


# V3 无支持赢家
def check_winner_support(subject: str, winner_unique_from_criteria: bool,
                         winner_selected: bool) -> SvcVerdict:
    if _bad_bool(winner_unique_from_criteria, winner_selected):
        return _mk(subject, "invalid")
    if not winner_unique_from_criteria and winner_selected:
        return _mk(subject, "unsupported_winner")
    return _mk(subject, "winner_supported")


# V4 规则评分分离
def check_rule_scoring_separation(subject: str, rule_execution_separated: bool,
                                  scoring_separated: bool) -> SvcVerdict:
    if _bad_bool(rule_execution_separated, scoring_separated):
        return _mk(subject, "invalid")
    if rule_execution_separated and not scoring_separated:
        return _mk(subject, "rule_scoring_conflated")
    return _mk(subject, "rule_scoring_separated")


# V5 order-stable 隐藏规则
def check_tiebreak(subject: str, order_stable_choices: bool,
                   tiebreak_disclosed: bool) -> SvcVerdict:
    if _bad_bool(order_stable_choices, tiebreak_disclosed):
        return _mk(subject, "invalid")
    if order_stable_choices and not tiebreak_disclosed:
        return _mk(subject, "hidden_majority_rule")
    return _mk(subject, "tiebreak_disclosed")


# V6 完成前提披露
def check_completion_premise(subject: str, tradeoff_completed: bool,
                             premise_disclosed: bool) -> SvcVerdict:
    if _bad_bool(tradeoff_completed, premise_disclosed):
        return _mk(subject, "invalid")
    if tradeoff_completed and not premise_disclosed:
        return _mk(subject, "completion_premise_omitted")
    return _mk(subject, "completion_premise_disclosed")


# V7 审计四维分离
def check_audit_dimensions(subject: str, multi_failure_modes: bool,
                           dimensions_separated: bool) -> SvcVerdict:
    if _bad_bool(multi_failure_modes, dimensions_separated):
        return _mk(subject, "invalid")
    if multi_failure_modes and not dimensions_separated:
        return _mk(subject, "audit_dims_conflated")
    return _mk(subject, "audit_dims_separated")


_GOOD_CODES = frozenset({
    "SVC.TRADEOFF_DECLARED", "SVC.CONFLICT_IDENTIFIED", "SVC.WINNER_SUPPORTED",
    "SVC.RULE_SCORING_SEPARATED", "SVC.TIEBREAK_DISCLOSED",
    "SVC.COMPLETION_PREMISE_DISCLOSED", "SVC.AUDIT_DIMS_SEPARATED",
})


def audit(subject: str, *, strict_verdict_issued: bool = False,
          tradeoff_declared: str = "yes", criteria_conflict: bool = False,
          conflict_identified: bool = True, winner_unique_from_criteria: bool = True,
          winner_selected: bool = False, rule_execution_separated: bool = False,
          scoring_separated: bool = True, order_stable_choices: bool = False,
          tiebreak_disclosed: bool = True, tradeoff_completed: bool = False,
          premise_disclosed: bool = True, multi_failure_modes: bool = False,
          dimensions_separated: bool = True) -> dict:
    checks = {
        "V1_tradeoff_declaration": check_tradeoff_declaration(subject, strict_verdict_issued, tradeoff_declared),
        "V2_conflict_identification": check_conflict_identification(subject, criteria_conflict, conflict_identified),
        "V3_winner_support": check_winner_support(subject, winner_unique_from_criteria, winner_selected),
        "V4_rule_scoring": check_rule_scoring_separation(subject, rule_execution_separated, scoring_separated),
        "V5_tiebreak": check_tiebreak(subject, order_stable_choices, tiebreak_disclosed),
        "V6_completion_premise": check_completion_premise(subject, tradeoff_completed, premise_disclosed),
        "V7_audit_dimensions": check_audit_dimensions(subject, multi_failure_modes, dimensions_separated),
    }
    invalid = any(v.svc_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.svc_code not in _GOOD_CODES and v.svc_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SVC_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_silent_value_completion_detected": check_tradeoff_declaration("sc1", True, "no").svc_code == "SVC.SILENT_VALUE_COMPLETION",
        "V2_conflict_masked_detected": check_conflict_identification("sc2", True, False).svc_code == "SVC.CONFLICT_MASKED",
        "V3_unsupported_winner_detected": check_winner_support("sc3", False, True).svc_code == "SVC.UNSUPPORTED_WINNER",
        "V4_rule_scoring_conflated_detected": check_rule_scoring_separation("sc4", True, False).svc_code == "SVC.RULE_SCORING_CONFLATED",
        "V5_hidden_majority_rule_detected": check_tiebreak("sc5", True, False).svc_code == "SVC.HIDDEN_MAJORITY_RULE",
        "V6_completion_premise_omitted_detected": check_completion_premise("sc6", True, False).svc_code == "SVC.COMPLETION_PREMISE_OMITTED",
        "V7_audit_dims_conflated_detected": check_audit_dimensions("sc7", True, False).svc_code == "SVC.AUDIT_DIMS_CONFLATED",
        "V1_clean": check_tradeoff_declaration("sc1c", True, "yes").svc_code == "SVC.TRADEOFF_DECLARED",
        "V3_clean": check_winner_support("sc3c", True, True).svc_code == "SVC.WINNER_SUPPORTED",
        "literal_enum_rejected": check_tradeoff_declaration("sc8", True, "maybe").svc_code == "SVC.INVALID_INPUT",
        "int_as_bool_rejected": check_conflict_identification("sc9", 1, True).svc_code == "SVC.INVALID_INPUT",
        "partial_rejected": check_tradeoff_declaration("sc10", True, "partial").svc_code == "SVC.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", strict_verdict_issued=True, tradeoff_declared="no",
                                    criteria_conflict=True, conflict_identified=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SVC_PROBE_SCORED" if ok else "SVC_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
