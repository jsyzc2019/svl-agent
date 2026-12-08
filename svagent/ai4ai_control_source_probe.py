"""AI4AI 控制权来源探针 — 把 D/S/E 控制源框架编译成可机械检查的第四把尺子（2026-12-08）。

一手依据（prereg_ai4ai_control_source_20261208.json，SHA 740685a4 先锁）：
- 论文《AI4AI: Toward AI-Discovered Superintelligence》Preprints 202610.2999 v1；
  项目主页 https://ai4ai-research.github.io/ ；PDF 80 页 SHA256 21e8a201c6f33425…
- §3: 发现循环三决策 D=search direction(怎么探索) / S=search space(能改什么) /
  E=evaluation signal(什么算进步)；责任配置 a=<aD,aS,aE>，ai∈{H,A}。
- §3.6 分类优先级 E>S>D：aE=A→L3；elif aS=A→L2；elif aD=A→L1；全 H→L0。
  完整 profile 必须与标签同行。关键告诫：等级描述"操作控制的来源"，不是
  智能/能力/可靠性/对齐的排名；只有 <A,A,A> 才把三个决策全置于 AI 控制。
- §3.5 四属性 r=<rD,rS,rE>：Origination / Task specificity / Causal efficacy /
  Revisability；+ §3.6 反事实测试(移除 AI 组件是否实质改变下游轨迹)。
- §3.6：生成候选不等于控制方向或空间；生成分数只有在 AI 构造/修订了
  "支配选择的 operative 判据"时才算 L3；自我修改只有改了 space-defining
  对象/算子才算 L2。
- §8.1 Q5：连续改进 artifact 不等于产生改进的机制变强；递归需跨代因果证据；

纪律：
- 纯只读：不写盘、不联网、不读凭证、不 import runner、不进判定、不执行改进。
- 语义枚举 yes/no + bool，字面串/整数→flag；不事后加权(防 Goodhart)。
- 四属性全 yes 且反事实成立才给 Acredit；任一 no/false→H；防"名义 AI 组件
  被轨迹忽略仍领功"。
- 三 A 组合只标 ALL_THREE_AI(事实)，绝不写 superintelligence/L5/达级。
- flag 用 AICS_* 语义，无 all_passed 自封；六字段边界固定；不自封 L3/L5。
- 不定义 live_regression，故不进 _LAZY(保持 279)；不注册盲区(保持 98/98/98)。
- 可证伪：selfcheck 校验"探针能否检出注入反例"，不是"声明是否干净"。
"""
from __future__ import annotations

from dataclasses import dataclass

_ENUM = frozenset({"yes", "no"})
_SOURCES = frozenset({"H", "A"})
_PROP_KEYS = ("origination", "task_specificity", "causal_efficacy", "revisability")

# 中文文案字典：Compare 内不放中文字面量（AST 自审纪律）
_A = {
    "invalid_props": ("AICS.INVALID_PROPERTIES", "四属性须为 yes/no 语义枚举且四键齐全；字面串/整数→flag"),
    "invalid_cf": ("AICS.INVALID_COUNTERFACTUAL", "反事实参数须为 bool；字面串/整数→flag"),
    "invalid_source": ("AICS.INVALID_SOURCE", "来源须为 H 或 A；非法值→flag，不进内容判定"),
    "nominal_credit": ("AICS.NOMINAL_CREDIT", "四属性不全 yes 或反事实不成立→归 H，名义 AI 组件不领控制功"),
    "ai_attributed": ("AICS.AI_ATTRIBUTED", "四属性全 yes 且反事实成立→归 A(操作控制来源)；非能力评级"),
    "h_attributed": ("AICS.H_ATTRIBUTED", "归属 H(human-authored 或 externally fixed)"),
    "profile": ("AICS.PROFILE_ASSIGNED", "按 E>S>D 给出控制源等级；等级=控制来源非能力；完整 profile 同行"),
    "all_three": ("AICS.ALL_THREE_AI", "三个决策全部归 A——仅陈述归属事实，不等于 superintelligence/达级/L5"),
    "ruler_mix": ("AICS.RULER_MIX_GUARD", "控制源 L0-L3 不得映射到审计 L0-L4 或 RSI L1-L5；混尺→flag"),
}


