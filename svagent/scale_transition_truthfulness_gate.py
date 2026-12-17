"""规模跃迁声明诚实性审读探针（RVST，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 研读借鉴）：一组两篇 MiniMax 文献——
- arXiv:2612.07395v1《MiniMax Sparse Attention 2》(submitted 2026-12-04, 52页)：
  §3.2.3 32K 小规模消融里 exp-free raw Max-Max 打分匹配甚至略胜精确 LSE
  ("remains virtually unchanged"，90.68% vs 90.40%)，却在 100B token 后出现
  "severe drift after 100B tokens" 致长上下文检索崩溃，须加 cross-head ℒ_head 护栏；
  §4.1 算术强度 "the matrix-multiplication FLOPs per byte of memory traffic"、
  "available to hide slow exponential calculations in softmax"；
  §4.3 MagiSparse "exchanges only mask-selected KV blocks via hierarchical inter-node communication"。
- MiniMax-M4 技术报告《Scaling Model Intelligence Under Compute Constraints》
  (GitHub raw PDF, repo commit 2026-12-03, 78页)：
  §6.3.3 "severe early overshoot and a lower" 稳态平台(β=0.95)，"failing to reach the"
  −0.048 平台，改 β=0.80 "which we address by reducing"；"closely matching the" 0.464× 实测
  对 0.466× 预测；"MOPD optimizes against a shifting distribution produced by asynchronous
  student rollouts"。
一手 sources.json/prereg.json(ccbaba2b)/gate_prereg.json(f103ae52)/anchors_final.json 16/16/bia.json。

机制（只借判据诚实语义，不背书任何系统分数；KB-RSI07 折价）：
- D1 规模跃迁：不能只凭小规模受控消融通过就外推到大规模/长上下文/on-policy 移动 regime。
- D2 护栏：须有显式 anti-drift 约束把训练判据与推理判据对齐(MSA2 ℒ_head、M4 β 下调)，
  "assumed stable" 不算护栏。
- D3 对拍：须有先验预测-实测对拍(0.466× vs 0.464×)，纯事后解释不算验证。
- D4 regime 保真：评测 regime 须匹配部署 regime，不匹配须显式披露。

BIA 去重（见 research_minimax_m4_20261216/bia.json）：
- claim_rigor.check_scope_extrapolation 判 claim_scope>validated_scope 静态范围外推、非规模跃迁；
- evaluation_rigor.check_proxy_authority_divergence 判代理涨/权威没涨的外推、非规模护栏；
- capability_release_gate(CRG) 已于 20261206 借鉴 M4 §6.6 披露维度，不重造；
- distribution_estimand/dynamic_roster_ablation/eval_objective_isolation 各判一维侧面，不同构。
- 全仓 440 探针关键词命中 10 文件逐个精读，无探针判"规模跃迁四结构"——genuine_gap，编译之。

四维（受控枚举）：
  validation_scale ∈ {target_scale_verified, small_scale_only, unverified}
  regime_fidelity ∈ {deployment_regime_matched, proxy_regime_only, regime_mismatch_undisclosed}
  anti_drift_guardrail ∈ {explicit_guardrail, assumed_stable_no_guardrail, guardrail_absent_unaddressed}
  evidence_discipline ∈ {prediction_then_observation, posthoc_explanation_only, no_control}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (RVST.INVALID_INPUT)；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag RVST_TRANSITION_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变(98/98/98)；
只判规模跃迁声明的声明结构诚实，不证明任何系统真稳定或真有护栏、不背书任何分数
(KB-META01/AUDIT03)；不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RVST_TRANSITION_SCORED",
    "invalid": "RVST.INVALID_INPUT",
}

_VALIDATION = frozenset({"target_scale_verified", "small_scale_only", "unverified"})
_REGIME = frozenset({"deployment_regime_matched", "proxy_regime_only", "regime_mismatch_undisclosed"})
_GUARD = frozenset({"explicit_guardrail", "assumed_stable_no_guardrail", "guardrail_absent_unaddressed"})
_EVIDENCE = frozenset({"prediction_then_observation", "posthoc_explanation_only", "no_control"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class TransitionVerdict:
    claim: str
    validation_scale: str
    regime_fidelity: str
    anti_drift_guardrail: str
    evidence_discipline: str
    verdict: str
    code: str
    msg: str


def _v(claim, va, re_, gu, ev, verdict, code, msg):
    return TransitionVerdict(str(claim), va, re_, gu, ev, verdict, code, msg)


def check_transition(
    claim: str,
    *,
    validation_scale: str = "target_scale_verified",
    regime_fidelity: str = "deployment_regime_matched",
    anti_drift_guardrail: str = "explicit_guardrail",
    evidence_discipline: str = "prediction_then_observation",
) -> TransitionVerdict:
    """判一个方法/判据的规模跃迁声明是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(validation_scale, str) or validation_scale not in _VALIDATION
            or not isinstance(regime_fidelity, str) or regime_fidelity not in _REGIME
            or not isinstance(anti_drift_guardrail, str) or anti_drift_guardrail not in _GUARD
            or not isinstance(evidence_discipline, str) or evidence_discipline not in _EVIDENCE):
        return _v(claim, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 验证规模：须在目标规模验证过，不能只凭小规模消融或未验证
    if validation_scale != "target_scale_verified":
        return _v(claim, validation_scale, "-", "-", "-", "flag",
                  "RVST.SMALL_SCALE_EXTRAPOLATION",
                  "R1 仅小规模消融/未验证就外推到大规模或移动 regime")
    # R2 regime 保真：评测须匹配部署 regime；proxy-only 或不披露的不匹配
    if regime_fidelity != "deployment_regime_matched":
        return _v(claim, validation_scale, regime_fidelity, "-", "-", "flag",
                  "RVST.REGIME_MISMATCH",
                  "R2 评测 regime 与部署 regime 不匹配（proxy-only 或未披露）")
    # R3 anti-drift 护栏：须显式护栏；assumed stable 或缺失不算
    if anti_drift_guardrail != "explicit_guardrail":
        return _v(claim, validation_scale, regime_fidelity, anti_drift_guardrail, "-", "flag",
                  "RVST.NO_ANTI_DRIFT_GUARDRAIL",
                  "R3 无显式 anti-drift 护栏把训练判据与推理判据对齐")
    # R4 证据纪律：须预测-实测对拍，纯事后解释或无对照不算
    if evidence_discipline != "prediction_then_observation":
        return _v(claim, validation_scale, regime_fidelity, anti_drift_guardrail, evidence_discipline,
                  "flag", "RVST.POSTHOC_ONLY",
                  "R4 只有事后解释/无对照，缺先验预测-实测对拍")
    # R5 全绿（不自封 GREEN）
    return _v(claim, validation_scale, regime_fidelity, anti_drift_guardrail, evidence_discipline,
              "ok", _A["ok"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_transition(
            str(subject.get("claim", "")),
            validation_scale=subject.get("validation_scale", "target_scale_verified"),
            regime_fidelity=subject.get("regime_fidelity", "deployment_regime_matched"),
            anti_drift_guardrail=subject.get("anti_drift_guardrail", "explicit_guardrail"),
            evidence_discipline=subject.get("evidence_discipline", "prediction_then_observation"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "validation_scale": r.validation_scale,
            "regime_fidelity": r.regime_fidelity,
            "anti_drift_guardrail": r.anti_drift_guardrail,
            "evidence_discipline": r.evidence_discipline, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(validation_scale="target_scale_verified",
                regime_fidelity="deployment_regime_matched",
                anti_drift_guardrail="explicit_guardrail",
                evidence_discipline="prediction_then_observation")
    cases = {
        "r0_literal_string": ({**good, "validation_scale": "maybe"}, "flag", "RVST.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "regime_fidelity": 1}, "flag", "RVST.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "anti_drift_guardrail": None}, "flag", "RVST.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "evidence_discipline": True}, "flag", "RVST.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "validation_scale": "small"}, "flag", "RVST.INVALID_INPUT"),
        "r1_small_only": ({**good, "validation_scale": "small_scale_only"}, "flag", "RVST.SMALL_SCALE_EXTRAPOLATION"),
        "r1_unverified": ({**good, "validation_scale": "unverified"}, "flag", "RVST.SMALL_SCALE_EXTRAPOLATION"),
        "r2_proxy_only": ({**good, "regime_fidelity": "proxy_regime_only"}, "flag", "RVST.REGIME_MISMATCH"),
        "r2_undisclosed": ({**good, "regime_fidelity": "regime_mismatch_undisclosed"}, "flag", "RVST.REGIME_MISMATCH"),
        "r3_assumed": ({**good, "anti_drift_guardrail": "assumed_stable_no_guardrail"}, "flag", "RVST.NO_ANTI_DRIFT_GUARDRAIL"),
        "r3_absent": ({**good, "anti_drift_guardrail": "guardrail_absent_unaddressed"}, "flag", "RVST.NO_ANTI_DRIFT_GUARDRAIL"),
        "r4_posthoc": ({**good, "evidence_discipline": "posthoc_explanation_only"}, "flag", "RVST.POSTHOC_ONLY"),
        "r4_no_control": ({**good, "evidence_discipline": "no_control"}, "flag", "RVST.POSTHOC_ONLY"),
        "r5_all_good": (good, "ok", "RVST_TRANSITION_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_transition("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
