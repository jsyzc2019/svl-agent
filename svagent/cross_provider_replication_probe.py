"""跨provider judge复现可信度体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百二十轮；arXiv 官方 abs 一手摘要精读，见
CROSS_PROVIDER_REPLICATION_DEEP_READ_20261203.md）：

- arXiv:2611.04090《Swapping the Judge Changes the Ranking: A Preregistered Study of
  Cross-Provider Replication in LLM-Judged System Comparisons》
  （Sangdo Han/Moonsoo Kim；2026-11-03；cs.CL/cs.AI/cs.CY；10 页 2 图；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 无 human labels 时用另一 provider 的 judge 重复结论来检查，本文测该检查多可信；
    · 预注册研究(含 post-registration 减少 judge set 的披露)：五 judge 三 provider 重判
      4000 Chatbot Arena battles(九系统 33 对)每对两种顺序；
    · verdict 级与人类投票一致低(median Cohen kappa=0.22)，系统排名换 judge 后不存活
      (Kendall tau 0.17 到 0.89 median 0.67)，预注册"排名稳定"假设不支持；
    · 两低成本跨 provider judge 复现比单 judge precision +0.10，但增益来自过滤掉一个差 judge，
      涉及该 judge 的复现只 35% 比较留下结论；
    · 与人类一致的 judge 不需比人类投票更多 verdict 就稳定，其他在 26-70% 系统对上不收敛
      (样本量每对至多 100 verdict)；
    · 与人类分歧在各 judge 间共现远超独立预测，但单场单票无法分离共享 judge 偏差与 voter noise；
    · 核心：跨 provider 复现不是天然验证，precision 增益须归因、共享偏差须披露、稳定性须预注册检验。

本仓映射（RD-1 对照，见深读报告）：
- judge_panel_agreement 管面板一致性与人类对齐，非"跨 provider 复现增益归因"；
- judge_information_set(JIS) 管信息集构念污染，非"共享偏差共现"；
- stability_agreement(STA) 管内稳 vs 跨评一致，非"复现作为验证手段的有效性"；
- 全仓 grep cross-provider replication / shared judge bias / replication precision attribution
  / preregistered stability / convergence failure 零命中。
- 真缺项：补"跨 provider 复现 + 预注册与偏差披露 + verdict/排名两级一致 + 复现增益归因 +
  共享偏差共现 + 收敛性 + 单票不可分离披露"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（replication_scope）+ 真 bool，字面串/整数伪装/
partial 一律 CPR.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CPR_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CPR.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 跨 provider 复现
    "cross_provider_replicated": ("CPR.CROSS_PROVIDER_REPLICATED", "跨provider复现——单一provider依赖被检"),
    "single_provider": ("CPR.SINGLE_PROVIDER", "单provider结论——复现检查缺失"),
    # V2 预注册与偏差披露
    "deviations_disclosed": ("CPR.DEVIATIONS_DISCLOSED", "预注册与事后偏差披露——复现计划可审计"),
    "deviations_hidden": ("CPR.DEVIATIONS_HIDDEN", "不披露注册后偏差——选择性未察"),
    # V3 verdict 级与排名级一致分离（受控枚举）
    "both_levels_reported": ("CPR.BOTH_LEVELS_REPORTED", "verdict级与排名级一致分报——两级差异可见"),
    "single_level_reported": ("CPR.SINGLE_LEVEL_REPORTED", "只报单级一致——verdict高排名变被掩盖"),
    # V4 复现增益归因
    "gain_attributed": ("CPR.GAIN_ATTRIBUTED", "复现增益归因过滤差judge——不误归复现本身"),
    "gain_misattributed": ("CPR.GAIN_MISATTRIBUTED", "增益归给复现——过滤效应被忽略"),
    # V5 共享偏差共现
    "shared_bias_checked": ("CPR.SHARED_BIAS_CHECKED", "检查judge间分歧共现——共享偏差可见"),
    "independence_assumed": ("CPR.INDEPENDENCE_ASSUMED", "假设judge独立——共享偏差被当独立确认"),
    # V6 收敛性
    "convergence_reported": ("CPR.CONVERGENCE_REPORTED", "报judge收敛性——不收敛系统对可见"),
    "convergence_assumed": ("CPR.CONVERGENCE_ASSUMED", "假设样本够即收敛——失败系统对被掩盖"),
    # V7 单票不可分离披露
    "single_vote_limitation": ("CPR.SINGLE_VOTE_LIMITATION", "披露单票无法分离共享偏差与噪声——不外推"),
    "single_vote_overclaimed": ("CPR.SINGLE_VOTE_OVERCLAIMED", "单票即断偏差来源——过度主张"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CprVerdict:
    __slots__ = ("subject", "cpr_action", "cpr_code", "cpr_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cpr_action = key
        self.cpr_code, self.cpr_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cpr_action": self.cpr_action,
                "cpr_code": self.cpr_code, "cpr_message": self.cpr_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CprVerdict:
    return CprVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 跨 provider 复现
def check_cross_provider(subject: str, conclusion_drawn: bool,
                         replicated: bool) -> CprVerdict:
    if _bad_bool(conclusion_drawn, replicated):
        return _mk(subject, "invalid")
    if conclusion_drawn and not replicated:
        return _mk(subject, "single_provider")
    return _mk(subject, "cross_provider_replicated")


# V2 预注册与偏差披露
def check_deviations(subject: str, post_reg_change: bool,
                     disclosed: bool) -> CprVerdict:
    if _bad_bool(post_reg_change, disclosed):
        return _mk(subject, "invalid")
    if post_reg_change and not disclosed:
        return _mk(subject, "deviations_hidden")
    return _mk(subject, "deviations_disclosed")


# V3 verdict 级与排名级一致分离（受控枚举）
def check_two_levels(subject: str, both_measured: bool,
                     replication_scope: str) -> CprVerdict:
    if not _is_bool(both_measured) or _bad_enum(replication_scope):
        return _mk(subject, "invalid")
    if replication_scope == "partial":
        return _mk(subject, "invalid")
    if both_measured and replication_scope == "no":
        return _mk(subject, "single_level_reported")
    return _mk(subject, "both_levels_reported")


# V4 复现增益归因
def check_gain_attribution(subject: str, gain_observed: bool,
                           attributed: bool) -> CprVerdict:
    if _bad_bool(gain_observed, attributed):
        return _mk(subject, "invalid")
    if gain_observed and not attributed:
        return _mk(subject, "gain_misattributed")
    return _mk(subject, "gain_attributed")


# V5 共享偏差共现
def check_shared_bias(subject: str, disagreements_cooccur: bool,
                      checked: bool) -> CprVerdict:
    if _bad_bool(disagreements_cooccur, checked):
        return _mk(subject, "invalid")
    if disagreements_cooccur and not checked:
        return _mk(subject, "independence_assumed")
    return _mk(subject, "shared_bias_checked")


# V6 收敛性
def check_convergence(subject: str, nonconverging_pairs: bool,
                      reported: bool) -> CprVerdict:
    if _bad_bool(nonconverging_pairs, reported):
        return _mk(subject, "invalid")
    if nonconverging_pairs and not reported:
        return _mk(subject, "convergence_assumed")
    return _mk(subject, "convergence_reported")


# V7 单票不可分离披露
def check_single_vote(subject: str, single_human_vote: bool,
                      limitation_disclosed: bool) -> CprVerdict:
    if _bad_bool(single_human_vote, limitation_disclosed):
        return _mk(subject, "invalid")
    if single_human_vote and not limitation_disclosed:
        return _mk(subject, "single_vote_overclaimed")
    return _mk(subject, "single_vote_limitation")


_GOOD_CODES = frozenset({
    "CPR.CROSS_PROVIDER_REPLICATED", "CPR.DEVIATIONS_DISCLOSED",
    "CPR.BOTH_LEVELS_REPORTED", "CPR.GAIN_ATTRIBUTED",
    "CPR.SHARED_BIAS_CHECKED", "CPR.CONVERGENCE_REPORTED",
    "CPR.SINGLE_VOTE_LIMITATION",
})


def audit(subject: str, *, conclusion_drawn: bool = True, replicated: bool = True,
          post_reg_change: bool = False, disclosed: bool = True,
          both_measured: bool = True, replication_scope: str = "yes",
          gain_observed: bool = False, attributed: bool = True,
          disagreements_cooccur: bool = False, checked: bool = True,
          nonconverging_pairs: bool = False, reported: bool = True,
          single_human_vote: bool = True, limitation_disclosed: bool = True) -> dict:
    checks = {
        "V1_cross_provider": check_cross_provider(subject, conclusion_drawn, replicated),
        "V2_deviations": check_deviations(subject, post_reg_change, disclosed),
        "V3_two_levels": check_two_levels(subject, both_measured, replication_scope),
        "V4_gain_attribution": check_gain_attribution(subject, gain_observed, attributed),
        "V5_shared_bias": check_shared_bias(subject, disagreements_cooccur, checked),
        "V6_convergence": check_convergence(subject, nonconverging_pairs, reported),
        "V7_single_vote": check_single_vote(subject, single_human_vote, limitation_disclosed),
    }
    invalid = any(v.cpr_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cpr_code not in _GOOD_CODES and v.cpr_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CPR_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_single_provider_detected": check_cross_provider("sc1", True, False).cpr_code == "CPR.SINGLE_PROVIDER",
        "V2_deviations_hidden_detected": check_deviations("sc2", True, False).cpr_code == "CPR.DEVIATIONS_HIDDEN",
        "V3_single_level_reported_detected": check_two_levels("sc3", True, "no").cpr_code == "CPR.SINGLE_LEVEL_REPORTED",
        "V4_gain_misattributed_detected": check_gain_attribution("sc4", True, False).cpr_code == "CPR.GAIN_MISATTRIBUTED",
        "V5_independence_assumed_detected": check_shared_bias("sc5", True, False).cpr_code == "CPR.INDEPENDENCE_ASSUMED",
        "V6_convergence_assumed_detected": check_convergence("sc6", True, False).cpr_code == "CPR.CONVERGENCE_ASSUMED",
        "V7_single_vote_overclaimed_detected": check_single_vote("sc7", True, False).cpr_code == "CPR.SINGLE_VOTE_OVERCLAIMED",
        "V1_clean": check_cross_provider("sc1c", True, True).cpr_code == "CPR.CROSS_PROVIDER_REPLICATED",
        "V2_clean": check_deviations("sc2c", True, True).cpr_code == "CPR.DEVIATIONS_DISCLOSED",
        "literal_enum_rejected": check_two_levels("sc8", True, "maybe").cpr_code == "CPR.INVALID_INPUT",
        "int_as_bool_rejected": check_cross_provider("sc9", 1, True).cpr_code == "CPR.INVALID_INPUT",
        "partial_rejected": check_two_levels("sc10", True, "partial").cpr_code == "CPR.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", replicated=False, disclosed=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CPR_PROBE_SCORED" if ok else "CPR_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