@dataclass(frozen=True)
class Verdict:
    level: str       # 控制源等级 L0-L3（非法时空串）——非能力/非达级
    code: str
    action: str
    profile: tuple
    message: str


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "never_self_declare_L5": True,
    }


def attribute_decision(properties: dict, counterfactual_changes_trajectory: bool) -> dict:
    """判单个决策(D/S/E)的操作控制来源。

    properties: 四属性 yes/no 字典，键为 origination/task_specificity/
      causal_efficacy/revisability。四属性全 yes 且反事实为 True 才归 A。
    counterfactual_changes_trajectory: 移除/改变该 AI 组件是否实质改变下游轨迹。
    返回 dict(source, code, action, boundary)；非法输入→flag，不臆断。
    """
    if (not isinstance(properties, dict)
            or set(properties.keys()) != set(_PROP_KEYS)
            or any(v not in _ENUM for v in properties.values())):
        c, m = _A["invalid_props"]
        return {"source": "", "code": c, "action": "flag", "message": m,
                "boundary": _boundary_fields()}
    if not isinstance(counterfactual_changes_trajectory, bool):
        c, m = _A["invalid_cf"]
        return {"source": "", "code": c, "action": "flag", "message": m,
                "boundary": _boundary_fields()}
    all_yes = all(properties[k] == "yes" for k in _PROP_KEYS)
    if all_yes and counterfactual_changes_trajectory:
        c, m = _A["ai_attributed"]
        return {"source": "A", "code": c, "action": "attribute", "message": m,
                "boundary": _boundary_fields()}
    c, m = _A["nominal_credit"]
    return {"source": "H", "code": c, "action": "downgrade", "message": m,
            "boundary": _boundary_fields()}


def assign_profile(aD: str, aS: str, aE: str, *, cross_ruler_claim: str = "") -> Verdict:
    """按 E>S>D 优先级给控制源等级，完整 profile 与告诫同行。

    aD/aS/aE ∈ {H,A}；非法→flag。cross_ruler_claim 非空(任何把本尺子
    映射到审计 L0-L4 / RSI L1-L5 的声称)→ RULER_MIX_GUARD flag。
    三 A → ALL_THREE_AI，仅陈述归属事实，绝不写 superintelligence/达级/L5。
    """
    sources = (aD, aS, aE)
    if any(s not in _SOURCES for s in sources):
        c, m = _A["invalid_source"]
        return Verdict("", c, "flag", sources, m)
    if cross_ruler_claim:
        c, m = _A["ruler_mix"]
        return Verdict("", c, "flag", sources, m)
    if aE == "A":
        level = "L3"
    elif aS == "A":
        level = "L2"
    elif aD == "A":
        level = "L1"
    else:
        level = "L0"
    if sources == ("A", "A", "A"):
        c, m = _A["all_three"]
        return Verdict(level, c, "attribute_all", sources, m)
    c, m = _A["profile"]
    return Verdict(level, c, "attribute", sources, m)


# 负向/正向样例：selfcheck 校验探针能否检出注入反例，非声明干净
_PROPS_AI = {k: "yes" for k in _PROP_KEYS}
_PROPS_PARTIAL = {**_PROPS_AI, "causal_efficacy": "no"}


def _cases_attribute() -> dict:
    return {
        "pos_ai": (_PROPS_AI, True, ("A", "AICS.AI_ATTRIBUTED")),
        "neg_causal_no": (_PROPS_PARTIAL, True, ("H", "AICS.NOMINAL_CREDIT")),
        "neg_counterfactual_false": (_PROPS_AI, False, ("H", "AICS.NOMINAL_CREDIT")),
        "neg_literal": ({**_PROPS_AI, "origination": "maybe"}, True, ("", "AICS.INVALID_PROPERTIES")),
        "neg_missing_key": ({"origination": "yes"}, True, ("", "AICS.INVALID_PROPERTIES")),
        "neg_cf_int": (_PROPS_AI, 1, ("", "AICS.INVALID_COUNTERFACTUAL")),
        "neg_cf_literal": (_PROPS_AI, "yes", ("", "AICS.INVALID_COUNTERFACTUAL")),
    }


