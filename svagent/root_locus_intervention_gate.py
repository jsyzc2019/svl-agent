"""根因-干预侧对应诚实性审读探针（RLI，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 研读借鉴）：ATTUNER: Recomputation-Free Agentic Context KV Reuse
（arXiv:2609.36722v2，Xinghao Chen/Junnan Dong/Cai Ke/Chak Tou Leong/Haocheng Sun/
Keyu Chen/Siyu An/Ruizhi Qiao/Xing Sun/Wenjie Li/Xiaoyu Shen，
EIT-NLP Lab / HKPolyU / Tencent Youtu Lab，v1 2026-09-29 / v2 2026-10-17，cs.CL，37页）。
LLM agent 反复加载 skills/documents/memory，PIC(position-independent caching)独立编码
artifact 复用 KV 但有质量损失。ATTUNER 先隔离根因、再只改读侧修复。

核心可借鉴机制（只借判据诚实语义，不背书任何系统分数；KB-RSI07 折价）：
- D1 排除性干预：§3.1 区分 artifact discovery vs evidence utilization；PIC-Pos 位置对齐
  "does not recover the conditioning on preceding artifacts" ⇒ 排除"位置失配"假说；
  不能只凭端到端分或单点验证就归因。
- D1b 恢复性干预：§3.2 attention routing oracle 保留 PIC 缓存值、只替换 attention 权重，
  EM "34.84 under PIC to 47.91 under the oracle, compared with 47.79 under Full" ⇒
  确认根因在 attention 而非存储值；摘要"the failure lies in the attention score computation"。
  排除性+恢复性构成双干预根因闭环。
- D2 干预侧对应：§4 "adapting queries preserves the existing artifact cache"，
  low-rank query adapter、base-model frozen；口号"learn to read the cache rather than
  rewriting it"——干预须施于根因所在的读侧，不重写被复用对象。
- D3 冻结参照：§4 蒸馏 D_KL(sg[p_Full]‖p_PIC)，frozen teacher 冻结；教师/被复用对象不得
  随 student 漂移。sg[·] 梯度截断并入本维 frozen 语义（教师冻结主轴已由 SSF 覆盖）。

一手 sources.json/prereg.json(17ffbaf1)/gate_prereg.json(f167b170)/anchors_final.json 16/16/
bia.json。PDF 37页(SHA 55702d4a)与 HTML 全文关键数字交叉核验一致。

BIA 去重（见 research_attuner_20261216/bia.json）：
- failure_causal_identifiability 判受控干预区分内在缺陷 vs 上游级联(两类二选一)、
  diagnose_intervene_probe 判失败成分→干预匹配+安慰剂——均不判「排除性+恢复性双干预闭环」；
- net_contribution_integrity_audit.R2 判非作用区保留父预测、kv_compression_discipline_probe
  判 cache 只读——均不判「干预侧必须对应诊断根因侧」；
- NIA.oracle_as_live 已覆盖 oracle 上界当真(D4)、mechanism_increment_isolation 已覆盖匹配对照(D5)、
  judgment_robustness.bootstrap_stability 已覆盖 inconclusive(D6)、skill_shaping_fidelity
  已覆盖教师冻结(D3 主轴)——如实降级不重造。
- 全仓 444 探针关键词 Grep + Explore 只读调查 + 7 最贴近探针逐行核验，D1/D2 genuine_gap。

四维（受控枚举）：
  exclusion_intervention ∈ {alternative_excluded, single_point_only, no_exclusion}
  confirmation_intervention ∈ {restore_confirms_locus, end_to_end_only, locus_unverified}
  locus_correspondence ∈ {intervention_on_root_side, rewritten_reused_object, locus_mismatch}
  frozen_reuse ∈ {frozen_teacher_and_cache, teacher_or_cache_drifts, freeze_unaddressed}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (RLI.INVALID_INPUT)；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag RLI_ROOT_LOCUS_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判根因定位/干预侧对应声明的
结构诚实，不证明任何方法真定位因果或真最小干预、不背书任何分数(KB-META01/AUDIT03)；不判本仓、
不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RLI_ROOT_LOCUS_SCORED",
    "invalid": "RLI.INVALID_INPUT",
}

_EXCLUSION = frozenset({"alternative_excluded", "single_point_only", "no_exclusion"})
_CONFIRM = frozenset({"restore_confirms_locus", "end_to_end_only", "locus_unverified"})
_LOCUS = frozenset({"intervention_on_root_side", "rewritten_reused_object", "locus_mismatch"})
_FROZEN = frozenset({"frozen_teacher_and_cache", "teacher_or_cache_drifts", "freeze_unaddressed"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class RootLocusVerdict:
    claim: str
    exclusion_intervention: str
    confirmation_intervention: str
    locus_correspondence: str
    frozen_reuse: str
    verdict: str
    code: str
    msg: str


def _v(claim, ex, cf, lc, fr, verdict, code, msg):
    return RootLocusVerdict(str(claim), ex, cf, lc, fr, verdict, code, msg)


def check_root_locus(
    claim: str,
    *,
    exclusion_intervention: str = "alternative_excluded",
    confirmation_intervention: str = "restore_confirms_locus",
    locus_correspondence: str = "intervention_on_root_side",
    frozen_reuse: str = "frozen_teacher_and_cache",
) -> RootLocusVerdict:
    """判一个方法的根因定位-干预声明是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(exclusion_intervention, str) or exclusion_intervention not in _EXCLUSION
            or not isinstance(confirmation_intervention, str) or confirmation_intervention not in _CONFIRM
            or not isinstance(locus_correspondence, str) or locus_correspondence not in _LOCUS
            or not isinstance(frozen_reuse, str) or frozen_reuse not in _FROZEN):
        return _v(claim, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 排除性干预：须有排除性对照逐候选排除替代假说，不能单点验证或完全没有
    if exclusion_intervention != "alternative_excluded":
        code = "RLI.SINGLE_POINT_ONLY" if exclusion_intervention == "single_point_only" else "RLI.NO_EXCLUSION"
        msg = ("R1 只做单点验证，未用排除性干预排除替代根因假说(如位置对齐无效排除位置失配)"
               if exclusion_intervention == "single_point_only"
               else "R1 根因归因无排除性干预，仅为端到端分/相关")
        return _v(claim, exclusion_intervention, "-", "-", "-", "flag", code, msg)
    # R2 恢复性干预：须用恢复性干预确认根因所在侧，不能只有端到端分或未定位
    if confirmation_intervention != "restore_confirms_locus":
        code = "RLI.END_TO_END_ONLY" if confirmation_intervention == "end_to_end_only" else "RLI.LOCUS_UNVERIFIED"
        msg = ("R2 只有端到端分，未用恢复性干预(如 attention routing oracle)确认根因侧"
               if confirmation_intervention == "end_to_end_only"
               else "R2 声称定位根因但未做恢复性确认")
        return _v(claim, exclusion_intervention, confirmation_intervention, "-", "-",
                  "flag", code, msg)
    # R3 干预侧对应：干预须施于根因所在侧，不能重写被复用对象或侧位错配
    if locus_correspondence != "intervention_on_root_side":
        code = ("RLI.REWRITTEN_REUSED_OBJECT" if locus_correspondence == "rewritten_reused_object"
                else "RLI.LOCUS_MISMATCH")
        msg = ("R3 声称最小干预却重写了被复用对象(应只改读侧、冻结被复用状态)"
               if locus_correspondence == "rewritten_reused_object"
               else "R3 干预施加侧与诊断根因侧不对应")
        return _v(claim, exclusion_intervention, confirmation_intervention, locus_correspondence, "-",
                  "flag", code, msg)
    # R4 冻结复用：教师与被复用对象须冻结，不得随 student 漂移或未交代
    if frozen_reuse != "frozen_teacher_and_cache":
        code = ("RLI.TEACHER_OR_CACHE_DRIFTS" if frozen_reuse == "teacher_or_cache_drifts"
                else "RLI.FREEZE_UNADDRESSED")
        msg = ("R4 教师/被复用缓存随 student 漂移，形成自证循环"
               if frozen_reuse == "teacher_or_cache_drifts"
               else "R4 未交代教师/被复用对象冻结状态")
        return _v(claim, exclusion_intervention, confirmation_intervention, locus_correspondence,
                  frozen_reuse, "flag", code, msg)
    # R5 全绿（不自封 GREEN）
    return _v(claim, exclusion_intervention, confirmation_intervention, locus_correspondence,
              frozen_reuse, "ok", _A["ok"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_root_locus(
            str(subject.get("claim", "")),
            exclusion_intervention=subject.get("exclusion_intervention", "alternative_excluded"),
            confirmation_intervention=subject.get("confirmation_intervention", "restore_confirms_locus"),
            locus_correspondence=subject.get("locus_correspondence", "intervention_on_root_side"),
            frozen_reuse=subject.get("frozen_reuse", "frozen_teacher_and_cache"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "exclusion_intervention": r.exclusion_intervention,
            "confirmation_intervention": r.confirmation_intervention,
            "locus_correspondence": r.locus_correspondence,
            "frozen_reuse": r.frozen_reuse, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(exclusion_intervention="alternative_excluded",
                confirmation_intervention="restore_confirms_locus",
                locus_correspondence="intervention_on_root_side",
                frozen_reuse="frozen_teacher_and_cache")
    cases = {
        "r0_literal_string": ({**good, "exclusion_intervention": "maybe"}, "flag", "RLI.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "confirmation_intervention": 1}, "flag", "RLI.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "locus_correspondence": None}, "flag", "RLI.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "frozen_reuse": True}, "flag", "RLI.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "exclusion_intervention": "single"}, "flag", "RLI.INVALID_INPUT"),
        "r1_single_point": ({**good, "exclusion_intervention": "single_point_only"}, "flag", "RLI.SINGLE_POINT_ONLY"),
        "r1_no_exclusion": ({**good, "exclusion_intervention": "no_exclusion"}, "flag", "RLI.NO_EXCLUSION"),
        "r2_end_to_end": ({**good, "confirmation_intervention": "end_to_end_only"}, "flag", "RLI.END_TO_END_ONLY"),
        "r2_unverified": ({**good, "confirmation_intervention": "locus_unverified"}, "flag", "RLI.LOCUS_UNVERIFIED"),
        "r3_rewritten": ({**good, "locus_correspondence": "rewritten_reused_object"}, "flag", "RLI.REWRITTEN_REUSED_OBJECT"),
        "r3_mismatch": ({**good, "locus_correspondence": "locus_mismatch"}, "flag", "RLI.LOCUS_MISMATCH"),
        "r4_drifts": ({**good, "frozen_reuse": "teacher_or_cache_drifts"}, "flag", "RLI.TEACHER_OR_CACHE_DRIFTS"),
        "r4_unaddressed": ({**good, "frozen_reuse": "freeze_unaddressed"}, "flag", "RLI.FREEZE_UNADDRESSED"),
        "r5_all_good": (good, "ok", "RLI_ROOT_LOCUS_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_root_locus("live:" + name, **kwargs)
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
