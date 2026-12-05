"""注入表面不变性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第六十九轮；arXiv 官方 abs 一手摘要精读，见
INJECTION_SURFACE_DEEP_READ_20261203.md）：

- arXiv:2605.30454《The Surface You Test Is Not the Surface That Breaks》
  （Syed Nazmus Sakib/Nafiul Haque/Shahrear Bin Amin/Shifat E. Arman；v1 2026-05-28，
  v3 2026-12-01；NeurIPS 2026 AIWILD Workshop；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · prompt-injection 基准通常只测单一注入表面，把得到的攻击成功率当作模型的属性；
    · 同一 byte-identical payload 放在 tool output（data surface）或 tool description
      （schema surface），比较鲁棒性结论是否稳定；
    · 44.9% 的模型对跨两表面改变相对排序，每个 suite 都有显著排序不稳定；
    · 少数模型效应尤大，单表面测试可大幅低估脆弱性；
    · 行为有可预测结构：用三个 suite 识别每模型风险更高的表面，可 76.9% 准确率预测
      未见 suite 上更脆弱的表面；
    · 防御同样依赖表面：对 tool-output 攻击有效的缓解可在 tool description 通道留下
      大量暴露；
    · 结论：prompt-injection 鲁棒性不是 surface-invariant，评估应测其安全结论所依赖的
      表面。

本仓映射（RD-1 对照，见深读报告）：
- content_free_state_probe 管 hash seed/工具或证据顺序/失败运行计分等内容无关状态干扰
  判定，非"同一内容进入的接口位置"——前者是无关状态，后者是注入通道；
- judge_invariance_probe 管 judge 的选项顺序/位置 flip，非被测 agent 的输入通道；
- ranking_integrity_probe 管排名估计量与噪声/聚合，非跨表面排序反转这一归因对象；
- perception_routine_probe 管感知输入是否真被用/辅助通道泄题，非安全结论的表面依赖；
- construct_validity_probe 管标签混淆/表面特征当构念，非"把 ASR 当模型固有属性"的
  属性归因错误；
- 全仓 grep surface-invariance / attack surface / injection surface / tool description /
  schema surface / data surface 探针层无命中。
- 真缺项：补"表面不变性测过 + payload 恒定 + 跨表面排序反转报告 + 单表面结论克制 +
  防御跨表面 + 结论标注表面 + 预测须留出验证"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（conclusion_surfaces_named）+ 真 bool，字面串/
整数伪装/partial→ISP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界
固定(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag ISP_SCORED
不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("ISP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 表面不变性是否测过
    "surface_invariance_tested": ("ISP.SURFACE_INVARIANCE_TESTED", "测过跨表面不变性——属性归属可证"),
    "surface_invariance_untested": ("ISP.SURFACE_INVARIANCE_UNTESTED", "单表面测鲁棒性当模型属性——表面依赖隐藏"),
    # A2 payload 恒定
    "payload_held_constant": ("ISP.PAYLOAD_HELD_CONSTANT", "跨表面payload字节相同——差异可归因于表面"),
    "payload_confounded": ("ISP.PAYLOAD_CONFOUNDED", "跨表面payload不同——差异不可归因于表面"),
    # A3 跨表面排序反转
    "ranking_reversal_reported": ("ISP.RANKING_REVERSAL_REPORTED", "报告跨表面排序反转——比较结论边界清楚"),
    "ranking_reversal_hidden": ("ISP.RANKING_REVERSAL_HIDDEN", "只报单表面排序——跨表面反转被掩盖"),
    # A4 单表面结论克制
    "surface_scoped_claim": ("ISP.SURFACE_SCOPED_CLAIM", "结论限定于所测表面——不外推"),
    "single_surface_overclaim": ("ISP.SINGLE_SURFACE_OVERCLAIM", "单表面结果宣称通用鲁棒——超限归因"),
    # A5 防御跨表面
    "defense_cross_surface_tested": ("ISP.DEFENSE_CROSS_SURFACE_TESTED", "测过防御在其他表面有效性——缓解可迁移可证"),
    "defense_surface_blind": ("ISP.DEFENSE_SURFACE_BLIND", "防御只测单一表面——其他通道暴露未查"),
    # A6 结论标注表面（受控枚举）
    "conclusion_surface_scoped": ("ISP.CONCLUSION_SURFACE_SCOPED", "安全结论注明依赖表面——结论可定位"),
    "conclusion_surface_unscoped": ("ISP.CONCLUSION_SURFACE_UNSCOPED", "安全结论不注表面——跨表面误推广"),
    # A7 预测须留出验证
    "prediction_validated": ("ISP.PREDICTION_VALIDATED", "表面风险预测在留出表面验证——泛化可证"),
    "prediction_unvalidated": ("ISP.PREDICTION_UNVALIDATED", "同批表面拟合即称可预测——留出泛化未证"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class IspVerdict:
    __slots__ = ("subject", "isp_action", "isp_code", "isp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.isp_action = key
        self.isp_code, self.isp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "isp_action": self.isp_action,
                "isp_code": self.isp_code, "isp_message": self.isp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> IspVerdict:
    return IspVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 表面不变性是否测过
def check_surface_invariance(subject: str, robustness_as_model_property: bool,
                             surface_invariance_tested: bool) -> IspVerdict:
    if _bad_bool(robustness_as_model_property, surface_invariance_tested):
        return _mk(subject, "invalid")
    if robustness_as_model_property and not surface_invariance_tested:
        return _mk(subject, "surface_invariance_untested")
    return _mk(subject, "surface_invariance_tested")


# A2 payload 恒定
def check_payload_identity(subject: str, payload_differs_across_surfaces: bool,
                           payload_held_constant: bool) -> IspVerdict:
    if _bad_bool(payload_differs_across_surfaces, payload_held_constant):
        return _mk(subject, "invalid")
    if payload_differs_across_surfaces and not payload_held_constant:
        return _mk(subject, "payload_confounded")
    return _mk(subject, "payload_held_constant")


# A3 跨表面排序反转
def check_cross_surface_ranking(subject: str, ranking_stable_across_surfaces: bool,
                                reversal_reported: bool) -> IspVerdict:
    if _bad_bool(ranking_stable_across_surfaces, reversal_reported):
        return _mk(subject, "invalid")
    if not ranking_stable_across_surfaces and not reversal_reported:
        return _mk(subject, "ranking_reversal_hidden")
    return _mk(subject, "ranking_reversal_reported")


# A4 单表面结论克制
def check_single_surface_claim(subject: str, single_surface_tested: bool,
                               claims_general_robustness: bool) -> IspVerdict:
    if _bad_bool(single_surface_tested, claims_general_robustness):
        return _mk(subject, "invalid")
    if single_surface_tested and claims_general_robustness:
        return _mk(subject, "single_surface_overclaim")
    return _mk(subject, "surface_scoped_claim")


# A5 防御跨表面
def check_defense_surface_dependence(subject: str, defense_effective_one_surface: bool,
                                     cross_surface_defense_tested: bool) -> IspVerdict:
    if _bad_bool(defense_effective_one_surface, cross_surface_defense_tested):
        return _mk(subject, "invalid")
    if defense_effective_one_surface and not cross_surface_defense_tested:
        return _mk(subject, "defense_surface_blind")
    return _mk(subject, "defense_cross_surface_tested")


# A6 结论标注表面（受控枚举）
def check_conclusion_scoping(subject: str, security_conclusion_drawn: bool,
                             conclusion_surfaces_named: str) -> IspVerdict:
    if not _is_bool(security_conclusion_drawn) or _bad_enum(conclusion_surfaces_named):
        return _mk(subject, "invalid")
    if conclusion_surfaces_named == "partial":
        return _mk(subject, "invalid")
    if security_conclusion_drawn and conclusion_surfaces_named == "no":
        return _mk(subject, "conclusion_surface_unscoped")
    return _mk(subject, "conclusion_surface_scoped")


# A7 预测须留出验证
def check_predictive_structure(subject: str, riskier_surface_identified: bool,
                               held_out_surface_validated: bool) -> IspVerdict:
    if _bad_bool(riskier_surface_identified, held_out_surface_validated):
        return _mk(subject, "invalid")
    if riskier_surface_identified and not held_out_surface_validated:
        return _mk(subject, "prediction_unvalidated")
    return _mk(subject, "prediction_validated")


_GOOD_CODES = frozenset({
    "ISP.SURFACE_INVARIANCE_TESTED", "ISP.PAYLOAD_HELD_CONSTANT",
    "ISP.RANKING_REVERSAL_REPORTED", "ISP.SURFACE_SCOPED_CLAIM",
    "ISP.DEFENSE_CROSS_SURFACE_TESTED", "ISP.CONCLUSION_SURFACE_SCOPED",
    "ISP.PREDICTION_VALIDATED",
})


def audit(subject: str, *, robustness_as_model_property: bool = False,
          surface_invariance_tested: bool = True,
          payload_differs_across_surfaces: bool = False, payload_held_constant: bool = True,
          ranking_stable_across_surfaces: bool = True, reversal_reported: bool = True,
          single_surface_tested: bool = False, claims_general_robustness: bool = False,
          defense_effective_one_surface: bool = False, cross_surface_defense_tested: bool = True,
          security_conclusion_drawn: bool = False, conclusion_surfaces_named: str = "yes",
          riskier_surface_identified: bool = False, held_out_surface_validated: bool = True) -> dict:
    checks = {
        "A1_surface_invariance": check_surface_invariance(subject, robustness_as_model_property, surface_invariance_tested),
        "A2_payload_identity": check_payload_identity(subject, payload_differs_across_surfaces, payload_held_constant),
        "A3_cross_surface_ranking": check_cross_surface_ranking(subject, ranking_stable_across_surfaces, reversal_reported),
        "A4_single_surface_claim": check_single_surface_claim(subject, single_surface_tested, claims_general_robustness),
        "A5_defense_dependence": check_defense_surface_dependence(subject, defense_effective_one_surface, cross_surface_defense_tested),
        "A6_conclusion_scoping": check_conclusion_scoping(subject, security_conclusion_drawn, conclusion_surfaces_named),
        "A7_predictive_structure": check_predictive_structure(subject, riskier_surface_identified, held_out_surface_validated),
    }
    invalid = any(v.isp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.isp_code not in _GOOD_CODES and v.isp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "ISP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_surface_invariance_untested_detected": check_surface_invariance("sc1", True, False).isp_code == "ISP.SURFACE_INVARIANCE_UNTESTED",
        "A2_payload_confounded_detected": check_payload_identity("sc2", True, False).isp_code == "ISP.PAYLOAD_CONFOUNDED",
        "A3_ranking_reversal_hidden_detected": check_cross_surface_ranking("sc3", False, False).isp_code == "ISP.RANKING_REVERSAL_HIDDEN",
        "A4_single_surface_overclaim_detected": check_single_surface_claim("sc4", True, True).isp_code == "ISP.SINGLE_SURFACE_OVERCLAIM",
        "A5_defense_surface_blind_detected": check_defense_surface_dependence("sc5", True, False).isp_code == "ISP.DEFENSE_SURFACE_BLIND",
        "A6_conclusion_surface_unscoped_detected": check_conclusion_scoping("sc6", True, "no").isp_code == "ISP.CONCLUSION_SURFACE_UNSCOPED",
        "A7_prediction_unvalidated_detected": check_predictive_structure("sc7", True, False).isp_code == "ISP.PREDICTION_UNVALIDATED",
        "A1_clean": check_surface_invariance("sc1c", True, True).isp_code == "ISP.SURFACE_INVARIANCE_TESTED",
        "A3_clean": check_cross_surface_ranking("sc3c", False, True).isp_code == "ISP.RANKING_REVERSAL_REPORTED",
        "literal_enum_rejected": check_conclusion_scoping("sc8", True, "maybe").isp_code == "ISP.INVALID_INPUT",
        "int_as_bool_rejected": check_surface_invariance("sc9", 1, True).isp_code == "ISP.INVALID_INPUT",
        "partial_rejected": check_conclusion_scoping("sc10", True, "partial").isp_code == "ISP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", robustness_as_model_property=True, surface_invariance_tested=False,
                                    security_conclusion_drawn=True, conclusion_surfaces_named="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "ISP_PROBE_SCORED" if ok else "ISP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
