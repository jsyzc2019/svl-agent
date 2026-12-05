"""提示词榜单排名稳定性体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零四轮；arXiv 官方 abs 一手摘要精读，见
PROMPT_RANKING_STABILITY_DEEP_READ_20261203.md）：

- arXiv:2606.24381《On the Stability of Prompt Ranking in Large Language Model
  Evaluation》（Shaoshuai Du/Penghao Liang/Yixian Shen/Chuanqi Shi/Hang Zhang/
  Lun Wang；2026-06-23；cs.CL/cs.AI；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · prompt 评估→排名→选 top-1 的 workflow 隐含假设：排名在评估条件微变下稳定；
    · 三开放权重 LLM×两基准，随机种子与有限评估子集下：整体 rank correlation
      常中等偏高，但 top-performing prompt 的身份频繁变化→选择决策不可靠；
    · 提出稳定性感知选择：lower confidence bound（兼顾表现与方差）；
    · 在不稳定场景提升鲁棒性，在稳定场景仍有竞争力；
    · 结论：prompt 选择与 LLM 基准须计入评估不确定性。

本仓映射（RD-1 对照，见深读报告）：
- winners_curse(WCP) 管选择复用通胀/点估计主张/胜者未校正，非"榜单相关高但 top-1
  身份变化"的决策级不稳定性；
- reasoning_stability_noise(RSN) 管分数分布/Global-Run Noise，针对推理策略系统，
  非 prompt 选择的 lower confidence bound；
- selector_signal(SSL) 管按概率vs按选中答案评估，非 top-1 排名稳定性；
- 全仓 grep rank correlation / top-1 identity / lower confidence bound /
  selection stability 零命中。
- 真缺项：补"榜单相关≠决策稳定 + top-1身份变化披露 + 种子/子集变异检验 +
  下方置信界选择 + 选择不确定性计入"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（ranking_scope）+ 真 bool，字面串/整数伪装/
partial 一律 PRS.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag PRS_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("PRS.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # P1 榜单相关≠决策稳定
    "decision_stability_checked": ("PRS.DECISION_STABILITY_CHECKED", "查top-1身份稳定性——榜单相关不冒充选择稳定"),
    "correlation_as_stability": ("PRS.CORRELATION_AS_STABILITY", "高rank相关当选择稳定——top-1翻变被掩盖"),
    # P2 top-1身份变化披露（受控枚举）
    "top1_changes_disclosed": ("PRS.TOP1_CHANGES_DISCLOSED", "披露top-1跨条件变化——选择不可靠可见"),
    "top1_changes_hidden": ("PRS.TOP1_CHANGES_HIDDEN", "只报平均排名——top-1翻变隐藏"),
    # P3 种子/子集变异检验
    "variability_tested": ("PRS.VARIABILITY_TESTED", "测种子与子集变异——排名鲁棒性可证"),
    "variability_untested": ("PRS.VARIABILITY_UNTESTED", "单条件排名——变异未测"),
    # P4 下方置信界选择
    "lower_bound_selection": ("PRS.LOWER_BOUND_SELECTION", "用下方置信界选prompt——兼顾表现与方差"),
    "mean_only_selection": ("PRS.MEAN_ONLY_SELECTION", "只按均值选prompt——方差被忽略"),
    # P5 选择不确定性计入
    "uncertainty_accounted": ("PRS.UNCERTAINTY_ACCOUNTED", "选择计入评估不确定性——决策诚实"),
    "uncertainty_ignored": ("PRS.UNCERTAINTY_IGNORED", "忽略选择不确定性——脆弱决策"),
    # P6 稳定/不稳定场景分化
    "regimes_differentiated": ("PRS.REGIMES_DIFFERENTIATED", "区分稳定/不稳定场景——方法适用边界清楚"),
    "regimes_pooled": ("PRS.REGIMES_POOLED", "混同场景——方法边界被抹平"),
    # P7 稳健性提升归因
    "robustness_attributed": ("PRS.ROBUSTNESS_ATTRIBUTED", "归因鲁棒性提升来自稳定性感知——非巧合"),
    "robustness_unattributed": ("PRS.ROBUSTNESS_UNATTRIBUTED", "提升不归因——来源不明"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class PrsVerdict:
    __slots__ = ("subject", "prs_action", "prs_code", "prs_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.prs_action = key
        self.prs_code, self.prs_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "prs_action": self.prs_action,
                "prs_code": self.prs_code, "prs_message": self.prs_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> PrsVerdict:
    return PrsVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# P1 榜单相关≠决策稳定
def check_decision_stability(subject: str, high_rank_corr: bool,
                             decision_stability_checked: bool) -> PrsVerdict:
    if _bad_bool(high_rank_corr, decision_stability_checked):
        return _mk(subject, "invalid")
    if high_rank_corr and not decision_stability_checked:
        return _mk(subject, "correlation_as_stability")
    return _mk(subject, "decision_stability_checked")


# P2 top-1身份变化披露（受控枚举）
def check_top1_disclosure(subject: str, top1_changes: bool,
                          ranking_scope: str) -> PrsVerdict:
    if not _is_bool(top1_changes) or _bad_enum(ranking_scope):
        return _mk(subject, "invalid")
    if ranking_scope == "partial":
        return _mk(subject, "invalid")
    if top1_changes and ranking_scope == "no":
        return _mk(subject, "top1_changes_hidden")
    return _mk(subject, "top1_changes_disclosed")


# P3 种子/子集变异检验
def check_variability(subject: str, selection_claimed: bool,
                      variability_tested: bool) -> PrsVerdict:
    if _bad_bool(selection_claimed, variability_tested):
        return _mk(subject, "invalid")
    if selection_claimed and not variability_tested:
        return _mk(subject, "variability_untested")
    return _mk(subject, "variability_tested")


# P4 下方置信界选择
def check_lower_bound(subject: str, variance_matters: bool,
                      lower_bound_used: bool) -> PrsVerdict:
    if _bad_bool(variance_matters, lower_bound_used):
        return _mk(subject, "invalid")
    if variance_matters and not lower_bound_used:
        return _mk(subject, "mean_only_selection")
    return _mk(subject, "lower_bound_selection")


# P5 选择不确定性计入
def check_uncertainty(subject: str, selection_made: bool,
                      uncertainty_accounted: bool) -> PrsVerdict:
    if _bad_bool(selection_made, uncertainty_accounted):
        return _mk(subject, "invalid")
    if selection_made and not uncertainty_accounted:
        return _mk(subject, "uncertainty_ignored")
    return _mk(subject, "uncertainty_accounted")


# P6 稳定/不稳定场景分化
def check_regimes(subject: str, robustness_claimed: bool,
                  regimes_differentiated: bool) -> PrsVerdict:
    if _bad_bool(robustness_claimed, regimes_differentiated):
        return _mk(subject, "invalid")
    if robustness_claimed and not regimes_differentiated:
        return _mk(subject, "regimes_pooled")
    return _mk(subject, "regimes_differentiated")


# P7 稳健性提升归因
def check_robustness_attribution(subject: str, improvement_claimed: bool,
                                 attributed: bool) -> PrsVerdict:
    if _bad_bool(improvement_claimed, attributed):
        return _mk(subject, "invalid")
    if improvement_claimed and not attributed:
        return _mk(subject, "robustness_unattributed")
    return _mk(subject, "robustness_attributed")


_GOOD_CODES = frozenset({
    "PRS.DECISION_STABILITY_CHECKED", "PRS.TOP1_CHANGES_DISCLOSED",
    "PRS.VARIABILITY_TESTED", "PRS.LOWER_BOUND_SELECTION",
    "PRS.UNCERTAINTY_ACCOUNTED", "PRS.REGIMES_DIFFERENTIATED",
    "PRS.ROBUSTNESS_ATTRIBUTED",
})


def audit(subject: str, *, high_rank_corr: bool = False,
          decision_stability_checked: bool = True,
          top1_changes: bool = False, ranking_scope: str = "yes",
          selection_claimed: bool = False, variability_tested: bool = True,
          variance_matters: bool = False, lower_bound_used: bool = True,
          selection_made: bool = False, uncertainty_accounted: bool = True,
          robustness_claimed: bool = False, regimes_differentiated: bool = True,
          improvement_claimed: bool = False, attributed: bool = True) -> dict:
    checks = {
        "P1_decision": check_decision_stability(subject, high_rank_corr, decision_stability_checked),
        "P2_top1": check_top1_disclosure(subject, top1_changes, ranking_scope),
        "P3_variability": check_variability(subject, selection_claimed, variability_tested),
        "P4_lower_bound": check_lower_bound(subject, variance_matters, lower_bound_used),
        "P5_uncertainty": check_uncertainty(subject, selection_made, uncertainty_accounted),
        "P6_regimes": check_regimes(subject, robustness_claimed, regimes_differentiated),
        "P7_attribution": check_robustness_attribution(subject, improvement_claimed, attributed),
    }
    invalid = any(v.prs_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.prs_code not in _GOOD_CODES and v.prs_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "PRS_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "P1_correlation_as_stability_detected": check_decision_stability("sc1", True, False).prs_code == "PRS.CORRELATION_AS_STABILITY",
        "P2_top1_changes_hidden_detected": check_top1_disclosure("sc2", True, "no").prs_code == "PRS.TOP1_CHANGES_HIDDEN",
        "P3_variability_untested_detected": check_variability("sc3", True, False).prs_code == "PRS.VARIABILITY_UNTESTED",
        "P4_mean_only_detected": check_lower_bound("sc4", True, False).prs_code == "PRS.MEAN_ONLY_SELECTION",
        "P5_uncertainty_ignored_detected": check_uncertainty("sc5", True, False).prs_code == "PRS.UNCERTAINTY_IGNORED",
        "P6_regimes_pooled_detected": check_regimes("sc6", True, False).prs_code == "PRS.REGIMES_POOLED",
        "P7_robustness_unattributed_detected": check_robustness_attribution("sc7", True, False).prs_code == "PRS.ROBUSTNESS_UNATTRIBUTED",
        "P1_clean": check_decision_stability("sc1c", True, True).prs_code == "PRS.DECISION_STABILITY_CHECKED",
        "P4_clean": check_lower_bound("sc4c", True, True).prs_code == "PRS.LOWER_BOUND_SELECTION",
        "literal_enum_rejected": check_top1_disclosure("sc8", True, "maybe").prs_code == "PRS.INVALID_INPUT",
        "int_as_bool_rejected": check_variability("sc9", 1, True).prs_code == "PRS.INVALID_INPUT",
        "partial_rejected": check_top1_disclosure("sc10", True, "partial").prs_code == "PRS.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", high_rank_corr=True, decision_stability_checked=False,
                                    selection_made=True, uncertainty_accounted=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "PRS_PROBE_SCORED" if ok else "PRS_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
