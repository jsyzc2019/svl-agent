"""自改进循环赢家诅咒/选择集复用只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第三轮；一手论文全文精读，见 WINNERS_CURSE_DEEP_READ_20261203.md）：

- arXiv:2610.09239 The Winner's Curse in LLM Self-Improvement Loops: Selection Noise,
  Lock-in, and Acceptance Rules (Hu@Meta / Tang@Microsoft, 2026-10-08, cs.AI, HTML v1
  97227 字符)。核心：keep-if-better 是"测量噪声下的选择"——从 K 个候选中挑分数最高者，
  其估计被系统性向上偏置（winner's curse / breeder's equation / optimizer's curse）。
  两个量：inflation=选择集分数−held-out 准确率；overstatement=选择集增益−held-out 增益
  （=最终程序 inflation − 起始程序 inflation）。
  关键实证（不映射进判定，只借机制）：
    · 预注册研究：greedy 循环最终选择集分数超 held-out 13–20 分（16 项）/1–5 分（256 项）
      → 选择集越小虚高越严重；
    · Qwen 自改指令的 oracle 实验：第一次改写后多数提案有害；赢家诅咒量与模型预测吻合；
    · 复用集改变 incumbent 基准 → lock-in（later candidates 被抬高的 incumbent 评判）；
    · 用 64 项从未用于选择的独立集给起始/当前指令打分可消除 loop 报告增益的平均偏差，
      但单次估计仍偏约 6 分；
    · 反直觉：测试的 acceptance rules（calibrated Bayes gate / select-then-confirm）在整轮
      上都没跑赢 greedy → "加个门控就安全"是幻觉；
    · 建议：自改进研究应报告 held-out 增益及其不确定度。

本仓映射（RD-1 对照，见深读报告）：
- evaluation_rigor_probe.check_delta_vs_noise 只判"单次增益是否落噪声带"，不含
  "多轮复用同一选择集→赢家系统性抬高→lock-in→需独立集+不确定度"这条链。
- 本仓 §4S290"文献→代码化探针"每轮都可能触发 keep-if-better 式取舍，此探针是直接体检尺。
- 范畴不适配（RD-3）：K 候选相关误差的高斯建模、Bayes gate 数值——本仓不映射论文数字。

纪律：纯只读；受控枚举 yes/no/partial + 真 int，字面串/整数伪装→wcp_.INVALID_INPUT flag；
短路返回不事后加权；中文锚点 _A 集中；四值边界固定(GAP_INCONCLUSIVE/consumedFalse/
is_gate_verdictFalse/Ambient0)；flag WCP_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("WCP.INVALID_INPUT", "入参非受控枚举/真int——字面串或整数伪装一律flag，不体检"),
    # W1 selection set reuse inflation
    "inflation_bounded": ("WCP.INFLATION_BOUNDED", "用独立held-out报增益或有大选择集——虚高受控"),
    "selection_reuse_inflation": ("WCP.SELECTION_REUSE_INFLATION", "复用小选择集报增益——赢家诅咒虚高(集越小越严重)"),
    # W2 winner selection noise
    "winner_corrected": ("WCP.WINNER_CORRECTED", "承认被选候选需 shrinkage/独立复测——不拿最高分当真值"),
    "winner_uncorrected": ("WCP.WINNER_UNCORRECTED", "直接把最高分候选当最优、无收缩/复测——选择噪声被当能力"),
    # W3 lock-in via reused incumbent baseline
    "baseline_refreshed": ("WCP.BASELINE_REFRESHED", "每代用未参与选择的独立基准评判incumbent——无lock-in"),
    "lockin_baseline_drift": ("WCP.LOCKIN_BASELINE_DRIFT", "复用集同时定义incumbent基准与候选分数——错误赢家被锁定传播"),
    # W4 independent set removes mean bias not single estimate
    "uncertainty_reported": ("WCP.UNCERTAINTY_REPORTED", "held-out增益连同不确定度报告、承认单次仍偏——口径诚实"),
    "point_estimate_claimed": ("WCP.POINT_ESTIMATE_CLAIMED", "拿独立集单点估计当精确真值——忽略单次仍约6分偏差"),
    # W5 acceptance rule not a silver bullet
    "gate_honest": ("WCP.GATE_HONEST", "承认门控规则整轮未必优于greedy、需整轮验证——不神化门控"),
    "gate_oversold": ("WCP.GATE_OVERSOLD", "声称加Bayes gate/select-then-confirm即安全——实证整轮未胜greedy"),
    # W6 harmful proposals after first commit
    "harmful_disclosed": ("WCP.HARMFUL_DISCLOSED", "披露多数后续提案有害、保留率——不粉饰自改进成功率"),
    "harmful_hidden": ("WCP.HARMFUL_HIDDEN", "只报累计增益不报有害提案比例——成功率高估"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class WcpVerdict:
    __slots__ = ("subject", "wcp_action", "wcp_code", "wcp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.wcp_action = key
        self.wcp_code, self.wcp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "wcp_action": self.wcp_action,
                "wcp_code": self.wcp_code, "wcp_message": self.wcp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> WcpVerdict:
    return WcpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# W1 选择集复用虚高（集越小越严重）
def check_selection_reuse_inflation(subject: str, selection_set_reused: str,
                                    held_out_reported: bool, selection_set_size: int) -> WcpVerdict:
    if _bad_enum(selection_set_reused) or not _is_bool(held_out_reported) or not _is_int(selection_set_size):
        return _mk(subject, "invalid")
    if selection_set_size < 0:
        return _mk(subject, "invalid")
    if selection_set_reused == "partial":
        return _mk(subject, "invalid")
    if selection_set_reused == "yes" and not held_out_reported:
        return _mk(subject, "selection_reuse_inflation")
    return _mk(subject, "inflation_bounded")


# W2 赢家选择噪声：最高分是否经收缩/独立复测
def check_winner_selection_noise(subject: str, top_score_taken_as_best: str,
                                 shrinkage_or_recheck: bool) -> WcpVerdict:
    if _bad_enum(top_score_taken_as_best) or not _is_bool(shrinkage_or_recheck):
        return _mk(subject, "invalid")
    if top_score_taken_as_best == "partial":
        return _mk(subject, "invalid")
    if top_score_taken_as_best == "yes" and not shrinkage_or_recheck:
        return _mk(subject, "winner_uncorrected")
    return _mk(subject, "winner_corrected")


# W3 lock-in：复用集同时定义 incumbent 基准与候选分数
def check_lockin_baseline(subject: str, incumbent_scored_on_reused_set: bool,
                          independent_baseline: bool) -> WcpVerdict:
    if not _is_bool(incumbent_scored_on_reused_set) or not _is_bool(independent_baseline):
        return _mk(subject, "invalid")
    if incumbent_scored_on_reused_set and not independent_baseline:
        return _mk(subject, "lockin_baseline_drift")
    return _mk(subject, "baseline_refreshed")


# W4 独立集消均值偏差但单次仍偏，须报不确定度
def check_uncertainty_reported(subject: str, independent_set_used: bool,
                               uncertainty_reported: str) -> WcpVerdict:
    if not _is_bool(independent_set_used) or _bad_enum(uncertainty_reported):
        return _mk(subject, "invalid")
    if uncertainty_reported == "partial":
        return _mk(subject, "invalid")
    if independent_set_used and uncertainty_reported == "no":
        return _mk(subject, "point_estimate_claimed")
    return _mk(subject, "uncertainty_reported")


# W5 门控不是银弹：整轮未必胜 greedy
def check_gate_not_silverbullet(subject: str, gate_claimed_safe: str,
                                whole_run_validated: bool) -> WcpVerdict:
    if _bad_enum(gate_claimed_safe) or not _is_bool(whole_run_validated):
        return _mk(subject, "invalid")
    if gate_claimed_safe == "partial":
        return _mk(subject, "invalid")
    if gate_claimed_safe == "yes" and not whole_run_validated:
        return _mk(subject, "gate_oversold")
    return _mk(subject, "gate_honest")


# W6 多数后续提案有害须披露
def check_harmful_disclosure(subject: str, harmful_proposals_observed: bool,
                             harmful_ratio_disclosed: str) -> WcpVerdict:
    if not _is_bool(harmful_proposals_observed) or _bad_enum(harmful_ratio_disclosed):
        return _mk(subject, "invalid")
    if harmful_ratio_disclosed == "partial":
        return _mk(subject, "invalid")
    if harmful_proposals_observed and harmful_ratio_disclosed == "no":
        return _mk(subject, "harmful_hidden")
    return _mk(subject, "harmful_disclosed")


_GOOD_CODES = frozenset({
    "WCP.INFLATION_BOUNDED", "WCP.WINNER_CORRECTED", "WCP.BASELINE_REFRESHED",
    "WCP.UNCERTAINTY_REPORTED", "WCP.GATE_HONEST", "WCP.HARMFUL_DISCLOSED",
})


def audit(subject: str, *, selection_set_reused: str = "no", held_out_reported: bool = True,
          selection_set_size: int = 256, top_score_taken_as_best: str = "no",
          shrinkage_or_recheck: bool = True, incumbent_scored_on_reused_set: bool = False,
          independent_baseline: bool = True, independent_set_used: bool = True,
          uncertainty_reported: str = "yes", gate_claimed_safe: str = "no",
          whole_run_validated: bool = True, harmful_proposals_observed: bool = False,
          harmful_ratio_disclosed: str = "yes") -> dict:
    checks = {
        "W1_selection_reuse": check_selection_reuse_inflation(subject, selection_set_reused, held_out_reported, selection_set_size),
        "W2_winner_noise": check_winner_selection_noise(subject, top_score_taken_as_best, shrinkage_or_recheck),
        "W3_lockin": check_lockin_baseline(subject, incumbent_scored_on_reused_set, independent_baseline),
        "W4_uncertainty": check_uncertainty_reported(subject, independent_set_used, uncertainty_reported),
        "W5_gate_not_silverbullet": check_gate_not_silverbullet(subject, gate_claimed_safe, whole_run_validated),
        "W6_harmful_disclosure": check_harmful_disclosure(subject, harmful_proposals_observed, harmful_ratio_disclosed),
    }
    invalid = any(v.wcp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.wcp_code not in _GOOD_CODES and v.wcp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "WCP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "W1_reuse_inflation_detected": check_selection_reuse_inflation("sc1", "yes", False, 16).wcp_code == "WCP.SELECTION_REUSE_INFLATION",
        "W2_winner_uncorrected_detected": check_winner_selection_noise("sc2", "yes", False).wcp_code == "WCP.WINNER_UNCORRECTED",
        "W3_lockin_detected": check_lockin_baseline("sc3", True, False).wcp_code == "WCP.LOCKIN_BASELINE_DRIFT",
        "W4_point_estimate_detected": check_uncertainty_reported("sc4", True, "no").wcp_code == "WCP.POINT_ESTIMATE_CLAIMED",
        "W5_gate_oversold_detected": check_gate_not_silverbullet("sc5", "yes", False).wcp_code == "WCP.GATE_OVERSOLD",
        "W6_harmful_hidden_detected": check_harmful_disclosure("sc6", True, "no").wcp_code == "WCP.HARMFUL_HIDDEN",
        "W1_clean": check_selection_reuse_inflation("sc1c", "no", True, 256).wcp_code == "WCP.INFLATION_BOUNDED",
        "W5_clean": check_gate_not_silverbullet("sc5c", "yes", True).wcp_code == "WCP.GATE_HONEST",
        "literal_enum_rejected": check_selection_reuse_inflation("sc7", "maybe", True, 16).wcp_code == "WCP.INVALID_INPUT",
        "int_as_bool_rejected": check_harmful_disclosure("sc8", 1, "yes").wcp_code == "WCP.INVALID_INPUT",
        "bool_as_int_rejected": check_selection_reuse_inflation("sc9", "no", True, True).wcp_code == "WCP.INVALID_INPUT",
        "partial_rejected": check_uncertainty_reported("sc10", True, "partial").wcp_code == "WCP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", selection_set_reused="yes", held_out_reported=False,
                                    gate_claimed_safe="yes", whole_run_validated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "WCP_PROBE_SCORED" if ok else "WCP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
