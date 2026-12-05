"""自改进治理(SIG)只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 阅鉴十篇：AI 研究/科学发现自动化 + 自改进 Agent + 技能记忆演化）：
一手取证见 SELF_IMPROVEMENT_GOVERNANCE_DEEP_READ_20261203.md。

- [1] Nature 651:914-919《Towards end-to-end automation of AI research》(The AI Scientist,
  Sakana AI, DOI 10.1038/s41586-026-10265-5)：idea archive + 树搜索实验 + 自动评审
  5-review ensemble/meta-review；一篇手稿过 workshop 首轮评审(6.33/10)，但自陈未达主会。
- [2] Nature 654:909-916《An AI system to help scientists write expert-level empirical
  software》(ERA, Google, DOI 10.1038/s41586-026-10658-6)：把软件创作变"可评分任务"，
  LLM 语义变异 + Flat-UCB 树搜索(可从任意历史节点回溯)；40 个单细胞方法超公开榜单、
  14 个 COVID 模型超 CDC ensemble；自陈"不等于真正科学发现(无因果/理论推理)"。
- [3] Nature 655:487-496《Accelerating scientific discovery with Co-Scientist》(Google,
  DOI 10.1038/s41586-026-10644-y)：generate-debate-evolve；Elo tournament 初始 1200；
  **Evolution agent 只生成新假设、不修改/替换高分旧假设**(防止劣质改进破坏 top 假设)；
  meta-review 汇总评审模式反馈给其他 agent；LLM-as-judge 评估自陈主观非 ground truth。
- [4] Nature 655:497-505《A multi-agent system for automating scientific discovery》(Robin,
  DOI 10.1038/s41586-026-10652-y)：lab-in-the-loop；专用文献 agent Crow/Falcon 防幻觉引用
  (消融：o4-mini 44.5% 幻觉引用 vs Crow 0%)；Finch 8 条分析轨迹 + meta-analysis 共识。
- [6] Huxley-Gödel Machine (arXiv:2510.21614, ICLR 2026 Oral)：**Metaproductivity-Performance
  Mismatch**——用当前 benchmark 性能挑自改进分支会错(元生产力≠当前性能)；CMP 度量用
  "后代聚合性能"作为自改进潜力指标，模拟 Gödel Machine 在假设下的行为。
- [10] Can Language Models Discover Scaling Laws? (arXiv:2507.21184, ICLR 2026)：SLDAgent
  **公式与参数共同进化**(evolution-based co-optimize)，5000+ 实验/8 任务；发现的定律
  外推一致优于人类定律；须防"内插冒充外推"与数据快照/榜单泄漏(论文固定 2025-05-18 快照)。

本仓映射（RD-1 对照，见深读报告）：
- 已覆盖不重复：DGM archive/自改(§4S22/§4S23 audit_dgm)、Hyperagents 元层可编辑(同)、
  skill_admission_calibration+skill_lifecycle_honesty(技能准入/退役)、improvement_memory
  (Rationale/Predicted/Observed/Context 四要素)、self_evolving(单调递归)、citation_provenance
  (引用出处反事实溯源，覆盖 Robin 幻觉引用)、disinvestment 未被单列但属范畴外宏观叙事。
- 真缺项(可代码化)：①当前性能冒充改进潜力(HGM CMP 维度，全仓 metaproductivity/CMP 零命中)；
  ②自改进时替换掉高分旧版本(Co-Scientist 不替换纪律)；③外推公式未证优于基线即采信(SLD)；
  ④内插当外推(SLD 快照/泄漏纪律)；⑤自评即结论(meta-review/LLM-judge 自陈主观非 GT)。
- 范畴外(沉淀知识不代码化)：ERA/AI Scientist 的端到端 wet-lab 与训练期 RL(DualAdv-GRPO)、
  Elo 数值本身、具体百分比——论文对象与判定无关，只借纪律语义。

纪律：纯只读；真 bool + 非负 int + 受控枚举 yes/no/partial；字面串/整数伪装 bool/
partial 一律 SIG.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；六字段边界固定；
flag SIG_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("SIG.INVALID_INPUT", "入参非受控枚举/真bool/非负int——字面串或整数伪装一律flag,不体检"),
    # V1 潜力用后代聚合(CMP)而非当前性能
    "descendant_aggregate": ("SIG.DESCENDANT_AGGREGATE", "以后代聚合性能作改进潜力——元生产力与当前性能分离"),
    "current_performance_as_potential": ("SIG.CURRENT_PERFORMANCE_AS_POTENTIAL", "拿当前性能当改进潜力——Metaproductivity-Performance Mismatch"),
    # V2 不替换高分旧版本
    "new_variant_only": ("SIG.NEW_VARIANT_ONLY", "改进只新增候选、保留高分旧版本——防劣质改进破坏top"),
    "overwrite_top": ("SIG.OVERWRITE_TOP", "改进直接覆盖高分旧版本——无保护易被劣质改进带偏"),
    # V3 meta-review 反馈闭环
    "cross_round_feedback": ("SIG.CROSS_ROUND_FEEDBACK", "汇总评审模式反馈给后续轮次——meta-review闭环"),
    "no_cross_round_feedback": ("SIG.NO_CROSS_ROUND_FEEDBACK", "评审只判定不回流——无跨轮自我改进"),
    # V4 外推须优于基线
    "extrapolation_beats_baseline": ("SIG.EXTRAPOLATION_BEATS_BASELINE", "发现公式在留出的外推区间优于人类基线才采信"),
    "in_sample_only": ("SIG.IN_SAMPLE_ONLY", "仅内插拟合好就采信——未证外推优于基线"),
    # V5 内插与外推分离（快照/泄漏）
    "heldout_extrapolation": ("SIG.HELDOUT_EXTRAPOLATION", "留出更大尺度做真外推、锁数据快照防泄漏"),
    "interpolation_as_extrapolation": ("SIG.INTERPOLATION_AS_EXTRAPOLATION", "拿内插当外推或未锁快照——结论可被泄漏抬高"),
    # V6 自评非结论
    "self_eval_nonfinal": ("SIG.SELF_EVAL_NONFINAL", "自评/LLM-as-judge仅排序信号,标注主观非ground truth"),
    "self_eval_as_truth": ("SIG.SELF_EVAL_AS_TRUTH", "把自评当客观结论——主观评分冒充ground truth"),
    # V7 评分任务须明确 quality metric
    "scorable_metric_declared": ("SIG.SCORABLE_METRIC_DECLARED", "优化对象有明确可评分质量指标——搜索有锚"),
    "metric_undeclared": ("SIG.METRIC_UNDECLARED", "声称优化但无质量指标——搜索无客观锚"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SigVerdict:
    __slots__ = ("subject", "sig_action", "sig_code", "sig_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.sig_action = key
        self.sig_code, self.sig_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "sig_action": self.sig_action,
                "sig_code": self.sig_code, "sig_message": self.sig_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SigVerdict:
    return SigVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 潜力用后代聚合(CMP)
def check_descendant_aggregate(subject: str, selecting_branch: bool,
                               uses_descendant_aggregate: bool) -> SigVerdict:
    if _bad_bool(selecting_branch, uses_descendant_aggregate):
        return _mk(subject, "invalid")
    if selecting_branch and not uses_descendant_aggregate:
        return _mk(subject, "current_performance_as_potential")
    return _mk(subject, "descendant_aggregate")


# V2 不替换高分旧版本
def check_new_variant_only(subject: str, improving_top: bool,
                           preserves_existing: bool) -> SigVerdict:
    if _bad_bool(improving_top, preserves_existing):
        return _mk(subject, "invalid")
    if improving_top and not preserves_existing:
        return _mk(subject, "overwrite_top")
    return _mk(subject, "new_variant_only")


# V3 meta-review 反馈闭环
def check_cross_round_feedback(subject: str, reviews_collected: bool,
                               fed_back: bool) -> SigVerdict:
    if _bad_bool(reviews_collected, fed_back):
        return _mk(subject, "invalid")
    if reviews_collected and not fed_back:
        return _mk(subject, "no_cross_round_feedback")
    return _mk(subject, "cross_round_feedback")


# V4 外推须优于基线（partial 受控枚举）
def check_extrapolation_beats_baseline(subject: str, claims_discovered: bool,
                                       extrapolation_scope: str) -> SigVerdict:
    if not _is_bool(claims_discovered) or _bad_enum(extrapolation_scope):
        return _mk(subject, "invalid")
    if extrapolation_scope == "partial":
        return _mk(subject, "invalid")
    if claims_discovered and extrapolation_scope != "yes":
        return _mk(subject, "in_sample_only")
    return _mk(subject, "extrapolation_beats_baseline")


# V5 内插与外推分离（快照/泄漏）
def check_heldout_extrapolation(subject: str, extrapolation_claimed: bool,
                                heldout_locked: bool) -> SigVerdict:
    if _bad_bool(extrapolation_claimed, heldout_locked):
        return _mk(subject, "invalid")
    if extrapolation_claimed and not heldout_locked:
        return _mk(subject, "interpolation_as_extrapolation")
    return _mk(subject, "heldout_extrapolation")


# V6 自评非结论
def check_self_eval_nonfinal(subject: str, self_scored: bool,
                             declared_nonfinal: bool) -> SigVerdict:
    if _bad_bool(self_scored, declared_nonfinal):
        return _mk(subject, "invalid")
    if self_scored and not declared_nonfinal:
        return _mk(subject, "self_eval_as_truth")
    return _mk(subject, "self_eval_nonfinal")


# V7 评分任务须明确 quality metric
def check_scorable_metric(subject: str, optimization_claimed: bool,
                          metric_declared: bool) -> SigVerdict:
    if _bad_bool(optimization_claimed, metric_declared):
        return _mk(subject, "invalid")
    if optimization_claimed and not metric_declared:
        return _mk(subject, "metric_undeclared")
    return _mk(subject, "scorable_metric_declared")


_GOOD_CODES = frozenset({
    "SIG.DESCENDANT_AGGREGATE", "SIG.NEW_VARIANT_ONLY", "SIG.CROSS_ROUND_FEEDBACK",
    "SIG.EXTRAPOLATION_BEATS_BASELINE", "SIG.HELDOUT_EXTRAPOLATION",
    "SIG.SELF_EVAL_NONFINAL", "SIG.SCORABLE_METRIC_DECLARED",
})


def audit(subject: str, *, selecting_branch: bool = True, uses_descendant_aggregate: bool = True,
          improving_top: bool = True, preserves_existing: bool = True,
          reviews_collected: bool = True, fed_back: bool = True,
          claims_discovered: bool = True, extrapolation_scope: str = "yes",
          extrapolation_claimed: bool = True, heldout_locked: bool = True,
          self_scored: bool = True, declared_nonfinal: bool = True,
          optimization_claimed: bool = True, metric_declared: bool = True) -> dict:
    checks = {
        "V1_descendant_aggregate": check_descendant_aggregate(subject, selecting_branch, uses_descendant_aggregate),
        "V2_new_variant_only": check_new_variant_only(subject, improving_top, preserves_existing),
        "V3_cross_round_feedback": check_cross_round_feedback(subject, reviews_collected, fed_back),
        "V4_extrapolation_baseline": check_extrapolation_beats_baseline(subject, claims_discovered, extrapolation_scope),
        "V5_heldout_extrapolation": check_heldout_extrapolation(subject, extrapolation_claimed, heldout_locked),
        "V6_self_eval_nonfinal": check_self_eval_nonfinal(subject, self_scored, declared_nonfinal),
        "V7_scorable_metric": check_scorable_metric(subject, optimization_claimed, metric_declared),
    }
    invalid = any(v.sig_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.sig_code not in _GOOD_CODES and v.sig_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SIG_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_current_perf_as_potential_detected": check_descendant_aggregate("sc1", True, False).sig_code == "SIG.CURRENT_PERFORMANCE_AS_POTENTIAL",
        "V2_overwrite_top_detected": check_new_variant_only("sc2", True, False).sig_code == "SIG.OVERWRITE_TOP",
        "V3_no_feedback_detected": check_cross_round_feedback("sc3", True, False).sig_code == "SIG.NO_CROSS_ROUND_FEEDBACK",
        "V4_in_sample_only_detected": check_extrapolation_beats_baseline("sc4", True, "no").sig_code == "SIG.IN_SAMPLE_ONLY",
        "V5_interpolation_as_extrap_detected": check_heldout_extrapolation("sc5", True, False).sig_code == "SIG.INTERPOLATION_AS_EXTRAPOLATION",
        "V6_self_eval_as_truth_detected": check_self_eval_nonfinal("sc6", True, False).sig_code == "SIG.SELF_EVAL_AS_TRUTH",
        "V7_metric_undeclared_detected": check_scorable_metric("sc7", True, False).sig_code == "SIG.METRIC_UNDECLARED",
        "V1_clean": check_descendant_aggregate("sc1c", True, True).sig_code == "SIG.DESCENDANT_AGGREGATE",
        "V4_not_claiming_clean": check_extrapolation_beats_baseline("sc4c", False, "no").sig_code == "SIG.EXTRAPOLATION_BEATS_BASELINE",
        "literal_enum_rejected": check_extrapolation_beats_baseline("sc8", True, "maybe").sig_code == "SIG.INVALID_INPUT",
        "partial_rejected": check_extrapolation_beats_baseline("sc9", True, "partial").sig_code == "SIG.INVALID_INPUT",
        "int_as_bool_rejected": check_new_variant_only("sc10", 1, True).sig_code == "SIG.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", uses_descendant_aggregate=False, preserves_existing=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SIG_PROBE_SCORED" if ok else "SIG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
