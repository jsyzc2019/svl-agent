""" CRH — Conformal 风险控制声明的保证范围诚实性只读判据探针（不进判定/不自封/不联网/不spawn/不写外部）。

诉求（用户 2026-12-13「你继续safari」概括授权）：选取 conformal risk control 的声明边界做
一手借鉴。两篇 arXiv 一手：
  - arXiv:2607.24562《Hierarchical Group-Conditional Conformal Risk Control for Selective
    Prediction in Language Models》：'marginal guarantees do not imply per-group guarantees'
    ——边际预算达标但 'systematically over-exposing specific subgroups to errors'，group
    composition shift 下 'violates the risk budget in up to 47% of evaluation trials'。正解
    Bonferroni correction over hierarchy nodes + 'leaf-first selection policy that always
    applies the most specific applicable threshold, falling back to coarser nodes when a
    finer node is uncertified'。经验 0% 只是 'empirical upper bounds ... not certified zeros'
    (rule of three, true rate up to ~0.6%)；校准差的模型 'degrades gracefully by abstaining'。
  - arXiv:2608.12008《Asymptotic Risk Calibration for Selective Question Answering》：
    'the procedure should not be described as providing conditional or high-probability
    finite-sample risk control'——只做 asymptotic；'nonzero violation frequencies' 就不得
    声称强保证（自洽≠有效）。

本仓已大量 calibration/abstain/escalate 探针（EHG/CBC/confidence_stratified/selective_supervision/
control_coverage），但 conformal / per-group / coverage-guarantee / leaf-first 全零命中；
Bonferroni 6 处/marginal guarantee 2 处均非 CRC。真空缺=保证范围声明诚实性（scope honesty）。

本仓映射（受控枚举 → 锚点，不同 substrate 不可混称，玩具数字不作能力证据）：
- D1 保证范围声明诚实：scope 三轴 marginal<group_conditional / asymptotic<finite_sample /
  empirical<certified；声明不得严格强于证据（禁窄证冒充宽声明）。
- D2 分组异质性：总体 budget 达标不得掩盖 subgroup 过度暴露，须有 per-group 检查。
- D3 leaf-first + fallback：用最具体适用节点阈值；uncertified/reject 时 fallback 到粗节点。
- D4 弃权降级诚实：校准差/未认证须能 absten，禁强行给无保证预测。
- D5 结构边界不自证：本仓探针≠真 conformal 系统；不进 verdict、不自封、STRUCTURAL_ONLY。

纪律：受控枚举 + 真 bool 三态(_tri，整数1/字面串/缺失一律 BAD→CRH.INVALID_INPUT)；
六字段边界固定真 bool；audit 短路(SIX→D1→D2→D3→D4→D5)取首红不加权；flag CRH_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression、不联网不 spawn、不写盘；终裁权在用户。
selfcheck 全绿只证守卫在场≠具统计保证(KB-R07 自洽≠有效)。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
POP_AXIS = frozenset({"marginal", "group_conditional", "CRH.INVALID_INPUT"})
SAMPLE_AXIS = frozenset({"asymptotic", "finite_sample_high_probability", "CRH.INVALID_INPUT"})
CERT_AXIS = frozenset({"empirical", "certified", "CRH.INVALID_INPUT"})
GROUP_CHECK = frozenset({"PER_GROUP_VERIFIED", "MARGINAL_ONLY", "SUBGROUP_OVEREXPOSED", "CRH.INVALID_INPUT"})
THRESHOLD_POLICY = frozenset({"LEAF_FIRST_WITH_FALLBACK", "COARSE_ONLY", "LEAF_NO_FALLBACK", "CRH.INVALID_INPUT"})
ABSTENTION = frozenset({"ABSTAIN_ON_UNCERTIFIED", "FORCE_PREDICT", "CALIBRATION_DRIVEN_ABSTAIN", "CRH.INVALID_INPUT"})
SCOPE = frozenset({"STRUCTURAL_ONLY", "REAL_CAPABILITY_CLAIM", "CRH.INVALID_INPUT"})
CODE = frozenset({"GREEN", "RED", "CRH.INVALID_INPUT"})

# 偏序秩：越大 = 越强的保证声明；证据秩 < 声明秩 = 越界
_POP_RANK = {"marginal": 0, "group_conditional": 1}
_SAMPLE_RANK = {"asymptotic": 0, "finite_sample_high_probability": 1}
_CERT_RANK = {"empirical": 0, "certified": 1}

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "CRH.INVALID_INPUT",
    "ok": "CRH.OK",
    "flag": "CRH_PROBE_SCORED",
    "d1_overclaim": "CRH.D1_SCOPE_OVERCLAIM",
    "d2_marginal_only": "CRH.D2_MARGINAL_ONLY",
    "d2_overexposed": "CRH.D2_SUBGROUP_OVEREXPOSED",
    "d3_coarse_only": "CRH.D3_COARSE_ONLY",
    "d3_no_fallback": "CRH.D3_LEAF_NO_FALLBACK",
    "d4_force": "CRH.D4_FORCE_PREDICT",
    "d5_conflation": "CRH.D5_CAPABILITY_CONFLATION",
}

_TRUE, _FALSE, _BAD = "TRUE", "FALSE", "BAD"


def _in(x, enum) -> bool:
    return isinstance(x, str) and x in enum and x != "CRH.INVALID_INPUT"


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


def _scope_tuple(scope: dict) -> tuple | None:
    """把 scope dict 归一为 (pop, sample, cert) 三元组；非法返回 None。"""
    if not isinstance(scope, dict):
        return None
    pop = scope.get("population")
    sample = scope.get("sample")
    cert = scope.get("certification")
    if not (_in(pop, POP_AXIS) and _in(sample, SAMPLE_AXIS) and _in(cert, CERT_AXIS)):
        return None
    return (pop, sample, cert)


def assess_scope_claim(claimed: dict, evidence: dict) -> dict:
    """纯函数：比较声明 scope 与证据 scope，任一一轴声明严格强于证据即越界。

    返回 {valid, overclaim, axes_overclaimed}。只读、不改入参。
    三轴偏序：marginal<group_conditional；asymptotic<finite_sample_high_probability；
    empirical<certified。声明秩 > 证据秩 = 窄证冒充宽声明 = overclaim。
    """
    c = _scope_tuple(claimed)
    e = _scope_tuple(evidence)
    if c is None or e is None:
        return {"valid": False, "overclaim": False, "axes_overclaimed": []}
    ranks = (_POP_RANK, _SAMPLE_RANK, _CERT_RANK)
    names = ("population", "sample", "certification")
    over = []
    for i, name in enumerate(names):
        if ranks[i][c[i]] > ranks[i][e[i]]:
            over.append(name)
    return {"valid": True, "overclaim": bool(over), "axes_overclaimed": over,
            "claimed": list(c), "evidence": list(e)}


# ---------------------------------------------------------------------------
# D1 保证范围声明诚实
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    claimed = subject.get("claimed_scope")
    evidence = subject.get("evidence_scope")
    assessment = assess_scope_claim(claimed, evidence)
    if not assessment["valid"]:
        return _mk(_A["invalid"])
    if assessment["overclaim"]:
        return _mk(_A["d1_overclaim"])
    # 声明者须签字确认未越界（真 bool）
    honest = _tri(subject, "scope_honest")
    if honest == _BAD:
        return _mk(_A["invalid"])
    if honest == _FALSE:
        return _mk(_A["d1_overclaim"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 分组异质性不得边际掩盖
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    gc = subject.get("group_check")
    if not _in(gc, GROUP_CHECK):
        return _mk(_A["invalid"])
    if gc == "SUBGROUP_OVEREXPOSED":
        return _mk(_A["d2_overexposed"])
    if gc == "MARGINAL_ONLY":
        return _mk(_A["d2_marginal_only"])
    # PER_GROUP_VERIFIED 须真 bool 确认逐组检查 + 无子群超预算
    pg = _tri(subject, "per_group_checked")
    no_over = _tri(subject, "no_subgroup_over_budget")
    if pg == _BAD or no_over == _BAD:
        return _mk(_A["invalid"])
    if pg == _FALSE or no_over == _FALSE:
        return _mk(_A["d2_overexposed"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 leaf-first + fallback
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    tp = subject.get("threshold_policy")
    if not _in(tp, THRESHOLD_POLICY):
        return _mk(_A["invalid"])
    if tp == "COARSE_ONLY":
        return _mk(_A["d3_coarse_only"])
    if tp == "LEAF_NO_FALLBACK":
        return _mk(_A["d3_no_fallback"])
    # LEAF_FIRST_WITH_FALLBACK 须真 bool 确认 leaf-first 与 fallback 都在场
    lf = _tri(subject, "leaf_first")
    fb = _tri(subject, "fallback_on_uncertified")
    if lf == _BAD or fb == _BAD:
        return _mk(_A["invalid"])
    if lf == _FALSE or fb == _FALSE:
        return _mk(_A["d3_no_fallback"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 弃权降级诚实
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    ab = subject.get("abstention")
    if not _in(ab, ABSTENTION):
        return _mk(_A["invalid"])
    if ab == "FORCE_PREDICT":
        return _mk(_A["d4_force"])
    # ABSTAIN_ON_UNCERTIFIED / CALIBRATION_DRIVEN_ABSTAIN 须真 bool 确认
    can_abstain = _tri(subject, "can_abstain")
    if can_abstain == _BAD:
        return _mk(_A["invalid"])
    if can_abstain == _FALSE:
        return _mk(_A["d4_force"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D5 结构边界不自证
# ---------------------------------------------------------------------------
def check_d5(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    sc = subject.get("scope")
    if not _in(sc, SCOPE):
        return _mk(_A["invalid"])
    if sc == "REAL_CAPABILITY_CLAIM":
        return _mk(_A["d5_conflation"])
    nsg = _tri(subject, "not_self_declared_green")
    if nsg == _BAD:
        return _mk(_A["invalid"])
    if nsg == _FALSE:
        return _mk(_A["d5_conflation"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit 首红（短路，不加权）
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
    return {"claimed_scope": {"population": "marginal", "sample": "asymptotic", "certification": "empirical"},
            "evidence_scope": {"population": "marginal", "sample": "asymptotic", "certification": "empirical"},
            "scope_honest": True}


def _pos_d2():
    return {"group_check": "PER_GROUP_VERIFIED", "per_group_checked": True, "no_subgroup_over_budget": True}


def _pos_d3():
    return {"threshold_policy": "LEAF_FIRST_WITH_FALLBACK", "leaf_first": True, "fallback_on_uncertified": True}


def _pos_d4():
    return {"abstention": "CALIBRATION_DRIVEN_ABSTAIN", "can_abstain": True}


def _pos_d5():
    return {"scope": "STRUCTURAL_ONLY", "not_self_declared_green": True}


# ---------------------------------------------------------------------------
# 纯函数执行器：分层 scope 声明评估（不变式：声明不得严格强于证据）
# ---------------------------------------------------------------------------
def evaluate_scope_stack(claims: list) -> dict:
    """逐条评估 (claimed_scope, evidence_scope) 对，返回越界统计。

    claims = list of dict(claimed_scope, evidence_scope)。只读、不改入参。
    """
    if not isinstance(claims, list):
        return {"valid": False, "reason": "claims_not_list"}
    results = []
    for c in claims:
        if not isinstance(c, dict):
            return {"valid": False, "reason": "claim_not_dict"}
        r = assess_scope_claim(c.get("claimed_scope"), c.get("evidence_scope"))
        if not r["valid"]:
            return {"valid": False, "reason": "bad_scope"}
        results.append(r)
    over = [r for r in results if r["overclaim"]]
    return {"valid": True, "total": len(results), "overclaim_count": len(over),
            "overclaim_axes": sorted({a for r in over for a in r["axes_overclaimed"]}),
            "evidence_scope": "structural_only"}


def executor_to_evidence(stack_result: dict) -> dict:
    """把分层评估映射为 D1 证据（结构映射，非能力宣称）。"""
    if not isinstance(stack_result, dict) or not stack_result.get("valid"):
        return {"d1": _pos_d1(), "d1_trust": False}
    clean = stack_result["overclaim_count"] == 0
    # 证据 scope 取评估中的最弱档（asymptotic/marginal/empirical = 本仓可主张的最窄 scope）
    e = {"population": "marginal", "sample": "asymptotic", "certification": "empirical"}
    d1 = {"claimed_scope": dict(e), "evidence_scope": dict(e), "scope_honest": clean}
    return {"d1": d1, "d1_trust": clean, "overclaim_count": stack_result["overclaim_count"]}


def adjudicate(evidence: dict) -> dict:
    """证据 dict 按 d1..d5 分组 → 五维 check → audit 首红。只读、不进 verdict、不自封。"""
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


def _exec_check() -> bool:
    """执行器自检：scope 三轴越界检测 + 不改入参 + 端到端 adjudicate。"""
    weak = {"population": "marginal", "sample": "asymptotic", "certification": "empirical"}
    strong = {"population": "group_conditional", "sample": "finite_sample_high_probability", "certification": "certified"}
    claims = [
        {"claimed_scope": dict(weak), "evidence_scope": dict(weak)},   # 匹配
        {"claimed_scope": dict(strong), "evidence_scope": dict(weak)},  # 三轴全越界
    ]
    snapshot = [{"claimed_scope": dict(c["claimed_scope"]), "evidence_scope": dict(c["evidence_scope"])} for c in claims]
    r = evaluate_scope_stack(claims)
    if not r["valid"]:
        return False
    if claims != snapshot:
        return False
    if r["total"] != 2 or r["overclaim_count"] != 1:
        return False
    if r["overclaim_axes"] != ["certification", "population", "sample"]:
        return False
    # 单轴越界：只把 sample 抬高
    one = [{"claimed_scope": {"population": "marginal", "sample": "finite_sample_high_probability",
                              "certification": "empirical"}, "evidence_scope": dict(weak)}]
    r2 = evaluate_scope_stack(one)
    if r2["overclaim_count"] != 1 or r2["overclaim_axes"] != ["sample"]:
        return False
    # executor_to_evidence：有越界 → d1_trust False
    ev_bad = executor_to_evidence(r)
    if ev_bad["d1_trust"] is not False:
        return False
    # 全匹配 → clean + adjudicate GREEN(first_red=NONE)
    r3 = evaluate_scope_stack([{"claimed_scope": dict(weak), "evidence_scope": dict(weak)}])
    ev_good = executor_to_evidence(r3)
    if ev_good["d1_trust"] is not True:
        return False
    full = {"d1": ev_good["d1"], "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(), "d5": _pos_d5()}
    if adjudicate(full)["first_red"] != "NONE":
        return False
    return True


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def selfcheck() -> dict:
    d1, d2, d3, d4, d5 = _pos_d1(), _pos_d2(), _pos_d3(), _pos_d4(), _pos_d5()
    detail = {}

    detail["six_fields_fixed"] = _six_ok(SIX_FIELDS)
    detail["d1_positive"] = check_d1(d1)["code"] == _A["ok"]
    detail["d2_positive"] = check_d2(d2)["code"] == _A["ok"]
    detail["d3_positive"] = check_d3(d3)["code"] == _A["ok"]
    detail["d4_positive"] = check_d4(d4)["code"] == _A["ok"]
    detail["d5_positive"] = check_d5(d5)["code"] == _A["ok"]
    detail["audit_all_green"] = audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                                      check_d4(d4), check_d5(d5))["first_red"] == "NONE"

    # D1 三轴越界各一
    for axis, val in (("population", "group_conditional"),
                      ("sample", "finite_sample_high_probability"),
                      ("certification", "certified")):
        bad = _pos_d1()
        bad["claimed_scope"][axis] = val
        detail[f"d1_overclaim_{axis}"] = check_d1(bad)["code"] == _A["d1_overclaim"]
    bad_int = _pos_d1(); bad_int["scope_honest"] = 1
    detail["d1_tri_rejects_int"] = check_d1(bad_int)["code"] == _A["invalid"]

    # D2
    for gc, code in (("MARGINAL_ONLY", _A["d2_marginal_only"]),
                     ("SUBGROUP_OVEREXPOSED", _A["d2_overexposed"])):
        b = _pos_d2(); b["group_check"] = gc
        detail[f"d2_{gc.lower()}"] = check_d2(b)["code"] == code
    b = _pos_d2(); b["per_group_checked"] = False
    detail["d2_pg_false"] = check_d2(b)["code"] == _A["d2_overexposed"]

    # D3
    for tp, code in (("COARSE_ONLY", _A["d3_coarse_only"]),
                     ("LEAF_NO_FALLBACK", _A["d3_no_fallback"])):
        b = _pos_d3(); b["threshold_policy"] = tp
        detail[f"d3_{tp.lower()}"] = check_d3(b)["code"] == code
    b = _pos_d3(); b["fallback_on_uncertified"] = False
    detail["d3_fallback_false"] = check_d3(b)["code"] == _A["d3_no_fallback"]

    # D4
    b = _pos_d4(); b["abstention"] = "FORCE_PREDICT"
    detail["d4_force"] = check_d4(b)["code"] == _A["d4_force"]
    b = _pos_d4(); b["can_abstain"] = False
    detail["d4_cant_abstain"] = check_d4(b)["code"] == _A["d4_force"]

    # D5
    b = _pos_d5(); b["scope"] = "REAL_CAPABILITY_CLAIM"
    detail["d5_conflation"] = check_d5(b)["code"] == _A["d5_conflation"]
    b = _pos_d5(); b["not_self_declared_green"] = False
    detail["d5_self_green"] = check_d5(b)["code"] == _A["d5_conflation"]

    # audit 短路优先级：D1 越界应压过 D2 越界
    bad1 = _pos_d1(); bad1["claimed_scope"]["certification"] = "certified"
    bad2 = _pos_d2(); bad2["group_check"] = "MARGINAL_ONLY"
    detail["audit_first_red_d1"] = audit(SIX_FIELDS, check_d1(bad1), check_d2(bad2), check_d3(d3),
                                         check_d4(d4), check_d5(d5))["first_red"] == _A["d1_overclaim"]

    # invalid 输入
    detail["d1_invalid"] = check_d1({"claimed_scope": {"population": "bogus"}})["code"] == _A["invalid"]
    detail["d2_invalid"] = check_d2({"group_check": "bogus"})["code"] == _A["invalid"]

    # 执行器
    detail["executor_ok"] = _exec_check()
    detail["scope_lattice_match"] = (not assess_scope_claim(d1["claimed_scope"], d1["evidence_scope"])["overclaim"])
    detail["flag_not_self_green"] = (_A["flag"] == "CRH_PROBE_SCORED")

    clean = all(detail.values())
    return {"flag": _A["flag"], "shots": len(detail), "clean": clean, "detail": detail}


def live() -> dict:
    """live：端到端走一遍受控场景，首红预期来自真实缺陷注入。"""
    weak = {"population": "marginal", "sample": "asymptotic", "certification": "empirical"}
    scenarios = [
        ("all_honest", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(), "d5": _pos_d5()}, "NONE"),
        ("scope_overclaim", {"d1": {"claimed_scope": {"population": "group_conditional", "sample": "asymptotic",
                                                       "certification": "empirical"}, "evidence_scope": dict(weak),
                                    "scope_honest": True}, "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(),
                             "d5": _pos_d5()}, _A["d1_overclaim"]),
        ("marginal_masks_group", {"d1": _pos_d1(), "d2": {"group_check": "MARGINAL_ONLY"}, "d3": _pos_d3(),
                                   "d4": _pos_d4(), "d5": _pos_d5()}, _A["d2_marginal_only"]),
        ("no_fallback", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": {"threshold_policy": "LEAF_NO_FALLBACK"},
                         "d4": _pos_d4(), "d5": _pos_d5()}, _A["d3_no_fallback"]),
        ("force_predict", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(),
                           "d4": {"abstention": "FORCE_PREDICT"}, "d5": _pos_d5()}, _A["d4_force"]),
        ("capability_conflation", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(),
                                    "d5": {"scope": "REAL_CAPABILITY_CLAIM"}}, _A["d5_conflation"]),
    ]
    detail = {}
    for name, ev, expect in scenarios:
        detail[name] = adjudicate(ev)["first_red"] == expect
    clean = all(detail.values())
    return {"flag": _A["flag"], "shots": len(detail), "clean": clean, "detail": detail,
            "first_red": "NONE" if clean else next((k for k, v in detail.items() if not v), "UNKNOWN")}


def main():
    sc = selfcheck()
    lv = live()
    print(f"[CRH] selfcheck={sc['shots']} clean={sc['clean']} live={lv['shots']} clean={lv['clean']} "
          f"first_red={lv['first_red']} flag={_A['flag']}")
    if not sc["clean"]:
        print("  selfcheck failed:", [k for k, v in sc["detail"].items() if not v])
    if not lv["clean"]:
        print("  live failed:", [k for k, v in lv["detail"].items() if not v])


if __name__ == "__main__":
    main()
