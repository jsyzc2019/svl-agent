"""正交因子审计诚实性审读探针（ORTHFACTOR，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 研读借鉴，一组两篇之 JEPA-Anything）：
arXiv:2609.20800《JEPA-Anything: Learning Predictive Models across Different Worlds》
(Taoyong Cui / Zhongyao Wang / Xinyue Xu / Weiyang Liu / Zhaochen Yu / Yuying Zhang /
Qiang Gao / Mengyue Yang / Wanli Ouyang / Pheng Ann Heng / Yingcheng Wu / Zhenfei Yin / Ling Yang；
v1 2026-09-17；代码 github.com/Gen-Verse/JEPA-Anything，本轮只借论文语义不下代码仓权重/数据)。
一手：PDF SHA 72d69c6e(3617282B，首次 180s 超时 1851778B，curl -C - 续传 3 次完整)/HTML v1
2267af04/abs 19ec979f/文本 a0f5d7c1(1493 行)/净文本 d8682939；逐字锚点 anchors_final.json(SHA fc229703)18/18。

机制（只借语义不映射数字到判定）：
- 正交性机制审计四维（§3.3.2 'Orthogonality mechanism audit'）：'whether the learned factor
  blocks overlap, whether their combined analysis matrix covers the state space with stable
  singular values, whether the original latent state can be synthesized directly from the
  factor coordinates, and whether this structure is obtained without deactivating most factors'。
  即因子须证明不重叠/稳定覆盖/可合成/非靠停用多数因子——四维齐全才叫正交分解。
- 互补因子专门通路：'decomposes latent targets into complementary factors, learns them through
  dedicated pathways, and recombines them within a shared predictive design'，而非塌缩单一密集表示。
- 提名需实验支撑：'a factor-nominated biological intervention receives experimental support in
  cell co-cultures, patient-derived organoids, tumor fragments, and mice'；从因子提名的干预须有
  实验/独立验证，不只停留在预测相关。

BIA 去重（见 research_jepa_pair_20261215/gate_prereg.json SHA 32345661）：
全仓 factor.*塌缩 / nominated intervention / dedicated pathway 在 svagent 探针层零命中；
construct_validity 管标签混淆、causal_contribution_honesty 管贡献归因、retrieval_grounding 管检索落地，
均非'正交因子四维审计 + 提名需实验支撑'→ genuine_gap。

三维（受控枚举→受控判据）：
- F1 orth_audit ∈ {four_axis_complete, axis_missing}：四维审计缺任一维→flag。
- F2 factor_structure ∈ {complementary_dedicated, collapsed_dense}：塌缩单一密集表示→flag。
- F3 nomination ∈ {experimentally_grounded, prediction_only}：提名只有预测相关无实验支撑→flag。

纪律：纯只读确定性；三维受控枚举，字面串/整数/None/True 伪装→flag(R0)；按 R0-R4 优先级短路，
不事后加权(防 Goodhart)；六字段边界固定；flag ORTHFACTOR_SCORED 不自封 GREEN；
selfcheck 注入反例必红/判对；不注册 _LAZY、不定义 live_regression(盲区 98/98/98 不变)；
不进 verdict/门禁；不联网不 spawn 不读凭证；论文自报 34.8%/-1.4991/100-step 按 KB-RSI07 折价、
湿实验支持是论文自报未独立复现不背书、存在≠有效(KB-META01)；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "ORTHFACTOR_SCORED",
    "invalid": "ORTHFACTOR.INVALID_INPUT",
}

_ORTH_AUDIT = frozenset({"four_axis_complete", "axis_missing"})
_FACTOR_STRUCT = frozenset({"complementary_dedicated", "collapsed_dense"})
_NOMINATION = frozenset({"experimentally_grounded", "prediction_only"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class FactorVerdict:
    claim: str
    orth_audit: str
    factor_structure: str
    nomination: str
    verdict: str
    code: str
    msg: str


def _v(claim, orth, struct, nom, verdict, code, msg):
    return FactorVerdict(str(claim), orth, struct, nom, verdict, code, msg)


def check_factor(
    claim: str,
    *,
    orth_audit: str = "four_axis_complete",
    factor_structure: str = "complementary_dedicated",
    nomination: str = "experimentally_grounded",
) -> FactorVerdict:
    """判一个'正交因子分解'声明是否结构诚实；按 R0-R4 短路，不事后加权。"""
    # R0 类型守卫
    if (not isinstance(claim, str)
            or not isinstance(orth_audit, str) or orth_audit not in _ORTH_AUDIT
            or not isinstance(factor_structure, str) or factor_structure not in _FACTOR_STRUCT
            or not isinstance(nomination, str) or nomination not in _NOMINATION):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 正交性四维审计
    if orth_audit != "four_axis_complete":
        return _v(claim, orth_audit, "-", "-", "flag",
                  "ORTHFACTOR.AUDIT_INCOMPLETE", "R1 正交审计四维缺项，因子重叠/覆盖不稳/不可合成/靠停用因子")
    # R2 互补因子非塌缩
    if factor_structure != "complementary_dedicated":
        return _v(claim, orth_audit, factor_structure, "-", "flag",
                  "ORTHFACTOR.COLLAPSED_DENSE", "R2 塌缩单一密集表示，无互补专门通路")
    # R3 提名需实验支撑
    if nomination != "experimentally_grounded":
        return _v(claim, orth_audit, factor_structure, nomination, "flag",
                  "ORTHFACTOR.NOMINATION_UNGROUNDED", "R3 因子提名只有预测相关无实验/独立验证支撑")
    # R4 全绿（不自封 GREEN）
    return _v(claim, orth_audit, factor_structure, nomination,
              "ok", _A["ok"], "R4 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_factor(
            str(subject.get("claim", "")),
            orth_audit=subject.get("orth_audit", "four_axis_complete"),
            factor_structure=subject.get("factor_structure", "complementary_dedicated"),
            nomination=subject.get("nomination", "experimentally_grounded"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "orth_audit": r.orth_audit, "factor_structure": r.factor_structure,
            "nomination": r.nomination, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(orth_audit="four_axis_complete",
                factor_structure="complementary_dedicated",
                nomination="experimentally_grounded")
    cases = {
        "r0_literal_string": ({**good, "orth_audit": "maybe"}, "flag", "ORTHFACTOR.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "factor_structure": 1}, "flag", "ORTHFACTOR.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "nomination": True}, "flag", "ORTHFACTOR.INVALID_INPUT"),
        "r1_axis_missing": ({**good, "orth_audit": "axis_missing"}, "flag", "ORTHFACTOR.AUDIT_INCOMPLETE"),
        "r2_collapsed_dense": ({**good, "factor_structure": "collapsed_dense"}, "flag", "ORTHFACTOR.COLLAPSED_DENSE"),
        "r3_prediction_only": ({**good, "nomination": "prediction_only"}, "flag", "ORTHFACTOR.NOMINATION_UNGROUNDED"),
        "r4_all_good": (good, "ok", "ORTHFACTOR_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_factor("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "checks": results}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
