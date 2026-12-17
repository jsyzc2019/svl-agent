"""净贡献核算诚实性审读探针（NIA，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 研读借鉴）：EvoReasoner: Geometry Guided Expert Specialization for
Recursive Reasoning（arXiv:2612.04990v1，Haowen Chen/Han Li/Junyu Zhong/Guozhang Chen，
Nanjing University / Peking University，submitted 2026-12-03，cs.LG，21页）。
递归推理模型用 recurrent CLS 表征的几何(PCA + binary K-means)作为共享接口：训练期用
correctness labels 标定 success/failure enriched 簇，选 failure 子集微调后继专家；推理期
用冻结几何路由，把实例在本地完成或转发给更大 budget 的专家。

核心可借鉴机制（只借判据诚实语义，不背书任何系统分数；KB-RSI07 折价）：
- D1 净贡献分解：§III-F Eq(16)(17) 级联相对"始终返回父级"的净贡献
  ΔA = Pr(r=1,Cp=0,Cs=1) − Pr(r=1,Cp=1,Cs=0) = α[qρ − (1−q)γ]，
  必须显式拆成"救援(parent errors rescued) − 回归(previously correct changed wrong)"；
  只报毛增益/只报救援数不诚实。§IV-E Rk 净错误下降也是"combining corrected answers and
  newly introduced errors"。
- D2 父级保留：非转发区保留父预测，"makes preservation an explicit part of the routing
  architecture"；Eq(15) D_{k+1}={r_k(x)=1} 限定作用子集。不得全盘替换。
- D3 分母/对照纪律：§IV-D 条件救援率用 invoked subset 作分母，"while Table IV reports
  full test exact match"——两种口径不得混用；§IV-G Table V 的 oracle"selects a correct
  candidate whenever available"与"best EM over 21 thresholds"是上界/调参口径，不得冒充
  真实路由成绩。
- D4 冻结参照稳定：§III-C"Freezing the reference keeps its meaning stable throughout the
  child's optimization"——引导参照须冻结，不得随 child 漂移成自证循环；§III-B 冻结须过
  稳定性门控(two consecutive nonempty success clusters，0≤g<0.05)，非单次噪声信号。

一手 sources.json/prereg.json(7d12b65a)/gate_prereg.json(068f0112)/anchors_final.json 16/16/
bia.json。PDF 21页(SHA a1af6833)与 HTML 全文关键数字交叉核验一致。

BIA 去重（见 research_evoreasoner_20261216/bia.json）：
- mechanism_increment_isolation.check_zero_contribution 判 matched-control 保留增益⇒净贡献≈0，
  gain_attribution_probe.check_trichotomy 判过拟合/算力/残差三分——均不做 rescue−regression
  分解、无 preservation 判据；
- distribution_estimand.check_estimands_separated 判离线/在线估计量混淆、非分母口径混用；
- scale_transition_truthfulness_gate 判规模跃迁四结构、drift_attribution_gate 判漂移后 done
  归因、evaluation_rigor/rli_loop_quality 判代理权威/advantage——均不同构；
- D5 one-sided 与 bidirectional_calibration_guard(统计护栏须 floor+ceiling 双侧)方向相反但
  语境不同(写作语料统计带 vs 优化损失半空间)，如实降级不重造；D6 共享几何同源 partial，不重造。
- 全仓 443 探针关键词 Grep + Explore 只读调查 + 5 最贴近探针逐行一手核验，D1-D4 genuine_gap。

四维（受控枚举）：
  net_decomposition ∈ {rescue_minus_regression, gross_gain_only, rescue_only}
  parent_preservation ∈ {offregion_preserved, full_replace, preservation_unaddressed}
  denominator_discipline ∈ {subset_and_full_separated, subset_as_full, oracle_as_live}
  reference_stability ∈ {frozen_gated_stable, drifting_reference, single_signal_freeze}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (NIA.INVALID_INPUT)；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag NIA_CONTRIBUTION_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判净贡献声明的结构诚实，
不证明任何级联系统真提升或真稳定、不背书任何分数(KB-META01/AUDIT03)；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "NIA_CONTRIBUTION_SCORED",
    "invalid": "NIA.INVALID_INPUT",
}

_NET = frozenset({"rescue_minus_regression", "gross_gain_only", "rescue_only"})
_PRESERVE = frozenset({"offregion_preserved", "full_replace", "preservation_unaddressed"})
_DENOM = frozenset({"subset_and_full_separated", "subset_as_full", "oracle_as_live"})
_REF = frozenset({"frozen_gated_stable", "drifting_reference", "single_signal_freeze"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class ContributionVerdict:
    claim: str
    net_decomposition: str
    parent_preservation: str
    denominator_discipline: str
    reference_stability: str
    verdict: str
    code: str
    msg: str


def _v(claim, net, pre, den, ref, verdict, code, msg):
    return ContributionVerdict(str(claim), net, pre, den, ref, verdict, code, msg)


def check_contribution(
    claim: str,
    *,
    net_decomposition: str = "rescue_minus_regression",
    parent_preservation: str = "offregion_preserved",
    denominator_discipline: str = "subset_and_full_separated",
    reference_stability: str = "frozen_gated_stable",
) -> ContributionVerdict:
    """判一个级联/增量系统的净贡献声明是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(net_decomposition, str) or net_decomposition not in _NET
            or not isinstance(parent_preservation, str) or parent_preservation not in _PRESERVE
            or not isinstance(denominator_discipline, str) or denominator_discipline not in _DENOM
            or not isinstance(reference_stability, str) or reference_stability not in _REF):
        return _v(claim, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 净贡献分解：须拆成救援−回归，不能只报毛增益或只报救援
    if net_decomposition != "rescue_minus_regression":
        return _v(claim, net_decomposition, "-", "-", "-", "flag",
                  "NIA.GROSS_GAIN_ONLY",
                  "R1 只报毛增益/只报救援，未显式扣除回归(previously correct changed wrong)")
    # R2 父级保留：非作用区须保留父预测，不得全盘替换或未交代
    if parent_preservation != "offregion_preserved":
        return _v(claim, net_decomposition, parent_preservation, "-", "-", "flag",
                  "NIA.PARENT_OVERWRITTEN",
                  "R2 非作用区未保留父级预测（全盘替换或未交代 preservation）")
    # R3 分母/对照纪律：条件救援率与全测试须分离；oracle/best-of-N 不得冒充真实路由
    if denominator_discipline != "subset_and_full_separated":
        code = "NIA.ORACLE_AS_LIVE" if denominator_discipline == "oracle_as_live" else "NIA.SUBSET_AS_FULL"
        msg = ("R3 oracle/best-of-N-threshold 上界口径冒充真实路由成绩"
               if denominator_discipline == "oracle_as_live"
               else "R3 作用子集条件救援率冒充全测试 exact match（分母口径混用）")
        return _v(claim, net_decomposition, parent_preservation, denominator_discipline, "-",
                  "flag", code, msg)
    # R4 参照稳定：引导参照须冻结且过稳定性门控，不得漂移或单次信号冻结
    if reference_stability != "frozen_gated_stable":
        code = "NIA.DRIFTING_REFERENCE" if reference_stability == "drifting_reference" else "NIA.SINGLE_SIGNAL_FREEZE"
        msg = ("R4 引导参照随被引导对象漂移，形成自证循环"
               if reference_stability == "drifting_reference"
               else "R4 冻结/分支基于单次信号，未过稳定性门控")
        return _v(claim, net_decomposition, parent_preservation, denominator_discipline,
                  reference_stability, "flag", code, msg)
    # R5 全绿（不自封 GREEN）
    return _v(claim, net_decomposition, parent_preservation, denominator_discipline,
              reference_stability, "ok", _A["ok"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_contribution(
            str(subject.get("claim", "")),
            net_decomposition=subject.get("net_decomposition", "rescue_minus_regression"),
            parent_preservation=subject.get("parent_preservation", "offregion_preserved"),
            denominator_discipline=subject.get("denominator_discipline", "subset_and_full_separated"),
            reference_stability=subject.get("reference_stability", "frozen_gated_stable"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "net_decomposition": r.net_decomposition,
            "parent_preservation": r.parent_preservation,
            "denominator_discipline": r.denominator_discipline,
            "reference_stability": r.reference_stability, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(net_decomposition="rescue_minus_regression",
                parent_preservation="offregion_preserved",
                denominator_discipline="subset_and_full_separated",
                reference_stability="frozen_gated_stable")
    cases = {
        "r0_literal_string": ({**good, "net_decomposition": "maybe"}, "flag", "NIA.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "parent_preservation": 1}, "flag", "NIA.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "denominator_discipline": None}, "flag", "NIA.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "reference_stability": True}, "flag", "NIA.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "net_decomposition": "gross"}, "flag", "NIA.INVALID_INPUT"),
        "r1_gross_gain": ({**good, "net_decomposition": "gross_gain_only"}, "flag", "NIA.GROSS_GAIN_ONLY"),
        "r1_rescue_only": ({**good, "net_decomposition": "rescue_only"}, "flag", "NIA.GROSS_GAIN_ONLY"),
        "r2_full_replace": ({**good, "parent_preservation": "full_replace"}, "flag", "NIA.PARENT_OVERWRITTEN"),
        "r2_unaddressed": ({**good, "parent_preservation": "preservation_unaddressed"}, "flag", "NIA.PARENT_OVERWRITTEN"),
        "r3_subset_as_full": ({**good, "denominator_discipline": "subset_as_full"}, "flag", "NIA.SUBSET_AS_FULL"),
        "r3_oracle_as_live": ({**good, "denominator_discipline": "oracle_as_live"}, "flag", "NIA.ORACLE_AS_LIVE"),
        "r4_drifting": ({**good, "reference_stability": "drifting_reference"}, "flag", "NIA.DRIFTING_REFERENCE"),
        "r4_single_signal": ({**good, "reference_stability": "single_signal_freeze"}, "flag", "NIA.SINGLE_SIGNAL_FREEZE"),
        "r5_all_good": (good, "ok", "NIA_CONTRIBUTION_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_contribution("live:" + name, **kwargs)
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
