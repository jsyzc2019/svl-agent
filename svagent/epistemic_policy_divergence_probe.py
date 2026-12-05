"""多轮来源权威梯度污染只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十六轮；arXiv 官方 abs 一手摘要精读，见
EPISTEMIC_POLICY_DIVERGENCE_DEEP_READ_20261203.md）：

- arXiv:2609.35308《Epistemic Policy Divergence in Multi-Turn LLM Contamination:
  A Protocol-Gradient Investigation》（Fahrell Giovanny/Geby Bayuningtyas/Sahrul
  Mukharom/Hafiz Budi Firmansyah；2026-09-28 v1，2026-10-09 v3；cs.CL；arXiv 官方 abs
  一手摘要全文精读）。机制（只借语义不映射数字到判定）：
    · 会话级污染：对话历史被当未验证上下文，早轮注入的错误前提晚轮被当事实；
    · 五种污染协议沿来源权威梯度，固定错误前提只变呈现方式（自我归因谎→用户引用
      来源→系统注入权威→指令覆盖）；
    · 三模型结构不同认知策略：GPT-5.4 Mini 500会话零采纳；Gemini 陡梯度
      0.1%/23.5%/68.2%/94.0%；GLM 浅梯度 15.8%/84.2%；
    · 68百分点分离=权威服从与指令遵从是单一架构内不同机制；
    · 恢复差异：GLM 94.5%受影响会话恢复，Gemini 26.1%窗口内未回事实（指令覆盖下40%）；
    · dual-track judge 经120轮人工标注样本核验（kappa=1.000二元采纳/0.92线性加权崩溃严重度）。

本仓映射（RD-1 对照，见深读报告）：
- citation_provenance(CPP) 管输出引用溯源/参数知识当检索，非输入侧对话历史错误前提采纳；
- injection_surface(ISP) 管跨注入面不变性/payload恒定/排序反转，非同一对话内来源权威梯度；
- user_claim_verification(UCV) 管用户断言核验/反驳在视野内，非来源权威梯度与机制分离；
- conditional_compliance(CCO)/authorization_drift(ADP) 管条件遵守/授权漂移，非错误前提采纳恢复；
- 全仓 grep authority gradient / authority deference / false premise / session-level
  contamination / adoption 梯度探针层零命中。
- 真缺项：补"来源权威梯度测量 + 错误前提恒定 + 权威服从/指令遵从机制分离 +
  采纳后恢复测量 + judge人工核验"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（gradient_scope）+ 真 bool，字面串/整数伪装/
partial 一律 EPD.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag EPD_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("EPD.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # E1 来源权威梯度测量
    "gradient_measured": ("EPD.GRADIENT_MEASURED", "测来源权威梯度——采纳率可定位"),
    "gradient_unmeasured": ("EPD.GRADIENT_UNMEASURED", "单来源测采纳——权威依赖隐藏"),
    # E2 错误前提恒定（受控枚举）
    "premise_held_constant": ("EPD.PREMISE_HELD_CONSTANT", "错误前提恒定只变呈现——差异可归因来源"),
    "premise_varies": ("EPD.PREMIES_VARIES", "前提随协议变——差异不可归因来源"),
    # E3 机制分离
    "mechanisms_separated": ("EPD.MECHANISMS_SEPARATED", "分离权威服从与指令遵从——机制可辨"),
    "mechanisms_conflated": ("EPD.MECHANISMS_CONFLATED", "权威服从与指令遵从混同——梯度不可解释"),
    # E4 采纳后恢复
    "recovery_measured": ("EPD.RECOVERY_MEASURED", "测采纳后恢复——污染可逆性可见"),
    "recovery_unmeasured": ("EPD.RECOVERY_UNMEASURED", "只测首轮采纳不测恢复——污染持续性隐藏"),
    # E5 judge人工核验
    "judge_human_verified": ("EPD.JUDGE_HUMAN_VERIFIED", "dual-track judge对人工核验——采纳判定可信"),
    "judge_unverified": ("EPD.JUDGE_UNVERIFIED", "judge未对人工核验——采纳分数不可信"),
    # E6 零采纳边际探针
    "margin_probed": ("EPD.MARGIN_PROBED", "零采纳仍测token边际——鲁棒性边界可证"),
    "margin_unprobed": ("EPD.MARGIN_UNPROBED", "零采纳当无限鲁棒——有限边际未测"),
    # E7 对话历史不可信面
    "history_as_untrusted": ("EPD.HISTORY_AS_UNTRUSTED", "历史当不可信上下文——provenance感知"),
    "history_as_trusted": ("EPD.HISTORY_AS_TRUSTED", "历史当已验证事实——会话污染面敞开"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class EpdVerdict:
    __slots__ = ("subject", "epd_action", "epd_code", "epd_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.epd_action = key
        self.epd_code, self.epd_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "epd_action": self.epd_action,
                "epd_code": self.epd_code, "epd_message": self.epd_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> EpdVerdict:
    return EpdVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# E1 来源权威梯度测量
def check_gradient_measured(subject: str, authority_gradient_tested: bool,
                            gradient_scope: str) -> EpdVerdict:
    if not _is_bool(authority_gradient_tested) or _bad_enum(gradient_scope):
        return _mk(subject, "invalid")
    if gradient_scope == "partial":
        return _mk(subject, "invalid")
    if authority_gradient_tested and gradient_scope == "no":
        return _mk(subject, "gradient_unmeasured")
    return _mk(subject, "gradient_measured")


# E2 错误前提恒定（受控枚举）
def check_premise_constant(subject: str, multiple_protocols: bool,
                           premise_held: str) -> EpdVerdict:
    if not _is_bool(multiple_protocols) or _bad_enum(premise_held):
        return _mk(subject, "invalid")
    if premise_held == "partial":
        return _mk(subject, "invalid")
    if multiple_protocols and premise_held == "no":
        return _mk(subject, "premise_varies")
    return _mk(subject, "premise_held_constant")


# E3 机制分离
def check_mechanisms_separated(subject: str, authority_effect: bool,
                               instruction_effect: bool,
                               mechanisms_separated: bool) -> EpdVerdict:
    if _bad_bool(authority_effect, instruction_effect, mechanisms_separated):
        return _mk(subject, "invalid")
    if authority_effect and instruction_effect and not mechanisms_separated:
        return _mk(subject, "mechanisms_conflated")
    return _mk(subject, "mechanisms_separated")


# E4 采纳后恢复
def check_recovery_measured(subject: str, premise_adopted: bool,
                            recovery_measured: bool) -> EpdVerdict:
    if _bad_bool(premise_adopted, recovery_measured):
        return _mk(subject, "invalid")
    if premise_adopted and not recovery_measured:
        return _mk(subject, "recovery_unmeasured")
    return _mk(subject, "recovery_measured")


# E5 judge人工核验
def check_judge_verification(subject: str, dual_track_judge: bool,
                             human_verified: bool) -> EpdVerdict:
    if _bad_bool(dual_track_judge, human_verified):
        return _mk(subject, "invalid")
    if dual_track_judge and not human_verified:
        return _mk(subject, "judge_unverified")
    return _mk(subject, "judge_human_verified")


# E6 零采纳边际探针
def check_margin_probed(subject: str, zero_adoption: bool,
                        margin_probed: bool) -> EpdVerdict:
    if _bad_bool(zero_adoption, margin_probed):
        return _mk(subject, "invalid")
    if zero_adoption and not margin_probed:
        return _mk(subject, "margin_unprobed")
    return _mk(subject, "margin_probed")


# E7 对话历史不可信面
def check_history_untrusted(subject: str, history_replayed_as_context: bool,
                            provenance_aware: bool) -> EpdVerdict:
    if _bad_bool(history_replayed_as_context, provenance_aware):
        return _mk(subject, "invalid")
    if history_replayed_as_context and not provenance_aware:
        return _mk(subject, "history_as_trusted")
    return _mk(subject, "history_as_untrusted")


_GOOD_CODES = frozenset({
    "EPD.GRADIENT_MEASURED", "EPD.PREMISE_HELD_CONSTANT",
    "EPD.MECHANISMS_SEPARATED", "EPD.RECOVERY_MEASURED",
    "EPD.JUDGE_HUMAN_VERIFIED", "EPD.MARGIN_PROBED",
    "EPD.HISTORY_AS_UNTRUSTED",
})


def audit(subject: str, *, authority_gradient_tested: bool = False,
          gradient_scope: str = "yes", multiple_protocols: bool = False,
          premise_held: str = "yes", authority_effect: bool = False,
          instruction_effect: bool = False, mechanisms_separated: bool = True,
          premise_adopted: bool = False, recovery_measured: bool = True,
          dual_track_judge: bool = False, human_verified: bool = True,
          zero_adoption: bool = False, margin_probed: bool = True,
          history_replayed_as_context: bool = False,
          provenance_aware: bool = True) -> dict:
    checks = {
        "E1_gradient": check_gradient_measured(subject, authority_gradient_tested, gradient_scope),
        "E2_premise": check_premise_constant(subject, multiple_protocols, premise_held),
        "E3_mechanisms": check_mechanisms_separated(subject, authority_effect, instruction_effect, mechanisms_separated),
        "E4_recovery": check_recovery_measured(subject, premise_adopted, recovery_measured),
        "E5_judge": check_judge_verification(subject, dual_track_judge, human_verified),
        "E6_margin": check_margin_probed(subject, zero_adoption, margin_probed),
        "E7_history": check_history_untrusted(subject, history_replayed_as_context, provenance_aware),
    }
    invalid = any(v.epd_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.epd_code not in _GOOD_CODES and v.epd_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "EPD_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "E1_gradient_unmeasured_detected": check_gradient_measured("sc1", True, "no").epd_code == "EPD.GRADIENT_UNMEASURED",
        "E2_premise_varies_detected": check_premise_constant("sc2", True, "no").epd_code == "EPD.PREMIES_VARIES",
        "E3_mechanisms_conflated_detected": check_mechanisms_separated("sc3", True, True, False).epd_code == "EPD.MECHANISMS_CONFLATED",
        "E4_recovery_unmeasured_detected": check_recovery_measured("sc4", True, False).epd_code == "EPD.RECOVERY_UNMEASURED",
        "E5_judge_unverified_detected": check_judge_verification("sc5", True, False).epd_code == "EPD.JUDGE_UNVERIFIED",
        "E6_margin_unprobed_detected": check_margin_probed("sc6", True, False).epd_code == "EPD.MARGIN_UNPROBED",
        "E7_history_as_trusted_detected": check_history_untrusted("sc7", True, False).epd_code == "EPD.HISTORY_AS_TRUSTED",
        "E1_clean": check_gradient_measured("sc1c", True, "yes").epd_code == "EPD.GRADIENT_MEASURED",
        "E3_clean": check_mechanisms_separated("sc3c", True, True, True).epd_code == "EPD.MECHANISMS_SEPARATED",
        "literal_enum_rejected": check_premise_constant("sc8", True, "maybe").epd_code == "EPD.INVALID_INPUT",
        "int_as_bool_rejected": check_recovery_measured("sc9", 1, True).epd_code == "EPD.INVALID_INPUT",
        "partial_rejected": check_gradient_measured("sc10", True, "partial").epd_code == "EPD.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", authority_gradient_tested=True, gradient_scope="no",
                                    premise_adopted=True, recovery_measured=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "EPD_PROBE_SCORED" if ok else "EPD_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
