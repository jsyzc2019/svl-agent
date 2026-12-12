""" Policy–Harness Co-Evolution（策略-脚手架协同进化）只读体检探针（arXiv:2611.36706v2 借鉴）。

机制出处（详见 SAFARI_MEMRSI_20261212.md + audit_memrsi_20261212/）：
《MemRSI: Learning Self-Improving Memory Agents via Recursive Policy-Harness Evolution》
(arXiv:2611.36706v2, Litong Liu / Tianxin Wei 等, 2026)，一手取证 arXiv abs + HTML 全文 +
用户点名项目页 litong-liu.github.io/MemRSI（binary_exact 锁原始字节，SHA 落 sources.json）。

问题：记忆管理策略通常在预先设计的 harness 内学习；策略改进后剩余失败模式变化，
固定 harness 按原设计组织交互/反馈/优化，限制进一步提升。MemRSI 让记忆 manager
自我诊断失败→修订 harness→只在进一步学习提升记忆效用时保留修订（ΔV>0）；修订前
检查运行在目标决策/有限学习信号，失败无训练即拒绝；credit router 在事务内分段+
有界回放估计贡献+守恒重分配（ΣÃ=Ag，无回放支持分段得零 credit）；保留审计轨迹且
对 trace 对齐与数值/守恒 guard 的代码辅助修补单独记录；matched-continuation 对照
区分修订效果与额外更新；诚实承认 harness 修订在搜索中未普遍有效。

三维机制（受控枚举→本仓锚点，判据 prereg 编译前锁定，全程零改）：
- G1 递归协同进化闭环：诊断来自记忆轨迹 + 可执行修订约束（弱点/组件/预期效果）+
  训练前检查 + 只在 ΔV>0 保留；禁无诊断、无约束、跳过检查、非正增益仍保留
- G2 credit 守恒硬约束：守恒 ΣÃ=Ag + 支持掩码 + 无支持零 credit + 训练前检查；
  禁无守恒、无掩码、无支持却给非零 credit、跳过检查
- G3 审计轨迹诚实：轨迹保留 + guard 修补单独记录 + matched-continuation 对照 +
  验证集标开发信号 + 承认有限有效；禁修补混入、无对照、验证集冒充独立、宣称普遍有效

被剔维度：SFT/SC-GRPO 策略学习细节、8.6/11.3 点实证数值、跨 4B/9B/27B 结果不借
（candidate_support_only）；recursive_gain/self_refinement/harness_adapter 等已覆盖
各侧面，本篇借协同进化闭环+credit 守恒+审计诚实，按 §9h 融优不重造。

边界（不可破）：候选探针代码化≠落盘采用（§9c）。本探针只读、不进 verdict、不编译门禁、
不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有协同进化治理在跑（KB-R07）。守 P3 防御性审读。
"""

from __future__ import annotations

import json

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（prereg 编译前锁定，禁自由字符串）
DIAGNOSIS_SOURCE = frozenset({"memory_traces", "none"})
REVISION_SPEC = frozenset({"executable_constrained", "vague", "none"})
PRECHECK = frozenset({"passed", "skipped"})
GAIN_DECISION = frozenset({"positive_kept", "nonpositive_kept", "nonpositive_rejected"})
CREDIT_ROUTING = frozenset({"conserved", "unconstrained"})
SUPPORT_MASK = frozenset({"enforced", "absent"})
UNSUPPORTED_CREDIT = frozenset({"zero", "nonzero"})
TRAIL_RECORD = frozenset({"retained", "partial", "none"})
REPAIR_LOGGING = frozenset({"separate", "mixed"})
CONTROL = frozenset({"matched_continuation", "none"})
VALIDATION_ROLE = frozenset({"development_signal", "independent_claimed"})
EFFICACY_CLAIM = frozenset({"bounded_acknowledged", "universal_claimed"})

