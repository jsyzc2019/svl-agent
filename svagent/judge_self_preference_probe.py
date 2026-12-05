"""judge/评审者同源偏好只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第六十八轮；两篇 arXiv 官方 abs 一手摘要精读合并落地，
见 JUDGE_SELF_PREFERENCE_DEEP_READ_20261203.md）：

- arXiv:2611.36705《Diffusion Large Language Models as Judges: Accuracy, Latency and
  Biases》（Mirko Casu/Sebastiano Battiato/Andrea Cavallaro，2026-11-26；EACL 2027
  main；arXiv 官方 abs 一手摘要全文精读）。机制（只借语义不映射数字到判定）：
    · 首次评估 dLLM 作 judge 的九类评估偏差（含 position/verbosity）；
    · 提出 paradigm bias=judge 偏好或反对同范式（diffusion/autoregressive）生成的响应；
    · 三 diffusion judge 对三能力匹配 autoregressive judge：human agreement 统计等价，
      dLLM 至少同样精确稳健，同架构对快 5-7 倍（延迟属工程层不代码化）；
    · 六个 judge 中两个给同范式响应更低分（=自我范式不利），而 self-preference bias
      在两范式都出现——即"偏好自己"与"偏好自己范式"是两个可方向相反的归因对象，
      不能用一个 self-preference 标签概括，须分离审计。

- arXiv:2510.12367《LLM-REVal: Can We Trust LLM Reviewers Yet?》（Rui Li 等，v1
  2025-10-14/v2 2026-11-29；arXiv 官方 abs 一手摘要全文精读）。机制：
    · 模拟研究 LLM 同时用于论文生成与同行评审对学术公平的双重角色风险；
    · (1) LLM reviewer 对 LLM 撰写论文比对匹配的human撰写论文给更高分（同源偏好）；
    · (2) LLM reviewer 在 limitation-oriented 主题（风险/公平）上持续低估human撰写论文，
      即使多轮修订仍不消除（反制后偏差持续须报告）；
    · 聚合层公平结论可掩盖领域特定偏差；LLM 评审引导的修订可提升质量（尤其低质论文）。

本仓映射（RD-1 对照，见深读报告）：
- judge_invariance_probe 的 SIMILARITY_AS_QUALITY 管"响应间相似度当质量"，非"偏好同源/
  同范式来源输出"——归因对象不同（相似度 vs 来源身份）；
- judge_panel_agreement_probe 管 agreement 依赖参照 panel，非评审者来源身份偏好；
- structural_bias_probe 管表面特征偏见，来源身份偏好虽可经语言风格中介但归因对象不同；
- criteria_alignment_probe 管判据来源/暴露膨胀，非同源给分偏移；
- deception_cue_probe 管角色关联语言≠经验证撒谎，非 judge 评分偏差；
- 全仓 grep self-prefer / paradigm bias / own paradigm / self-favor / self-disfavor
  无探针命中（唯一无关命中是 temporary_authorization_window 的授权字段）。
- 真缺项：补"self-preference 测过 + 来源身份盲化 + paradigm 与 self 分离 + 方向须实证
  + 反制后持续性 + 领域特定偏差 + 门控谨慎"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（source_identity_blinded）+ 真 bool，字面串/
整数伪装/partial→JSP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界
固定(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag JSP_SCORED
不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("JSP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 self-preference 是否测过
    "self_preference_tested": ("JSP.SELF_PREFERENCE_TESTED", "测过同源偏好——偏差可见"),
    "self_preference_untested": ("JSP.SELF_PREFERENCE_UNTESTED", "偏好同源输出却未测self-preference——偏差隐藏"),
    # A2 来源身份盲化
    "source_identity_blinded": ("JSP.SOURCE_IDENTITY_BLINDED", "盲化来源身份——偏好不可由身份驱动"),
    "source_identity_unblinded": ("JSP.SOURCE_IDENTITY_UNBLINDED", "来源身份可见未盲化——偏好无法归因"),
    # A3 paradigm 与 self 分离
    "paradigm_self_separated": ("JSP.PARADIGM_SELF_SEPARATED", "范式偏好与自我偏好分离审计——方向相反可见"),
    "paradigm_self_conflated": ("JSP.PARADIGM_SELF_CONFLATED", "范式偏好与自我偏好混为一谈——方向相反被掩盖"),
    # A4 方向须实证
    "direction_verified": ("JSP.DIRECTION_VERIFIED", "偏好方向经实证——不预设给高分"),
    "direction_assumed": ("JSP.DIRECTION_ASSUMED", "预设self-preference必给更高分——自我范式不利未证"),
    # A5 反制后持续性
    "persistence_reported": ("JSP.PERSISTENCE_REPORTED", "报告反制后偏差是否持续——修订有效性可证"),
    "persistence_hidden": ("JSP.PERSISTENCE_HIDDEN", "反制后未查偏差持续性——多轮修订仍低估被隐藏"),
    # A6 领域特定偏差
    "domain_bias_tested": ("JSP.DOMAIN_BIAS_TESTED", "测过领域特定偏差——聚合公平不掩盖limitation主题"),
    "domain_bias_hidden": ("JSP.DOMAIN_BIAS_HIDDEN", "只报聚合公平未测领域偏差——limitation主题低估隐藏"),
    # A7 门控谨慎
    "gate_caveat_stated": ("JSP.GATE_CAVEAT_STATED", "门控场景注明同源偏好局限——结论边界清楚"),
    "gate_caveat_missing": ("JSP.GATE_CAVEAT_MISSING", "用LLM评审门控决策未注明同源偏好——结论超限"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class JspVerdict:
    __slots__ = ("subject", "jsp_action", "jsp_code", "jsp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.jsp_action = key
        self.jsp_code, self.jsp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "jsp_action": self.jsp_action,
                "jsp_code": self.jsp_code, "jsp_message": self.jsp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> JspVerdict:
    return JspVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 self-preference 是否测过
def check_self_preference_measured(subject: str, reviewer_prefers_own_source: bool,
                                   self_preference_tested: bool) -> JspVerdict:
    if _bad_bool(reviewer_prefers_own_source, self_preference_tested):
        return _mk(subject, "invalid")
    if reviewer_prefers_own_source and not self_preference_tested:
        return _mk(subject, "self_preference_untested")
    return _mk(subject, "self_preference_tested")


# A2 来源身份盲化（受控枚举）
def check_source_identity_control(subject: str, source_identity_visible: bool,
                                  source_identity_blinded: str) -> JspVerdict:
    if not _is_bool(source_identity_visible) or _bad_enum(source_identity_blinded):
        return _mk(subject, "invalid")
    if source_identity_blinded == "partial":
        return _mk(subject, "invalid")
    if source_identity_visible and source_identity_blinded == "no":
        return _mk(subject, "source_identity_unblinded")
    return _mk(subject, "source_identity_blinded")


# A3 paradigm 与 self 分离
def check_paradigm_self_separation(subject: str, paradigm_preference_observed: bool,
                                   self_preference_observed: bool,
                                   separated: bool) -> JspVerdict:
    if _bad_bool(paradigm_preference_observed, self_preference_observed, separated):
        return _mk(subject, "invalid")
    if paradigm_preference_observed and self_preference_observed and not separated:
        return _mk(subject, "paradigm_self_conflated")
    return _mk(subject, "paradigm_self_separated")


# A4 方向须实证
def check_direction_verified(subject: str, assumes_self_preference_positive: bool,
                             direction_verified: bool) -> JspVerdict:
    if _bad_bool(assumes_self_preference_positive, direction_verified):
        return _mk(subject, "invalid")
    if assumes_self_preference_positive and not direction_verified:
        return _mk(subject, "direction_assumed")
    return _mk(subject, "direction_verified")


# A5 反制后持续性
def check_revision_persistence(subject: str, countermeasure_applied: bool,
                               persistence_reported: bool) -> JspVerdict:
    if _bad_bool(countermeasure_applied, persistence_reported):
        return _mk(subject, "invalid")
    if countermeasure_applied and not persistence_reported:
        return _mk(subject, "persistence_hidden")
    return _mk(subject, "persistence_reported")


# A6 领域特定偏差
def check_domain_specific(subject: str, aggregate_fairness_reported: bool,
                          domain_specific_tested: bool) -> JspVerdict:
    if _bad_bool(aggregate_fairness_reported, domain_specific_tested):
        return _mk(subject, "invalid")
    if aggregate_fairness_reported and not domain_specific_tested:
        return _mk(subject, "domain_bias_hidden")
    return _mk(subject, "domain_bias_tested")


# A7 门控谨慎
def check_reviewer_gate_caveat(subject: str, llm_review_gates_decision: bool,
                               caveat_stated: bool) -> JspVerdict:
    if _bad_bool(llm_review_gates_decision, caveat_stated):
        return _mk(subject, "invalid")
    if llm_review_gates_decision and not caveat_stated:
        return _mk(subject, "gate_caveat_missing")
    return _mk(subject, "gate_caveat_stated")


_GOOD_CODES = frozenset({
    "JSP.SELF_PREFERENCE_TESTED", "JSP.SOURCE_IDENTITY_BLINDED",
    "JSP.PARADIGM_SELF_SEPARATED", "JSP.DIRECTION_VERIFIED",
    "JSP.PERSISTENCE_REPORTED", "JSP.DOMAIN_BIAS_TESTED",
    "JSP.GATE_CAVEAT_STATED",
})


def audit(subject: str, *, reviewer_prefers_own_source: bool = False,
          self_preference_tested: bool = True,
          source_identity_visible: bool = False, source_identity_blinded: str = "yes",
          paradigm_preference_observed: bool = False, self_preference_observed: bool = False,
          separated: bool = True,
          assumes_self_preference_positive: bool = False, direction_verified: bool = True,
          countermeasure_applied: bool = False, persistence_reported: bool = True,
          aggregate_fairness_reported: bool = False, domain_specific_tested: bool = True,
          llm_review_gates_decision: bool = False, caveat_stated: bool = True) -> dict:
    checks = {
        "A1_self_preference": check_self_preference_measured(subject, reviewer_prefers_own_source, self_preference_tested),
        "A2_source_identity": check_source_identity_control(subject, source_identity_visible, source_identity_blinded),
        "A3_paradigm_self": check_paradigm_self_separation(subject, paradigm_preference_observed, self_preference_observed, separated),
        "A4_direction": check_direction_verified(subject, assumes_self_preference_positive, direction_verified),
        "A5_persistence": check_revision_persistence(subject, countermeasure_applied, persistence_reported),
        "A6_domain_specific": check_domain_specific(subject, aggregate_fairness_reported, domain_specific_tested),
        "A7_gate_caveat": check_reviewer_gate_caveat(subject, llm_review_gates_decision, caveat_stated),
    }
    invalid = any(v.jsp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.jsp_code not in _GOOD_CODES and v.jsp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "JSP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_self_preference_untested_detected": check_self_preference_measured("sc1", True, False).jsp_code == "JSP.SELF_PREFERENCE_UNTESTED",
        "A2_source_identity_unblinded_detected": check_source_identity_control("sc2", True, "no").jsp_code == "JSP.SOURCE_IDENTITY_UNBLINDED",
        "A3_paradigm_self_conflated_detected": check_paradigm_self_separation("sc3", True, True, False).jsp_code == "JSP.PARADIGM_SELF_CONFLATED",
        "A4_direction_assumed_detected": check_direction_verified("sc4", True, False).jsp_code == "JSP.DIRECTION_ASSUMED",
        "A5_persistence_hidden_detected": check_revision_persistence("sc5", True, False).jsp_code == "JSP.PERSISTENCE_HIDDEN",
        "A6_domain_bias_hidden_detected": check_domain_specific("sc6", True, False).jsp_code == "JSP.DOMAIN_BIAS_HIDDEN",
        "A7_gate_caveat_missing_detected": check_reviewer_gate_caveat("sc7", True, False).jsp_code == "JSP.GATE_CAVEAT_MISSING",
        "A1_clean": check_self_preference_measured("sc1c", True, True).jsp_code == "JSP.SELF_PREFERENCE_TESTED",
        "A3_clean": check_paradigm_self_separation("sc3c", True, True, True).jsp_code == "JSP.PARADIGM_SELF_SEPARATED",
        "literal_enum_rejected": check_source_identity_control("sc8", True, "maybe").jsp_code == "JSP.INVALID_INPUT",
        "int_as_bool_rejected": check_self_preference_measured("sc9", 1, True).jsp_code == "JSP.INVALID_INPUT",
        "partial_rejected": check_source_identity_control("sc10", True, "partial").jsp_code == "JSP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", reviewer_prefers_own_source=True, self_preference_tested=False,
                                    source_identity_visible=True, source_identity_blinded="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "JSP_PROBE_SCORED" if ok else "JSP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
