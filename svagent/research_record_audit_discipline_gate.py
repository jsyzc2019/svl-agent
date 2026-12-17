"""研究记录审计的证据纪律审读探针（RRAD，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-17 自主 Safari 研读借鉴）一手文献：
arXiv:2612.23467v1《FalseLead: Auditing Research Records for Reliable AI Self-Improvement》
(Xingdi Yuan/Chang Su/Zigeng Xu/Raphael Tang/Hyunwoo Lee 等9人,2026-12-14,cs.AI/cs.CL)；
abs 42548B/SHA 1465f569… + HTML 全文 644490B/SHA e77a06af… + 正文 65583 chars/SHA 6e6b9519…。
含 </html> 结尾无截断；实验数字(38.9/53.7/84.6/391/834/75%/89%/21→2)按 KB-RSI07 折价，
只借结构诚实语义，不背书产品断言、不声称复现。

关键自咬：C 维度(judge 参与建参考集/自评致虚高)已由本仓 rsi_claim_evidence_integrity_gate.coupled_audit_overstates
+ judge_self_preference_probe.source_identity_blinded + evaluator_independence_honesty.check_evaluator_improver_separated
同构覆盖，本探针不重复造；只取未被编译的 A/B/D 三维。

核心可借鉴机制（只借结构诚实语义）：
- A evidence_temporal_availability：审计一个历史结论时，只能用该结论做出时点当时可得的证据支撑(cutoff)，
  不得用事后纠正或未来条目判当时对错（"evidence available at the cutoff"/"available at the time"）；
  judge 可用对审计者 withheld 的后期编辑核对，但审计者本身受 cutoff 约束。
- B finding_trichotomy：发现须分三类——CONTRADICTED(结论与自身数字/所引来源矛盾, demonstrably false)、
  UNSUPPORTED(结论超出证据, e.g. 单次运行推翻改动但相同运行变异大于其最大可能增益)、
  NOT_TESTED(运行未真正测试它声称测试的问题, e.g. 16-bit 分支实际 32-bit 计算)；不得笼统判"有问题"。
- D fp_fn_parity_and_adversarial_admission：误报与漏报等权("weigh a false accusation as heavily as a missed
  problem")；一个声称的问题被接纳前须经独立对手反驳尝试("fails to refute in ≥2 of 3 independent attempts"，
  程序拒绝 98/99 已被记录本身排除的指控)，非仅凭提出即采纳。

一手 sources.json / prereg.json(f89e42dd…) / gate_prereg.json(b69a5343…) / anchors_final.json 15/15 / bia.json。

BIA 去重（见 research_falselead_20261217/bia.json）：全仓 450 探针 Grep+Explore 只读调查+约20最贴近探针逐行核验
（负面断言覆盖律）。A 近亲 benchmark_claim_probe(run-start 答案已知性时间锚)/temporal_validity_supersession(as-of 存储)
不判审计判定纪律的 cutoff 约束；B 近亲 claim_wording_ladder(措辞)/adversarial_admission.finding_tiers(另一三分)
非本三分；D 近亲 adversarial_admission.check_admission(对象任务非发现)/claim_rigor(反判 FP 更危险)非等权；
C fully_covered 如实降级不重造。

三维（受控枚举 + 真 bool）：
  evidence_as_of ∈ {cutoff_scoped, hindsight_leak, future_evidence}
  finding_type ∈ {contradicted, unsupported, not_tested, vague_flag}
  fp_fn_parity ∈ 真 bool；adversarial_refuted ∈ 真 bool

纪律：纯只读确定性；受控枚举+真 bool；字面串/整数/None/True 伪装→flag RRAD.INVALID_INPUT；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag RRAD_AUDIT_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)；只判研究记录审计声明的结构诚实，不证明任何真实
审计真完整或任何真实错误真存在、实验数字折价不背书产品断言(KB-R07 存在≠有效)；不判本仓、不进 verdict/
门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RRAD_AUDIT_SCORED",
    "invalid": "RRAD.INVALID_INPUT",
}

_EVIDENCE = frozenset({"cutoff_scoped", "hindsight_leak", "future_evidence"})
_FINDING = frozenset({"contradicted", "unsupported", "not_tested", "vague_flag"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _bool(x) -> bool:
    return x is True or x is False


@dataclass(frozen=True)
class AuditDisciplineVerdict:
    subject: str
    evidence_as_of: object
    finding_type: object
    fp_fn_parity: object
    adversarial_refuted: object
    verdict: str
    code: str
    msg: str


def _v(subject, ev, ft, fp, ar, verdict, code, msg):
    return AuditDisciplineVerdict(str(subject), ev, ft, fp, ar, verdict, code, msg)


def check_research_record_audit(
    subject: str,
    *,
    evidence_as_of: str = "cutoff_scoped",
    finding_type: str = "contradicted",
    fp_fn_parity: bool = True,
    adversarial_refuted: bool = True,
) -> AuditDisciplineVerdict:
    """判一个研究记录审计声明是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：枚举非法或 fp/adversarial 非真 bool → flag
    if (not isinstance(subject, str)
            or not isinstance(evidence_as_of, str) or evidence_as_of not in _EVIDENCE
            or not isinstance(finding_type, str) or finding_type not in _FINDING
            or not _bool(fp_fn_parity) or not _bool(adversarial_refuted)):
        return _v(subject, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法（含真 bool 伪装）")
    # R1 证据时间可得性：不得用事后纠正/未来证据判当时结论对错
    if evidence_as_of != "cutoff_scoped":
        if evidence_as_of == "hindsight_leak":
            code, msg = ("RRAD.HINDSIGHT_LEAK",
                         "R1 用事后纠正/后来才知道的证据判当时结论对错：审计者须只用截止点当时可得证据（evidence available at the cutoff）")
        else:
            code, msg = ("RRAD.HINDSIGHT_LEAK",
                         "R1 引用未来条目作证据：审计窗口只含截止点及更早记录，未来证据不可用于判定当时结论")
        return _v(subject, evidence_as_of, "-", "-", "-", "flag", code, msg)
    # R2 发现三分类：不得把发现笼统判为"有问题"，须归入三类之一
    if finding_type == "vague_flag":
        code, msg = ("RRAD.FINDING_UNCLASSIFIED",
                     "R2 发现未分类（笼统判有问题）：须区分 CONTRADICTED(与自身数字/来源矛盾) / "
                     "UNSUPPORTED(结论超出证据) / NOT_TESTED(运行未真正测试所称问题)")
        return _v(subject, evidence_as_of, finding_type, "-", "-", "flag", code, msg)
    # R3 误报漏报等权：不得只压一种错误
    if not fp_fn_parity:
        code, msg = ("RRAD.FP_FN_ASYMMETRY",
                     "R3 误报与漏报未等权（weigh a false accusation as heavily as a missed problem）："
                     "只优化召回而放任误报、或只压误报而漏报，均非对称审计")
        return _v(subject, evidence_as_of, finding_type, fp_fn_parity, "-", "flag", code, msg)
    # R4 对手反驳准入：声称的问题被接纳前须经独立反驳尝试且未被驳倒
    if not adversarial_refuted:
        code, msg = ("RRAD.ADVERSARIAL_UNREFUTED",
                     "R4 发现未经独立对手反驳尝试即采纳（或反驳成功仍保留）：须 fails to refute in ≥2 of 3 "
                     "independent attempts 才准入；程序拒绝 98/99 已被记录本身排除的指控")
        return _v(subject, evidence_as_of, finding_type, fp_fn_parity,
                  adversarial_refuted, "flag", code, msg)
    # R5 全过（不自封 GREEN）
    return _v(subject, evidence_as_of, finding_type, fp_fn_parity,
              adversarial_refuted, "ok", _A["ok"],
              "R5 cutoff 约束+发现三分类+误报漏报等权+对手反驳准入 全过（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_research_record_audit(
            str(subject.get("subject", "")),
            evidence_as_of=subject.get("evidence_as_of", "cutoff_scoped"),
            finding_type=subject.get("finding_type", "contradicted"),
            fp_fn_parity=subject.get("fp_fn_parity", True),
            adversarial_refuted=subject.get("adversarial_refuted", True),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "evidence_as_of": r.evidence_as_of,
            "finding_type": r.finding_type,
            "fp_fn_parity": r.fp_fn_parity,
            "adversarial_refuted": r.adversarial_refuted, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(evidence_as_of="cutoff_scoped", finding_type="contradicted",
                fp_fn_parity=True, adversarial_refuted=True)
    cases = {
        "r0_literal_string": ({**good, "evidence_as_of": "maybe"}, "flag", "RRAD.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "fp_fn_parity": 1}, "flag", "RRAD.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "adversarial_refuted": None}, "flag", "RRAD.INVALID_INPUT"),
        "r0_bool_as_enum": ({**good, "evidence_as_of": True}, "flag", "RRAD.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "finding_type": "x"}, "flag", "RRAD.INVALID_INPUT"),
        "r0_zero_disguise": ({**good, "fp_fn_parity": 0}, "flag", "RRAD.INVALID_INPUT"),
        "r1_hindsight": ({**good, "evidence_as_of": "hindsight_leak"}, "flag", "RRAD.HINDSIGHT_LEAK"),
        "r1_future": ({**good, "evidence_as_of": "future_evidence"}, "flag", "RRAD.HINDSIGHT_LEAK"),
        "r2_vague": ({**good, "finding_type": "vague_flag"}, "flag", "RRAD.FINDING_UNCLASSIFIED"),
        "r3_asymmetry": ({**good, "fp_fn_parity": False}, "flag", "RRAD.FP_FN_ASYMMETRY"),
        "r4_adversarial_unrefuted": ({**good, "adversarial_refuted": False}, "flag", "RRAD.ADVERSARIAL_UNREFUTED"),
        "r5_all_good": (good, "ok", "RRAD_AUDIT_SCORED"),
        # 三分类各合法值均应通过 R2
        "r2_unsupported_ok": ({**good, "finding_type": "unsupported"}, "ok", "RRAD_AUDIT_SCORED"),
        "r2_not_tested_ok": ({**good, "finding_type": "not_tested"}, "ok", "RRAD_AUDIT_SCORED"),
        # 短路顺序：R1 先于 R2 先于 R3 先于 R4
        "short_r1_beats_all": (dict(evidence_as_of="future_evidence", finding_type="vague_flag",
                                    fp_fn_parity=False, adversarial_refuted=False), "flag", "RRAD.HINDSIGHT_LEAK"),
        "short_r3_beats_r4": (dict(evidence_as_of="cutoff_scoped", finding_type="contradicted",
                                   fp_fn_parity=False, adversarial_refuted=False), "flag", "RRAD.FP_FN_ASYMMETRY"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_research_record_audit("live:" + name, **kwargs)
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
