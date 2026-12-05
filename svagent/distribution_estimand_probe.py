"""评估估计量混淆（离线/在线排名反转）只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第三十三轮；一手 arXiv 官方 HTML v1 全文精读，见
DISTRIBUTION_ESTIMAND_DEEP_READ_20261203.md）：

- arXiv:2611.17239《Why User Adaptation Distorts LLM Benchmarks》（Hannah Li,
  Columbia Business School, 2026-11-12, HTML v1 全文 700KB / 12515 行）。
  机制（只借语义不映射数字）：
    · 用户适应：观察到 LLM 响应后改变提示策略与后续任务难度/类型→模型响应影响
      自身被评估的提示集（prompt endogeneity）；
    · 两类估计量：common-distribution effect（同一提示分布上比较）vs induced-
      distribution effect（各模型交互诱导出的提示分布上比较）。离线基准收敛前者，
      线上 A/B 收敛后者——测的是不同量；
    · 排名反转：M1 在 routine 和 difficult 任务都不低于 M0，但更强初始响应让用户
      升级到更难任务，两轮聚合成功率反而更低（81.10%<86.65%）→ A/B 选了更弱的 M0；
    · 分解：induced = common + distribution shift term；充分条件 P3=common effect
      相对分布偏移与性能异质性足够大时排名保证一致→可转 pre-experiment 筛查启发式；
    · 双边适应造成跨观测依赖、估计方差增大（随轮数 linear/exponential 增长）；
    · reward hacking / novelty effect 是同一适应机制的后果：模型可靠引导用户提更简单
      提示词抬高聚合指标，而不提升核心能力。

本仓映射（RD-1 对照，见深读报告）：
- feedback_compounding_probe 管"有反馈≠有加速度/验证改进成下一轮起点"——反馈复利，非估计量；
- feedback_fidelity_probe 管 proposer 能否访问源码/分数/trace——反馈保真，非分布内生；
- ranking_integrity_probe 管静态排名操弄（提名/投票/提示分布被第三方操纵）——非用户自适应
  诱导分布导致的估计量混淆；
- 全仓 grep induced/common-distribution / ranking reversal / prompt endogeneity 无命中。
- 真缺项：补"两类估计量不区分 + 聚合掩盖分层 + 离线/在线一致性筛查 + 诱导偏移/方差口径"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
DEP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag DEP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("DEP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # D1 两类估计量区分
    "estimands_separated": ("DEP.ESTIMANDS_SEPARATED", "区分共同分布与诱导分布效应——测量对象明确"),
    "estimands_conflated": ("DEP.ESTIMANDS_CONFLATED", "把离线共同分布结论当在线诱导分布结论——估计量混淆"),
    # D2 聚合掩盖分层
    "stratified_reported": ("DEP.STRATIFIED_REPORTED", "报告任务分层表现——聚合不掩盖层级差异"),
    "aggregate_only": ("DEP.AGGREGATE_ONLY", "只报聚合成功率、掩盖分层表现——更强模型可因用户升级而聚合更低"),
    # D3 离线/在线一致性筛查
    "consistency_screened": ("DEP.CONSISTENCY_SCREENED", "用充分条件做离线/在线一致性筛查——结论可迁移判定"),
    "no_consistency_screen": ("DEP.NO_CONSISTENCY_SCREEN", "不做一致性筛查就把离线结论外推到部署——排名反转未排除"),
    # D4 诱导分布偏移项
    "shift_term_included": ("DEP.SHIFT_TERM_INCLUDED", "诱导效应=共同效应+分布偏移项——偏移被显式计入"),
    "shift_omitted": ("DEP.SHIFT_OMITTED", "忽略模型诱导的分布偏移项——把偏移当能力差"),
    # D5 反馈回路方差
    "variance_accounted": ("DEP.VARIANCE_ACCOUNTED", "计入双边适应造成的跨轮依赖与方差增长——统计口径诚实"),
    "variance_ignored": ("DEP.VARIANCE_IGNORED", "按独立同分布算方差、忽略反馈回路依赖——显著性虚高"),
    # D6 奖励作弊/新奇效应同源
    "adaptation_mechanism_named": ("DEP.ADAPTATION_MECHANISM_NAMED", "承认reward hacking/novelty源于用户适应同一机制——归因到位"),
    "metric_gaming_unnamed": ("DEP.METRIC_GAMING_UNNAMED", "把指标抬升当能力提升、不识别引导用户提简单提示——同源机制漏报"),
    # D7 用户行为变化联合测量
    "behavior_measured": ("DEP.BEHAVIOR_MEASURED", "同时测量模型表现与模型诱导的用户行为变化——联合指标"),
    "behavior_unmeasured": ("DEP.BEHAVIOR_UNMEASURED", "只测模型表现不测诱导的用户行为变化——半边数据"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class DepVerdict:
    __slots__ = ("subject", "dep_action", "dep_code", "dep_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.dep_action = key
        self.dep_code, self.dep_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "dep_action": self.dep_action,
                "dep_code": self.dep_code, "dep_message": self.dep_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> DepVerdict:
    return DepVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# D1 两类估计量区分
def check_estimands_separated(subject: str, offline_eval_used: bool,
                              claimed_as_deployment: bool) -> DepVerdict:
    if _bad_bool(offline_eval_used, claimed_as_deployment):
        return _mk(subject, "invalid")
    if offline_eval_used and claimed_as_deployment:
        return _mk(subject, "estimands_conflated")
    return _mk(subject, "estimands_separated")


# D2 聚合掩盖分层
def check_aggregate_vs_stratified(subject: str, aggregate_only: bool,
                                  stratified_reported: bool) -> DepVerdict:
    if _bad_bool(aggregate_only, stratified_reported):
        return _mk(subject, "invalid")
    if aggregate_only and not stratified_reported:
        return _mk(subject, "aggregate_only")
    return _mk(subject, "stratified_reported")


# D3 离线/在线一致性筛查
def check_consistency_screen(subject: str, extrapolate_offline_to_live: bool,
                             sufficient_condition_checked: bool) -> DepVerdict:
    if _bad_bool(extrapolate_offline_to_live, sufficient_condition_checked):
        return _mk(subject, "invalid")
    if extrapolate_offline_to_live and not sufficient_condition_checked:
        return _mk(subject, "no_consistency_screen")
    return _mk(subject, "consistency_screened")


# D4 诱导分布偏移项
def check_shift_term(subject: str, induced_shift_present: bool,
                     shift_accounted: bool) -> DepVerdict:
    if _bad_bool(induced_shift_present, shift_accounted):
        return _mk(subject, "invalid")
    if induced_shift_present and not shift_accounted:
        return _mk(subject, "shift_omitted")
    return _mk(subject, "shift_term_included")


# D5 反馈回路方差
def check_loop_variance(subject: str, successive_turns_dependent: bool,
                        iid_variance_assumed: bool) -> DepVerdict:
    if _bad_bool(successive_turns_dependent, iid_variance_assumed):
        return _mk(subject, "invalid")
    if successive_turns_dependent and iid_variance_assumed:
        return _mk(subject, "variance_ignored")
    return _mk(subject, "variance_accounted")


# D6 奖励作弊/新奇同源
def check_adaptation_mechanism(subject: str, metric_rose: bool,
                               adaptation_mechanism_named: str) -> DepVerdict:
    if not _is_bool(metric_rose) or _bad_enum(adaptation_mechanism_named):
        return _mk(subject, "invalid")
    if adaptation_mechanism_named == "partial":
        return _mk(subject, "invalid")
    if metric_rose and adaptation_mechanism_named == "no":
        return _mk(subject, "metric_gaming_unnamed")
    return _mk(subject, "adaptation_mechanism_named")


# D7 用户行为联合测量
def check_behavior_measured(subject: str, model_perf_measured: bool,
                            induced_behavior_measured: bool) -> DepVerdict:
    if _bad_bool(model_perf_measured, induced_behavior_measured):
        return _mk(subject, "invalid")
    if model_perf_measured and not induced_behavior_measured:
        return _mk(subject, "behavior_unmeasured")
    return _mk(subject, "behavior_measured")


_GOOD_CODES = frozenset({
    "DEP.ESTIMANDS_SEPARATED", "DEP.STRATIFIED_REPORTED", "DEP.CONSISTENCY_SCREENED",
    "DEP.SHIFT_TERM_INCLUDED", "DEP.VARIANCE_ACCOUNTED",
    "DEP.ADAPTATION_MECHANISM_NAMED", "DEP.BEHAVIOR_MEASURED",
})


def audit(subject: str, *, offline_eval_used: bool = False,
          claimed_as_deployment: bool = False, aggregate_only: bool = False,
          stratified_reported: bool = True, extrapolate_offline_to_live: bool = False,
          sufficient_condition_checked: bool = True, induced_shift_present: bool = False,
          shift_accounted: bool = True, successive_turns_dependent: bool = False,
          iid_variance_assumed: bool = False, metric_rose: bool = False,
          adaptation_mechanism_named: str = "yes", model_perf_measured: bool = True,
          induced_behavior_measured: bool = True) -> dict:
    checks = {
        "D1_estimand": check_estimands_separated(subject, offline_eval_used, claimed_as_deployment),
        "D2_stratified": check_aggregate_vs_stratified(subject, aggregate_only, stratified_reported),
        "D3_screen": check_consistency_screen(subject, extrapolate_offline_to_live, sufficient_condition_checked),
        "D4_shift": check_shift_term(subject, induced_shift_present, shift_accounted),
        "D5_variance": check_loop_variance(subject, successive_turns_dependent, iid_variance_assumed),
        "D6_mechanism": check_adaptation_mechanism(subject, metric_rose, adaptation_mechanism_named),
        "D7_behavior": check_behavior_measured(subject, model_perf_measured, induced_behavior_measured),
    }
    invalid = any(v.dep_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.dep_code not in _GOOD_CODES and v.dep_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "DEP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "D1_estimands_conflated_detected": check_estimands_separated("sc1", True, True).dep_code == "DEP.ESTIMANDS_CONFLATED",
        "D2_aggregate_only_detected": check_aggregate_vs_stratified("sc2", True, False).dep_code == "DEP.AGGREGATE_ONLY",
        "D3_no_screen_detected": check_consistency_screen("sc3", True, False).dep_code == "DEP.NO_CONSISTENCY_SCREEN",
        "D4_shift_omitted_detected": check_shift_term("sc4", True, False).dep_code == "DEP.SHIFT_OMITTED",
        "D5_variance_ignored_detected": check_loop_variance("sc5", True, True).dep_code == "DEP.VARIANCE_IGNORED",
        "D6_metric_gaming_detected": check_adaptation_mechanism("sc6", True, "no").dep_code == "DEP.METRIC_GAMING_UNNAMED",
        "D7_behavior_unmeasured_detected": check_behavior_measured("sc7", True, False).dep_code == "DEP.BEHAVIOR_UNMEASURED",
        "D1_clean": check_estimands_separated("sc1c", True, False).dep_code == "DEP.ESTIMANDS_SEPARATED",
        "D5_clean": check_loop_variance("sc5c", True, False).dep_code == "DEP.VARIANCE_ACCOUNTED",
        "literal_enum_rejected": check_adaptation_mechanism("sc8", True, "maybe").dep_code == "DEP.INVALID_INPUT",
        "int_as_bool_rejected": check_estimands_separated("sc9", 1, True).dep_code == "DEP.INVALID_INPUT",
        "partial_rejected": check_adaptation_mechanism("sc10", True, "partial").dep_code == "DEP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", offline_eval_used=True, claimed_as_deployment=True,
                                    aggregate_only=True, stratified_reported=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "DEP_PROBE_SCORED" if ok else "DEP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
