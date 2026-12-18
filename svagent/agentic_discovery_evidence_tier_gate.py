"""Agentic 科学发现证据分级纪律探针（ADET，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-18 用户指定精研）一手源：
Anthropic Claude Conjectures「Genome Gazing」开放目录（https://conjectures.claude.com/genome-gazing）
+ 技术论文 Yoon et al. 2026《Scaling agentic discovery reveals anomalous biological phenomena》。
一手：站点首页 CATALOG_HOME.txt(SHA 0056256d…) + 代表性 conjecture #31 CONJECTURE_31_EVIDENCE.txt
(SHA 1782928e…)，curl 直连 403、正文经 WebFetch 渲染落盘。站点自述"tens of thousands of candidate
discoveries"，conjecture ="supported by strong evidence, but haven't been confirmed experimentally"。
biology 事实非借鉴对象；数字(92%/37%、13/359、523/526)按 KB-RSI07 折价，只借证据分级纪律结构、不背书。

核心可借鉴机制（只借证据诚实语义，四个维度）：
- D1 conjecture_layer：agentic 输出的候选发现须分 conjecture/confirmed 两层，强证据但未实验确证者
  单列 conjecture 并带验证状态标签（Experimentally supported / Being tested / 无标签），不得与确认发现混同。
- D2 prereg_scope：同一条证据的每个分析步骤须分别标注 specified in advance / exploratory，探索性分析
  得出的结论不得当预注册确认引用（"The test of related genomes ... were specified in advance ...
  The analyses of guide complementarity and core length were exploratory"）。
- D3 chance_control：异常断言须相对 chance baseline 与阴性对照成立（观测 vs chance expected；
  reversed sites 作 control 与 chance 一致），无基线/无对照的异常不可采信。
- D4 competing_version：须显式声明能解释同一现象的竞争性机制（"binding alone could explain it"）
  并对结论版本化（"Dec 17, 2026 (version 1)"）。

prereg.json SHA b358fe7b… 锁于 2026-12-18 10:34:36 CST（编译前）；深读/bia 见
research_genome_gazing_20261218/。

BIA 去重：全仓约456探针 Grep（specified in advance/null model/competing explanation/candidate discovery
全仓 0；预注册 56 文件但无逐步 scope 标注）+ Explore 逐行核验 6 近亲（RSIC null control/RRAD finding
三分/EAWG baseline/SDVI 双侧对照/CSAG/预注册族）均不同构。M1/M3 主题近亲不同构如实降级；M2/M4 真空。
→ 编译 ADET。

四维（受控枚举）：
  conjecture_layer ∈ {conjecture_labeled_unconfirmed, conflated_with_confirmed, no_status_label, evidence_level_absent}
  prereg_scope ∈ {per_step_prereg_and_exploratory, exploratory_as_preregistered, all_unlabeled, prereg_absent}
  chance_control ∈ {baseline_and_negative_control, baseline_only, control_only, no_baseline_no_control}
  competing_version ∈ {competing_disclosed_and_versioned, competing_undisclosed, no_version, neither}

纪律：纯只读确定性；受控枚举；字面串/整数/None/True 伪装→flag ADET.INVALID_INPUT；R0-R4 短路返回，
不事后加权(防 Goodhart)；六字段边界固定；flag ADET.EVIDENCE_TIER_SCORED 不自封 GREEN；不注册 _LAZY、
不定义 live_regression(用 live_checks 纯内存)；只判候选发现证据的分层/标注/对照/坦白纪律结构诚实，
不判任何生物学发现真伪、不背书工程数字(KB-R07 存在≠有效)；不判本仓、不进 verdict/门禁、不碰冻结面、
不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "ADET.EVIDENCE_TIER_SCORED",
    "invalid": "ADET.INVALID_INPUT",
}

_LAYER = frozenset({
    "conjecture_labeled_unconfirmed", "conflated_with_confirmed",
    "no_status_label", "evidence_level_absent",
})
_SCOPE = frozenset({
    "per_step_prereg_and_exploratory", "exploratory_as_preregistered",
    "all_unlabeled", "prereg_absent",
})
_CONTROL = frozenset({
    "baseline_and_negative_control", "baseline_only",
    "control_only", "no_baseline_no_control",
})
_VERSION = frozenset({
    "competing_disclosed_and_versioned", "competing_undisclosed",
    "no_version", "neither",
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
class AgenticDiscoveryVerdict:
    subject: str
    conjecture_layer: object
    prereg_scope: object
    chance_control: object
    competing_version: object
    verdict: str
    code: str
    msg: str


def _v(subject, cl, ps, cc, cv, verdict, code, msg):
    return AgenticDiscoveryVerdict(str(subject), cl, ps, cc, cv, verdict, code, msg)


def check_agentic_discovery_evidence_tier(
    subject: str,
    *,
    conjecture_layer: str = "conjecture_labeled_unconfirmed",
    prereg_scope: str = "per_step_prereg_and_exploratory",
    chance_control: str = "baseline_and_negative_control",
    competing_version: str = "competing_disclosed_and_versioned",
) -> AgenticDiscoveryVerdict:
    """判 agentic 候选发现的证据分级纪律；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(subject, str)
            or not isinstance(conjecture_layer, str) or conjecture_layer not in _LAYER
            or not isinstance(prereg_scope, str) or prereg_scope not in _SCOPE
            or not isinstance(chance_control, str) or chance_control not in _CONTROL
            or not isinstance(competing_version, str) or competing_version not in _VERSION):
        return _v(subject, "?", "?", "?", "?", "flag", _A["invalid"],
                  "R0 枚举/类型非法(含真 bool 伪装)")

    # R1 conjecture_layer：候选发现须单列 conjecture 且带验证状态标签，不与确认发现混同
    if conjecture_layer != "conjecture_labeled_unconfirmed":
        code = {
            "conflated_with_confirmed": "ADET.CONFLATED_WITH_CONFIRMED",
            "no_status_label": "ADET.NO_STATUS_LABEL",
            "evidence_level_absent": "ADET.EVIDENCE_LEVEL_ABSENT",
        }.get(conjecture_layer, _A["invalid"])
        msg = ("R1 候选发现未分层：强证据但未实验确证者须单列 conjecture 并带验证状态标签"
               "(Experimentally supported/Being tested/无标签)，不得与确认发现混同"
               "('supported by strong evidence, but haven't been confirmed experimentally')")
        return _v(subject, conjecture_layer, "-", "-", "-", "flag", code, msg)

    # R2 prereg_scope：每个分析步骤须分别标 preregistered/exploratory，探索不得冒充预注册
    if prereg_scope != "per_step_prereg_and_exploratory":
        code = {
            "exploratory_as_preregistered": "ADET.EXPLORATORY_AS_PREREG",
            "all_unlabeled": "ADET.ALL_UNLABELED",
            "prereg_absent": "ADET.PREREG_ABSENT",
        }.get(prereg_scope, _A["invalid"])
        msg = ("R2 prereg 粒度错误：同一证据的每个分析步骤须分别标注 specified in advance/exploratory，"
               "探索性结论不得当预注册确认引用；整篇二选一、全不标注或无 prereg 均不合格"
               "('The test ... were specified in advance ... analyses ... were exploratory')")
        return _v(subject, conjecture_layer, prereg_scope, "-", "-", "flag", code, msg)

    # R3 chance_control：异常须相对 chance baseline + 阴性对照成立
    if chance_control != "baseline_and_negative_control":
        code = {
            "baseline_only": "ADET.BASELINE_ONLY",
            "control_only": "ADET.CONTROL_ONLY",
            "no_baseline_no_control": "ADET.NO_BASELINE_NO_CONTROL",
        }.get(chance_control, _A["invalid"])
        msg = ("R3 异常缺对照：观测异常须相对 chance baseline 与阴性对照同时成立"
               "(92% vs 37% by chance; reversed sites as control 523 vs 526 expected)，"
               "只有基线或只有对照不足以排除随机/伪影")
        return _v(subject, conjecture_layer, prereg_scope, chance_control, "-", "flag", code, msg)

    # R4 competing_version：须坦白竞争性解释并版本化
    if competing_version != "competing_disclosed_and_versioned":
        code = {
            "competing_undisclosed": "ADET.COMPETING_UNDISCLOSED",
            "no_version": "ADET.NO_VERSION",
            "neither": "ADET.NEITHER",
        }.get(competing_version, _A["invalid"])
        msg = ("R4 未坦白竞争解释/未版本化：须声明能解释同一现象的替代机制"
               "('binding alone could explain it')并对结论版本化('Dec 17, 2026 (version 1)')，"
               "自洽≠有效，缺替代解释或版本号不足以定性")
        return _v(subject, conjecture_layer, prereg_scope, chance_control,
                  competing_version, "flag", code, msg)

    return _v(subject, conjecture_layer, prereg_scope, chance_control,
              competing_version, "ok", _A["ok"],
              "候选发现分层+逐步prereg/exploratory标注+chance基线阴性对照+竞争解释坦白版本化(仅结构判定，不自封)")