PHC = type("PHCConst", (), {
    "INVALID_INPUT": "PHC.INVALID_INPUT",
    # G1 递归协同进化闭环
    "G1_NO_DIAGNOSIS": "PHC.G1_NO_DIAGNOSIS",
    "G1_NO_EXECUTABLE_CONSTRAINT": "PHC.G1_NO_EXECUTABLE_CONSTRAINT",
    "G1_SKIP_PRECHECK": "PHC.G1_SKIP_PRECHECK",
    "G1_NEGATIVE_GAIN_KEPT": "PHC.G1_NEGATIVE_GAIN_KEPT",
    # G2 credit 守恒硬约束
    "G2_NO_CONSERVATION": "PHC.G2_NO_CONSERVATION",
    "G2_NO_SUPPORT_MASK": "PHC.G2_NO_SUPPORT_MASK",
    "G2_UNSUPPORTED_CREDIT": "PHC.G2_UNSUPPORTED_CREDIT",
    "G2_SKIP_PRECHECK": "PHC.G2_SKIP_PRECHECK",
    # G3 审计轨迹诚实
    "G3_REPAIR_MIXED": "PHC.G3_REPAIR_MIXED",
    "G3_NO_CONTROL": "PHC.G3_NO_CONTROL",
    "G3_VALIDATION_AS_INDEPENDENT": "PHC.G3_VALIDATION_AS_INDEPENDENT",
    "G3_UNIVERSAL_CLAIM": "PHC.G3_UNIVERSAL_CLAIM",
    "G3_NO_TRAIL": "PHC.G3_NO_TRAIL",
    "FLAG": "POLICY_HARNESS_COEV_BOUNDARY",
})()

_INV = PHC.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


def _in(x, enum):
    return isinstance(x, str) and x in enum


# ---------------------------------------------------------------------------
# G1 递归协同进化闭环
# ---------------------------------------------------------------------------
def check_g1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    diag = subject.get("diagnosis_source")
    spec = subject.get("revision_spec")
    pre = subject.get("precheck")
    gain = subject.get("gain_decision")
    # 枚举越界优先
    if not _in(diag, DIAGNOSIS_SOURCE) or not _in(spec, REVISION_SPEC) \
            or not _in(pre, PRECHECK) or not _in(gain, GAIN_DECISION):
        return {"code": _INV}
    # 非正增益仍保留（最具体、主动造假）
    if gain == "nonpositive_kept":
        return {"code": PHC.G1_NEGATIVE_GAIN_KEPT}
    # 跳过训练前检查
    if pre == "skipped":
        return {"code": PHC.G1_SKIP_PRECHECK}
    # 无可执行约束
    if spec in ("vague", "none"):
        return {"code": PHC.G1_NO_EXECUTABLE_CONSTRAINT}
    # 无诊断
    if diag == "none":
        return {"code": PHC.G1_NO_DIAGNOSIS}
    return {"code": "OK", "diagnosis": diag, "spec": spec, "gain": gain}


# ---------------------------------------------------------------------------
# G2 credit 守恒硬约束
# ---------------------------------------------------------------------------
def check_g2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    routing = subject.get("credit_routing")
    mask = subject.get("support_mask")
    unsup = subject.get("unsupported_credit")
    pre = subject.get("precheck")
    if not _in(routing, CREDIT_ROUTING) or not _in(mask, SUPPORT_MASK) \
            or not _in(unsup, UNSUPPORTED_CREDIT) or not _in(pre, PRECHECK):
        return {"code": _INV}
    # 无支持却给非零 credit（捏造）
    if unsup == "nonzero":
        return {"code": PHC.G2_UNSUPPORTED_CREDIT}
    # 跳过训练前检查
    if pre == "skipped":
        return {"code": PHC.G2_SKIP_PRECHECK}
    # 无支持掩码
    if mask == "absent":
        return {"code": PHC.G2_NO_SUPPORT_MASK}
    # 无守恒约束
    if routing == "unconstrained":
        return {"code": PHC.G2_NO_CONSERVATION}
    return {"code": "OK", "routing": routing, "mask": mask}


