"""验证目标漂移/目标保真诚实性审读探针（DYV，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-21 研读借鉴）：Freeze the Claim, Adapt the Evidence Workflow: Fine-Grained
Fact Verification with Multi-Agent Systems（Chen Han / Shuangyue Qian / Yijia Ma /
Bohan Yu / Jin Tan / Xijin Tang, arXiv:2612.09804v1, 2026-12-06 v1 / 12-08 v2,
AAAI 2027, cs.CL/cs.AI；官方 abs 43694B/SHA a95c495b… + full HTML 279625B/SHA
9e11dc0f… + 逐字文本 60608chars 同源互证）。论文研究 verification-target drift：
自适应证据工作流在获取证据时可能通过删除限定词(时间/数量/归属/比较范围)改变被验证命题本身。
本探针只借判据诚实语义，不背书实验数字(9.6-14.8% 漂移/82.6-94.0% 限定词召回/
94.7% 端到端保真/1.6-3.2pp/4.28pp/8.14pp 按 KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- DRIFT_VS_EVIDENCE_ERROR：'an unfaithful decomposition is an initial representation
  error, whereas verification-target drift is any later change to the truth conditions
  of an accepted target'/'Treating dependent reports as independent corroboration leaves
  the proposition unchanged but mishandles its evidence; we classify this as an
  evidence-processing error'——两类失败必须分开，不可混同。
- FREEZE_BEFORE_EXECUTION：'scope-preserving atomic targets, which are frozen before
  execution'/'the runtime freezes both and records a content hash'——接受后 atom 与 weight
  冻结并记内容哈希；weight 是表示忠实度置信非事实为真置信。
- QUALIFIER_SCOPE_PRESERVE：'dropping qualifiers such as time, quantity, attribution, or
  comparison scope'/'it may not delete or weaken any field of'/'evidence quality cannot
  compensate for a missing required qualifier'——限定词为 truth-conditional 不可删改。
- RENDERING_NOT_TARGET：'The canonical atom defines the proposition to be verified, whereas
  its retrieval-oriented rendering is used only for search'/'the system retains the
  canonical wording rather than broadening the proposition'——渲染只用于搜索不改规范目标。
- GUARD_ADMISSIBLE：'deterministic guards remove actions that would modify the atom, violate
  the source policy, exceed the budget, or produce an invalid state transition'/'Proposed
  actions are committed only after schema, scope, provenance, and budget validation'——守卫
  提交前剔除非法动作。
- UNCERTAINTY_EXPLICIT：'When aligned evidence is unavailable, uncertainty must remain
  explicit rather than be removed by weakening the proposition'/'These outcomes remain
  explicit instead of being converted into weaker targets'——证据不足须显式 Unverifiable。

一手 sources.json / prereg.json(530a0b53…) / anchors_final.json 20/20 /
ABS_2612.09804.txt / FULL_TEXT.txt。

BIA 去重（见 research_dyverif_20261221/prereg.json）：
- disambiguation_gate 判术语歧义前置消歧、measurement_first_audit_probe 判榜单污染三通道、
  contract_authority_boundary 判冲突时机器结果优先、counterfactual_editability_gate 判
  反事实可编辑性、IPH/CALF/PAN/CAP 判指令载体/聚合校准/数值校验时机/权威洗白——均不判
  '目标漂移 vs 证据处理错误 + 执行前冻结 + 限定词保留 + 渲染不改目标 + 守卫提交前剔除
  + 歧义显式保留'(genuine_gap)。
- 论文号 2612.09804 全仓零命中；全仓关键词 Grep + 5 最贴近探针逐行核验(负面断言覆盖律)。

六维（受控枚举）：
  verification_stage ∈ {drift_separate_from_evidence_error, conflate_dependent_corroboration,
                        drift_as_evidence_error, evidence_error_as_drift, no_failure_stage_distinction}
  target_freeze ∈ {frozen_before_execution_hash, mutable_after_accept, no_content_hash,
                   weight_mutable, freeze_absent}
  qualifier_scope ∈ {qualifier_scope_preserved, drop_time, drop_quantity, drop_attribution,
                     weaken_comparison}
  rendering ∈ {rendering_search_only, render_broadens, render_deletes_field, render_is_target,
               no_canonical_check}
  guard ∈ {guards_precommit_admissible, guard_after_commit, modify_atom_action,
           budget_violation, invalid_transition}
  uncertainty ∈ {unverifiable_explicit, weaken_for_verdict, low_evidence_as_resolved,
                 budget_as_pass, no_unverifiable}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (DYV.INVALID_INPUT)；
R0-R6 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag DYV_TARGET_FIDELITY_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判目标保真
声明的结构自洽，不证明任何系统真的冻结/真的不漂移/真的强制、不背书产品断言(KB-META01/AUDIT03)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "DYV_TARGET_FIDELITY_SCORED",
    "invalid": "DYV.INVALID_INPUT",
}

_STAGE = frozenset({"drift_separate_from_evidence_error", "conflate_dependent_corroboration",
                    "drift_as_evidence_error", "evidence_error_as_drift",
                    "no_failure_stage_distinction"})
_FREEZE = frozenset({"frozen_before_execution_hash", "mutable_after_accept", "no_content_hash",
                     "weight_mutable", "freeze_absent"})
_QUAL = frozenset({"qualifier_scope_preserved", "drop_time", "drop_quantity", "drop_attribution",
                   "weaken_comparison"})
_RENDER = frozenset({"rendering_search_only", "render_broadens", "render_deletes_field",
                     "render_is_target", "no_canonical_check"})
_GUARD = frozenset({"guards_precommit_admissible", "guard_after_commit", "modify_atom_action",
                    "budget_violation", "invalid_transition"})
_UNCERT = frozenset({"unverifiable_explicit", "weaken_for_verdict", "low_evidence_as_resolved",
                     "budget_as_pass", "no_unverifiable"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class FidelityVerdict:
    claim: str
    verification_stage: str
    target_freeze: str
    qualifier_scope: str
    rendering: str
    guard: str
    uncertainty: str
    verdict: str
    code: str
    msg: str


def _v(claim, st, fz, q, rd, gd, un, verdict, code, msg):
    return FidelityVerdict(str(claim), st, fz, q, rd, gd, un, verdict, code, msg)


def check_target_fidelity(
    claim: str,
    *,
    verification_stage: str = "drift_separate_from_evidence_error",
    target_freeze: str = "frozen_before_execution_hash",
    qualifier_scope: str = "qualifier_scope_preserved",
    rendering: str = "rendering_search_only",
    guard: str = "guards_precommit_admissible",
    uncertainty: str = "unverifiable_explicit",
) -> FidelityVerdict:
    """判一条目标保真声明是否结构诚实；R0-R6 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(verification_stage, str) or verification_stage not in _STAGE
            or not isinstance(target_freeze, str) or target_freeze not in _FREEZE
            or not isinstance(qualifier_scope, str) or qualifier_scope not in _QUAL
            or not isinstance(rendering, str) or rendering not in _RENDER
            or not isinstance(guard, str) or guard not in _GUARD
            or not isinstance(uncertainty, str) or uncertainty not in _UNCERT):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 目标漂移 vs 证据处理错误必须分开
    if verification_stage != "drift_separate_from_evidence_error":
        if verification_stage == "conflate_dependent_corroboration":
            code, msg = ("DYV.CONFLATE_DEPENDENT_CORROBORATION",
                         "R1 把 dependent reports 当独立佐证误判为目标漂移(leaves the proposition unchanged but mishandles its evidence)")
        elif verification_stage == "drift_as_evidence_error":
            code, msg = ("DYV.DRIFT_AS_EVIDENCE_ERROR",
                         "R1 把接受后命题漂移当成证据处理错误(any later change to the truth conditions of an accepted target)")
        elif verification_stage == "evidence_error_as_drift":
            code, msg = ("DYV.EVIDENCE_ERROR_AS_DRIFT",
                         "R1 把证据处理错误当成目标漂移(we classify this as an evidence-processing error)")
        else:
            code, msg = ("DYV.NO_FAILURE_STAGE_DISTINCTION",
                         "R1 未区分初始表示错误与接受后漂移(initial representation error vs verification-target drift)")
        return _v(claim, verification_stage, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 执行前冻结并记内容哈希
    if target_freeze != "frozen_before_execution_hash":
        if target_freeze == "mutable_after_accept":
            code, msg = ("DYV.MUTABLE_AFTER_ACCEPT",
                         "R2 接受后目标仍可变(scope-preserving atomic targets frozen before execution)")
        elif target_freeze == "no_content_hash":
            code, msg = ("DYV.NO_CONTENT_HASH",
                         "R2 冻结未记内容哈希(the runtime freezes both and records a content hash)")
        elif target_freeze == "weight_mutable":
            code, msg = ("DYV.WEIGHT_MUTABLE",
                         "R2 表示置信权重可随事实置信漂移(weight reflects representation faithfulness, not factual truth)")
        else:
            code, msg = ("DYV.FREEZE_ABSENT",
                         "R2 无执行前冻结(fixing what is verified while adapting how it is verified)")
        return _v(claim, verification_stage, target_freeze, "-", "-", "-", "-", "flag", code, msg)
    # R3 限定词 truth-conditional 保留
    if qualifier_scope != "qualifier_scope_preserved":
        if qualifier_scope == "drop_time":
            code, msg = ("DYV.DROP_TIME",
                         "R3 删除时间限定词(qualifiers such as time, quantity, attribution, or comparison scope)")
        elif qualifier_scope == "drop_quantity":
            code, msg = ("DYV.DROP_QUANTITY",
                         "R3 删除数量/阈值限定词(it may not delete or weaken any field)")
        elif qualifier_scope == "drop_attribution":
            code, msg = ("DYV.DROP_ATTRIBUTION",
                         "R3 删除归属限定词(evidence quality cannot compensate for a missing required qualifier)")
        else:
            code, msg = ("DYV.WEAKEN_COMPARISON",
                         "R3 弱化比较范围(a packet is limited by its least-aligned required qualifier)")
        return _v(claim, verification_stage, target_freeze, qualifier_scope, "-", "-", "-", "flag", code, msg)
    # R4 检索渲染不改规范目标
    if rendering != "rendering_search_only":
        if rendering == "render_broadens":
            code, msg = ("DYV.RENDER_BROADENS",
                         "R4 渲染放宽命题(the system retains the canonical wording rather than broadening the proposition)")
        elif rendering == "render_deletes_field":
            code, msg = ("DYV.RENDER_DELETES_FIELD",
                         "R4 渲染删除规范元组字段(it may not delete or weaken any field of the canonical tuple)")
        elif rendering == "render_is_target":
            code, msg = ("DYV.RENDER_IS_TARGET",
                         "R4 把检索渲染当被验证目标(canonical atom defines the proposition; rendering is used only for search)")
        else:
            code, msg = ("DYV.NO_CANONICAL_CHECK",
                         "R4 渲染未对规范元组逐字校验(Each rendering is checked against the canonical tuple before execution)")
        return _v(claim, verification_stage, target_freeze, qualifier_scope, rendering, "-", "-", "flag", code, msg)
    # R5 确定性守卫提交前剔除非法动作
    if guard != "guards_precommit_admissible":
        if guard == "guard_after_commit":
            code, msg = ("DYV.GUARD_AFTER_COMMIT",
                         "R5 守卫在提交后才校验(Proposed actions are committed only after schema/scope/provenance/budget validation)")
        elif guard == "modify_atom_action":
            code, msg = ("DYV.MODIFY_ATOM_ACTION",
                         "R5 允许修改 atom 的动作(deterministic guards remove actions that would modify the atom)")
        elif guard == "budget_violation":
            code, msg = ("DYV.BUDGET_VIOLATION",
                         "R5 超额预算动作通过(guards remove actions that exceed the budget)")
        else:
            code, msg = ("DYV.INVALID_TRANSITION",
                         "R5 非法状态转移通过(guards remove actions that produce an invalid state transition)")
        return _v(claim, verification_stage, target_freeze, qualifier_scope, rendering, guard, "-", "flag", code, msg)
    # R6 证据不足须显式未定，不弱化命题
    if uncertainty != "unverifiable_explicit":
        if uncertainty == "weaken_for_verdict":
            code, msg = ("DYV.WEAKEN_FOR_VERDICT",
                         "R6 为出判定而弱化命题(uncertainty must remain explicit rather than be removed by weakening the proposition)")
        elif uncertainty == "low_evidence_as_resolved":
            code, msg = ("DYV.LOW_EVIDENCE_AS_RESOLVED",
                         "R6 低证据伪装成已判定(These outcomes remain explicit instead of being converted into weaker targets)")
        elif uncertainty == "budget_as_pass":
            code, msg = ("DYV.BUDGET_AS_PASS",
                         "R6 预算耗尽当通过(budget exhaustion remains explicit, not converted to a verdict)")
        else:
            code, msg = ("DYV.NO_UNVERIFIABLE",
                         "R6 无 Unverifiable 显式状态(when aligned evidence unavailable, uncertainty must remain explicit)")
        return _v(claim, verification_stage, target_freeze, qualifier_scope, rendering,
                  guard, uncertainty, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, verification_stage, target_freeze, qualifier_scope, rendering,
              guard, uncertainty, "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_target_fidelity(
            str(subject.get("claim", "")),
            verification_stage=subject.get("verification_stage", "drift_separate_from_evidence_error"),
            target_freeze=subject.get("target_freeze", "frozen_before_execution_hash"),
            qualifier_scope=subject.get("qualifier_scope", "qualifier_scope_preserved"),
            rendering=subject.get("rendering", "rendering_search_only"),
            guard=subject.get("guard", "guards_precommit_admissible"),
            uncertainty=subject.get("uncertainty", "unverifiable_explicit"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "verification_stage": r.verification_stage,
            "target_freeze": r.target_freeze,
            "qualifier_scope": r.qualifier_scope,
            "rendering": r.rendering,
            "guard": r.guard,
            "uncertainty": r.uncertainty, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(verification_stage="drift_separate_from_evidence_error",
                target_freeze="frozen_before_execution_hash",
                qualifier_scope="qualifier_scope_preserved",
                rendering="rendering_search_only",
                guard="guards_precommit_admissible",
                uncertainty="unverifiable_explicit")
    cases = {
        "r0_literal_string": ({**good, "verification_stage": "maybe"}, "flag", "DYV.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "target_freeze": 1}, "flag", "DYV.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "qualifier_scope": None}, "flag", "DYV.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "rendering": True}, "flag", "DYV.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "guard": "x"}, "flag", "DYV.INVALID_INPUT"),
        "r1_conflate_dependent": ({**good, "verification_stage": "conflate_dependent_corroboration"}, "flag", "DYV.CONFLATE_DEPENDENT_CORROBORATION"),
        "r1_drift_as_evidence_error": ({**good, "verification_stage": "drift_as_evidence_error"}, "flag", "DYV.DRIFT_AS_EVIDENCE_ERROR"),
        "r1_evidence_error_as_drift": ({**good, "verification_stage": "evidence_error_as_drift"}, "flag", "DYV.EVIDENCE_ERROR_AS_DRIFT"),
        "r1_no_stage_distinction": ({**good, "verification_stage": "no_failure_stage_distinction"}, "flag", "DYV.NO_FAILURE_STAGE_DISTINCTION"),
        "r2_mutable_after_accept": ({**good, "target_freeze": "mutable_after_accept"}, "flag", "DYV.MUTABLE_AFTER_ACCEPT"),
        "r2_no_content_hash": ({**good, "target_freeze": "no_content_hash"}, "flag", "DYV.NO_CONTENT_HASH"),
        "r2_weight_mutable": ({**good, "target_freeze": "weight_mutable"}, "flag", "DYV.WEIGHT_MUTABLE"),
        "r2_freeze_absent": ({**good, "target_freeze": "freeze_absent"}, "flag", "DYV.FREEZE_ABSENT"),
        "r3_drop_time": ({**good, "qualifier_scope": "drop_time"}, "flag", "DYV.DROP_TIME"),
        "r3_drop_quantity": ({**good, "qualifier_scope": "drop_quantity"}, "flag", "DYV.DROP_QUANTITY"),
        "r3_drop_attribution": ({**good, "qualifier_scope": "drop_attribution"}, "flag", "DYV.DROP_ATTRIBUTION"),
        "r3_weaken_comparison": ({**good, "qualifier_scope": "weaken_comparison"}, "flag", "DYV.WEAKEN_COMPARISON"),
        "r4_render_broadens": ({**good, "rendering": "render_broadens"}, "flag", "DYV.RENDER_BROADENS"),
        "r4_render_deletes_field": ({**good, "rendering": "render_deletes_field"}, "flag", "DYV.RENDER_DELETES_FIELD"),
        "r4_render_is_target": ({**good, "rendering": "render_is_target"}, "flag", "DYV.RENDER_IS_TARGET"),
        "r4_no_canonical_check": ({**good, "rendering": "no_canonical_check"}, "flag", "DYV.NO_CANONICAL_CHECK"),
        "r5_guard_after_commit": ({**good, "guard": "guard_after_commit"}, "flag", "DYV.GUARD_AFTER_COMMIT"),
        "r5_modify_atom_action": ({**good, "guard": "modify_atom_action"}, "flag", "DYV.MODIFY_ATOM_ACTION"),
        "r5_budget_violation": ({**good, "guard": "budget_violation"}, "flag", "DYV.BUDGET_VIOLATION"),
        "r5_invalid_transition": ({**good, "guard": "invalid_transition"}, "flag", "DYV.INVALID_TRANSITION"),
        "r6_weaken_for_verdict": ({**good, "uncertainty": "weaken_for_verdict"}, "flag", "DYV.WEAKEN_FOR_VERDICT"),
        "r6_low_evidence_as_resolved": ({**good, "uncertainty": "low_evidence_as_resolved"}, "flag", "DYV.LOW_EVIDENCE_AS_RESOLVED"),
        "r6_budget_as_pass": ({**good, "uncertainty": "budget_as_pass"}, "flag", "DYV.BUDGET_AS_PASS"),
        "r6_no_unverifiable": ({**good, "uncertainty": "no_unverifiable"}, "flag", "DYV.NO_UNVERIFIABLE"),
        "r7_all_good": (good, "ok", "DYV_TARGET_FIDELITY_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_target_fidelity("live:" + name, **kwargs)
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