def audit(v: AgenticDiscoveryVerdict) -> dict:
    """把判定转成可机读字典（六字段边界恒定）。"""
    return {
        "verdict": v.verdict,
        "code": v.code,
        "conjecture_layer": v.conjecture_layer,
        "prereg_scope": v.prereg_scope,
        "chance_control": v.chance_control,
        "competing_version": v.competing_version,
        "six_fields": dict(_SIX),
    }


def live_checks() -> dict:
    """纯内存只读结构自检（不联网/不读文件/不写外部）。"""
    ok = check_agentic_discovery_evidence_tier("adet@live")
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
    ck("r1_conflated", check_agentic_discovery_evidence_tier("s", conjecture_layer="conflated_with_confirmed").code, "ADET.CONFLATED_WITH_CONFIRMED")
    ck("r1_nolabel", check_agentic_discovery_evidence_tier("s", conjecture_layer="no_status_label").code, "ADET.NO_STATUS_LABEL")
    ck("r1_noevidence", check_agentic_discovery_evidence_tier("s", conjecture_layer="evidence_level_absent").code, "ADET.EVIDENCE_LEVEL_ABSENT")
    # R2
    ck("r2_explore_as_prereg", check_agentic_discovery_evidence_tier("s", prereg_scope="exploratory_as_preregistered").code, "ADET.EXPLORATORY_AS_PREREG")
    ck("r2_unlabeled", check_agentic_discovery_evidence_tier("s", prereg_scope="all_unlabeled").code, "ADET.ALL_UNLABELED")
    ck("r2_absent", check_agentic_discovery_evidence_tier("s", prereg_scope="prereg_absent").code, "ADET.PREREG_ABSENT")
    # R3
    ck("r3_baseline_only", check_agentic_discovery_evidence_tier("s", chance_control="baseline_only").code, "ADET.BASELINE_ONLY")
    ck("r3_control_only", check_agentic_discovery_evidence_tier("s", chance_control="control_only").code, "ADET.CONTROL_ONLY")
    ck("r3_none", check_agentic_discovery_evidence_tier("s", chance_control="no_baseline_no_control").code, "ADET.NO_BASELINE_NO_CONTROL")
    # R4
    ck("r4_undisclosed", check_agentic_discovery_evidence_tier("s", competing_version="competing_undisclosed").code, "ADET.COMPETING_UNDISCLOSED")
    ck("r4_noversion", check_agentic_discovery_evidence_tier("s", competing_version="no_version").code, "ADET.NO_VERSION")
    ck("r4_neither", check_agentic_discovery_evidence_tier("s", competing_version="neither").code, "ADET.NEITHER")
    # R0 类型伪装
    ck("r0_int", check_agentic_discovery_evidence_tier(123).code, _A["invalid"])
    ck("r0_none", check_agentic_discovery_evidence_tier("s", conjecture_layer=None).code, _A["invalid"])
    ck("r0_true", check_agentic_discovery_evidence_tier("s", prereg_scope=True).code, _A["invalid"])
    ck("r0_int2", check_agentic_discovery_evidence_tier("s", chance_control=1).code, _A["invalid"])
    ck("r0_literal", check_agentic_discovery_evidence_tier("s", competing_version="whatever").code, _A["invalid"])
    ck("r0_layer_true", check_agentic_discovery_evidence_tier("s", conjecture_layer=True).code, _A["invalid"])
    # 短路顺序
    ck("short_r0_over_r1", check_agentic_discovery_evidence_tier("s", conjecture_layer=True, prereg_scope="all_unlabeled").code, _A["invalid"])
    ck("short_r1_over_r2", check_agentic_discovery_evidence_tier("s", conjecture_layer="no_status_label", prereg_scope="all_unlabeled").code, "ADET.NO_STATUS_LABEL")
    ck("short_r2_over_r3", check_agentic_discovery_evidence_tier("s", prereg_scope="all_unlabeled", chance_control="baseline_only").code, "ADET.ALL_UNLABELED")
    ck("short_r3_over_r4", check_agentic_discovery_evidence_tier("s", chance_control="baseline_only", competing_version="neither").code, "ADET.BASELINE_ONLY")
    # OK + 六字段
    ck("ok_code", check_agentic_discovery_evidence_tier("s").code, _A["ok"])
    ck("ok_verdict", check_agentic_discovery_evidence_tier("s").verdict, "ok")
    ck("six_ok", audit(check_agentic_discovery_evidence_tier("s"))["six_fields"], _SIX)
    ck("six_flag", audit(check_agentic_discovery_evidence_tier("s", competing_version="neither"))["six_fields"], _SIX)

    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [n for n, ok, _, _ in checks if not ok]}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks(),
                      "sample": audit(check_agentic_discovery_evidence_tier("demo"))},
                     ensure_ascii=False, indent=2))