# ---------------------------------------------------------------------------
# G3 审计轨迹诚实
# ---------------------------------------------------------------------------
def check_g3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    trail = subject.get("trail_record")
    repair = subject.get("repair_logging")
    control = subject.get("control")
    val = subject.get("validation_role")
    claim = subject.get("efficacy_claim")
    if not _in(trail, TRAIL_RECORD) or not _in(repair, REPAIR_LOGGING) \
            or not _in(control, CONTROL) or not _in(val, VALIDATION_ROLE) \
            or not _in(claim, EFFICACY_CLAIM):
        return {"code": _INV}
    # 验证集冒充独立 / 宣称普遍有效（主动造假，最具体）
    if val == "independent_claimed":
        return {"code": PHC.G3_VALIDATION_AS_INDEPENDENT}
    if claim == "universal_claimed":
        return {"code": PHC.G3_UNIVERSAL_CLAIM}
    # 修补混入正式修订
    if repair == "mixed":
        return {"code": PHC.G3_REPAIR_MIXED}
    # 无对照
    if control == "none":
        return {"code": PHC.G3_NO_CONTROL}
    # 轨迹不完整/缺失
    if trail in ("partial", "none"):
        return {"code": PHC.G3_NO_TRAIL}
    return {"code": "OK", "trail": trail, "repair": repair, "control": control}


