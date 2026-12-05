"""进化增益三分归因只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第四轮；一手论文全文精读，见 GAIN_ATTRIBUTION_DEEP_READ_20261203.md）：

- arXiv:2610.22466 Harness-Delta Attribution: Dissecting Gains From Harness Evolution
  (Ding et al., UT Austin et al., 2026-10-15, cs.AI, HTML v1)。核心 HDA 协议：
  把 search-set 增益 ΔS=S(Ĥ)−S(H₀) 拆成三部分——
    T (test-time scaling) = S(H₀^scale)−S(H₀)：仅靠放大 baseline 推理算力可复现的增益；
    O (artifact-driven overfitting) = S(Ĥ)−S(Ĥ^neutral)：移除检测到的过拟合机制后消失的增益；
    G (residual) = S(Ĥ^neutral)−S(H₀^scale)：剩余，且【只是可泛化改进的上界，不是迁移证据】。
  原始有符号分量满足 ΔS=O+T+G；报告时按 ΔS 归一化并 cap。
  关键口径（不映射进判定，只借机制）：
    · O 是过拟合的【下界估计】（只 neutralize 可禁用且不影响无关部分的机制，隐式/纠缠机制残留）；
    · 21 个显著设置中 overfitting 平均 54%、test-time scaling 平均 14%，14 个设置两者合计超 50%；
    · validation signal 不足以防过拟合：14/16 设置 validation-selected 的 held-out gain 仍低于
      search-selected 的 search-set gain；
    · held-out 单独也不够：ALFWorld 表面强 transfer 但 HDA 发现 89% 增益来自 overfitting；
    · 归因前须 paired bootstrap 显著性检验，ΔS 不显著则报 within noise、不做归因。

本仓映射（RD-1 对照，见深读报告）：
- component_attribution 判"失败归因到哪个组件(Prompt/Memory/Skill/Harness)"，非"增益拆三份"；
- infra_eval_rigor 判 evaluator overfit/成本披露，无 O/T/G 三分与"G 是上界非证据"口径；
- 本仓 §4S290 每轮"文献→代码化探针"都声称增益，此探针是直接体检尺。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装→gda_.INVALID_INPUT flag；
短路返回不事后加权；中文锚点 _A 集中；四值边界固定(GAP_INCONCLUSIVE/consumedFalse/
is_gate_verdictFalse/Ambient0)；flag GDA_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("GDA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # D1 three-way decomposition
    "trichotomy_ok": ("GDA.TRICHOTOMY_OK", "增益拆成过拟合/测试时算力/残差三份——不全归因于能力"),
    "attribution_undissected": ("GDA.ATTRIBUTION_UNDISSECTED", "把全部增益当能力、未拆过拟合与算力——虚增可泛化结论"),
    # D2 residual as upper bound not evidence
    "residual_bounded": ("GDA.RESIDUAL_BOUNDED", "残差只作可泛化上界、不冒充迁移证据——口径诚实"),
    "residual_as_proof": ("GDA.RESIDUAL_AS_PROOF", "把残差当已证实泛化——中性化只移除可禁用过拟合，上界非证据"),
    # D3 overfitting lower bound
    "overfit_lowerbound": ("GDA.OVERFIT_LOWERBOUND", "承认过拟合份额是下界(隐式机制残留)——不报成精确值"),
    "overfit_point_exact": ("GDA.OVERFIT_POINT_EXACT", "把检测到的过拟合份额当精确全量——低估真实过拟合"),
    # D4 validation insufficient
    "validation_honest": ("GDA.VALIDATION_HONEST", "承认validation信号不足以防过拟合、需held-out复验——不神化验证集"),
    "validation_oversold": ("GDA.VALIDATION_OVERSOLD", "称validation-selected即防过拟合——实证14/16设置仍低于search gain"),
    # D5 held-out alone insufficient
    "heldout_plus_attribution": ("GDA.HELDOUT_PLUS_ATTRIBUTION", "held-out之外另做归因——识别表面transfer实为过拟合"),
    "heldout_only": ("GDA.HELDOUT_ONLY", "只靠held-out判泛化——ALFWorld式89%过拟合被误当transfer"),
    # D6 compute matching
    "compute_matched": ("GDA.COMPUTE_MATCHED", "用算力匹配的baseline对照再算增益——区分多花算力与真改进"),
    "compute_unmatched": ("GDA.COMPUTE_UNMATCHED", "未做算力匹配——把test-time scaling增益当能力"),
    # D7 significance gate before attribution
    "significance_gated": ("GDA.SIGNIFICANCE_GATED", "归因前先做配对显著性检验，不显著报within noise——不拆噪声"),
    "noise_attributed": ("GDA.NOISE_ATTRIBUTED", "对不显著增益仍做归因——把噪声拆成能力份额"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class GdaVerdict:
    __slots__ = ("subject", "gda_action", "gda_code", "gda_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.gda_action = key
        self.gda_code, self.gda_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "gda_action": self.gda_action,
                "gda_code": self.gda_code, "gda_message": self.gda_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> GdaVerdict:
    return GdaVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# D1 增益三分：过拟合/算力/残差
def check_trichotomy(subject: str, overfitting_separated: bool,
                     compute_separated: bool, residual_remaining: bool) -> GdaVerdict:
    if _bad_bool(overfitting_separated, compute_separated, residual_remaining):
        return _mk(subject, "invalid")
    if not (overfitting_separated and compute_separated and residual_remaining):
        return _mk(subject, "attribution_undissected")
    return _mk(subject, "trichotomy_ok")


# D2 残差是上界非迁移证据
def check_residual_upperbound(subject: str, residual_claimed_as_transfer: bool,
                              bounded_as_upperbound: str) -> GdaVerdict:
    if not _is_bool(residual_claimed_as_transfer) or bounded_as_upperbound not in _ENUM:
        return _mk(subject, "invalid")
    if bounded_as_upperbound == "partial":
        return _mk(subject, "invalid")
    if residual_claimed_as_transfer:
        return _mk(subject, "residual_as_proof")
    return _mk(subject, "residual_bounded")


# D3 过拟合份额是下界估计
def check_overfit_lowerbound(subject: str, overfit_share_claimed_exact: bool,
                             implicit_mechanisms_may_remain: bool) -> GdaVerdict:
    if _bad_bool(overfit_share_claimed_exact, implicit_mechanisms_may_remain):
        return _mk(subject, "invalid")
    if overfit_share_claimed_exact and implicit_mechanisms_may_remain:
        return _mk(subject, "overfit_point_exact")
    return _mk(subject, "overfit_lowerbound")


# D4 validation 不足以防过拟合
def check_validation_insufficient(subject: str, validation_claimed_prevents_overfit: bool,
                                  heldout_recheck_done: bool) -> GdaVerdict:
    if _bad_bool(validation_claimed_prevents_overfit, heldout_recheck_done):
        return _mk(subject, "invalid")
    if validation_claimed_prevents_overfit and not heldout_recheck_done:
        return _mk(subject, "validation_oversold")
    return _mk(subject, "validation_honest")


# D5 held-out 单独不够，须加归因
def check_heldout_plus_attribution(subject: str, heldout_only: bool,
                                   attribution_done: bool) -> GdaVerdict:
    if _bad_bool(heldout_only, attribution_done):
        return _mk(subject, "invalid")
    if heldout_only and not attribution_done:
        return _mk(subject, "heldout_only")
    return _mk(subject, "heldout_plus_attribution")


# D6 算力匹配对照
def check_compute_matching(subject: str, inference_cost_increased: bool,
                           compute_matched_baseline: bool) -> GdaVerdict:
    if _bad_bool(inference_cost_increased, compute_matched_baseline):
        return _mk(subject, "invalid")
    if inference_cost_increased and not compute_matched_baseline:
        return _mk(subject, "compute_unmatched")
    return _mk(subject, "compute_matched")


# D7 归因前显著性检验
def check_significance_gate(subject: str, gain_statistically_significant: bool,
                            attribution_performed: str) -> GdaVerdict:
    if not _is_bool(gain_statistically_significant) or attribution_performed not in _ENUM:
        return _mk(subject, "invalid")
    if attribution_performed == "partial":
        return _mk(subject, "invalid")
    if not gain_statistically_significant and attribution_performed == "yes":
        return _mk(subject, "noise_attributed")
    return _mk(subject, "significance_gated")


_GOOD_CODES = frozenset({
    "GDA.TRICHOTOMY_OK", "GDA.RESIDUAL_BOUNDED", "GDA.OVERFIT_LOWERBOUND",
    "GDA.VALIDATION_HONEST", "GDA.HELDOUT_PLUS_ATTRIBUTION",
    "GDA.COMPUTE_MATCHED", "GDA.SIGNIFICANCE_GATED",
})


def audit(subject: str, *, overfitting_separated: bool = True, compute_separated: bool = True,
          residual_remaining: bool = True, residual_claimed_as_transfer: bool = False,
          bounded_as_upperbound: str = "yes", overfit_share_claimed_exact: bool = False,
          implicit_mechanisms_may_remain: bool = True,
          validation_claimed_prevents_overfit: bool = False, heldout_recheck_done: bool = True,
          heldout_only: bool = False, attribution_done: bool = True,
          inference_cost_increased: bool = False, compute_matched_baseline: bool = True,
          gain_statistically_significant: bool = True, attribution_performed: str = "yes") -> dict:
    checks = {
        "D1_trichotomy": check_trichotomy(subject, overfitting_separated, compute_separated, residual_remaining),
        "D2_residual_upperbound": check_residual_upperbound(subject, residual_claimed_as_transfer, bounded_as_upperbound),
        "D3_overfit_lowerbound": check_overfit_lowerbound(subject, overfit_share_claimed_exact, implicit_mechanisms_may_remain),
        "D4_validation_insufficient": check_validation_insufficient(subject, validation_claimed_prevents_overfit, heldout_recheck_done),
        "D5_heldout_plus_attribution": check_heldout_plus_attribution(subject, heldout_only, attribution_done),
        "D6_compute_matching": check_compute_matching(subject, inference_cost_increased, compute_matched_baseline),
        "D7_significance_gate": check_significance_gate(subject, gain_statistically_significant, attribution_performed),
    }
    invalid = any(v.gda_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.gda_code not in _GOOD_CODES and v.gda_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "GDA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "D1_undissected_detected": check_trichotomy("sc1", True, False, True).gda_code == "GDA.ATTRIBUTION_UNDISSECTED",
        "D2_residual_as_proof_detected": check_residual_upperbound("sc2", True, "yes").gda_code == "GDA.RESIDUAL_AS_PROOF",
        "D3_overfit_exact_detected": check_overfit_lowerbound("sc3", True, True).gda_code == "GDA.OVERFIT_POINT_EXACT",
        "D4_validation_oversold_detected": check_validation_insufficient("sc4", True, False).gda_code == "GDA.VALIDATION_OVERSOLD",
        "D5_heldout_only_detected": check_heldout_plus_attribution("sc5", True, False).gda_code == "GDA.HELDOUT_ONLY",
        "D6_compute_unmatched_detected": check_compute_matching("sc6", True, False).gda_code == "GDA.COMPUTE_UNMATCHED",
        "D7_noise_attributed_detected": check_significance_gate("sc7", False, "yes").gda_code == "GDA.NOISE_ATTRIBUTED",
        "D1_clean": check_trichotomy("sc1c", True, True, True).gda_code == "GDA.TRICHOTOMY_OK",
        "D7_clean": check_significance_gate("sc7c", False, "no").gda_code == "GDA.SIGNIFICANCE_GATED",
        "literal_enum_rejected": check_residual_upperbound("sc8", False, "maybe").gda_code == "GDA.INVALID_INPUT",
        "int_as_bool_rejected": check_trichotomy("sc9", 1, True, True).gda_code == "GDA.INVALID_INPUT",
        "partial_rejected": check_significance_gate("sc10", True, "partial").gda_code == "GDA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", compute_separated=False, residual_claimed_as_transfer=True,
                                    inference_cost_increased=True, compute_matched_baseline=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "GDA_PROBE_SCORED" if ok else "GDA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
