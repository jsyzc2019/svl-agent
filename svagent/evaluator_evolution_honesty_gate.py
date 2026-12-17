"""评估器演化诚实性审读探针（EVEO，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 研读借鉴）：EvalOpt: Evolving Evaluators for Open-Ended Tasks with Human Feedback
（arXiv:2612.02431v1，Muzhao Tian/Anzhe Cheng/Zezi Zeng/Yifan Yang/Yan Li/Xin Gao/Zisu Huang/
Jingwen Xu/Mingxi Cheng/Bei Liu/Kai Qiu/Qi Dai/Dong Chen/Yue Dong/Xiaoqing Zheng/Chong Luo，
cs.AI，v1 2026-12-01；HTML 全文 606038B）。EvalOpt 在固定基座权重下用人类偏好演化开放式任务的
评估程序，结合分歧偏好挖掘与深度优先评估器演化。本探针只借判据诚实语义，不背书任何系统分数
(KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- C1 声明式对照+机制检查先行+no-op 拒绝：§4『Declared predictions about intermediate outputs are
  recorded before execution and evaluated as mechanism checks against the resulting traces』
  『An edit that leaves the scoring computation unchanged is rejected unless predeclared as
  scaffolding and validated by a separate execution preflight』『each declared contrast must avoid
  a decrease in mean accuracy, and every declared mechanism check must pass』。修订须执行前声明
  对照与中间预测、用机制检查校验 traces、拒绝评分计算未变的空操作(no-op)。
- C2 候选判定⊥方向延续+rollback 保诊断：§3『Candidate decisions and direction continuation are
  separate』§4『Rollback alone neither ends the direction nor erases』『an unsuccessful revision
  can still guide the next attempt at the same correction』『rejection checks take precedence over
  confirmation and staging』。rollback 只撤改动不抹诊断 H、不结论方向无效；候选判定继续/结束两轴
  分离；一次失败不切换方向；拒绝优先于确认。
- C3 三态 W/R/B+Val 封存：§4『working evaluator W / reference evaluator R / best evaluator B』
  『Each new direction restarts from the globally retained evaluator, setting R←B and W←B』
  『Val cases and traces remain sealed; the evolution agent receives only the promotion indicator
  and retained best score』。探索/方向内参照/全局最佳三态分离，跨方向只经 Val 保留传递，Val 逐案
  诊断对搜索 agent 封存防自适应过拟合。

一手 sources.json / prereg.json(eaa30294ab162a82…锁定) / gate_prereg.json(2727e5965f4832a0…)
/ anchors_final.json 14/14 / bia.json。

BIA 去重（见 research_evalopt_20261216/bia.json）：
- mechanism_increment_isolation 判 matched-control 净贡献、prereg_integrity 判锁与源一致、
  protocol_executability_binding 判协议可执行谓词——均不判「执行前对照/中间预测+traces 机制检查
  +scoring-unchanged no-op 拒绝」；全仓 scoring-unchanged 零同构(C1 genuine_gap)；
- pdca 判决策∈{adopt/rollback/no-op/converged}、negative_result_preservation 判失败留存、
  growth_misjudgment_recovery_gate 判防过早放弃——三片散落，无单一探针判「撤改动留诊断H+不弃方向
  +候选判定⊥方向延续+拒绝优先」(C2 真空)；
- winners_curse_probe 判独立 held-out、validation_honesty_gate 判失败不入 prompt、
  eval_hillclimb_discipline_gate 判失败隔离+噪声闸门——污染隔离覆盖但 W/R/B 三态与 R←B/W←B 迁移
  无探针(C3 真空)；
- C4 disagreement mining 仅「相关信号非独立票」被 group_reliability_probe 同构，本次不纳入；
  C5 buffer 非显著/inconclusive 已由 evaluation_rigor_probe 等覆盖，如实降级不重造。
- 全仓 445 探针关键词 Grep + Explore 只读调查 + 最贴近探针逐行核验（负面断言覆盖律）。

三维（受控枚举）：
  declared_mechanism_check ∈ {predeclared_and_checked, no_op_scoring_unchanged, check_after_exec, contrast_declined_unhandled}
  decision_continuation_split ∈ {split_and_diagnosis_kept, rollback_erases_diagnosis, failure_switches_direction, rejection_after_confirm}
  three_state_sealed ∈ {w_r_b_sealed, states_conflated, cross_direction_leak, val_diagnosis_exposed}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (EVEO.INVALID_INPUT)；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag EVEO_EVOLUTION_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判评估器演化声明的结构诚实，
不证明任何方法真提升评估器或下游输出、不背书任何分数(KB-META01/AUDIT03)；不判本仓、不进 verdict/
门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "EVEO_EVOLUTION_SCORED",
    "invalid": "EVEO.INVALID_INPUT",
}

_MECH = frozenset({"predeclared_and_checked", "no_op_scoring_unchanged", "check_after_exec", "contrast_declined_unhandled"})
_DEC = frozenset({"split_and_diagnosis_kept", "rollback_erases_diagnosis", "failure_switches_direction", "rejection_after_confirm"})
_STATE = frozenset({"w_r_b_sealed", "states_conflated", "cross_direction_leak", "val_diagnosis_exposed"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class EvolutionVerdict:
    claim: str
    declared_mechanism_check: str
    decision_continuation_split: str
    three_state_sealed: str
    verdict: str
    code: str
    msg: str


def _v(claim, me, de, st, verdict, code, msg):
    return EvolutionVerdict(str(claim), me, de, st, verdict, code, msg)


def check_evolution(
    claim: str,
    *,
    declared_mechanism_check: str = "predeclared_and_checked",
    decision_continuation_split: str = "split_and_diagnosis_kept",
    three_state_sealed: str = "w_r_b_sealed",
) -> EvolutionVerdict:
    """判一个评估器演化声明是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(declared_mechanism_check, str) or declared_mechanism_check not in _MECH
            or not isinstance(decision_continuation_split, str) or decision_continuation_split not in _DEC
            or not isinstance(three_state_sealed, str) or three_state_sealed not in _STATE):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 声明式机制检查：对照/中间预测须执行前声明并校验 traces；拒绝评分计算未变的 no-op
    if declared_mechanism_check != "predeclared_and_checked":
        if declared_mechanism_check == "no_op_scoring_unchanged":
            code, msg = ("EVEO.NO_OP_SCORING_UNCHANGED",
                         "R1 编辑未改变评分计算却声称改进(除非预先声明 scaffolding 并经独立 preflight)")
        elif declared_mechanism_check == "check_after_exec":
            code, msg = ("EVEO.CHECK_AFTER_EXEC",
                         "R1 机制检查/对照在执行后才补声明，未在执行前记录，不可作机制验证")
        else:
            code, msg = ("EVEO.CONTRAST_DECLINED_UNHANDLED",
                         "R1 声明的对照案例排序下降未被处理(confirm 要求每对照不下降)")
        return _v(claim, declared_mechanism_check, "-", "-", "flag", code, msg)
    # R2 候选判定⊥方向延续：rollback 留诊断 H、不弃方向；一次失败不切换方向；拒绝优先确认
    if decision_continuation_split != "split_and_diagnosis_kept":
        if decision_continuation_split == "rollback_erases_diagnosis":
            code, msg = ("EVEO.ROLLBACK_ERASES_DIAGNOSIS",
                         "R2 rollback 抹除了诊断历史 H/终止了方向(应只撤改动、保留诊断、不结论方向无效)")
        elif decision_continuation_split == "failure_switches_direction":
            code, msg = ("EVEO.FAILURE_SWITCHES_DIRECTION",
                         "R2 一次非改进候选即切换修正方向(应在同方向继续直到诊断支持放弃)")
        else:
            code, msg = ("EVEO.REJECTION_AFTER_CONFIRM",
                         "R2 拒绝检查未优先于确认(complete measurements 下 rejection 须先判定)")
        return _v(claim, declared_mechanism_check, decision_continuation_split, "-", "flag", code, msg)
    # R3 三态封存：W/R/B 分离，跨方向只经 Val 保留，Val 逐案诊断对搜索 agent 封存
    if three_state_sealed != "w_r_b_sealed":
        if three_state_sealed == "states_conflated":
            code, msg = ("EVEO.STATES_CONFLATED",
                         "R3 working/reference/best 三态混同，缺方向内回滚点与全局保留分离")
        elif three_state_sealed == "cross_direction_leak":
            code, msg = ("EVEO.CROSS_DIRECTION_LEAK",
                         "R3 跨方向改动未经 Val 保留直接传递(应 R←B/W←B 只经全局最佳)")
        else:
            code, msg = ("EVEO.VAL_DIAGNOSIS_EXPOSED",
                         "R3 Val 逐案诊断泄露给演化 agent(应只回传 promotion indicator 与 best score)")
        return _v(claim, declared_mechanism_check, decision_continuation_split,
                  three_state_sealed, "flag", code, msg)
    # R4 全绿（不自封 GREEN）
    return _v(claim, declared_mechanism_check, decision_continuation_split,
              three_state_sealed, "ok", _A["ok"], "R4 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_evolution(
            str(subject.get("claim", "")),
            declared_mechanism_check=subject.get("declared_mechanism_check", "predeclared_and_checked"),
            decision_continuation_split=subject.get("decision_continuation_split", "split_and_diagnosis_kept"),
            three_state_sealed=subject.get("three_state_sealed", "w_r_b_sealed"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "declared_mechanism_check": r.declared_mechanism_check,
            "decision_continuation_split": r.decision_continuation_split,
            "three_state_sealed": r.three_state_sealed, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(declared_mechanism_check="predeclared_and_checked",
                decision_continuation_split="split_and_diagnosis_kept",
                three_state_sealed="w_r_b_sealed")
    cases = {
        "r0_literal_string": ({**good, "declared_mechanism_check": "maybe"}, "flag", "EVEO.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "decision_continuation_split": 1}, "flag", "EVEO.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "three_state_sealed": None}, "flag", "EVEO.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "declared_mechanism_check": True}, "flag", "EVEO.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "three_state_sealed": "x"}, "flag", "EVEO.INVALID_INPUT"),
        "r1_no_op": ({**good, "declared_mechanism_check": "no_op_scoring_unchanged"}, "flag", "EVEO.NO_OP_SCORING_UNCHANGED"),
        "r1_after_exec": ({**good, "declared_mechanism_check": "check_after_exec"}, "flag", "EVEO.CHECK_AFTER_EXEC"),
        "r1_contrast_declined": ({**good, "declared_mechanism_check": "contrast_declined_unhandled"}, "flag", "EVEO.CONTRAST_DECLINED_UNHANDLED"),
        "r2_erases": ({**good, "decision_continuation_split": "rollback_erases_diagnosis"}, "flag", "EVEO.ROLLBACK_ERASES_DIAGNOSIS"),
        "r2_switches": ({**good, "decision_continuation_split": "failure_switches_direction"}, "flag", "EVEO.FAILURE_SWITCHES_DIRECTION"),
        "r2_rejection_after": ({**good, "decision_continuation_split": "rejection_after_confirm"}, "flag", "EVEO.REJECTION_AFTER_CONFIRM"),
        "r3_conflated": ({**good, "three_state_sealed": "states_conflated"}, "flag", "EVEO.STATES_CONFLATED"),
        "r3_cross_leak": ({**good, "three_state_sealed": "cross_direction_leak"}, "flag", "EVEO.CROSS_DIRECTION_LEAK"),
        "r3_val_exposed": ({**good, "three_state_sealed": "val_diagnosis_exposed"}, "flag", "EVEO.VAL_DIAGNOSIS_EXPOSED"),
        "r4_all_good": (good, "ok", "EVEO_EVOLUTION_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_evolution("live:" + name, **kwargs)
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