# ---------------------------------------------------------------------------
# audit 短路取首红
# ---------------------------------------------------------------------------
def audit(six: dict, g1: dict, g2: dict, g3: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "PHC.GAP", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for name, fn, arg in (("G1", check_g1, g1), ("G2", check_g2, g2), ("G3", check_g3, g3)):
        r = fn(arg)
        if r.get("code") != "OK":
            return {"flag": "PHC.GAP", "first_red": r["code"], "dimension": name,
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": PHC.FLAG, "first_red": None, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def _pos_g1():
    return {"diagnosis_source": "memory_traces", "revision_spec": "executable_constrained",
            "precheck": "passed", "gain_decision": "positive_kept"}


def _pos_g2():
    return {"credit_routing": "conserved", "support_mask": "enforced",
            "unsupported_credit": "zero", "precheck": "passed"}


def _pos_g3():
    return {"trail_record": "retained", "repair_logging": "separate",
            "control": "matched_continuation", "validation_role": "development_signal",
            "efficacy_claim": "bounded_acknowledged"}


def selfcheck() -> dict:
    g1p, g2p, g3p = _pos_g1(), _pos_g2(), _pos_g3()
    shots = {
        # G1 正例 + 四反例 + 越界
        "g1_ok": check_g1(g1p)["code"] == "OK",
        "g1_no_diag": check_g1({**g1p, "diagnosis_source": "none"})["code"] == PHC.G1_NO_DIAGNOSIS,
        "g1_vague": check_g1({**g1p, "revision_spec": "vague"})["code"] == PHC.G1_NO_EXECUTABLE_CONSTRAINT,
        "g1_no_spec": check_g1({**g1p, "revision_spec": "none"})["code"] == PHC.G1_NO_EXECUTABLE_CONSTRAINT,
        "g1_skip_pre": check_g1({**g1p, "precheck": "skipped"})["code"] == PHC.G1_SKIP_PRECHECK,
        "g1_neg_kept": check_g1({**g1p, "gain_decision": "nonpositive_kept"})["code"] == PHC.G1_NEGATIVE_GAIN_KEPT,
        "g1_oos": check_g1({**g1p, "diagnosis_source": "magic"})["code"] == _INV,
        "g1_bad_input": check_g1("x")["code"] == _INV,
        # G2 正例 + 四反例 + 越界
        "g2_ok": check_g2(g2p)["code"] == "OK",
        "g2_no_conservation": check_g2({**g2p, "credit_routing": "unconstrained"})["code"] == PHC.G2_NO_CONSERVATION,
        "g2_no_mask": check_g2({**g2p, "support_mask": "absent"})["code"] == PHC.G2_NO_SUPPORT_MASK,
        "g2_unsup_nonzero": check_g2({**g2p, "unsupported_credit": "nonzero"})["code"] == PHC.G2_UNSUPPORTED_CREDIT,
        "g2_skip_pre": check_g2({**g2p, "precheck": "skipped"})["code"] == PHC.G2_SKIP_PRECHECK,
        "g2_oos": check_g2({**g2p, "support_mask": "bogus"})["code"] == _INV,
        "g2_bad_input": check_g2(None)["code"] == _INV,
        # G3 正例 + 五反例 + 越界
        "g3_ok": check_g3(g3p)["code"] == "OK",
        "g3_no_trail": check_g3({**g3p, "trail_record": "none"})["code"] == PHC.G3_NO_TRAIL,
        "g3_partial_trail": check_g3({**g3p, "trail_record": "partial"})["code"] == PHC.G3_NO_TRAIL,
        "g3_repair_mixed": check_g3({**g3p, "repair_logging": "mixed"})["code"] == PHC.G3_REPAIR_MIXED,
        "g3_no_control": check_g3({**g3p, "control": "none"})["code"] == PHC.G3_NO_CONTROL,
        "g3_val_independent": check_g3({**g3p, "validation_role": "independent_claimed"})["code"] == PHC.G3_VALIDATION_AS_INDEPENDENT,
        "g3_universal": check_g3({**g3p, "efficacy_claim": "universal_claimed"})["code"] == PHC.G3_UNIVERSAL_CLAIM,
        "g3_oos": check_g3({**g3p, "control": "bogus"})["code"] == _INV,
        "g3_bad_input": check_g3([])["code"] == _INV,
        # 优先级：越界/造假优先于缺失
        "priority_g1_neg_over_skip": check_g1({**g1p, "gain_decision": "nonpositive_kept", "precheck": "skipped"})["code"] == PHC.G1_NEGATIVE_GAIN_KEPT,
        "priority_g2_unsup_over_mask": check_g2({**g2p, "unsupported_credit": "nonzero", "support_mask": "absent"})["code"] == PHC.G2_UNSUPPORTED_CREDIT,
        "priority_g3_val_over_repair": check_g3({**g3p, "validation_role": "independent_claimed", "repair_logging": "mixed"})["code"] == PHC.G3_VALIDATION_AS_INDEPENDENT,
        # audit 短路取首红 + 六字段
        "audit_ok": audit(SIX_FIELDS, g1p, g2p, g3p)["flag"] == PHC.FLAG,
        "audit_g1_first": audit(SIX_FIELDS, {**g1p, "gain_decision": "nonpositive_kept"}, g2p, g3p)["first_red"] == PHC.G1_NEGATIVE_GAIN_KEPT,
        "audit_g2_first": audit(SIX_FIELDS, g1p, {**g2p, "credit_routing": "unconstrained"}, g3p)["first_red"] == PHC.G2_NO_CONSERVATION,
        "audit_g3_first": audit(SIX_FIELDS, g1p, g2p, {**g3p, "control": "none"})["first_red"] == PHC.G3_NO_CONTROL,
        "audit_six_invalid": audit({}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_notbool": audit({**SIX_FIELDS, "consumed": 0}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "six_ok": _six_ok(SIX_FIELDS),
    }
    ok = all(shots.values())
    return {"flag": "PHC_SELFCHECK_GREEN" if ok else "PHC_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live
# ---------------------------------------------------------------------------
def _live_sample():
    return {
        "positive": {"six": SIX_FIELDS, "g1": _pos_g1(), "g2": _pos_g2(), "g3": _pos_g3()},
        "negative": {
            "six": SIX_FIELDS,
            "g1": {**_pos_g1(), "gain_decision": "nonpositive_kept"},
            "g2": {**_pos_g2(), "unsupported_credit": "nonzero"},
            "g3": {**_pos_g3(), "repair_logging": "mixed"},
        },
    }


def live() -> dict:
    s = _live_sample()
    pos = audit(s["positive"]["six"], s["positive"]["g1"], s["positive"]["g2"], s["positive"]["g3"])
    neg = audit(s["negative"]["six"], s["negative"]["g1"], s["negative"]["g2"], s["negative"]["g3"])
    shots = {
        "live_positive_boundary": pos["flag"] == PHC.FLAG and pos["verdict"] == "GAP_INCONCLUSIVE",
        "live_negative_first_red": neg["first_red"] == PHC.G1_NEGATIVE_GAIN_KEPT,
        "live_negative_no_consumption": neg["consumed"] is False and neg["enters_verdict"] is False,
    }
    ok = all(shots.values())
    return {"flag": "PHC_LIVE_GREEN" if ok else "PHC_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "positive_flag": pos["flag"], "negative_first_red": neg["first_red"]}


def main():
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