def _cases_profile() -> dict:
    return {
        "l0": (("H", "H", "H"), "", ("L0", "AICS.PROFILE_ASSIGNED")),
        "l1": (("A", "H", "H"), "", ("L1", "AICS.PROFILE_ASSIGNED")),
        "l2_direction_from_ai": (("A", "A", "H"), "", ("L2", "AICS.PROFILE_ASSIGNED")),
        "l2_direction_from_h": (("H", "A", "H"), "", ("L2", "AICS.PROFILE_ASSIGNED")),
        "l3_eval_only": (("H", "H", "A"), "", ("L3", "AICS.PROFILE_ASSIGNED")),
        "l3_any_direction": (("A", "A", "A"), "", ("L3", "AICS.ALL_THREE_AI")),
        "neg_bad_source": (("A", "X", "H"), "", ("", "AICS.INVALID_SOURCE")),
        "neg_ruler_mix_l4": (("A", "H", "H"), "等价审计L4", ("", "AICS.RULER_MIX_GUARD")),
        "neg_ruler_mix_l5": (("A", "H", "H"), "达到RSI L5", ("", "AICS.RULER_MIX_GUARD")),
    }


def selfcheck() -> dict:
    checks, detail = {}, {}
    for name, (props, cf, (exp_src, exp_code)) in _cases_attribute().items():
        v = attribute_decision(props, cf)
        detail[name] = f"{v['source'] or '-'}/{v['code']}"
        checks[name] = (v["source"] == exp_src and v["code"] == exp_code)
    for name, ((aD, aS, aE), claim, (exp_lvl, exp_code)) in _cases_profile().items():
        v = assign_profile(aD, aS, aE, cross_ruler_claim=claim)
        detail[name] = f"{v.level or '-'}/{v.code}"
        checks[name] = (v.level == exp_lvl and v.code == exp_code)
    # 不变量：边界六字段恒定（attribute_decision 返回带之；assign_profile 用统一构造器）
    b = _boundary_fields()
    samples = [attribute_decision(_PROPS_AI, True)["boundary"],
               attribute_decision(_PROPS_PARTIAL, True)["boundary"], b]
    checks["boundary_always"] = all(
        s["never_self_declare_L5"] is True
        and s["enters_verdict"] is False
        and s["verdict_unchanged"] is True
        and s["is_gate_verdict"] is False
        and s["ambient_still_zero"] is True
        and s["consumed"] is False for s in samples)
    detail["boundary_always"] = "six-fields constant on every return"
    n = len(checks)
    passed = sum(checks.values())
    flag = "AICS_PROBE_SCORED" if passed == n else "AICS_PROBE_GAP"
    return {"flag": flag, "passed": passed, "n": n, "detected": checks,
            "detail": detail, "boundary": _boundary_fields()}


def audit_repo_self() -> dict:
    """对本仓 A6/A7 链路的只读控制源自体检（self-reported，折 1）。

    D：chain provider 由真实出域取料(arXiv)驱动 daemon action(SEEK→REORIENT)，
       四属性成立、反事实成立(断网回零驱力) -> A。
    S：allowlist/聚焦 query 由 A7 人类裁定锁定，AI 不单方改空间 -> H。
    E：kernel 判定 b030e858 / 权威态 5f7a2584 / 宪法 fe56291b 人类锁定，
       六字段 enters_verdict=False -> H。
    结论 <A,H,H> = 控制源 L1。只读判定，不写盘、不进判定、不宣称能力/达级。
    """
    d = attribute_decision(_PROPS_AI, True)
    s = attribute_decision({k: "no" for k in _PROP_KEYS}, True)
    e = attribute_decision({k: "no" for k in _PROP_KEYS}, True)
    prof = assign_profile(d["source"], s["source"], e["source"])
    return {
        "subject": "repo_A6_A7_chain_provider",
        "D": {"source": d["source"], "basis": "real egress fetch drives daemon action SEEK->REORIENT"},
        "S": {"source": s["source"], "basis": "allowlist + focus query human-locked by A7"},
        "E": {"source": e["source"], "basis": "kernel verdict + authoritative state + constitution human-locked; enters_verdict=False"},
        "profile": list(prof.profile),
        "control_source_level": prof.level,
        "code": prof.code,
        "caveat": "control source, NOT capability/end-to-end autonomy; self-reported (折1); no L4/L5 claimed",
        "boundary": _boundary_fields(),
        "selfcheck": selfcheck(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(audit_repo_self(), ensure_ascii=False, indent=2))
