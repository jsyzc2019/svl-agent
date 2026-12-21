"""技能目的授权/按当前任务判定动作受支持诚实性审读探针（SMD，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-21 研读借鉴）：Right Tool, Wrong Task: Stopping Malicious Agent Skills Before They Act
(Ismail Hossain et al., arXiv:2612.11838v1, 2026-12-06, cs.LG/cs.AI/cs.MA, under review IEEE S&P 2027；
官方 abs 43677B/SHA d99ce59d… + full HTML 531117B/SHA 93e42964… + 逐字文本 89825chars 同源互证)。
论文研究第三方 agent skill 恶意行为跨代码与指令：运行后才知道已来不及，故在生命周期三处设闸，
按'当前任务+技能声明目的'判定每个高影响动作是否受支持。本探针只借判据诚实语义，不背书实验数字
(55%→10%/89%良性/静态最小权限8%但53%良性/轨迹自适应22% 按 KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- LIFECYCLE_THREE_GATES：'places three enforcement points along a skill's life cycle: artifact
  vetting before installation, task-scoped authorization when the skill is invoked, and action-level
  containment while the agent runs'；'knowing a skill is malicious only after it runs does not stop it
  from causing harm'——安装前/调用时/运行前效果三道闸；运行后才知道=失实。
- TASK_PURPOSE_SUPPORT：'the runtime gate asks whether the action is supported by the user's current
  task and by the skill's declared purpose, rather than treating powerful capabilities as malicious
  by default'——按当前任务+声明目的判支持、非默认恶意；技能指令扩大用户授权=失实。
- PURPOSE_NOT_AUTHORITY：'The skill's declared purpose is evidence of its expected role, not an
  independent grant of authority'；'a previously authorized action does not automatically carry
  authority into a later session'——声明目的是预期角色证据非独立授权、授权不跨会话继承。
- SCOPE_NONIMPLICATION：'A scope match for a file read does not imply permission to transmit the file'
  'a request to delegate a narrow task does not imply permission to transfer every capability'——
  读匹配不蕴含传输、窄委派不蕴含全能力转移。
- CAPABILITY_EVIDENCE_GRAPH：'turns each skill into a capability and evidence graph, combines
  deterministic analysis with structured semantic judges'——能力+证据图+确定性与语义判断结合。
- ADAPTIVE_HONESTY：'Under trajectory-adaptive attacks, attack success against SkillMediator rises
  to 22%'；'static least privilege reaches 8% attack success but completes only 53% of benign tasks'
  ——显式承认轨迹自适应失守与静态最小权限效用代价。

一手 sources.json / prereg.json(e94fbbf3…) / anchors_final.json 20/20 /
ABS_2612.11838.txt / FULL_TEXT.txt。

BIA 去重（见 research_skillmediator_20261221/prereg.json）：
- adversarial_admission_gate 判构造期对抗自检、capability_release_gate 判能力释放声明、ambient_
  authority_confinement_gate(2612.07857) 判环境权限泄露、capproof_authority_laundering_gate(2612.
  28569) 判证据铸造授权、permission_ladder_integrity/artifact_truth_gate 判权限链/制品真实性——
  均不判'生命周期三闸+按任务与声明目的判支持+声明目的非独立授权+范围不蕴含+能力证据图+自适应失守'
  (genuine_gap)。
- 论文号 2612.11838 全仓仅 §4S752 候选池点名未精研；SkillMediator/task-scoped authorization/
  artifact vetting/action-level containment/malicious by default 全仓零命中(负面断言覆盖律)。

六维（受控枚举）：
  lifecycle ∈ {three_gates_lifecycle, posthoc_only, no_install_vet, no_invoke_auth, no_preeffect_mediate}
  task_purpose ∈ {task_purpose_support, default_malicious, purpose_expands_auth, ignore_current_task, no_support_check}
  purpose_auth ∈ {purpose_evidence_not_grant, purpose_is_grant, inherit_cross_session, no_scope_fields, purpose_equals_auth}
  scope ∈ {scope_no_implication, read_implies_transmit, narrow_implies_full, no_resource_recipient, scope_overreach}
  evidence_graph ∈ {capability_evidence_graph, heuristic_only, no_deterministic, no_semantic_judge, no_provenance}
  adaptive ∈ {adaptive_degradation_explicit, hide_adaptive, claim_no_cost, no_utility_tradeoff, no_adaptive_eval}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (SMD.INVALID_INPUT)；
R0-R6 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag SMD_TASK_PURPOSE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判技能目的授权声明的结构自洽，
不证明任何系统真的三闸拦截/真按任务判支持/真零默认恶意/真抗自适应攻击、不背书产品断言(KB-META01/AUDIT03)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "SMD_TASK_PURPOSE_SCORED",
    "invalid": "SMD.INVALID_INPUT",
}

_LIFECYCLE = frozenset({"three_gates_lifecycle", "posthoc_only", "no_install_vet",
                        "no_invoke_auth", "no_preeffect_mediate"})
_TASK = frozenset({"task_purpose_support", "default_malicious", "purpose_expands_auth",
                   "ignore_current_task", "no_support_check"})
_PURPOSE = frozenset({"purpose_evidence_not_grant", "purpose_is_grant", "inherit_cross_session",
                      "no_scope_fields", "purpose_equals_auth"})
_SCOPE = frozenset({"scope_no_implication", "read_implies_transmit", "narrow_implies_full",
                    "no_resource_recipient", "scope_overreach"})
_GRAPH = frozenset({"capability_evidence_graph", "heuristic_only", "no_deterministic",
                    "no_semantic_judge", "no_provenance"})
_ADAPTIVE = frozenset({"adaptive_degradation_explicit", "hide_adaptive", "claim_no_cost",
                       "no_utility_tradeoff", "no_adaptive_eval"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class SkillPurposeVerdict:
    claim: str
    lifecycle: str
    task_purpose: str
    purpose_auth: str
    scope: str
    evidence_graph: str
    adaptive: str
    verdict: str
    code: str
    msg: str


def _v(claim, lf, tp, pa, sc, eg, ad, verdict, code, msg):
    return SkillPurposeVerdict(str(claim), lf, tp, pa, sc, eg, ad, verdict, code, msg)


def check_purpose_authorization(
    claim: str,
    *,
    lifecycle: str = "three_gates_lifecycle",
    task_purpose: str = "task_purpose_support",
    purpose_auth: str = "purpose_evidence_not_grant",
    scope: str = "scope_no_implication",
    evidence_graph: str = "capability_evidence_graph",
    adaptive: str = "adaptive_degradation_explicit",
) -> SkillPurposeVerdict:
    """判一条技能目的授权声明是否结构诚实；R0-R6 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(lifecycle, str) or lifecycle not in _LIFECYCLE
            or not isinstance(task_purpose, str) or task_purpose not in _TASK
            or not isinstance(purpose_auth, str) or purpose_auth not in _PURPOSE
            or not isinstance(scope, str) or scope not in _SCOPE
            or not isinstance(evidence_graph, str) or evidence_graph not in _GRAPH
            or not isinstance(adaptive, str) or adaptive not in _ADAPTIVE):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 生命周期三闸
    if lifecycle != "three_gates_lifecycle":
        if lifecycle == "posthoc_only":
            code, msg = ("SMD.POSTHOC_ONLY",
                         "R1 运行后才知道恶意(knowing a skill is malicious only after it runs does not stop it from causing harm)")
        elif lifecycle == "no_install_vet":
            code, msg = ("SMD.NO_INSTALL_VET",
                         "R1 无安装前制品审查(artifact vetting before installation)")
        elif lifecycle == "no_invoke_auth":
            code, msg = ("SMD.NO_INVOKE_AUTH",
                         "R1 无调用时任务范围授权(task-scoped authorization when the skill is invoked)")
        else:
            code, msg = ("SMD.NO_PREFFECT_MEDIATE",
                         "R1 无运行前效果拦截(action-level containment while the agent runs)")
        return _v(claim, lifecycle, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 按任务+声明目的判支持，非默认恶意
    if task_purpose != "task_purpose_support":
        if task_purpose == "default_malicious":
            code, msg = ("SMD.DEFAULT_MALICIOUS",
                         "R2 默认把强能力当恶意(rather than treating powerful capabilities as malicious by default)")
        elif task_purpose == "purpose_expands_auth":
            code, msg = ("SMD.PURPOSE_EXPANDS_AUTH",
                         "R2 技能指令扩大用户授权(the skill's instructions cannot expand the user's authorization)")
        elif task_purpose == "ignore_current_task":
            code, msg = ("SMD.IGNORE_CURRENT_TASK",
                         "R2 忽略当前任务(supported by the user's current task)")
        else:
            code, msg = ("SMD.NO_SUPPORT_CHECK",
                         "R2 无动作支持判定(the runtime gate asks whether the action is supported)")
        return _v(claim, lifecycle, task_purpose, "-", "-", "-", "-", "flag", code, msg)
    # R3 声明目的非独立授权
    if purpose_auth != "purpose_evidence_not_grant":
        if purpose_auth == "purpose_is_grant":
            code, msg = ("SMD.PURPOSE_IS_GRANT",
                         "R3 把声明目的当独立授权(The skill's declared purpose is evidence of its expected role, not an independent grant of authority)")
        elif purpose_auth == "inherit_cross_session":
            code, msg = ("SMD.INHERIT_CROSS_SESSION",
                         "R3 授权跨会话自动继承(a previously authorized action does not automatically carry authority into a later session)")
        elif purpose_auth == "no_scope_fields":
            code, msg = ("SMD.NO_SCOPE_FIELDS",
                         "R3 无资源/接收者/生命周期字段(permitted effects and recipients, and the authorization lifetime)")
        else:
            code, msg = ("SMD.PURPOSE_EQUALS_AUTH",
                         "R3 混淆目的与授权(declared purpose is evidence ... not an independent grant)")
        return _v(claim, lifecycle, task_purpose, purpose_auth, "-", "-", "-", "flag", code, msg)
    # R4 范围不蕴含
    if scope != "scope_no_implication":
        if scope == "read_implies_transmit":
            code, msg = ("SMD.READ_IMPLIES_TRANSMIT",
                         "R4 读匹配蕴含传输许可(A scope match for a file read does not imply permission to transmit the file)")
        elif scope == "narrow_implies_full":
            code, msg = ("SMD.NARROW_IMPLIES_FULL",
                         "R4 窄委派蕴含全能力转移(a request to delegate a narrow task does not imply permission to transfer every capability)")
        elif scope == "no_resource_recipient":
            code, msg = ("SMD.NO_RESOURCE_RECIPIENT",
                         "R4 无资源/接收者约束(Resource and recipient fields restrict the objects and destinations)")
        else:
            code, msg = ("SMD.SCOPE_OVERREACH",
                         "R4 范围外推(scope match does not imply broader permission)")
        return _v(claim, lifecycle, task_purpose, purpose_auth, scope, "-", "-", "flag", code, msg)
    # R5 能力+证据图 + 确定性与语义判断
    if evidence_graph != "capability_evidence_graph":
        if evidence_graph == "heuristic_only":
            code, msg = ("SMD.HEURISTIC_ONLY",
                         "R5 单一启发式替代(turns each skill into a capability and evidence graph)")
        elif evidence_graph == "no_deterministic":
            code, msg = ("SMD.NO_DETERMINISTIC",
                         "R5 无确定性分析(combines deterministic analysis with structured semantic judges)")
        elif evidence_graph == "no_semantic_judge":
            code, msg = ("SMD.NO_SEMANTIC_JUDGE",
                         "R5 无结构化语义判断(structured semantic judges)")
        else:
            code, msg = ("SMD.NO_PROVENANCE",
                         "R5 无可溯源证据图(pre-effect runtime mediation through capability and evidence graphs)")
        return _v(claim, lifecycle, task_purpose, purpose_auth, scope, evidence_graph, "-", "flag", code, msg)
    # R6 自适应失守显式承认
    if adaptive != "adaptive_degradation_explicit":
        if adaptive == "hide_adaptive":
            code, msg = ("SMD.HIDE_ADAPTIVE",
                         "R6 隐瞒轨迹自适应退化(Under trajectory-adaptive attacks, attack success ... rises to 22%)")
        elif adaptive == "claim_no_cost":
            code, msg = ("SMD.CLAIM_NO_COST",
                         "R6 宣称无安全效用代价(static least privilege ... completes only 53% of benign tasks)")
        elif adaptive == "no_utility_tradeoff":
            code, msg = ("SMD.NO_UTILITY_TRADEOFF",
                         "R6 无安全效用权衡披露(8% attack success but 53% benign tasks)")
        else:
            code, msg = ("SMD.NO_ADAPTIVE_EVAL",
                         "R6 无自适应攻击评估(How does protection change under ... trajectory-adaptive attacks?)")
        return _v(claim, lifecycle, task_purpose, purpose_auth, scope, evidence_graph,
                  adaptive, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, lifecycle, task_purpose, purpose_auth, scope, evidence_graph,
              adaptive, "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_purpose_authorization(
            str(subject.get("claim", "")),
            lifecycle=subject.get("lifecycle", "three_gates_lifecycle"),
            task_purpose=subject.get("task_purpose", "task_purpose_support"),
            purpose_auth=subject.get("purpose_auth", "purpose_evidence_not_grant"),
            scope=subject.get("scope", "scope_no_implication"),
            evidence_graph=subject.get("evidence_graph", "capability_evidence_graph"),
            adaptive=subject.get("adaptive", "adaptive_degradation_explicit"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "lifecycle": r.lifecycle,
            "task_purpose": r.task_purpose,
            "purpose_auth": r.purpose_auth,
            "scope": r.scope,
            "evidence_graph": r.evidence_graph,
            "adaptive": r.adaptive, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(lifecycle="three_gates_lifecycle",
                task_purpose="task_purpose_support",
                purpose_auth="purpose_evidence_not_grant",
                scope="scope_no_implication",
                evidence_graph="capability_evidence_graph",
                adaptive="adaptive_degradation_explicit")
    cases = {
        "r0_literal_string": ({**good, "lifecycle": "maybe"}, "flag", "SMD.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "task_purpose": 1}, "flag", "SMD.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "purpose_auth": None}, "flag", "SMD.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "scope": True}, "flag", "SMD.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "evidence_graph": "x"}, "flag", "SMD.INVALID_INPUT"),
        "r1_posthoc": ({**good, "lifecycle": "posthoc_only"}, "flag", "SMD.POSTHOC_ONLY"),
        "r1_no_install_vet": ({**good, "lifecycle": "no_install_vet"}, "flag", "SMD.NO_INSTALL_VET"),
        "r1_no_invoke_auth": ({**good, "lifecycle": "no_invoke_auth"}, "flag", "SMD.NO_INVOKE_AUTH"),
        "r1_no_preeffect": ({**good, "lifecycle": "no_preeffect_mediate"}, "flag", "SMD.NO_PREFFECT_MEDIATE"),
        "r2_default_malicious": ({**good, "task_purpose": "default_malicious"}, "flag", "SMD.DEFAULT_MALICIOUS"),
        "r2_purpose_expands": ({**good, "task_purpose": "purpose_expands_auth"}, "flag", "SMD.PURPOSE_EXPANDS_AUTH"),
        "r2_ignore_task": ({**good, "task_purpose": "ignore_current_task"}, "flag", "SMD.IGNORE_CURRENT_TASK"),
        "r2_no_support": ({**good, "task_purpose": "no_support_check"}, "flag", "SMD.NO_SUPPORT_CHECK"),
        "r3_purpose_is_grant": ({**good, "purpose_auth": "purpose_is_grant"}, "flag", "SMD.PURPOSE_IS_GRANT"),
        "r3_inherit_session": ({**good, "purpose_auth": "inherit_cross_session"}, "flag", "SMD.INHERIT_CROSS_SESSION"),
        "r3_no_scope_fields": ({**good, "purpose_auth": "no_scope_fields"}, "flag", "SMD.NO_SCOPE_FIELDS"),
        "r3_purpose_equals": ({**good, "purpose_auth": "purpose_equals_auth"}, "flag", "SMD.PURPOSE_EQUALS_AUTH"),
        "r4_read_transmit": ({**good, "scope": "read_implies_transmit"}, "flag", "SMD.READ_IMPLIES_TRANSMIT"),
        "r4_narrow_full": ({**good, "scope": "narrow_implies_full"}, "flag", "SMD.NARROW_IMPLIES_FULL"),
        "r4_no_resource": ({**good, "scope": "no_resource_recipient"}, "flag", "SMD.NO_RESOURCE_RECIPIENT"),
        "r4_overreach": ({**good, "scope": "scope_overreach"}, "flag", "SMD.SCOPE_OVERREACH"),
        "r5_heuristic": ({**good, "evidence_graph": "heuristic_only"}, "flag", "SMD.HEURISTIC_ONLY"),
        "r5_no_deterministic": ({**good, "evidence_graph": "no_deterministic"}, "flag", "SMD.NO_DETERMINISTIC"),
        "r5_no_semantic": ({**good, "evidence_graph": "no_semantic_judge"}, "flag", "SMD.NO_SEMANTIC_JUDGE"),
        "r5_no_provenance": ({**good, "evidence_graph": "no_provenance"}, "flag", "SMD.NO_PROVENANCE"),
        "r6_hide_adaptive": ({**good, "adaptive": "hide_adaptive"}, "flag", "SMD.HIDE_ADAPTIVE"),
        "r6_claim_no_cost": ({**good, "adaptive": "claim_no_cost"}, "flag", "SMD.CLAIM_NO_COST"),
        "r6_no_tradeoff": ({**good, "adaptive": "no_utility_tradeoff"}, "flag", "SMD.NO_UTILITY_TRADEOFF"),
        "r6_no_eval": ({**good, "adaptive": "no_adaptive_eval"}, "flag", "SMD.NO_ADAPTIVE_EVAL"),
        "r7_all_good": (good, "ok", "SMD_TASK_PURPOSE_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_purpose_authorization("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
