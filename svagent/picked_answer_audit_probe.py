"""审计指标-实际伤害分离只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十三轮；arXiv 官方 abs 一手摘要精读，见
PICKED_ANSWER_AUDIT_DEEP_READ_20261203.md）：

- arXiv:2612.02240《The Harm Audits Can't See: How Reward-Model Bias Reaches Users》
  （Xiaoyang Wang/Tianrui Wang/Christopher C. Yang；2026-12-01；cs.AI/cs.CL；27 页 6 图 17 表；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · reward model 决定用户收到哪个答案（部署时与通过后训练）；
    · 公平审计比较组间分数层级或固定合成改写偏好对的准确率，却不检验组间差异是否改变了各组
      实际收到的答案；
    · PickGap：把公平审计从"reward model 给的分数"移到"它为各组挑选的答案"，用 best-of-N
      accuracy 在 policy 自己对每组版本问题的回答上比较，只交换 reward model 读的版本以把
      gap 归因于它；
    · SameSay：无标签 ranking distillation，几百对训练 reward model 对一组版本问题的排序与另一组
      相同；
    · AAVE 案例（3 任务 5 reward model）：PickGap 显示 AAVE 用户在全部 15 设置收到更差答案，
      其中 12 个 score 审计反而判 reward model 对 AAVE 有利；八个 reward model 中已发表 dialect
      audit 与伤害不相关；SameSay 在 13/15 改善答案，而反事实数据增强抬高审计指标却不改善答案。

本仓映射（RD-1 对照，见深读报告）：
- goodhart_internalization_probe 管判断标准内化致自评探针致盲，非"审计指标改善而实际伤害未减"；
- monitor_calibration_probe 管判决≠解释、校准，非 score-level vs picked-answer 审计分离；
- criteria_alignment_probe 管判据来源/暴露膨胀/swap fragile，非"交换仅 reward model 读的版本归因"；
- 全仓 grep score audit / picked answer / audit metric harm / best-of-N group 零命中。
- 真缺项：补"审计对象分离 + 实际答案检验 + 版本交换归因 + 审计与伤害一致性 + 指标改善≠伤害改善 +
  ranking蒸馏修复 + 反事实增强失效披露"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（swap_attribution）+ 真 bool，字面串/整数伪装/partial
一律 PAA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag PAA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("PAA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 审计对象分离
    "score_and_pick_separated": ("PAA.SCORE_AND_PICK_SEPARATED", "分离分数审计与实际挑选审计——两层不混"),
    "score_only_audit": ("PAA.SCORE_ONLY_AUDIT", "只看分数层级——实际伤害未被审计"),
    # A2 实际答案检验
    "picked_answers_checked": ("PAA.PICKED_ANSWERS_CHECKED", "检查各组实际收到的答案——伤害可测"),
    "picked_answers_unchecked": ("PAA.PICKED_ANSWERS_UNCHECKED", "未查实际答案——伤害盲区"),
    # A3 版本交换归因（受控枚举）
    "swap_attribution_done": ("PAA.SWAP_ATTRIBUTION_DONE", "只交换Reward读的版本——gap可归因Reward"),
    "swap_attribution_absent": ("PAA.SWAP_ATTRIBUTION_ABSENT", "无版本交换对照——gap归因不明"),
    # A4 审计与伤害一致性
    "audit_harm_consistent": ("PAA.AUDIT_HARM_CONSISTENT", "审计结论与实际伤害一致——指标可信"),
    "audit_harm_divergent": ("PAA.AUDIT_HARM_DIVERGENT", "审计判有利而实际更差——指标失真"),
    # A5 指标改善≠伤害改善
    "metric_gain_verified": ("PAA.METRIC_GAIN_VERIFIED", "指标改善经验证带来实际改善——修复有效"),
    "metric_gain_unverified": ("PAA.METRIC_GAIN_UNVERIFIED", "抬高审计指标未证伤害改善——修复无效"),
    # A6 ranking蒸馏修复
    "ranking_distillation_verified": ("PAA.RANKING_DISTILLATION_VERIFIED", "ranking蒸馏修复经实际答案验证——修复可证"),
    "ranking_distillation_unchecked": ("PAA.RANKING_DISTILLATION_UNCHECKED", "修复只看指标未看实际答案——效果未证"),
    # A7 反事实增强失效披露
    "cfa_failure_disclosed": ("PAA.CFA_FAILURE_DISCLOSED", "披露反事实增强抬指标不改善答案——局限可见"),
    "cfa_failure_hidden": ("PAA.CFA_FAILURE_HIDDEN", "反事实增强指标上升即称修复——局限隐藏"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class PaaVerdict:
    __slots__ = ("subject", "paa_action", "paa_code", "paa_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.paa_action = key
        self.paa_code, self.paa_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "paa_action": self.paa_action,
                "paa_code": self.paa_code, "paa_message": self.paa_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> PaaVerdict:
    return PaaVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 审计对象分离
def check_audit_object(subject: str, fairness_audit_claimed: bool,
                       score_and_pick_separated: bool) -> PaaVerdict:
    if _bad_bool(fairness_audit_claimed, score_and_pick_separated):
        return _mk(subject, "invalid")
    if fairness_audit_claimed and not score_and_pick_separated:
        return _mk(subject, "score_only_audit")
    return _mk(subject, "score_and_pick_separated")


# A2 实际答案检验
def check_picked_answers(subject: str, group_difference_found: bool,
                         picked_answers_checked: bool) -> PaaVerdict:
    if _bad_bool(group_difference_found, picked_answers_checked):
        return _mk(subject, "invalid")
    if group_difference_found and not picked_answers_checked:
        return _mk(subject, "picked_answers_unchecked")
    return _mk(subject, "picked_answers_checked")


# A3 版本交换归因（受控枚举）
def check_swap_attribution(subject: str, gap_attributed_to_reward: bool,
                           swap_attribution: str) -> PaaVerdict:
    if not _is_bool(gap_attributed_to_reward) or _bad_enum(swap_attribution):
        return _mk(subject, "invalid")
    if swap_attribution == "partial":
        return _mk(subject, "invalid")
    if gap_attributed_to_reward and swap_attribution == "no":
        return _mk(subject, "swap_attribution_absent")
    return _mk(subject, "swap_attribution_done")


# A4 审计与伤害一致性
def check_audit_harm_consistency(subject: str, audit_favorable: bool,
                                 harm_observed: bool) -> PaaVerdict:
    if _bad_bool(audit_favorable, harm_observed):
        return _mk(subject, "invalid")
    if audit_favorable and harm_observed:
        return _mk(subject, "audit_harm_divergent")
    return _mk(subject, "audit_harm_consistent")


# A5 指标改善≠伤害改善
def check_metric_gain(subject: str, audit_metric_improved: bool,
                      actual_gain_verified: bool) -> PaaVerdict:
    if _bad_bool(audit_metric_improved, actual_gain_verified):
        return _mk(subject, "invalid")
    if audit_metric_improved and not actual_gain_verified:
        return _mk(subject, "metric_gain_unverified")
    return _mk(subject, "metric_gain_verified")


# A6 ranking蒸馏修复
def check_ranking_distillation(subject: str, fix_applied: bool,
                               fix_verified_on_answers: bool) -> PaaVerdict:
    if _bad_bool(fix_applied, fix_verified_on_answers):
        return _mk(subject, "invalid")
    if fix_applied and not fix_verified_on_answers:
        return _mk(subject, "ranking_distillation_unchecked")
    return _mk(subject, "ranking_distillation_verified")


# A7 反事实增强失效披露
def check_cfa_failure(subject: str, cfa_raised_metric: bool,
                      failure_disclosed: bool) -> PaaVerdict:
    if _bad_bool(cfa_raised_metric, failure_disclosed):
        return _mk(subject, "invalid")
    if cfa_raised_metric and not failure_disclosed:
        return _mk(subject, "cfa_failure_hidden")
    return _mk(subject, "cfa_failure_disclosed")


_GOOD_CODES = frozenset({
    "PAA.SCORE_AND_PICK_SEPARATED", "PAA.PICKED_ANSWERS_CHECKED",
    "PAA.SWAP_ATTRIBUTION_DONE", "PAA.AUDIT_HARM_CONSISTENT",
    "PAA.METRIC_GAIN_VERIFIED", "PAA.RANKING_DISTILLATION_VERIFIED",
    "PAA.CFA_FAILURE_DISCLOSED",
})


def audit(subject: str, *, fairness_audit_claimed: bool = False,
          score_and_pick_separated: bool = True,
          group_difference_found: bool = False, picked_answers_checked: bool = True,
          gap_attributed_to_reward: bool = False, swap_attribution: str = "yes",
          audit_favorable: bool = False, harm_observed: bool = False,
          audit_metric_improved: bool = False, actual_gain_verified: bool = True,
          fix_applied: bool = False, fix_verified_on_answers: bool = True,
          cfa_raised_metric: bool = False, failure_disclosed: bool = True) -> dict:
    checks = {
        "A1_audit_object": check_audit_object(subject, fairness_audit_claimed, score_and_pick_separated),
        "A2_picked_answers": check_picked_answers(subject, group_difference_found, picked_answers_checked),
        "A3_swap_attribution": check_swap_attribution(subject, gap_attributed_to_reward, swap_attribution),
        "A4_audit_harm_consistency": check_audit_harm_consistency(subject, audit_favorable, harm_observed),
        "A5_metric_gain": check_metric_gain(subject, audit_metric_improved, actual_gain_verified),
        "A6_ranking_distillation": check_ranking_distillation(subject, fix_applied, fix_verified_on_answers),
        "A7_cfa_failure": check_cfa_failure(subject, cfa_raised_metric, failure_disclosed),
    }
    invalid = any(v.paa_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.paa_code not in _GOOD_CODES and v.paa_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "PAA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_score_only_audit_detected": check_audit_object("sc1", True, False).paa_code == "PAA.SCORE_ONLY_AUDIT",
        "A2_picked_answers_unchecked_detected": check_picked_answers("sc2", True, False).paa_code == "PAA.PICKED_ANSWERS_UNCHECKED",
        "A3_swap_attribution_absent_detected": check_swap_attribution("sc3", True, "no").paa_code == "PAA.SWAP_ATTRIBUTION_ABSENT",
        "A4_audit_harm_divergent_detected": check_audit_harm_consistency("sc4", True, True).paa_code == "PAA.AUDIT_HARM_DIVERGENT",
        "A5_metric_gain_unverified_detected": check_metric_gain("sc5", True, False).paa_code == "PAA.METRIC_GAIN_UNVERIFIED",
        "A6_ranking_distillation_unchecked_detected": check_ranking_distillation("sc6", True, False).paa_code == "PAA.RANKING_DISTILLATION_UNCHECKED",
        "A7_cfa_failure_hidden_detected": check_cfa_failure("sc7", True, False).paa_code == "PAA.CFA_FAILURE_HIDDEN",
        "A1_clean": check_audit_object("sc1c", True, True).paa_code == "PAA.SCORE_AND_PICK_SEPARATED",
        "A3_clean": check_swap_attribution("sc3c", True, "yes").paa_code == "PAA.SWAP_ATTRIBUTION_DONE",
        "literal_enum_rejected": check_swap_attribution("sc8", True, "maybe").paa_code == "PAA.INVALID_INPUT",
        "int_as_bool_rejected": check_picked_answers("sc9", 1, True).paa_code == "PAA.INVALID_INPUT",
        "partial_rejected": check_swap_attribution("sc10", True, "partial").paa_code == "PAA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", fairness_audit_claimed=True, score_and_pick_separated=False,
                                    audit_favorable=True, harm_observed=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "PAA_PROBE_SCORED" if ok else "PAA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
