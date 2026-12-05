"""榜单排名不确定性(RULER)体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百二十二轮；arXiv 官方 abs 一手摘要精读，见
RULER_LEADERBOARD_UNCERTAINTY_DEEP_READ_20261203.md）：

- arXiv:2611.22227《SOTA or Luck? The Winner's Curse in LLM Leaderboards》
  （Sikun Xu/Raphael Thomadsen/Dennis J. Zhang/Heng Zhang；2026-11-17；
  cs.LG/cs.CL/stat.ME/stat.ML；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 公开榜单报告的头部模型性能被系统性高估——leaderboard winner's curse 源于
      "对带噪 benchmark 分数排序=奖励抽样运气+真实能力"；
    · 同一选择效应扭曲整个榜单分数，称 rank-induced bias；
    · m-out-of-N bootstrap 校正：假设固定 model pool + iid 有界任务、允许 task 内
      模型间任意相关；在正间隔分离的 population tiers 下把 Θ(N^{-1/2}) 排序偏差
      降到期望残差 o(N^{-1/2})；
    · 14 benchmarks/5 families 的 rank-1 调整 0.09 到 3.86 个百分点；
      SWE-bench Verified 并列领先者调整 0.90 个百分点，获胜者统计脆弱；
    · 用同一 bootstrap 量化每模型可能名次区间、按 common-intersection 分组 tiers，
      SWE-bench Verified 173 模型中 13 个进 leading tier；
    · RULER=Rank Uncertainty and Leaderboard Evaluation Report，合并分数调整与名次区间，
      用 sample splitting + calibrated simulations 验证有限样本表现，主张与原始榜单并排发布；
    · 核心：榜单分数是"排序后的后选择对象"，须校正 rank-induced bias + 报名次区间 +
      tier 分组 + 有限样本验证 + 与原始榜单并排发布，不能只读单点名次。

本仓映射（RD-1 对照，见深读报告）：
- winners_curse(WCP) 管自改进里选择集复用虚高/单点当真值，非"全榜 rank-induced bias 校正 + 名次区间"；
- ranking_integrity(RIP) 管提名/提示/投票操弄与聚合敏感，非"排序后选择偏差的 bootstrap 校正"；
- gauge_ranking_validity(GAG) 管排名效度 vs 构念效度/近强对分辨率，非"名次区间与 tier 分组"；
- total_evaluation_error(TEE) 管设置方差/CI 覆盖，非"排名选择效应引起的榜单位置偏差"；
- 全仓 grep rank-induced bias / rank interval / m-out-of-N bootstrap / tier grouping / RULER 零命中。
- 真缺项：补"选择效应后处理 + 全榜偏差校正 + 名次区间 + tier 分组 + 有限样本验证 + 并排发布"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（tier_scope）+ 真 bool，字面串/整数伪装/
partial 一律 RLB.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag RLB_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("RLB.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 全榜 rank-induced bias 校正
    "bias_corrected": ("RLB.BIAS_CORRECTED", "报全榜rank-induced bias校正——排序后选择偏差可见"),
    "top_only": ("RLB.TOP_ONLY", "只报top-1虚高、不校正全榜——rank-induced bias被掩盖"),
    # V2 m-out-of-N bootstrap 校正方法
    "bootstrap_used": ("RLB.BOOTSTRAP_USED", "用bootstrap重采样校正排序偏差——校正方法可追溯"),
    "naive_scores": ("RLB.NAIVE_SCORES", "直接用原始榜单分数——无重采样校正"),
    # V3 名次区间而非单点名次
    "rank_interval_reported": ("RLB.RANK_INTERVAL_REPORTED", "报每模型可能名次区间——排序精度可见"),
    "point_rank_only": ("RLB.POINT_RANK_ONLY", "只报单点名次——排序不确定性被掩盖"),
    # V4 tier 分组（受控枚举）
    "tier_grouped": ("RLB.TIER_GROUPED", "不可区分模型归同一tier——统计脆弱赢家被识别"),
    "total_order_forced": ("RLB.TOTAL_ORDER_FORCED", "强行全序——不可区分模型被假分开"),
    # V5 有限样本验证（sample splitting / simulation）
    "finite_sample_validated": ("RLB.FINITE_SAMPLE_VALIDATED", "用样本分割/校准仿真验证——校正有效性有据"),
    "validation_absent": ("RLB.VALIDATION_ABSENT", "无有限样本验证——校正可靠性未证"),
    # V6 假设声明（固定pool/iid有界/允许task内相关）
    "assumptions_declared": ("RLB.ASSUMPTIONS_DECLARED", "声明固定pool与iid有界假设——校正前提可查"),
    "assumptions_implicit": ("RLB.ASSUMPTIONS_IMPLICIT", "不声明校正假设——前提不可审计"),
    # V7 与原始榜单并排发布
    "published_alongside": ("RLB.PUBLISHED_ALONGSIDE", "RULER与原始榜单并排发布——读者可评估排序精度"),
    "adjusted_only": ("RLB.ADJUSTED_ONLY", "只发调整后榜单——原始名次不可回查"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class RlbVerdict:
    __slots__ = ("subject", "rlb_action", "rlb_code", "rlb_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.rlb_action = key
        self.rlb_code, self.rlb_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "rlb_action": self.rlb_action,
                "rlb_code": self.rlb_code, "rlb_message": self.rlb_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> RlbVerdict:
    return RlbVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 全榜 rank-induced bias 校正
def check_rank_induced_bias(subject: str, ranking_reported: bool,
                            bias_corrected: bool) -> RlbVerdict:
    if _bad_bool(ranking_reported, bias_corrected):
        return _mk(subject, "invalid")
    if ranking_reported and not bias_corrected:
        return _mk(subject, "top_only")
    return _mk(subject, "bias_corrected")


# V2 m-out-of-N bootstrap 校正方法
def check_bootstrap(subject: str, adjustment_claimed: bool,
                    bootstrap_used: bool) -> RlbVerdict:
    if _bad_bool(adjustment_claimed, bootstrap_used):
        return _mk(subject, "invalid")
    if adjustment_claimed and not bootstrap_used:
        return _mk(subject, "naive_scores")
    return _mk(subject, "bootstrap_used")


# V3 名次区间而非单点名次
def check_rank_interval(subject: str, winner_declared: bool,
                        interval_reported: bool) -> RlbVerdict:
    if _bad_bool(winner_declared, interval_reported):
        return _mk(subject, "invalid")
    if winner_declared and not interval_reported:
        return _mk(subject, "point_rank_only")
    return _mk(subject, "rank_interval_reported")


# V4 tier 分组（受控枚举）
def check_tier_grouping(subject: str, close_models: bool,
                        tier_scope: str) -> RlbVerdict:
    if not _is_bool(close_models) or _bad_enum(tier_scope):
        return _mk(subject, "invalid")
    if tier_scope == "partial":
        return _mk(subject, "invalid")
    if close_models and tier_scope == "no":
        return _mk(subject, "total_order_forced")
    return _mk(subject, "tier_grouped")


# V5 有限样本验证
def check_finite_sample_validation(subject: str, correction_proposed: bool,
                                   validated: bool) -> RlbVerdict:
    if _bad_bool(correction_proposed, validated):
        return _mk(subject, "invalid")
    if correction_proposed and not validated:
        return _mk(subject, "validation_absent")
    return _mk(subject, "finite_sample_validated")


# V6 假设声明
def check_assumptions(subject: str, correction_claimed: bool,
                      assumptions_declared: bool) -> RlbVerdict:
    if _bad_bool(correction_claimed, assumptions_declared):
        return _mk(subject, "invalid")
    if correction_claimed and not assumptions_declared:
        return _mk(subject, "assumptions_implicit")
    return _mk(subject, "assumptions_declared")


# V7 与原始榜单并排发布
def check_publish_alongside(subject: str, ruler_published: bool,
                            alongside_raw: bool) -> RlbVerdict:
    if _bad_bool(ruler_published, alongside_raw):
        return _mk(subject, "invalid")
    if ruler_published and not alongside_raw:
        return _mk(subject, "adjusted_only")
    return _mk(subject, "published_alongside")


_GOOD_CODES = frozenset({
    "RLB.BIAS_CORRECTED", "RLB.BOOTSTRAP_USED", "RLB.RANK_INTERVAL_REPORTED",
    "RLB.TIER_GROUPED", "RLB.FINITE_SAMPLE_VALIDATED",
    "RLB.ASSUMPTIONS_DECLARED", "RLB.PUBLISHED_ALONGSIDE",
})


def audit(subject: str, *, ranking_reported: bool = True, bias_corrected: bool = True,
          adjustment_claimed: bool = True, bootstrap_used: bool = True,
          winner_declared: bool = True, interval_reported: bool = True,
          close_models: bool = True, tier_scope: str = "yes",
          correction_proposed: bool = True, validated: bool = True,
          correction_claimed: bool = True, assumptions_declared: bool = True,
          ruler_published: bool = True, alongside_raw: bool = True) -> dict:
    checks = {
        "V1_rank_induced_bias": check_rank_induced_bias(subject, ranking_reported, bias_corrected),
        "V2_bootstrap": check_bootstrap(subject, adjustment_claimed, bootstrap_used),
        "V3_rank_interval": check_rank_interval(subject, winner_declared, interval_reported),
        "V4_tier_grouping": check_tier_grouping(subject, close_models, tier_scope),
        "V5_finite_sample_validation": check_finite_sample_validation(subject, correction_proposed, validated),
        "V6_assumptions": check_assumptions(subject, correction_claimed, assumptions_declared),
        "V7_publish_alongside": check_publish_alongside(subject, ruler_published, alongside_raw),
    }
    invalid = any(v.rlb_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.rlb_code not in _GOOD_CODES and v.rlb_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "RLB_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_top_only_detected": check_rank_induced_bias("sc1", True, False).rlb_code == "RLB.TOP_ONLY",
        "V2_naive_scores_detected": check_bootstrap("sc2", True, False).rlb_code == "RLB.NAIVE_SCORES",
        "V3_point_rank_detected": check_rank_interval("sc3", True, False).rlb_code == "RLB.POINT_RANK_ONLY",
        "V4_total_order_detected": check_tier_grouping("sc4", True, "no").rlb_code == "RLB.TOTAL_ORDER_FORCED",
        "V5_validation_absent_detected": check_finite_sample_validation("sc5", True, False).rlb_code == "RLB.VALIDATION_ABSENT",
        "V6_assumptions_implicit_detected": check_assumptions("sc6", True, False).rlb_code == "RLB.ASSUMPTIONS_IMPLICIT",
        "V7_adjusted_only_detected": check_publish_alongside("sc7", True, False).rlb_code == "RLB.ADJUSTED_ONLY",
        "V1_clean": check_rank_induced_bias("sc1c", True, True).rlb_code == "RLB.BIAS_CORRECTED",
        "V2_clean": check_bootstrap("sc2c", True, True).rlb_code == "RLB.BOOTSTRAP_USED",
        "literal_enum_rejected": check_tier_grouping("sc8", True, "maybe").rlb_code == "RLB.INVALID_INPUT",
        "int_as_bool_rejected": check_rank_induced_bias("sc9", 1, True).rlb_code == "RLB.INVALID_INPUT",
        "partial_rejected": check_tier_grouping("sc10", True, "partial").rlb_code == "RLB.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", bias_corrected=False, bootstrap_used=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "RLB_PROBE_SCORED" if ok else "RLB_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
