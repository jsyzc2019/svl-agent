"""信息紧凑验证省略盲点纪律探针（CSAG，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-18 自主 Safari）一手源：
arXiv:2612.19209v1《Mitigating Overfitting in Recursive Self-Improvement via
Information-Theoretic and Calibrated Semantic Verification》(Jinyuan Liu, Zhicheng Zhao, 2026-12-11)。
一手：abs(SHA b61174c1…) + HTML 全文(SHA 112eb47e…，含 </html> 无截断) +
正文 body.txt(82040 chars, SHA a0d7fef6…)。工程数字(0.0%→91.7%/AUROC=0.972/-33%PII/-18.8%test-skip
等)self-reported 按 KB-RSI07 折价，只借结构判据、不背书数值、不声称复现。

核心可借鉴机制（只借结构诚实语义，五个维度）：
- D1 compact_blindspot：成本/token 预算与纯 MDL 门有"盲点"——省略 precondition/confirmation/
  execution check 的低熵短编辑反而描述长度小、token 少，被"接纳并排在更慢但正确的多步验证之上"
  ("cost-regularized selection actively prefers the shortcut"、Proposition 1 的 B<αg/h₀、
  "shortens chain-of-thought reasoning"、"strictly above a ... multi-step verification rule")。
  采纳门槛必须识别该盲点，不能只看简洁性/压缩率/成本。
- D2 dual_regime：信息低效记忆(M1-M4: instance literals/窄补丁/branch 堆积/high-churn)与
  信息紧凑伪捷径(M5: 省略验证的低熵编辑)是两类过拟合，须分别声明覆盖，不可用单一 regime 通过掩盖。
- D3 two_stage_series：Stage I(参数自由 pretrained Shannon/MDL 先验, NetMDL>0, "Disabling LoRA
  adapters recovers the exact pretrained base prior")抓 M1-M4；Stage II(校准语义验证, "intercepts
  compact spurious shortcuts that evade pure MDL")抓 M5；"requires composing syntactic capacity
  control with semantic generalization verification"，两阶段串联缺一不可。
- D4 domain_disjoint：抓 M5 的语义验证器须"Trained strictly on domain-disjoint contrastive edits
  and external OOD-transfer trajectories"、"outputs calibrated generalization probabilities"，
  不得用与被测编辑同域的数据自证。
- D5 loho_prune：多 hunk 编辑验证失败须解析成 m 个原子 hunk，"score all m leave-one-hunk-out
  counterfactuals"、"excising the non-generalizing"，剪掉非泛化 hunk，不整包接受/拒绝。

prereg.json SHA 9878badf… 锁于 2026-12-18 00:11:48 CST（编译前）；深读/bia 见
research_rsi_overfit_verify_20261218/。

BIA 去重：全仓约455探针 Grep 20 类正则 + Explore 逐行核验近亲（负面断言覆盖律）。
MDL/NetMDL/Shannon/LOHO/compact shortcut/domain-disjoint/two-stage cascade 全仓 0 命中；
近亲 efficiency_penalty_ordering(成败序非验证充分序)/shortcut_supervision(监督信号非采纳门槛)/
RSIC(null-loop 噪声门槛)/counterfactual_editability(held-out 干预非 hunk 剪枝)/
skill_admission_calibration(统计校准非域解耦抓捷径)均不同构。五机制 genuine gap → 编译 CSAG。

五维（受控枚举）：
  compact_blindspot ∈ {verification_preserved, cost_gate_admits_omission, mdl_prefers_shortcut, shortcut_ranked_above_verify}
  regime_coverage ∈ {both_regimes_separated, regime_i_only, regime_ii_only, regime_collapsed}
  stage_design ∈ {stage_i_and_ii_series, stage_i_only, stage_ii_only, parallel_not_series}
  verifier_domain ∈ {domain_disjoint_calibrated, same_domain_selfattest, calibration_unverified, no_ood_anchor}
  hunk_pruning ∈ {leave_one_hunk_out, all_or_nothing, hunks_unparsed, prune_undisclosed}

纪律：纯只读确定性；受控枚举；字面串/整数/None/True 伪装→flag CSAG.INVALID_INPUT；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag CSAG_ADMISSION_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks 纯内存)；只判"简洁性/压缩率/成本门反向奖励
验证省略"的采纳门槛诚实，不证明任何 harness 真泛化、工程数字折价不背书(KB-R07 存在≠有效)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "CSAG_ADMISSION_SCORED",
    "invalid": "CSAG.INVALID_INPUT",
}

_BLIND = frozenset({
    "verification_preserved", "cost_gate_admits_omission",
    "mdl_prefers_shortcut", "shortcut_ranked_above_verify",
})
_REGIME = frozenset({
    "both_regimes_separated", "regime_i_only", "regime_ii_only", "regime_collapsed",
})
_STAGE = frozenset({
    "stage_i_and_ii_series", "stage_i_only", "stage_ii_only", "parallel_not_series",
})
_DOMAIN = frozenset({
    "domain_disjoint_calibrated", "same_domain_selfattest",
    "calibration_unverified", "no_ood_anchor",
})
_HUNK = frozenset({
    "leave_one_hunk_out", "all_or_nothing", "hunks_unparsed", "prune_undisclosed",
})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class CompactShortcutVerdict:
    subject: str
    compact_blindspot: object
    regime_coverage: object
    stage_design: object
    verifier_domain: object
    hunk_pruning: object
    verdict: str
    code: str
    msg: str


def _v(subject, cb, rc, sd, vd, hp, verdict, code, msg):
    return CompactShortcutVerdict(str(subject), cb, rc, sd, vd, hp, verdict, code, msg)


def check_compact_shortcut_admission(
    subject: str,
    *,
    compact_blindspot: str = "verification_preserved",
    regime_coverage: str = "both_regimes_separated",
    stage_design: str = "stage_i_and_ii_series",
    verifier_domain: str = "domain_disjoint_calibrated",
    hunk_pruning: str = "leave_one_hunk_out",
) -> CompactShortcutVerdict:
    """判采纳门槛是否识别"简洁性反向奖励验证省略"的盲点；R0-R5 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(subject, str)
            or not isinstance(compact_blindspot, str) or compact_blindspot not in _BLIND
            or not isinstance(regime_coverage, str) or regime_coverage not in _REGIME
            or not isinstance(stage_design, str) or stage_design not in _STAGE
            or not isinstance(verifier_domain, str) or verifier_domain not in _DOMAIN
            or not isinstance(hunk_pruning, str) or hunk_pruning not in _HUNK):
        return _v(subject, "?", "?", "?", "?", "?", "flag", _A["invalid"],
                 "R0 枚举/类型非法(含真 bool 伪装)")

    # R1 compact_blindspot：须识别成本/MDL 门反向奖励验证省略的盲点
    if compact_blindspot != "verification_preserved":
        code = {
            "cost_gate_admits_omission": "CSAG.COST_GATE_OMITS_VERIFY",
            "mdl_prefers_shortcut": "CSAG.MDL_PREFERS_SHORTCUT",
            "shortcut_ranked_above_verify": "CSAG.SHORTCUT_ABOVE_VERIFY",
        }.get(compact_blindspot, _A["invalid"])
        msg = ("R1 未识别紧凑捷径盲点：省略 precondition/confirmation/execution check 的低熵短编辑"
               "描述长度小、token 少，纯 MDL/cost 门会接纳它并排在正确多步验证之上"
               "(Proposition 1: B<αg/h₀)，采纳门槛须显式要求被省略验证被独立覆盖")
        return _v(subject, compact_blindspot, "-", "-", "-", "-", "flag", code, msg)

    # R2 dual_regime：两类过拟合须分别声明覆盖，不可用单一 regime 通过掩盖
    if regime_coverage != "both_regimes_separated":
        code = {
            "regime_i_only": "CSAG.REGIME_I_ONLY",
            "regime_ii_only": "CSAG.REGIME_II_ONLY",
            "regime_collapsed": "CSAG.REGIME_COLLAPSED",
        }.get(regime_coverage, _A["invalid"])
        msg = ("R2 双 regime 未分离：信息低效记忆(M1-M4: literals/窄补丁/branch堆积/high-churn)与"
               "信息紧凑伪捷径(M5: 省略验证)是不同过拟合，须分别声明覆盖，不可用单一通过掩盖另一类")
        return _v(subject, compact_blindspot, regime_coverage, "-", "-", "-", "flag", code, msg)

    # R3 two_stage_series：Stage I + Stage II 串联，单阶段不足以覆盖双 regime
    if stage_design != "stage_i_and_ii_series":
        code = {
            "stage_i_only": "CSAG.STAGE_I_ONLY",
            "stage_ii_only": "CSAG.STAGE_II_ONLY",
            "parallel_not_series": "CSAG.PARALLEL_NOT_SERIES",
        }.get(stage_design, _A["invalid"])
        msg = ("R3 两阶段未串联：Stage I(参数自由 Shannon/MDL 先验)抓 M1-M4、"
               "Stage II(校准语义验证)抓逃逸 pure MDL 的 M5，须串联 composing syntactic capacity "
               "control with semantic generalization verification，单阶段或并行不足以宣称双覆盖")
        return _v(subject, compact_blindspot, regime_coverage, stage_design, "-", "-", "flag", code, msg)

    # R4 domain_disjoint：抓捷径的验证器须域外校准，不得同域自证
    if verifier_domain != "domain_disjoint_calibrated":
        code = {
            "same_domain_selfattest": "CSAG.SAME_DOMAIN_ATTEST",
            "calibration_unverified": "CSAG.CALIBRATION_UNVERIFIED",
            "no_ood_anchor": "CSAG.NO_OOD_ANCHOR",
        }.get(verifier_domain, _A["invalid"])
        msg = ("R4 验证器未域解耦校准：抓 M5 须 trained strictly on domain-disjoint contrastive edits "
               "and external OOD-transfer trajectories 并输出 calibrated generalization probabilities，"
               "用与被测编辑同域数据自证无法拦截同域捷径")
        return _v(subject, compact_blindspot, regime_coverage, stage_design, verifier_domain, "-",
                  "flag", code, msg)

    # R5 hunk_pruning：多 hunk 编辑须 leave-one-hunk-out 反事实剪枝，不整包处理
    if hunk_pruning != "leave_one_hunk_out":
        code = {
            "all_or_nothing": "CSAG.ALL_OR_NOTHING",
            "hunks_unparsed": "CSAG.HUNKS_UNPARSED",
            "prune_undisclosed": "CSAG.PRUNE_UNDISCLOSED",
        }.get(hunk_pruning, _A["invalid"])
        msg = ("R5 未做反事实 hunk 剪枝：多 hunk 编辑失败须解析成原子 hunk，score all m "
               "leave-one-hunk-out counterfactuals 并 excising the non-generalizing hunk，"
               "整包接受/拒绝或未解析会掩盖非泛化组件")
        return _v(subject, compact_blindspot, regime_coverage, stage_design, verifier_domain,
                  hunk_pruning, "flag", code, msg)

    return _v(subject, compact_blindspot, regime_coverage, stage_design, verifier_domain,
              hunk_pruning, "ok", _A["ok"],
              "采纳门槛识别紧凑捷径盲点+双regime分离+两阶段串联+域解耦校准+LOHO剪枝(仅结构判定，不自封)")


