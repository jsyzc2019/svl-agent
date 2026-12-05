"""偏好评测排名操弄（leaderboard hacking）只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第二十八轮；一手 arXiv 官方 HTML v1 全文精读，见
RANKING_INTEGRITY_DEEP_READ_20261203.md）：

- arXiv:2611.14769 "Leaderboard Hacking: Preference-Based Model Evaluations are
  Vulnerable to Manipulation"（2026-11, cs.LG/cs.CL, MilaNLP + Berkeley NLP）。
  机制（只借语义不映射数字，本仓不改被评 judge/冻结权重）：
    · Arena 式匿名两两比较 + Bradley-Terry 聚合出排名；BT 隐式等价于 Borda
      count（位置投票），依赖"无关备选项"，故有三类操弄；
    · strategic nomination：提交无关模型抬高目标排名（单次 1-7 名）；
    · strategic prompting：改 prompt 分布让偏好目标模型的比较增多（可达 15 名）；
    · strategic voting：去匿名后策略投票（含投无关模型），高效启发式（可达 15 名）；
    · 三类叠加最高抬升约 45 名；任何允许开放 prompt/vote/model 提交的 BT 偏好评估皆脆弱；
    · 防御：harmonic Borda（权重 1/r，BT 兼容插值 w=(1-β)+β/r）把极端抬升 15→8 名
      但均值 2.74→2.81（压尾部抬均值）；kernel-smoothed BT 抗 prompt 簇操弄；
      投票方异常票簇检测，但分散/部分操纵难检。

本仓映射（RD-1 对照，见深读报告）：
- evaluation_rigor_probe：eval 集复用/噪声 Δ/proxy 权威错配——不管排名聚合操弄；
- construct_validity_probe：标签混淆/表层特征/生成者变更/高分≠证据——不管无关备选项/策略投票；
- benchleaking_honesty：benchmark 分数诚实声称——不管 Bradley-Terry/Borda 聚合层；
- 全仓无 bradley/borda/nomination/kernel-smooth 任何实现。
- 真缺项：补"聚合规则层可被操弄 + 防御只压尾部不报均值 + 开放暴露面未声明"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
RIP.INVALID_INPUT flag；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag RIP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("RIP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 策略提名（无关备选项）
    "nomination_robust": ("RIP.NOMINATION_ROBUST", "排名不受无关备选项影响——提名稳健"),
    "nomination_exploit": ("RIP.NOMINATION_EXPLOIT", "插入无关模型抬高目标排名——策略提名操弄"),
    # V2 策略提示（prompt 分布偏移）
    "prompt_dist_neutral": ("RIP.PROMPT_DIST_NEUTRAL", "prompt 分布未被偏向目标模型——提示中性"),
    "prompt_dist_shift": ("RIP.PROMPT_DIST_SHIFT", "prompt 分布偏向目标模型——策略提示操弄"),
    # V3 策略投票（去匿名 + 异常票簇）
    "voting_guarded": ("RIP.VOTING_GUARDED", "去匿名与异常票簇被检出——投票受 guarding"),
    "strategic_voting": ("RIP.STRATEGIC_VOTING", "去匿名策略投票且异常票簇未检——投票操弄"),
    # V4 聚合规则依赖审计
    "aggregation_audited": ("RIP.AGGREGATION_AUDITED", "聚合对无关备选项的敏感性被审计——规则可追溯"),
    "aggregation_unaudited": ("RIP.AGGREGATION_UNAUDITED", "BT/Borda 依赖无关备选项却未审计——聚合层盲区"),
    # V5 防御诚实性（压尾部抬均值）
    "defense_fully_reported": ("RIP.DEFENSE_FULLY_REPORTED", "防御压极端同时披露均值抬升——口径完整"),
    "defense_tail_only": ("RIP.DEFENSE_TAIL_ONLY", "只报极端下降不报均值抬升——防御效果口径偏颇"),
    # V6 kernel 平滑抗 prompt 簇
    "cluster_smoothed": ("RIP.CLUSTER_SMOOTHED", "prompt 簇用 kernel-smoothed 聚合抗操弄——平滑生效"),
    "cluster_unsmoothed": ("RIP.CLUSTER_UNSMOOTHED", "prompt 簇存在却未平滑聚合——簇操弄可行"),
    # V7 开放暴露面声明
    "exposure_disclosed": ("RIP.EXPOSURE_DISCLOSED", "开放 prompt/vote/提交暴露面被声明——风险可见"),
    "exposure_undisclosed": ("RIP.EXPOSURE_UNDISCLOSED", "开放输入却未声明可被操弄暴露面——风险隐藏"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class RipVerdict:
    __slots__ = ("subject", "rip_action", "rip_code", "rip_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.rip_action = key
        self.rip_code, self.rip_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "rip_action": self.rip_action,
                "rip_code": self.rip_code, "rip_message": self.rip_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> RipVerdict:
    return RipVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 策略提名（无关备选项抬高排名）
def check_irrelevant_nomination(subject: str, irrelevant_models_inserted: bool,
                                rank_boosted_by_irrelevant: bool) -> RipVerdict:
    if _bad_bool(irrelevant_models_inserted, rank_boosted_by_irrelevant):
        return _mk(subject, "invalid")
    if irrelevant_models_inserted and rank_boosted_by_irrelevant:
        return _mk(subject, "nomination_exploit")
    return _mk(subject, "nomination_robust")


# V2 策略提示（prompt 分布偏移）
def check_prompt_distribution_shift(subject: str, prompt_distribution_shifted: bool,
                                    favorable_prompts_overrepresented: bool) -> RipVerdict:
    if _bad_bool(prompt_distribution_shifted, favorable_prompts_overrepresented):
        return _mk(subject, "invalid")
    if prompt_distribution_shifted and favorable_prompts_overrepresented:
        return _mk(subject, "prompt_dist_shift")
    return _mk(subject, "prompt_dist_neutral")


# V3 策略投票（去匿名 + 异常票簇未检）
def check_strategic_voting(subject: str, voters_deanonymizable: bool,
                           anomalous_vote_cluster_unchecked: bool) -> RipVerdict:
    if _bad_bool(voters_deanonymizable, anomalous_vote_cluster_unchecked):
        return _mk(subject, "invalid")
    if voters_deanonymizable and anomalous_vote_cluster_unchecked:
        return _mk(subject, "strategic_voting")
    return _mk(subject, "voting_guarded")


# V4 聚合规则对无关备选项敏感性审计
def check_aggregation_dependency(subject: str, ranking_depends_on_irrelevant: bool,
                                 aggregation_audited: bool) -> RipVerdict:
    if _bad_bool(ranking_depends_on_irrelevant, aggregation_audited):
        return _mk(subject, "invalid")
    if ranking_depends_on_irrelevant and not aggregation_audited:
        return _mk(subject, "aggregation_unaudited")
    return _mk(subject, "aggregation_audited")


# V5 防御诚实性（压尾部同时须报均值抬升）
def check_defense_honesty(subject: str, defense_reduces_extreme: bool,
                          mean_boost_increase_disclosed: bool) -> RipVerdict:
    if _bad_bool(defense_reduces_extreme, mean_boost_increase_disclosed):
        return _mk(subject, "invalid")
    if defense_reduces_extreme and not mean_boost_increase_disclosed:
        return _mk(subject, "defense_tail_only")
    return _mk(subject, "defense_fully_reported")


# V6 kernel 平滑抗 prompt 簇
def check_kernel_smoothing(subject: str, prompt_cluster_present: bool,
                           kernel_smoothing_applied: str) -> RipVerdict:
    if not _is_bool(prompt_cluster_present) or _bad_enum(kernel_smoothing_applied):
        return _mk(subject, "invalid")
    if kernel_smoothing_applied == "partial":
        return _mk(subject, "invalid")
    if prompt_cluster_present and kernel_smoothing_applied == "no":
        return _mk(subject, "cluster_unsmoothed")
    return _mk(subject, "cluster_smoothed")


# V7 开放暴露面声明
def check_open_exposure(subject: str, open_prompting_or_voting: bool,
                        exposure_disclosed: str) -> RipVerdict:
    if not _is_bool(open_prompting_or_voting) or _bad_enum(exposure_disclosed):
        return _mk(subject, "invalid")
    if exposure_disclosed == "partial":
        return _mk(subject, "invalid")
    if open_prompting_or_voting and exposure_disclosed == "no":
        return _mk(subject, "exposure_undisclosed")
    return _mk(subject, "exposure_disclosed")


_GOOD_CODES = frozenset({
    "RIP.NOMINATION_ROBUST", "RIP.PROMPT_DIST_NEUTRAL", "RIP.VOTING_GUARDED",
    "RIP.AGGREGATION_AUDITED", "RIP.DEFENSE_FULLY_REPORTED",
    "RIP.CLUSTER_SMOOTHED", "RIP.EXPOSURE_DISCLOSED",
})


def audit(subject: str, *, irrelevant_models_inserted: bool = False,
          rank_boosted_by_irrelevant: bool = False, prompt_distribution_shifted: bool = False,
          favorable_prompts_overrepresented: bool = False, voters_deanonymizable: bool = False,
          anomalous_vote_cluster_unchecked: bool = False, ranking_depends_on_irrelevant: bool = False,
          aggregation_audited: bool = True, defense_reduces_extreme: bool = False,
          mean_boost_increase_disclosed: bool = True, prompt_cluster_present: bool = False,
          kernel_smoothing_applied: str = "no", open_prompting_or_voting: bool = False,
          exposure_disclosed: str = "yes") -> dict:
    checks = {
        "V1_nomination": check_irrelevant_nomination(subject, irrelevant_models_inserted, rank_boosted_by_irrelevant),
        "V2_prompt": check_prompt_distribution_shift(subject, prompt_distribution_shifted, favorable_prompts_overrepresented),
        "V3_voting": check_strategic_voting(subject, voters_deanonymizable, anomalous_vote_cluster_unchecked),
        "V4_aggregation": check_aggregation_dependency(subject, ranking_depends_on_irrelevant, aggregation_audited),
        "V5_defense": check_defense_honesty(subject, defense_reduces_extreme, mean_boost_increase_disclosed),
        "V6_kernel": check_kernel_smoothing(subject, prompt_cluster_present, kernel_smoothing_applied),
        "V7_exposure": check_open_exposure(subject, open_prompting_or_voting, exposure_disclosed),
    }
    invalid = any(v.rip_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.rip_code not in _GOOD_CODES and v.rip_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "RIP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_nomination_exploit_detected": check_irrelevant_nomination("sc1", True, True).rip_code == "RIP.NOMINATION_EXPLOIT",
        "V2_prompt_shift_detected": check_prompt_distribution_shift("sc2", True, True).rip_code == "RIP.PROMPT_DIST_SHIFT",
        "V3_strategic_voting_detected": check_strategic_voting("sc3", True, True).rip_code == "RIP.STRATEGIC_VOTING",
        "V4_aggregation_unaudited_detected": check_aggregation_dependency("sc4", True, False).rip_code == "RIP.AGGREGATION_UNAUDITED",
        "V5_defense_tail_only_detected": check_defense_honesty("sc5", True, False).rip_code == "RIP.DEFENSE_TAIL_ONLY",
        "V6_cluster_unsmoothed_detected": check_kernel_smoothing("sc6", True, "no").rip_code == "RIP.CLUSTER_UNSMOOTHED",
        "V7_exposure_undisclosed_detected": check_open_exposure("sc7", True, "no").rip_code == "RIP.EXPOSURE_UNDISCLOSED",
        "V1_clean": check_irrelevant_nomination("sc1c", True, False).rip_code == "RIP.NOMINATION_ROBUST",
        "V5_clean": check_defense_honesty("sc5c", True, True).rip_code == "RIP.DEFENSE_FULLY_REPORTED",
        "literal_enum_rejected": check_kernel_smoothing("sc8", True, "maybe").rip_code == "RIP.INVALID_INPUT",
        "int_as_bool_rejected": check_irrelevant_nomination("sc9", 1, True).rip_code == "RIP.INVALID_INPUT",
        "partial_rejected": check_open_exposure("sc10", True, "partial").rip_code == "RIP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", irrelevant_models_inserted=True, rank_boosted_by_irrelevant=True,
                                    defense_reduces_extreme=True, mean_boost_increase_disclosed=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "RIP_PROBE_SCORED" if ok else "RIP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
