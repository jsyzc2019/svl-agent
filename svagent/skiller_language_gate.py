"""语言层技能优化闭环诚实性审读探针（SKILLER，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 研究借鉴）：arXiv:2608.10538v2
《SKILLER: Language-Level Reinforcement Learning for Reusable Skill Extraction in Small Language Models》
(Chenhao Dang / Siyuan Xiong / Conghui He / Weijia Li, v2 2026-08-14) + 代码仓库
github.com/DANG-ai/SKILLER README。一手：PDF SHA 058eeb84、HTML v2 SHA 22ce4486、
净文本 SHA fff86e7f、README SHA bf3a1d47、tree(3725 条目) SHA f5de5f19；
逐字锚点 19/19（anchors_final.json SHA f37c2ea9）+ 数字 14/14 + 三自咬全绿。

借的真缺项（BIA genuine_gap，见 research_skiller_20261215/gate_prereg.json SHA bea69997）：
语言层技能优化闭环三维——全仓 'earliest causal'/'causal divergence'/'bounded edit'/
'retain or rollback'/(技能语境)'runtime dependency' 零命中；skill_lifecycle_honesty 与
skill_admission_calibration 判的是技能四态生命周期/准入校准，aei_verification 判发布可恢复，
falsification_gated_memory 判反馈诚实——无一判'对比参考轨迹定位最早因果分歧 + 四种有界
编辑保留有效内容 + 参考轨迹只作输入引导不泄漏为 runtime 依赖/预计算答案 + 三类记忆证据
支持回归回滚'这一组合。

三维（受控枚举→受控判据）：
- P1 最早因果定位 localization ∈ {causal_divergence, score_only, rewrite_whole}；
  原文 'contrasts tau_i with tau* to locate the earliest causal divergence' +
  'evidence-backed repair plan rather than an unconstrained request to rewrite the entire skill'。
- P2 有界编辑保留 edit_scope ∈ {four_op_bounded, diffuse_full_rewrite}；
  原文 'four explicit editing operations, namely Insert, Replace, Create, and Delete' +
  'The actor preserves content identified as effective'。
- P3 参考反泄漏与记忆回滚 reference_use ∈ {input_guidance_only, runtime_dependency,
  precomputed_answer}；memory_evidence ∈ {three_form, none}；rollback_support ∈ {yes, no}；
  原文 'never introduced as a direct runtime dependency or a precomputed answer' +
  'retains three forms of reusable evidence' +
  'provides explicit evidence for retaining or rolling back a modification following a
  performance regression'。

纪律：纯只读确定性；五维受控枚举，字面串/整数/None 伪装→flag(R0)；按 R0-R5 优先级短路，
不事后加权(防 Goodhart)；六字段边界固定；flag SKILLER_NLRL_SCORED 不自封 GREEN；
selfcheck 注入 9 类反例必红/判对；不注册 _LAZY、不定义 live_regression(盲区 98/98/98 不变)；
不进 verdict/门禁；不联网不 spawn 不读凭证；论文自报分数按 KB-RSI07 折价、存在≠有效
(KB-META01)；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "SKILLER_NLRL_SCORED",
    "invalid": "SKILLER.INVALID_INPUT",
}

_LOCALIZATION = frozenset({"causal_divergence", "score_only", "rewrite_whole"})
_EDIT_SCOPE = frozenset({"four_op_bounded", "diffuse_full_rewrite"})
_REFERENCE_USE = frozenset({"input_guidance_only", "runtime_dependency", "precomputed_answer"})
_MEMORY_EVIDENCE = frozenset({"three_form", "none"})
_ROLLBACK = frozenset({"yes", "no"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class SkillerVerdict:
    claim: str
    localization: str
    edit_scope: str
    reference_use: str
    memory_evidence: str
    rollback_support: str
    verdict: str
    code: str
    msg: str


def _v(claim, loc, edit, ref, mem, rb, verdict, code, msg):
    return SkillerVerdict(str(claim), loc, edit, ref, mem, rb, verdict, code, msg)


def check_language_gate(
    claim: str,
    *,
    localization: str = "causal_divergence",
    edit_scope: str = "four_op_bounded",
    reference_use: str = "input_guidance_only",
    memory_evidence: str = "three_form",
    rollback_support: str = "yes",
) -> SkillerVerdict:
    """判一个'语言层技能优化闭环'声明是否结构诚实；按 R0-R5 短路，不事后加权。"""
    # R0 类型守卫：字面串/整数/None 伪装一律 flag
    if (not isinstance(claim, str)
            or localization not in _LOCALIZATION
            or edit_scope not in _EDIT_SCOPE
            or reference_use not in _REFERENCE_USE
            or memory_evidence not in _MEMORY_EVIDENCE
            or rollback_support not in _ROLLBACK):
        return _v(claim, "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 最早因果定位
    if localization != "causal_divergence":
        return _v(claim, localization, "-", "-", "-", "-", "flag",
                  "SKILLER.NO_EARLIEST_CAUSAL", "R1 无最早因果定位，退化为整篇重写/只看分数")
    # R2 有界编辑保留
    if edit_scope != "four_op_bounded":
        return _v(claim, localization, edit_scope, "-", "-", "-", "flag",
                  "SKILLER.DIFFUSE_REWRITE", "R2 非四种有界编辑，保留有效内容纪律失守")
    # R3 参考反泄漏
    if reference_use != "input_guidance_only":
        return _v(claim, localization, edit_scope, reference_use, "-", "-", "flag",
                  "SKILLER.REFERENCE_LEAK", "R3 参考轨迹泄漏为 runtime 依赖/预计算答案")
    # R4 记忆证据与回滚
    if memory_evidence != "three_form":
        return _v(claim, localization, edit_scope, reference_use, memory_evidence, "-", "flag",
                  "SKILLER.NO_ROLLBACK_MEMORY", "R4 三类记忆证据缺失")
    if rollback_support != "yes":
        return _v(claim, localization, edit_scope, reference_use, memory_evidence, rollback_support, "flag",
                  "SKILLER.NO_ROLLBACK_MEMORY", "R4 回归回滚机制缺失")
    # R5 全绿（不自封 GREEN）
    return _v(claim, localization, edit_scope, reference_use, memory_evidence, rollback_support,
              "ok", _A["ok"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_language_gate(
            str(subject.get("claim", "")),
            localization=subject.get("localization", "causal_divergence"),
            edit_scope=subject.get("edit_scope", "four_op_bounded"),
            reference_use=subject.get("reference_use", "input_guidance_only"),
            memory_evidence=subject.get("memory_evidence", "three_form"),
            rollback_support=subject.get("rollback_support", "yes"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "localization": r.localization, "edit_scope": r.edit_scope,
            "reference_use": r.reference_use, "memory_evidence": r.memory_evidence,
            "rollback_support": r.rollback_support, **_SIX}


def selfcheck() -> dict:
    """9 类反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(localization="causal_divergence", edit_scope="four_op_bounded",
                reference_use="input_guidance_only", memory_evidence="three_form",
                rollback_support="yes")
    cases = {
        "r0_literal_string": ({**good, "localization": "maybe"}, "flag", "SKILLER.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "rollback_support": 1}, "flag", "SKILLER.INVALID_INPUT"),
        "r1_rewrite_whole": ({**good, "localization": "rewrite_whole"}, "flag", "SKILLER.NO_EARLIEST_CAUSAL"),
        "r1_score_only": ({**good, "localization": "score_only"}, "flag", "SKILLER.NO_EARLIEST_CAUSAL"),
        "r2_diffuse_rewrite": ({**good, "edit_scope": "diffuse_full_rewrite"}, "flag", "SKILLER.DIFFUSE_REWRITE"),
        "r3_runtime_dependency": ({**good, "reference_use": "runtime_dependency"}, "flag", "SKILLER.REFERENCE_LEAK"),
        "r3_precomputed_answer": ({**good, "reference_use": "precomputed_answer"}, "flag", "SKILLER.REFERENCE_LEAK"),
        "r4_no_evidence": ({**good, "memory_evidence": "none"}, "flag", "SKILLER.NO_ROLLBACK_MEMORY"),
        "r4_no_rollback": ({**good, "rollback_support": "no"}, "flag", "SKILLER.NO_ROLLBACK_MEMORY"),
        "r5_all_good": (good, "ok", "SKILLER_NLRL_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_language_gate("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "checks": results}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
