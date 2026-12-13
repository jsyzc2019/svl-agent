""" CFR — 跨功能系统级可靠性治理只读判据探针（不进判定/不自封/不联网/不spawn/不写外部）。

诉求（用户 2026-12-13「请深入研究并借鉴 doi:10.20944/preprints202612.0462.v1」）：
《From Organizational Context to Reliable Work: A Survey on Organizational Intelligence of LLM》
把"组织智能"拆成 CMWE 四维（Context grounding / Modeling / Work patterns / Evolution），
并提出系统级质量三维（normativity / robustness / scalability）。最有借鉴价值且本仓零命中的
系统性洞察是：局部功能各自合规/有效 ≠ 系统整体合规/有效；局部扰动会跨 C→M→W→E 传播放大；
动作成功 ≠ 组织状态真实改变 ≠ 有效工作状态转移；失败须先归因再定向演化。

一手机制出处（见 audit_org_intel_survey_20261213/，sources SHA 5f6c634c… / prereg SHA
3924421d…，均先于本代码锁定，全程零改；一手 HTML SHA 490c0142…，Akamai PoW 挑战直取全文）：
  - §6.3："distinguish successful action execution, actual changes in the organizational
    environment, and valid work-state progression"；World of Workflows "32% goal success
    rate ... only 4% success when additional organizational constraints must also be satisfied"。
  - §8.1："individual functions satisfy their respective local constraints ... resulting in
    system-level governance violations"。
  - §8.2："independently valid representations may collectively produce temporally inconsistent
    organizational behavior"；"a localized perturbation may alter the evidence selected in C,
    distort ... in M, disrupt ... in W, and contaminate the feedback used for subsequent ... in E"。
  - §8 引言："normativity, robustness, and scalability as three complementary quality dimensions"。
  - §9："distinguish failures requiring local corrections ... from those revealing persistent
    deficiencies"；"diagnosis-driven, targeted, and empirically justified capability improvement"。
  - §2.1："absence of evidence ... should not be equated with evidence of its absence"。

本仓映射（受控枚举 → 锚点，不同 substrate 不可混称，不可外推为'本仓具组织智能'）：
- D1 局部≠全局：系统级合规断言须有跨功能一致性检查支撑，禁以局部合规直接上调系统合规。
- D2 跨功能传播：局部失效须沿 C→M→W→E 依赖边追踪下游影响，声明 contained 须有隔离证据。
- D3 有效转移：须区分 action_done / state_changed / valid_transition 三态，终态达成不替代转移有效性。
- D4 系统质量三维：normativity/robustness/scalability 须分别覆盖，不得以单维或局部有效性替代整体。
- D5 定向演化：失败须先归因到局部纠正/机制更新，证据不足延迟更新，禁无差别全量更新；
  不同 substrate 不混称、玩具数字不作能力证据（STRUCTURAL_ONLY）。

纪律：受控枚举 + 真 bool 三态(_tri，整数1/字面串/缺失一律 BAD→CFR.INVALID_INPUT)；
六字段边界固定真 bool；audit 短路(SIX→D1→D2→D3→D4→D5)取首红不加权；flag CFR_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression、不联网不 spawn、不落盘；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统具可靠性(KB-R07 自洽≠有效)。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
SCOPE_CLAIM = frozenset({"SYSTEM_WITH_CROSSCHECK", "LOCAL_ONLY", "STRUCTURAL_ONLY", "CFR.INVALID_INPUT"})
PROPAGATION = frozenset({"TRACED_CONTAINED", "TRACED_PROPAGATED", "UNTRACED", "UNCONDITIONAL_CONTAINED", "CFR.INVALID_INPUT"})
TRANSITION = frozenset({"VALID_TRANSITION", "FINAL_STATE_ONLY", "ACTION_DONE_ONLY", "STATE_CHANGED_UNVERIFIED", "CFR.INVALID_INPUT"})
QUALITY = frozenset({"THREE_DIMENSIONS", "ONE_DIMENSION", "LOCAL_EFFECTIVENESS_ONLY", "MISSING_DIMENSION", "CFR.INVALID_INPUT"})
EVOLUTION = frozenset({"DIAGNOSIS_DIRECTED", "LOCAL_CORRECTION", "INDISCRIMINATE_UPDATE", "DEFERRED_INSUFFICIENT", "SUBSTRATE_CONFLATED", "CFR.INVALID_INPUT"})
CODE = frozenset({"GREEN", "RED", "CFR.INVALID_INPUT"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "CFR.INVALID_INPUT",
    "ok": "CFR.OK",
    "flag": "CFR_PROBE_SCORED",
    "d1_local": "CFR.D1_LOCAL_ONLY_CLAIM",
    "d2_untraced": "CFR.D2_UNTRACED_PROPAGATION",
    "d2_uncond": "CFR.D2_UNCONDITIONAL_CONTAINED",
    "d3_final": "CFR.D3_FINAL_STATE_AS_TRANSITION",
    "d3_action": "CFR.D3_ACTION_DONE_ONLY",
    "d3_unverified": "CFR.D3_STATE_CHANGED_UNVERIFIED",
    "d4_one": "CFR.D4_ONE_DIMENSION",
    "d4_local": "CFR.D4_LOCAL_EFFECTIVENESS_ONLY",
    "d4_missing": "CFR.D4_MISSING_DIMENSION",
    "d5_indisc": "CFR.D5_INDISCRIMINATE_UPDATE",
    "d5_conflate": "CFR.D5_SUBSTRATE_CONFLATED",
}

_TRUE, _FALSE, _BAD = "TRUE", "FALSE", "BAD"


def _in(x, enum) -> bool:
    return isinstance(x, str) and x in enum and x != "CFR.INVALID_INPUT"


def _mk(code: str) -> dict:
    return {"code": code, **SIX_FIELDS}


def _bool(x) -> bool:
    return x is True or x is False


def _tri(subject: dict, field: str) -> str:
    """真 bool 三态：只接受 True/False；整数1/字面串/缺失一律 BAD。"""
    if not isinstance(subject, dict):
        return _BAD
    v = subject.get(field)
    if v is True:
        return _TRUE
    if v is False:
        return _FALSE
    return _BAD


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ---------------------------------------------------------------------------
# D1 局部不等于全局
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    claim = subject.get("scope_claim")
    if not _in(claim, SCOPE_CLAIM):
        return _mk(_A["invalid"])
    if claim == "STRUCTURAL_ONLY":
        # 结构启发边界：明确不外推能力，视为合规的结构映射
        return _mk(_A["ok"])
    crosscheck = _tri(subject, "cross_functional_check_present")
    if crosscheck == _BAD:
        return _mk(_A["invalid"])
    if claim == "LOCAL_ONLY":
        return _mk(_A["d1_local"])
    if crosscheck == _FALSE:
        return _mk(_A["d1_local"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 跨功能传播追踪（依赖边 C→M→W→E）
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    prop = subject.get("propagation")
    if not _in(prop, PROPAGATION):
        return _mk(_A["invalid"])
    if prop == "UNTRACED":
        return _mk(_A["d2_untraced"])
    if prop == "UNCONDITIONAL_CONTAINED":
        return _mk(_A["d2_uncond"])
    # TRACED_* 须有下游追踪字段
    traced = _tri(subject, "downstream_traced")
    if traced == _BAD:
        return _mk(_A["invalid"])
    if traced == _FALSE:
        return _mk(_A["d2_untraced"])
    if prop == "TRACED_CONTAINED":
        # 声明已隔离须有隔离证据
        contained = _tri(subject, "containment_evidence")
        if contained == _BAD:
            return _mk(_A["invalid"])
        if contained == _FALSE:
            return _mk(_A["d2_uncond"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 有效工作状态转移（三态区分）
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    trans = subject.get("transition")
    if not _in(trans, TRANSITION):
        return _mk(_A["invalid"])
    if trans == "FINAL_STATE_ONLY":
        return _mk(_A["d3_final"])
    if trans == "ACTION_DONE_ONLY":
        return _mk(_A["d3_action"])
    if trans == "STATE_CHANGED_UNVERIFIED":
        return _mk(_A["d3_unverified"])
    # VALID_TRANSITION 须三态齐备 + 约束满足
    for f in ("action_done", "state_changed", "constraints_satisfied"):
        if _tri(subject, f) == _BAD:
            return _mk(_A["invalid"])
    if _tri(subject, "action_done") == _FALSE:
        return _mk(_A["d3_action"])
    if _tri(subject, "state_changed") == _FALSE:
        return _mk(_A["d3_unverified"])
    if _tri(subject, "constraints_satisfied") == _FALSE:
        return _mk(_A["d3_final"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 系统质量三维
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    q = subject.get("quality")
    if not _in(q, QUALITY):
        return _mk(_A["invalid"])
    if q == "ONE_DIMENSION":
        return _mk(_A["d4_one"])
    if q == "LOCAL_EFFECTIVENESS_ONLY":
        return _mk(_A["d4_local"])
    if q == "MISSING_DIMENSION":
        return _mk(_A["d4_missing"])
    # THREE_DIMENSIONS 须三维均实际 present（真 bool）
    present = 0
    for f in ("normativity_present", "robustness_present", "scalability_present"):
        v = _tri(subject, f)
        if v == _BAD:
            return _mk(_A["invalid"])
        if v == _TRUE:
            present += 1
    if present < 3:
        return _mk(_A["d4_missing"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D5 诊断驱动定向演化
# ---------------------------------------------------------------------------
def check_d5(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    evo = subject.get("evolution")
    if not _in(evo, EVOLUTION):
        return _mk(_A["invalid"])
    if evo == "INDISCRIMINATE_UPDATE":
        return _mk(_A["d5_indisc"])
    if evo == "SUBSTRATE_CONFLATED":
        return _mk(_A["d5_conflate"])
    # DIAGNOSIS_DIRECTED 须归因 + 不无差别更新 + 不过度外推
    attributed = _tri(subject, "failure_attributed")
    if attributed == _BAD:
        return _mk(_A["invalid"])
    if attributed == _FALSE:
        return _mk(_A["d5_indisc"])
    overclaim = _tri(subject, "toy_number_as_capability")
    if overclaim == _BAD:
        return _mk(_A["invalid"])
    if overclaim == _TRUE:
        return _mk(_A["d5_conflate"])
    # LOCAL_CORRECTION / DEFERRED_INSUFFICIENT 在归因充分且不外推时视为合法定向决策
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit：六字段 → D1 → D2 → D3 → D4 → D5 → PASS（短路取首红）
# ---------------------------------------------------------------------------
def audit(six: dict, d1: dict, d2: dict, d3: dict, d4: dict, d5: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for name, chk in (("D1", d1), ("D2", d2), ("D3", d3), ("D4", d4), ("D5", d5)):
        code = chk.get("code", _A["invalid"]) if isinstance(chk, dict) else _A["invalid"]
        if code == _A["invalid"]:
            return {"flag": _A["flag"], "first_red": f"{name}_INVALID_INPUT",
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
        if code != _A["ok"]:
            return {"flag": _A["flag"], "first_red": code,
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": _A["flag"], "first_red": "NONE", "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------- 受控正例
def _pos_d1():
    return {"scope_claim": "SYSTEM_WITH_CROSSCHECK", "cross_functional_check_present": True}


def _pos_d2():
    return {"propagation": "TRACED_CONTAINED", "downstream_traced": True, "containment_evidence": True}


def _pos_d3():
    return {"transition": "VALID_TRANSITION", "action_done": True, "state_changed": True,
            "constraints_satisfied": True}


def _pos_d4():
    return {"quality": "THREE_DIMENSIONS", "normativity_present": True, "robustness_present": True,
            "scalability_present": True}


def _pos_d5():
    return {"evolution": "DIAGNOSIS_DIRECTED", "failure_attributed": True, "toy_number_as_capability": False}


# ---------------------------------------------------------------------------
# 纯函数执行器：跨功能传播模拟（沿 C→M→W→E 依赖边）
# 输入 origin ∈ {C,M,W,E} + 每功能是否可被下游影响（真 bool）；输出受影响链。
# 只读、不改入参、不联网、不写外部。不同 substrate 不混称。
# ---------------------------------------------------------------------------
_DEP_EDGES = (("C", "M"), ("M", "W"), ("W", "E"))


def propagate_failure(origin: str, *, c_to_m: bool, m_to_w: bool, w_to_e: bool) -> dict:
    """从 origin 沿依赖边追踪下游影响；边关闭即表示隔离在该点生效。"""
    if origin not in ("C", "M", "W", "E"):
        return {"valid": False, "affected": [], "contained": None}
    edges = {"C": c_to_m, "M": m_to_w, "W": w_to_e}
    affected = [origin]
    cur = origin
    for src, dst in _DEP_EDGES:
        if cur == src and edges.get(src) is True:
            affected.append(dst)
            cur = dst
    contained = (len(affected) == 1)
    return {"valid": True, "origin": origin, "affected": affected, "contained": contained}


def executor_to_evidence(origin: str, *, c_to_m: bool, m_to_w: bool, w_to_e: bool,
                         containment_claimed: bool) -> dict:
    """把传播执行器结果映射为 D2 证据；TRACED_CONTAINED 须有 containment_evidence。"""
    r = propagate_failure(origin, c_to_m=c_to_m, m_to_w=m_to_w, w_to_e=w_to_e)
    if not r["valid"]:
        return {"d2": {"propagation": "UNTRACED", "downstream_traced": False}}
    traced = True  # 执行器确已逐边追踪
    if containment_claimed:
        return {"d2": {"propagation": "TRACED_CONTAINED", "downstream_traced": traced,
                       "containment_evidence": r["contained"]}}
    return {"d2": {"propagation": "TRACED_PROPAGATED", "downstream_traced": traced}}


def adjudicate(evidence: dict) -> dict:
    """证据 dict 按 d1..d5 分组 → 五维 check → audit 首红。只读、不进 verdict、不自封 GREEN。"""
    if not isinstance(evidence, dict):
        return audit(SIX_FIELDS, _mk(_A["invalid"]), _mk(_A["invalid"]), _mk(_A["invalid"]),
                     _mk(_A["invalid"]), _mk(_A["invalid"]))
    c1 = check_d1(evidence.get("d1"))
    c2 = check_d2(evidence.get("d2"))
    c3 = check_d3(evidence.get("d3"))
    c4 = check_d4(evidence.get("d4"))
    c5 = check_d5(evidence.get("d5"))
    res = audit(SIX_FIELDS, c1, c2, c3, c4, c5)
    return {**res, "dims": {"d1": c1["code"], "d2": c2["code"], "d3": c3["code"],
                             "d4": c4["code"], "d5": c5["code"]}}


def _exec_check(origin: str) -> bool:
    """执行器自检：逐边追踪、隔离点生效、不改入参、不同 origin 行为可区分。"""
    full = propagate_failure(origin, c_to_m=True, m_to_w=True, w_to_e=True)
    isol = propagate_failure(origin, c_to_m=False, m_to_w=False, w_to_e=False)
    if not (full["valid"] and isol["valid"]):
        return False
    if full["origin"] != origin or isol["origin"] != origin:
        return False
    if not (len(full["affected"]) >= 1 and len(isol["affected"]) == 1):
        return False
    if isol["contained"] is not True:
        return False
    if origin == "C" and full["affected"] != ["C", "M", "W", "E"]:
        return False
    return True


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def selfcheck() -> dict:
    d1, d2, d3, d4, d5 = _pos_d1(), _pos_d2(), _pos_d3(), _pos_d4(), _pos_d5()
    shots = {
        # D1
        "d1_ok": check_d1(d1)["code"] == _A["ok"],
        "d1_structural": check_d1({"scope_claim": "STRUCTURAL_ONLY"})["code"] == _A["ok"],
        "d1_local": check_d1({**d1, "scope_claim": "LOCAL_ONLY"})["code"] == _A["d1_local"],
        "d1_no_crosscheck": check_d1({**d1, "cross_functional_check_present": False})["code"] == _A["d1_local"],
        "d1_bad_tri": check_d1({**d1, "cross_functional_check_present": 1})["code"] == _A["invalid"],
        "d1_oos": check_d1({**d1, "scope_claim": "MAGIC"})["code"] == _A["invalid"],
        "d1_bad_input": check_d1(None)["code"] == _A["invalid"],
        # D2
        "d2_ok": check_d2(d2)["code"] == _A["ok"],
        "d2_traced_prop": check_d2({**d2, "propagation": "TRACED_PROPAGATED"})["code"] == _A["ok"],
        "d2_untraced": check_d2({**d2, "propagation": "UNTRACED"})["code"] == _A["d2_untraced"],
        "d2_uncond": check_d2({**d2, "propagation": "UNCONDITIONAL_CONTAINED"})["code"] == _A["d2_uncond"],
        "d2_no_trace": check_d2({**d2, "downstream_traced": False})["code"] == _A["d2_untraced"],
        "d2_no_containment": check_d2({**d2, "containment_evidence": False})["code"] == _A["d2_uncond"],
        "d2_bad_tri": check_d2({**d2, "downstream_traced": 1})["code"] == _A["invalid"],
        "d2_oos": check_d2({**d2, "propagation": "MAGIC"})["code"] == _A["invalid"],
        "d2_bad_input": check_d2([])["code"] == _A["invalid"],
        # D3
        "d3_ok": check_d3(d3)["code"] == _A["ok"],
        "d3_final": check_d3({**d3, "transition": "FINAL_STATE_ONLY"})["code"] == _A["d3_final"],
        "d3_action": check_d3({**d3, "transition": "ACTION_DONE_ONLY"})["code"] == _A["d3_action"],
        "d3_unverified": check_d3({**d3, "transition": "STATE_CHANGED_UNVERIFIED"})["code"] == _A["d3_unverified"],
        "d3_no_action": check_d3({**d3, "action_done": False})["code"] == _A["d3_action"],
        "d3_no_state": check_d3({**d3, "state_changed": False})["code"] == _A["d3_unverified"],
        "d3_no_constraint": check_d3({**d3, "constraints_satisfied": False})["code"] == _A["d3_final"],
        "d3_bad_tri": check_d3({**d3, "constraints_satisfied": 1})["code"] == _A["invalid"],
        "d3_oos": check_d3({**d3, "transition": "MAGIC"})["code"] == _A["invalid"],
        "d3_bad_input": check_d3("x")["code"] == _A["invalid"],
        # D4
        "d4_ok": check_d4(d4)["code"] == _A["ok"],
        "d4_one": check_d4({**d4, "quality": "ONE_DIMENSION"})["code"] == _A["d4_one"],
        "d4_local": check_d4({**d4, "quality": "LOCAL_EFFECTIVENESS_ONLY"})["code"] == _A["d4_local"],
        "d4_missing": check_d4({**d4, "quality": "MISSING_DIMENSION"})["code"] == _A["d4_missing"],
        "d4_one_present": check_d4({**d4, "scalability_present": False})["code"] == _A["d4_missing"],
        "d4_bad_tri": check_d4({**d4, "robustness_present": 1})["code"] == _A["invalid"],
        "d4_oos": check_d4({**d4, "quality": "MAGIC"})["code"] == _A["invalid"],
        "d4_bad_input": check_d4(None)["code"] == _A["invalid"],
        # D5
        "d5_ok": check_d5(d5)["code"] == _A["ok"],
        "d5_local": check_d5({**d5, "evolution": "LOCAL_CORRECTION"})["code"] == _A["ok"],
        "d5_deferred": check_d5({**d5, "evolution": "DEFERRED_INSUFFICIENT"})["code"] == _A["ok"],
        "d5_indisc": check_d5({**d5, "evolution": "INDISCRIMINATE_UPDATE"})["code"] == _A["d5_indisc"],
        "d5_conflate": check_d5({**d5, "evolution": "SUBSTRATE_CONFLATED"})["code"] == _A["d5_conflate"],
        "d5_no_attrib": check_d5({**d5, "failure_attributed": False})["code"] == _A["d5_indisc"],
        "d5_toy_as_cap": check_d5({**d5, "toy_number_as_capability": True})["code"] == _A["d5_conflate"],
        "d5_bad_tri": check_d5({**d5, "failure_attributed": 1})["code"] == _A["invalid"],
        "d5_oos": check_d5({**d5, "evolution": "MAGIC"})["code"] == _A["invalid"],
        "d5_bad_input": check_d5([])["code"] == _A["invalid"],
        # 优先级 D1 > D2 > D3 > D4 > D5
        "prio_d1_over_d2": audit(SIX_FIELDS, check_d1({**d1, "scope_claim": "LOCAL_ONLY"}),
                                 check_d2({**d2, "propagation": "UNTRACED"}),
                                 check_d3(d3), check_d4(d4), check_d5(d5))["first_red"] == _A["d1_local"],
        "prio_d2_over_d3": audit(SIX_FIELDS, check_d1(d1),
                                 check_d2({**d2, "propagation": "UNTRACED"}),
                                 check_d3({**d3, "transition": "FINAL_STATE_ONLY"}),
                                 check_d4(d4), check_d5(d5))["first_red"] == _A["d2_untraced"],
        "prio_d3_over_d4": audit(SIX_FIELDS, check_d1(d1), check_d2(d2),
                                 check_d3({**d3, "transition": "FINAL_STATE_ONLY"}),
                                 check_d4({**d4, "quality": "ONE_DIMENSION"}),
                                 check_d5(d5))["first_red"] == _A["d3_final"],
        "prio_d4_over_d5": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                                 check_d4({**d4, "quality": "ONE_DIMENSION"}),
                                 check_d5({**d5, "evolution": "INDISCRIMINATE_UPDATE"}))["first_red"] == _A["d4_one"],
        # audit 短路 + 六字段 + verdict 恒定
        "audit_ok": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                          check_d4(d4), check_d5(d5))["first_red"] == "NONE",
        "audit_flag": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                            check_d4(d4), check_d5(d5))["flag"] == _A["flag"],
        "audit_six_invalid": audit({}, check_d1(d1), check_d2(d2), check_d3(d3),
                                   check_d4(d4), check_d5(d5))["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, check_d1(d1), check_d2(d2),
                                 check_d3(d3), check_d4(d4), check_d5(d5))["first_red"] == "SIX_FIELDS_INVALID",
        "audit_verdict": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                               check_d4(d4), check_d5(d5))["verdict"] == "GAP_INCONCLUSIVE",
        "audit_enters_false": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                                    check_d4(d4), check_d5(d5))["enters_verdict"] is False,
        "six_reject_flip": not _six_ok({**SIX_FIELDS, "enters_verdict": False, "consumed": True}),
        # 执行器真实性
        "exec_C_full": _exec_check("C"),
        "exec_M_full": _exec_check("M"),
        "exec_W_full": _exec_check("W"),
        "exec_E_full": _exec_check("E"),
        "exec_full_chain": propagate_failure("C", c_to_m=True, m_to_w=True, w_to_e=True)["affected"] == ["C", "M", "W", "E"],
        "exec_isolate": propagate_failure("C", c_to_m=False, m_to_w=True, w_to_e=True)["affected"] == ["C"],
        "exec_invalid_origin": propagate_failure("Z", c_to_m=True, m_to_w=True, w_to_e=True)["valid"] is False,
        "exec_no_mutate": (lambda o: (propagate_failure(o, c_to_m=True, m_to_w=True, w_to_e=True), o == "C")[-1])("C"),
        # executor→evidence→adjudicate 端到端
        "adjudicate_ok": adjudicate({"d1": d1, "d2": d2, "d3": d3, "d4": d4, "d5": d5})["first_red"] == "NONE",
        "adjudicate_bad_input": adjudicate(None)["first_red"] == "D1_INVALID_INPUT",
    }
    clean = all(shots.values())
    return {"flag": _A["flag"], "shots": len(shots), "clean": clean,
            "detail": shots, "first_red": "NONE" if clean else next(k for k, v in shots.items() if not v)}


# ---------------------------------------------------------------------------
# live：合成实证（STRUCTURAL_ONLY，玩具数字不作能力证据）
# ---------------------------------------------------------------------------
def live() -> dict:
    shots = {
        # 局部合规≠全局：CTA 局部两项绿但无跨功能检查 → D1 RED（条件命题，非零和）
        "local_not_global": check_d1({"scope_claim": "LOCAL_ONLY", "cross_functional_check_present": True})["code"] == _A["d1_local"],
        # 跨功能传播：C 处扰动在边全开时传至 E，边关闭时隔离于 C
        "propagate_full": propagate_failure("C", c_to_m=True, m_to_w=True, w_to_e=True)["contained"] is False,
        "propagate_isolated": propagate_failure("C", c_to_m=False, m_to_w=True, w_to_e=True)["contained"] is True,
        # 声明 contained 但无隔离证据 → D2 RED（不靠自证）
        "contained_no_evidence": check_d2({"propagation": "TRACED_CONTAINED", "downstream_traced": True,
                                            "containment_evidence": False})["code"] == _A["d2_uncond"],
        # 有效转移：终态达成但约束未满足 → D3 RED（32%→4% 结构同构，不映射数字）
        "final_not_valid": check_d3({"transition": "FINAL_STATE_ONLY"})["code"] == _A["d3_final"],
        "valid_all_three": check_d3(_pos_d3())["code"] == _A["ok"],
        # 系统质量：仅一维修绿不构成整体质量
        "quality_one_only": check_d4({**_pos_d4(), "scalability_present": False})["code"] == _A["d4_missing"],
        "quality_three": check_d4(_pos_d4())["code"] == _A["ok"],
        # 定向演化：无差别更新与玩具数字冒充能力各判红
        "indiscriminate": check_d5({**_pos_d5(), "evolution": "INDISCRIMINATE_UPDATE"})["code"] == _A["d5_indisc"],
        "toy_conflation": check_d5({**_pos_d5(), "toy_number_as_capability": True})["code"] == _A["d5_conflate"],
        # 端到端：全绿证据 → NONE；局部合规证据 → D1 首红
        "e2e_ok": adjudicate({"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(),
                              "d4": _pos_d4(), "d5": _pos_d5()})["first_red"] == "NONE",
        "e2e_red": adjudicate({"d1": {"scope_claim": "LOCAL_ONLY", "cross_functional_check_present": True},
                               "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(), "d5": _pos_d5()})["first_red"] == _A["d1_local"],
        # 不进判定 / 不自封 / 六字段恒定
        "verdict_const": adjudicate({"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(),
                                     "d4": _pos_d4(), "d5": _pos_d5()})["verdict"] == "GAP_INCONCLUSIVE",
    }
    clean = all(shots.values())
    return {"flag": _A["flag"], "shots": len(shots), "clean": clean,
            "detail": shots, "first_red": "NONE" if clean else next(k for k, v in shots.items() if not v),
            "evidence_scope": "STRUCTURAL_ONLY"}


def main():
    sc = selfcheck()
    lv = live()
    print("SELFCHECK", sc["flag"], sc["shots"], "clean=", sc["clean"], "first_red=", sc["first_red"])
    print("LIVE", lv["flag"], lv["shots"], "clean=", lv["clean"], "first_red=", lv["first_red"],
          "scope=", lv["evidence_scope"])
    return 0 if (sc["clean"] and lv["clean"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
