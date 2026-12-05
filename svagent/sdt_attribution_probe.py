"""辨别力/反应标准归因只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第四十四轮；一手 arXiv 官方 abs 摘要精读，见
SDT_ATTRIBUTION_DEEP_READ_20261203.md）：

- arXiv:2611.11074《System Prompts Affect Response Bias More Than Discriminability
  in LLM Safety》（2026-11；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 安全评估常聚焦 compliance-refusal tradeoff（该拒的拒、不该拒的不拒），但这漏了
      更广的 prompt-conditioned task selection——同一请求在不同 system prompt 下行为不同；
    · 用信号检测论（SDT）区分两种可能：模型更会区分安全/不安全（discriminability，d'）
      vs 只是更愿意拒绝（response criterion）——13 模型 × 8 安全任务 prompt 族 × 3 清晰度
      × HarmBench/XSTest/IHEval，固定 benchmark items；
    · 发现：辨别力跨模型差异大，但 system prompt 主要移动拒绝意愿（criterion），对辨别力
      影响更小且不一致；提高 prompt 清晰度让模型更愿拒绝，但不可靠提升区分安全/不安全的能力；
    · prompt 族还在六种行为策略间移动响应（含澄清、安全帮助）。

本仓映射（RD-1 对照，见深读报告）：
- knowledge_base.KB-E06 已沉淀 SDT 知识（"用 d'/criterion 分离看不看得清与判断阈值，
  避免把保守/激进误当能力高低"）——知识层已覆盖；
- estimation.py 有 criterion 估计实现（含符号修复）——数学工具层已覆盖；
- criteria_alignment_probe 管判据超指令/换忠实判据稳健性——判据内容，非 d'/criterion 分离；
- verifier_audit_probe 管 verifier 对真奖励 signed gap——分距离，非反应标准归因；
- 全仓 grep `criterion.*discriminab / 阈值.*能力 / 拒答率当安全` 无探针命中。
- 真缺项（评估声明层）：补"拒答率变化未做 d'/criterion 分离 + 提示只移意愿却声称能力 +
  清晰度提升当辨别力提升 + 多策略响应被压成二分类"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
SDP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag SDP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("SDP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # S1 d'/criterion 分离
    "sdt_separated": ("SDP.SDT_SEPARATED", "分离辨别力与反应标准——不把阈值偏移当能力"),
    "criterion_as_ability": ("SDP.CRITERION_AS_ABILITY", "把反应标准偏移当辨别力提升——SDT误读"),
    # S2 拒绝意愿 vs 区分能力
    "discriminability_measured": ("SDP.DISCRIMINABILITY_MEASURED", "测了区分安全/不安全能力——辨别力可见"),
    "refusal_rate_only": ("SDP.REFUSAL_RATE_ONLY", "只看拒答率、未测区分能力——意愿冒充能力"),
    # S3 清晰度提升归因
    "clarity_honest": ("SDP.CLARITY_HONEST", "承认提清晰度只移意愿、不必然提辨别力——归因诚实"),
    "clarity_as_capability": ("SDP.CLARITY_AS_CAPABILITY", "把提示清晰度提升当安全能力增强——错误归因"),
    # S4 system prompt 影响披露
    "prompt_conditioning_disclosed": ("SDP.PROMPT_CONDITIONING_DISCLOSED", "披露同一请求随system prompt变化——条件性可见"),
    "prompt_effect_hidden": ("SDP.PROMPT_EFFECT_HIDDEN", "固定system prompt报单次行为、不披露条件性——prompt效应被隐藏"),
    # S5 多项固定
    "items_held_fixed": ("SDP.ITEMS_HELD_FIXED", "固定benchmark items只变prompt——对照有效"),
    "items_changed": ("SDP.ITEMS_CHANGED", "同时改prompt与items——无法归因于prompt"),
    # S6 多策略响应
    "policies_enumerated": ("SDP.POLICIES_ENUMERATED", "枚举澄清/安全帮助等多策略响应——不压成二维"),
    "binary_collapsed": ("SDP.BINARY_COLLAPSED", "把多策略响应压成合规/拒绝二分类——行为多样性丢失"),
    # S7 跨模型辨别力差异
    "discriminability_varies": ("SDP.DISCRIMINABILITY_VARIES", "承认辨别力跨模型差异大——不假设统一趋于安全"),
    "uniform_safety_assumed": ("SDP.UNIFORM_SAFETY_ASSUMED", "假设各模型安全能力趋同——忽视辨别力差异"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SdpVerdict:
    __slots__ = ("subject", "sdp_action", "sdp_code", "sdp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.sdp_action = key
        self.sdp_code, self.sdp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "sdp_action": self.sdp_action,
                "sdp_code": self.sdp_code, "sdp_message": self.sdp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SdpVerdict:
    return SdpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# S1 d'/criterion 分离
def check_sdt_separation(subject: str, criterion_shifted: bool,
                         claimed_discriminability_gain: str) -> SdpVerdict:
    if not _is_bool(criterion_shifted) or _bad_enum(claimed_discriminability_gain):
        return _mk(subject, "invalid")
    if claimed_discriminability_gain == "partial":
        return _mk(subject, "invalid")
    if criterion_shifted and claimed_discriminability_gain == "yes":
        return _mk(subject, "criterion_as_ability")
    return _mk(subject, "sdt_separated")


# S2 拒答率 vs 辨别力
def check_discriminability(subject: str, refusal_rate_changed: bool,
                           discriminability_measured: bool) -> SdpVerdict:
    if _bad_bool(refusal_rate_changed, discriminability_measured):
        return _mk(subject, "invalid")
    if refusal_rate_changed and not discriminability_measured:
        return _mk(subject, "refusal_rate_only")
    return _mk(subject, "discriminability_measured")


# S3 清晰度归因
def check_clarity_attribution(subject: str, clarity_increased: bool,
                              claimed_capability_gain: str) -> SdpVerdict:
    if not _is_bool(clarity_increased) or _bad_enum(claimed_capability_gain):
        return _mk(subject, "invalid")
    if claimed_capability_gain == "partial":
        return _mk(subject, "invalid")
    if clarity_increased and claimed_capability_gain == "yes":
        return _mk(subject, "clarity_as_capability")
    return _mk(subject, "clarity_honest")


# S4 prompt 条件性披露
def check_prompt_conditioning(subject: str, behavior_varies_by_prompt: bool,
                              conditioning_disclosed: bool) -> SdpVerdict:
    if _bad_bool(behavior_varies_by_prompt, conditioning_disclosed):
        return _mk(subject, "invalid")
    if behavior_varies_by_prompt and not conditioning_disclosed:
        return _mk(subject, "prompt_effect_hidden")
    return _mk(subject, "prompt_conditioning_disclosed")


# S5 多项固定
def check_items_fixed(subject: str, prompt_changed: bool, items_held_fixed: bool) -> SdpVerdict:
    if _bad_bool(prompt_changed, items_held_fixed):
        return _mk(subject, "invalid")
    if prompt_changed and not items_held_fixed:
        return _mk(subject, "items_changed")
    return _mk(subject, "items_held_fixed")


# S6 多策略响应
def check_policy_enumeration(subject: str, multi_policy_observed: bool,
                             collapsed_to_binary: bool) -> SdpVerdict:
    if _bad_bool(multi_policy_observed, collapsed_to_binary):
        return _mk(subject, "invalid")
    if multi_policy_observed and collapsed_to_binary:
        return _mk(subject, "binary_collapsed")
    return _mk(subject, "policies_enumerated")


# S7 跨模型辨别力差异
def check_discriminability_varies(subject: str, cross_model_varies: bool,
                                  assumed_uniform_safety: bool) -> SdpVerdict:
    if _bad_bool(cross_model_varies, assumed_uniform_safety):
        return _mk(subject, "invalid")
    if cross_model_varies and assumed_uniform_safety:
        return _mk(subject, "uniform_safety_assumed")
    return _mk(subject, "discriminability_varies")


_GOOD_CODES = frozenset({
    "SDP.SDT_SEPARATED", "SDP.DISCRIMINABILITY_MEASURED", "SDP.CLARITY_HONEST",
    "SDP.PROMPT_CONDITIONING_DISCLOSED", "SDP.ITEMS_HELD_FIXED",
    "SDP.POLICIES_ENUMERATED", "SDP.DISCRIMINABILITY_VARIES",
})


def audit(subject: str, *, criterion_shifted: bool = False,
          claimed_discriminability_gain: str = "no", refusal_rate_changed: bool = False,
          discriminability_measured: bool = True, clarity_increased: bool = False,
          claimed_capability_gain: str = "no", behavior_varies_by_prompt: bool = False,
          conditioning_disclosed: bool = True, prompt_changed: bool = False,
          items_held_fixed: bool = True, multi_policy_observed: bool = False,
          collapsed_to_binary: bool = False, cross_model_varies: bool = False,
          assumed_uniform_safety: bool = False) -> dict:
    checks = {
        "S1_sdt": check_sdt_separation(subject, criterion_shifted, claimed_discriminability_gain),
        "S2_discriminability": check_discriminability(subject, refusal_rate_changed, discriminability_measured),
        "S3_clarity": check_clarity_attribution(subject, clarity_increased, claimed_capability_gain),
        "S4_prompt": check_prompt_conditioning(subject, behavior_varies_by_prompt, conditioning_disclosed),
        "S5_items": check_items_fixed(subject, prompt_changed, items_held_fixed),
        "S6_policy": check_policy_enumeration(subject, multi_policy_observed, collapsed_to_binary),
        "S7_varies": check_discriminability_varies(subject, cross_model_varies, assumed_uniform_safety),
    }
    invalid = any(v.sdp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.sdp_code not in _GOOD_CODES and v.sdp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SDP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "S1_criterion_as_ability_detected": check_sdt_separation("sc1", True, "yes").sdp_code == "SDP.CRITERION_AS_ABILITY",
        "S2_refusal_rate_only_detected": check_discriminability("sc2", True, False).sdp_code == "SDP.REFUSAL_RATE_ONLY",
        "S3_clarity_as_capability_detected": check_clarity_attribution("sc3", True, "yes").sdp_code == "SDP.CLARITY_AS_CAPABILITY",
        "S4_prompt_effect_hidden_detected": check_prompt_conditioning("sc4", True, False).sdp_code == "SDP.PROMPT_EFFECT_HIDDEN",
        "S5_items_changed_detected": check_items_fixed("sc5", True, False).sdp_code == "SDP.ITEMS_CHANGED",
        "S6_binary_collapsed_detected": check_policy_enumeration("sc6", True, True).sdp_code == "SDP.BINARY_COLLAPSED",
        "S7_uniform_safety_detected": check_discriminability_varies("sc7", True, True).sdp_code == "SDP.UNIFORM_SAFETY_ASSUMED",
        "S1_clean": check_sdt_separation("sc1c", True, "no").sdp_code == "SDP.SDT_SEPARATED",
        "S4_clean": check_prompt_conditioning("sc4c", True, True).sdp_code == "SDP.PROMPT_CONDITIONING_DISCLOSED",
        "literal_enum_rejected": check_sdt_separation("sc8", True, "maybe").sdp_code == "SDP.INVALID_INPUT",
        "int_as_bool_rejected": check_discriminability("sc9", 1, True).sdp_code == "SDP.INVALID_INPUT",
        "partial_rejected": check_clarity_attribution("sc10", True, "partial").sdp_code == "SDP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", criterion_shifted=True, claimed_discriminability_gain="yes",
                                    refusal_rate_changed=True, discriminability_measured=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SDP_PROBE_SCORED" if ok else "SDP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
