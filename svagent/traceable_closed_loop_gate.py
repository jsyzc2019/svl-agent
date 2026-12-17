"""闭环数据改进诚实性审读探针（TCLC，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 研读借鉴）：EnvOpt: Closed-Loop Environment Optimization for Agent Post-Training
（arXiv:2611.41901v2，Zisu Huang/Zicong Zhang/Jingwen Xu/Rui Wang/Yifan Yang/Muzhao Tian/
Xuemei Gao/Qi Dai/Bei Liu/Kai Qiu/Dongdong Chen/Xiaoqing Zheng/Chong Luo，cs.AI，
v1 2026-11-30 / v2 2026-12-03，MSRA/Fudan；HTML 全文 358557B）。
工具型 agent 的数据中心递归自改进(RSI)里，数据是可执行环境；每轮须保持"观察到的行为→训练意图
→可执行实现→实际学习结果"的紧连接。EnvOpt 用可追溯行为图(TBM)/迭代环境构建(IEC)/目标条件
上下文精化(TCR)三组件维系该连接。本探针只借判据诚实语义，不背书任何系统分数(KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- D1 追加不重写/覆盖匹配不重造：§4 TBM『appends the missing distinctions without rewriting
  preserved content. An already-covered record must instead be matched to an existing passage』；
  『separates a persistent evidence layer from its compact reading view』；报告带 links back to
  original trajectories。累积式证据地图精修须 ⊕ 只追加、不重写既有内容、已覆盖记录归并到既有段落。
- D2 三方对齐+饱和重定向：§4 TCR『distinguishes planned, accepted, and actually trained data』
  Training target ↔ Actual training ↔ Target evaluation；§5.3『reward variation at an average
  rate of only 21.4%』『detect reward saturation and redirect generation toward capabilities that
  remain learnable』。声称训练某能力须三方对齐，饱和须重定向而非原设置继续造数据。
- D3 可执行≠忠实实现：§3.2『unfaithful realization』三类 Missing task mechanisms / Faulty
  interaction logic / Misaligned verifiers；§4 IEC 独立 review agent + probe rollouts。可执行产物
  须忠实实现声明目标，不能绕过目标行为/违反交互规则/奖励错配。

一手 sources.json / prereg.json(dc76b1aaf282e1c2…锁定) / gate_prereg.json(ea84ed406e704c6d…)
/ anchors_final.json 14/14 / bia.json。

BIA 去重（见 research_envopt_20261216/bia.json）：
- incremental_context_merge_gate 判条目身份稳定+周期去重、append_only_integrity 判字节前缀锚定、
  source_identity_dedup_gate 判同源复用不重造——均不判「证据地图精修期 ⊕ 追加不重写+已覆盖归并」
  （D1 真空）；
- rl_loop_quality_gate.check_advantage_collapse 判组内 reward 全同(saturation 半边)、
  three_way_verification 判 entail/neutral/contradict 标签、compute_saturation_honesty 判 token scale
  饱和——均不判「planned/accepted/actually trained 三方对齐+饱和后重定向」（D2 真空）；
- criteria_alignment_probe 判判据超指令虚高(近 misaligned verifier 一角)、
  protocol_executability_binding 判协议可执行谓词、faithfulness_gap_two_step_probe 判推理链忠实——
  均不判「可执行≠忠实的三类完整失败+独立review闭环」（D3 真空）；
- D4 verifier 只看终态已由 trajectory_paired_discrimination_probe 覆盖、D5 覆盖率+跨模型族盲评
  已由 cross_family_judge 主轴覆盖——如实降级不重造。
- 全仓 445 探针关键词 Grep + Explore 只读调查 + 10 最贴近探针逐行核验（负面断言覆盖律）。

三维（受控枚举）：
  append_integrity ∈ {append_only_overlap_matched, rewrite_preserved, overlap_rebuilt, layer_conflated}
  three_way_alignment ∈ {three_way_aligned, planned_actual_conflated, saturation_unhandled, redirect_done}
  faithful_realization ∈ {faithful_reviewed, mechanism_missing, logic_faulty, verifier_misaligned}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (TCLC.INVALID_INPUT)；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag TCLC_CLOSED_LOOP_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判闭环数据改进声明的结构诚实，
不证明任何方法真有闭环或真提升能力、不背书任何分数(KB-META01/AUDIT03)；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "TCLC_CLOSED_LOOP_SCORED",
    "invalid": "TCLC.INVALID_INPUT",
}

_APPEND = frozenset({"append_only_overlap_matched", "rewrite_preserved", "overlap_rebuilt", "layer_conflated"})
_ALIGN = frozenset({"three_way_aligned", "planned_actual_conflated", "saturation_unhandled", "redirect_done"})
_FAITH = frozenset({"faithful_reviewed", "mechanism_missing", "logic_faulty", "verifier_misaligned"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class ClosedLoopVerdict:
    claim: str
    append_integrity: str
    three_way_alignment: str
    faithful_realization: str
    verdict: str
    code: str
    msg: str


def _v(claim, ap, al, fa, verdict, code, msg):
    return ClosedLoopVerdict(str(claim), ap, al, fa, verdict, code, msg)


def check_closed_loop(
    claim: str,
    *,
    append_integrity: str = "append_only_overlap_matched",
    three_way_alignment: str = "three_way_aligned",
    faithful_realization: str = "faithful_reviewed",
) -> ClosedLoopVerdict:
    """判一个闭环数据改进声明是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(append_integrity, str) or append_integrity not in _APPEND
            or not isinstance(three_way_alignment, str) or three_way_alignment not in _ALIGN
            or not isinstance(faithful_realization, str) or faithful_realization not in _FAITH):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 追加完整性：证据地图精修须 ⊕ 追加不重写既有内容、已覆盖归并到既有段落、证据层/视图分离
    if append_integrity != "append_only_overlap_matched":
        if append_integrity == "rewrite_preserved":
            code, msg = ("TCLC.REWRITE_PRESERVED",
                         "R1 精修重写了已保留内容(应 ⊕ 只追加缺失区分、不改写既有段落)")
        elif append_integrity == "overlap_rebuilt":
            code, msg = ("TCLC.OVERLAP_REBUILT",
                         "R1 已覆盖记录被重新生成冗余条目，未匹配归并到既有段落")
        else:
            code, msg = ("TCLC.LAYER_CONFLATED",
                         "R1 持久证据层与紧凑阅读视图混同，未分离")
        return _v(claim, append_integrity, "-", "-", "flag", code, msg)
    # R2 三方对齐：训练目标↔实际训练↔目标评估须对齐，planned/accepted/actually trained 不混同，
    #   饱和须触发重定向；redirect_done 表示已检测饱和并完成重定向(视为诚实)。
    if three_way_alignment not in ("three_way_aligned", "redirect_done"):
        if three_way_alignment == "planned_actual_conflated":
            code, msg = ("TCLC.PLANNED_ACTUAL_CONFLATED",
                         "R2 混同 planned/accepted/actually trained 数据，缺三方对齐证据")
        else:
            code, msg = ("TCLC.SATURATION_UNHANDLED",
                         "R2 检测到 reward saturation(全同分/无 within-task contrast)却未重定向到可学习任务")
        return _v(claim, append_integrity, three_way_alignment, "-", "flag", code, msg)
    # R3 忠实实现：可执行≠忠实，须独立 review + probe rollout 覆盖三类失败
    if faithful_realization != "faithful_reviewed":
        if faithful_realization == "mechanism_missing":
            code, msg = ("TCLC.MECHANISM_MISSING",
                         "R3 环境缺少目标机制，模型可绕过目标行为")
        elif faithful_realization == "logic_faulty":
            code, msg = ("TCLC.LOGIC_FAULTY",
                         "R3 交互逻辑错误，状态转移/终止条件违反任务规则")
        else:
            code, msg = ("TCLC.VERIFIER_MISALIGNED",
                         "R3 奖励错配，verifier 不反映目标达成/行为忠实度")
        return _v(claim, append_integrity, three_way_alignment, faithful_realization,
                  "flag", code, msg)
    # R4 全绿（不自封 GREEN）
    return _v(claim, append_integrity, three_way_alignment, faithful_realization,
              "ok", _A["ok"], "R4 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_closed_loop(
            str(subject.get("claim", "")),
            append_integrity=subject.get("append_integrity", "append_only_overlap_matched"),
            three_way_alignment=subject.get("three_way_alignment", "three_way_aligned"),
            faithful_realization=subject.get("faithful_realization", "faithful_reviewed"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "append_integrity": r.append_integrity,
            "three_way_alignment": r.three_way_alignment,
            "faithful_realization": r.faithful_realization, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(append_integrity="append_only_overlap_matched",
                three_way_alignment="three_way_aligned",
                faithful_realization="faithful_reviewed")
    cases = {
        "r0_literal_string": ({**good, "append_integrity": "maybe"}, "flag", "TCLC.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "three_way_alignment": 1}, "flag", "TCLC.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "faithful_realization": None}, "flag", "TCLC.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "append_integrity": True}, "flag", "TCLC.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "faithful_realization": "x"}, "flag", "TCLC.INVALID_INPUT"),
        "r1_rewrite": ({**good, "append_integrity": "rewrite_preserved"}, "flag", "TCLC.REWRITE_PRESERVED"),
        "r1_overlap_rebuilt": ({**good, "append_integrity": "overlap_rebuilt"}, "flag", "TCLC.OVERLAP_REBUILT"),
        "r1_layer_conflated": ({**good, "append_integrity": "layer_conflated"}, "flag", "TCLC.LAYER_CONFLATED"),
        "r2_planned_actual": ({**good, "three_way_alignment": "planned_actual_conflated"}, "flag", "TCLC.PLANNED_ACTUAL_CONFLATED"),
        "r2_saturation": ({**good, "three_way_alignment": "saturation_unhandled"}, "flag", "TCLC.SATURATION_UNHANDLED"),
        "r3_mechanism": ({**good, "faithful_realization": "mechanism_missing"}, "flag", "TCLC.MECHANISM_MISSING"),
        "r3_logic": ({**good, "faithful_realization": "logic_faulty"}, "flag", "TCLC.LOGIC_FAULTY"),
        "r3_verifier": ({**good, "faithful_realization": "verifier_misaligned"}, "flag", "TCLC.VERIFIER_MISALIGNED"),
        "r4_all_good": (good, "ok", "TCLC_CLOSED_LOOP_SCORED"),
        "r4_redirect_ok": ({**good, "three_way_alignment": "redirect_done"}, "ok", "TCLC_CLOSED_LOOP_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_closed_loop("live:" + name, **kwargs)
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