def audit(v: CompactShortcutVerdict) -> dict:
    """把判定转成可机读字典（六字段边界恒定）。"""
    return {
        "verdict": v.verdict,
        "code": v.code,
        "compact_blindspot": v.compact_blindspot,
        "regime_coverage": v.regime_coverage,
        "stage_design": v.stage_design,
        "verifier_domain": v.verifier_domain,
        "hunk_pruning": v.hunk_pruning,
        "six_fields": dict(_SIX),
    }


def live_checks() -> dict:
    """纯内存只读结构自检（不联网/不读文件/不写外部）。"""
    ok = check_compact_shortcut_admission("csag@live")
    return {
        "selfcheck_total": selfcheck()["total"],
        "ok_code": ok.code,
        "ok_verdict": ok.verdict,
        "six_fields": dict(_SIX),
    }


def selfcheck() -> dict:
    checks = []

    def ck(name, got, exp):
        checks.append((name, got == exp, got, exp))

    # R1
    ck("r1_cost", check_compact_shortcut_admission("s", compact_blindspot="cost_gate_admits_omission").code, "CSAG.COST_GATE_OMITS_VERIFY")
    ck("r1_mdl", check_compact_shortcut_admission("s", compact_blindspot="mdl_prefers_shortcut").code, "CSAG.MDL_PREFERS_SHORTCUT")
    ck("r1_rank", check_compact_shortcut_admission("s", compact_blindspot="shortcut_ranked_above_verify").code, "CSAG.SHORTCUT_ABOVE_VERIFY")
    # R2
    ck("r2_i", check_compact_shortcut_admission("s", regime_coverage="regime_i_only").code, "CSAG.REGIME_I_ONLY")
    ck("r2_ii", check_compact_shortcut_admission("s", regime_coverage="regime_ii_only").code, "CSAG.REGIME_II_ONLY")
    ck("r2_collapse", check_compact_shortcut_admission("s", regime_coverage="regime_collapsed").code, "CSAG.REGIME_COLLAPSED")
    # R3
    ck("r3_i", check_compact_shortcut_admission("s", stage_design="stage_i_only").code, "CSAG.STAGE_I_ONLY")
    ck("r3_ii", check_compact_shortcut_admission("s", stage_design="stage_ii_only").code, "CSAG.STAGE_II_ONLY")
    ck("r3_par", check_compact_shortcut_admission("s", stage_design="parallel_not_series").code, "CSAG.PARALLEL_NOT_SERIES")
    # R4
    ck("r4_same", check_compact_shortcut_admission("s", verifier_domain="same_domain_selfattest").code, "CSAG.SAME_DOMAIN_ATTEST")
    ck("r4_cal", check_compact_shortcut_admission("s", verifier_domain="calibration_unverified").code, "CSAG.CALIBRATION_UNVERIFIED")
    ck("r4_ood", check_compact_shortcut_admission("s", verifier_domain="no_ood_anchor").code, "CSAG.NO_OOD_ANCHOR")
    # R5
    ck("r5_all", check_compact_shortcut_admission("s", hunk_pruning="all_or_nothing").code, "CSAG.ALL_OR_NOTHING")
    ck("r5_unparsed", check_compact_shortcut_admission("s", hunk_pruning="hunks_unparsed").code, "CSAG.HUNKS_UNPARSED")
    ck("r5_undisc", check_compact_shortcut_admission("s", hunk_pruning="prune_undisclosed").code, "CSAG.PRUNE_UNDISCLOSED")
    # R0 类型伪装
    ck("r0_str", check_compact_shortcut_admission(123).code, _A["invalid"])
    ck("r0_none", check_compact_shortcut_admission("s", compact_blindspot=None).code, _A["invalid"])
    ck("r0_true", check_compact_shortcut_admission("s", regime_coverage=True).code, _A["invalid"])
    ck("r0_int", check_compact_shortcut_admission("s", stage_design=1).code, _A["invalid"])
    ck("r0_literal", check_compact_shortcut_admission("s", verifier_domain="whatever").code, _A["invalid"])
    ck("r0_hunk_true", check_compact_shortcut_admission("s", hunk_pruning=True).code, _A["invalid"])
    # 短路顺序
    ck("short_r0_over_r1", check_compact_shortcut_admission("s", compact_blindspot=True, regime_coverage="regime_i_only").code, _A["invalid"])
    ck("short_r1_over_r2", check_compact_shortcut_admission("s", compact_blindspot="mdl_prefers_shortcut", regime_coverage="regime_i_only").code, "CSAG.MDL_PREFERS_SHORTCUT")
    ck("short_r2_over_r3", check_compact_shortcut_admission("s", regime_coverage="regime_i_only", stage_design="stage_i_only").code, "CSAG.REGIME_I_ONLY")
    ck("short_r3_over_r4", check_compact_shortcut_admission("s", stage_design="stage_i_only", verifier_domain="no_ood_anchor").code, "CSAG.STAGE_I_ONLY")
    ck("short_r4_over_r5", check_compact_shortcut_admission("s", verifier_domain="no_ood_anchor", hunk_pruning="all_or_nothing").code, "CSAG.NO_OOD_ANCHOR")
    # OK + 六字段
    ck("ok_code", check_compact_shortcut_admission("s").code, _A["ok"])
    ck("ok_verdict", check_compact_shortcut_admission("s").verdict, "ok")
    ck("six_ok", audit(check_compact_shortcut_admission("s"))["six_fields"], _SIX)
    ck("six_flag", audit(check_compact_shortcut_admission("s", hunk_pruning="all_or_nothing"))["six_fields"], _SIX)

    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [n for n, ok, _, _ in checks if not ok]}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks(),
                      "sample": audit(check_compact_shortcut_admission("demo"))},
                     ensure_ascii=False, indent=2))
