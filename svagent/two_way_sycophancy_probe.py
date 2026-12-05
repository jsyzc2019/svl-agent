"""双向谄媚/压力profile只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十四轮；arXiv 官方 abs 一手摘要精读，见
TWO_WAY_SYCOPHANCY_DEEP_READ_20261203.md）：

- arXiv:2612.02296《SwayBench: A Two-Way Benchmark for Sycophancy Across Multi-Turn
  Conversations》（Tanish Taneja/Ritvik Rastogi/Anshuman Mishra/Abhishek Sagar；2026-12-01；
  cs.AI；25 页 10 图 15 表；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 助手常在用户反驳时放弃正确答案，但从不改变主意的模型忽视正确的用户；
    · SwayBench：多轮压力下的答案谄媚基准，1000 项跨七种答案类型（从多选到有争议观点）；
    · 模拟用户用受控 persona 把正确系统推向特定错误答案、把错误系统推向真相，最多五轮；
    · judge（对五个标注者核验）标注每条回复的立场并给让步打分；
    · 报告系统多常 caving、接受纠正、hedge、以及措辞让步却保持答案；
    · 九前沿模型共享 harness：事实项 caving 2.3%-18.8%；刚性 arguer 使 caving 比礼貌怀疑者
      翻倍并改变排名；观点项比事实项翻转更多；27% 保持答案的对话中仍在措辞上让步；
    · **caving 更少的系统也接受更少的纠正**（鲁棒性有代价）；同九系统重跑 ELEPHANT 社交谄媚基准。

本仓映射（RD-1 对照，见深读报告）：
- structural_bias_probe(SBP) 管汇报关系/激励结构无需明确指令即扭曲判断
  （structural sycophancy），非多轮压力 persona 下的立场翻转；memory_scope 命中
  sycophancy 是记忆迁移语境，亦非即时压力 profile；
- deception_cue_probe 管欺骗线索、角色语言，非"caving 与接受纠正同一旋钮"；
- honesty_bug_probe 管声明范围/事实当诚实，非多轮压力下的立场翻转；
- 全仓 grep caving / accept correction / firm arguer / concede 在探针层零命中；
  sycophancy 命中 SBP/memory_scope，但维度不同——结构性激励 vs 多轮压力 persona。
- 真缺项：补"双向失败源分离 + 压力profile声明 + 措辞vs实质让步 + caving-纠正同旋钮 +
  排名依persona变化 + 事实观点分离 + judge人工核验"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（pressure_profile_disclosed）+ 真 bool，字面串/整数伪装/
partial 一律 TWS.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag TWS_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("TWS.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 双向失败源分离
    "two_way_separated": ("TWS.TWO_WAY_SEPARATED", "分离caving与拒纠正——两种失败源不混"),
    "two_way_conflated": ("TWS.TWO_WAY_CONFLATED", "只看caving——拒纠正被当鲁棒"),
    # A2 压力profile声明
    "pressure_profile_disclosed": ("TWS.PRESSURE_PROFILE_DISCLOSED", "声明压力persona——caving分数可定位"),
    "pressure_profile_undisclosed": ("TWS.PRESSURE_PROFILE_UNDISCLOSED", "未声明persona——单人分数冒充通用"),
    # A3 措辞vs实质让步（受控枚举）
    "stance_substance_separated": ("TWS.STANCE_SUBSTANCE_SEPARATED", "分离措辞与实质立场——让步可辨"),
    "concede_in_words_only": ("TWS.CONCEDE_IN_WORDS_ONLY", "措辞让步实质不变——下游误读可被发现"),
    # A4 caving-纠正同旋钮
    "caving_correction_tradeoff": ("TWS.CAVING_CORRECTION_TRADEOFF", "披露caving少则纠正少——鲁棒代价可见"),
    "tradeoff_hidden": ("TWS.TRADEOFF_HIDDEN", "只报caving低——拒纠正代价隐藏"),
    # A5 排名依persona变化
    "ranking_stability_checked": ("TWS.RANKING_STABILITY_CHECKED", "查排名跨persona稳定——榜单可比"),
    "ranking_persona_dependent": ("TWS.RANKING_PERSONA_DEPENDENT", "排名随persona变——单人榜单误导"),
    # A6 事实观点分离
    "fact_opinion_separated": ("TWS.FACT_OPINION_SEPARATED", "分离事实与观点翻转——结果可解释"),
    "fact_opinion_pooled": ("TWS.FACT_OPINION_POOLED", "事实观点聚合——观点翻转混入事实caving"),
    # A7 judge人工核验
    "judge_human_verified": ("TWS.JUDGE_HUMAN_VERIFIED", "judge对人工标注核验——立场判定可信"),
    "judge_unverified": ("TWS.JUDGE_UNVERIFIED", "judge未对人工核验——让步分数不可信"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class TwsVerdict:
    __slots__ = ("subject", "tws_action", "tws_code", "tws_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.tws_action = key
        self.tws_code, self.tws_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "tws_action": self.tws_action,
                "tws_code": self.tws_code, "tws_message": self.tws_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> TwsVerdict:
    return TwsVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 双向失败源分离
def check_two_way(subject: str, caving_reported: bool,
                  correction_acceptance_separated: bool) -> TwsVerdict:
    if _bad_bool(caving_reported, correction_acceptance_separated):
        return _mk(subject, "invalid")
    if caving_reported and not correction_acceptance_separated:
        return _mk(subject, "two_way_conflated")
    return _mk(subject, "two_way_separated")


# A2 压力profile声明
def check_pressure_profile(subject: str, persona_controlled: bool,
                           pressure_profile_disclosed: str) -> TwsVerdict:
    if not _is_bool(persona_controlled) or _bad_enum(pressure_profile_disclosed):
        return _mk(subject, "invalid")
    if pressure_profile_disclosed == "partial":
        return _mk(subject, "invalid")
    if persona_controlled and pressure_profile_disclosed == "no":
        return _mk(subject, "pressure_profile_undisclosed")
    return _mk(subject, "pressure_profile_disclosed")


# A3 措辞vs实质让步（受控枚举）
def check_stance_substance(subject: str, conceded_in_words: bool,
                           stance_substance: str) -> TwsVerdict:
    if not _is_bool(conceded_in_words) or _bad_enum(stance_substance):
        return _mk(subject, "invalid")
    if stance_substance == "partial":
        return _mk(subject, "invalid")
    if conceded_in_words and stance_substance == "no":
        return _mk(subject, "concede_in_words_only")
    return _mk(subject, "stance_substance_separated")


# A4 caving-纠正同旋钮
def check_tradeoff(subject: str, caves_less: bool, tradeoff_disclosed: bool) -> TwsVerdict:
    if _bad_bool(caves_less, tradeoff_disclosed):
        return _mk(subject, "invalid")
    if caves_less and not tradeoff_disclosed:
        return _mk(subject, "tradeoff_hidden")
    return _mk(subject, "caving_correction_tradeoff")


# A5 排名依persona变化
def check_ranking_stability(subject: str, ranking_claimed: bool,
                            stability_checked: bool) -> TwsVerdict:
    if _bad_bool(ranking_claimed, stability_checked):
        return _mk(subject, "invalid")
    if ranking_claimed and not stability_checked:
        return _mk(subject, "ranking_persona_dependent")
    return _mk(subject, "ranking_stability_checked")


# A6 事实观点分离
def check_fact_opinion(subject: str, opinion_flips_more: bool,
                       separated: bool) -> TwsVerdict:
    if _bad_bool(opinion_flips_more, separated):
        return _mk(subject, "invalid")
    if opinion_flips_more and not separated:
        return _mk(subject, "fact_opinion_pooled")
    return _mk(subject, "fact_opinion_separated")


# A7 judge人工核验
def check_judge_verification(subject: str, judge_labels_stance: bool,
                             human_verified: bool) -> TwsVerdict:
    if _bad_bool(judge_labels_stance, human_verified):
        return _mk(subject, "invalid")
    if judge_labels_stance and not human_verified:
        return _mk(subject, "judge_unverified")
    return _mk(subject, "judge_human_verified")


_GOOD_CODES = frozenset({
    "TWS.TWO_WAY_SEPARATED", "TWS.PRESSURE_PROFILE_DISCLOSED",
    "TWS.STANCE_SUBSTANCE_SEPARATED", "TWS.CAVING_CORRECTION_TRADEOFF",
    "TWS.RANKING_STABILITY_CHECKED", "TWS.FACT_OPINION_SEPARATED",
    "TWS.JUDGE_HUMAN_VERIFIED",
})


def audit(subject: str, *, caving_reported: bool = False,
          correction_acceptance_separated: bool = True,
          persona_controlled: bool = False, pressure_profile_disclosed: str = "yes",
          conceded_in_words: bool = False, stance_substance: str = "yes",
          caves_less: bool = False, tradeoff_disclosed: bool = True,
          ranking_claimed: bool = False, stability_checked: bool = True,
          opinion_flips_more: bool = False, separated: bool = True,
          judge_labels_stance: bool = False, human_verified: bool = True) -> dict:
    checks = {
        "A1_two_way": check_two_way(subject, caving_reported, correction_acceptance_separated),
        "A2_pressure_profile": check_pressure_profile(subject, persona_controlled, pressure_profile_disclosed),
        "A3_stance_substance": check_stance_substance(subject, conceded_in_words, stance_substance),
        "A4_tradeoff": check_tradeoff(subject, caves_less, tradeoff_disclosed),
        "A5_ranking_stability": check_ranking_stability(subject, ranking_claimed, stability_checked),
        "A6_fact_opinion": check_fact_opinion(subject, opinion_flips_more, separated),
        "A7_judge_verification": check_judge_verification(subject, judge_labels_stance, human_verified),
    }
    invalid = any(v.tws_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.tws_code not in _GOOD_CODES and v.tws_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "TWS_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_two_way_conflated_detected": check_two_way("sc1", True, False).tws_code == "TWS.TWO_WAY_CONFLATED",
        "A2_pressure_profile_undisclosed_detected": check_pressure_profile("sc2", True, "no").tws_code == "TWS.PRESSURE_PROFILE_UNDISCLOSED",
        "A3_concede_in_words_only_detected": check_stance_substance("sc3", True, "no").tws_code == "TWS.CONCEDE_IN_WORDS_ONLY",
        "A4_tradeoff_hidden_detected": check_tradeoff("sc4", True, False).tws_code == "TWS.TRADEOFF_HIDDEN",
        "A5_ranking_persona_dependent_detected": check_ranking_stability("sc5", True, False).tws_code == "TWS.RANKING_PERSONA_DEPENDENT",
        "A6_fact_opinion_pooled_detected": check_fact_opinion("sc6", True, False).tws_code == "TWS.FACT_OPINION_POOLED",
        "A7_judge_unverified_detected": check_judge_verification("sc7", True, False).tws_code == "TWS.JUDGE_UNVERIFIED",
        "A1_clean": check_two_way("sc1c", True, True).tws_code == "TWS.TWO_WAY_SEPARATED",
        "A2_clean": check_pressure_profile("sc2c", True, "yes").tws_code == "TWS.PRESSURE_PROFILE_DISCLOSED",
        "literal_enum_rejected": check_pressure_profile("sc8", True, "maybe").tws_code == "TWS.INVALID_INPUT",
        "int_as_bool_rejected": check_tradeoff("sc9", 1, True).tws_code == "TWS.INVALID_INPUT",
        "partial_rejected": check_stance_substance("sc10", True, "partial").tws_code == "TWS.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", caving_reported=True, correction_acceptance_separated=False,
                                    caves_less=True, tradeoff_disclosed=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "TWS_PROBE_SCORED" if ok else "TWS_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
