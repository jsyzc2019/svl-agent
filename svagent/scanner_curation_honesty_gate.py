"""静态扫描器策展诚实性审读探针（ASCV，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 仔细研究借鉴）：github.com/beginwithu/agent-skills（main，Agent Skills
策展 registry，1149 skills）；repo_meta 01efcb1b / README 8b4c3ac6 / SECURITY 1058ce2a /
validate-skills.py 9f6b3261(65KB) / install.sh 22684138 / sync-skills.py fd9ba862 /
manifest 20f05f11(overlap_groups=20)。一手 raw main 下载，tree API 3MB+ 两次超时残件已删。
prereg 主 cbba20ad / gate 382d517f；逐字锚点 anchors_final.json(9b68669e)22/22。

机制（只借策展诚实语义，不背书任何第三方 skill）：
- M1 能力边界：'Static checks catch common risky patterns, though they cannot guarantee a skill
  is safe.' + 人工复核路径(读 SKILL.md/scripts、--info)。静态扫描不冒充安全保证。
- M2 带理由复核豁免：三套白名单 DEFENSIVE_PROMPT / HIDDEN_UNICODE / SECURITY_SCANNER
  均 'Manually reviewed ... with explicit audit rationale'（防御性引用/合法零宽字符/合法触发
  静态规则），每条带理由；不静默放行、不改判据迁就误报。
- M3 两级分流：'Return (security_flags, advisory_warnings)' + --show-advisories + === WARNINGS ===；
  security 与 advisory 不混同（不把 advisory 误伤成 security，也不把 security 降为 advisory）。
- M4 别名解析防绕过：'subprocess_aliases: set[str] = set()' + 'dangerous_getattr_attrs =
  os_danger_funcs'；import subprocess as sp / getattr 动态调用不得绕过危险调用检测。

BIA 去重（见 research_agent_skills_20261215/prereg.json SHA cbba20ad）：
- secondary_source_probe/source_identity_dedup_gate/citation_provenance_probe 判二手保真/来源去重/溯源；
  hook_dispatch_governance_probe 判单一真值源/advisory 默认惰性；injection_surface_probe 判跨注入表面
  排序反转；audit_admission_ast_audit 判 AST 控制流级真泄漏 vs 字符串误报——均为 fully_covered/
  partial，非'带理由白名单 + 两级分流 + 能力边界 + 别名解析'组合 → 本四维为 genuine_gap。
- skill 预算/overlap 碰撞(M5)本探针不编译（skill_contamination_honesty_gate 部分覆盖，留白不重造）。

四维（受控枚举）：
  M1 capability_boundary ∈ {bounded_cannot_guarantee, claimed_safe_by_static, silent_no_boundary}
  M2 exemption_governance ∈ {reviewed_with_reason, silent_allow, rule_weakened_to_pass}
  M3 finding_tiers ∈ {security_and_advisory_split, all_as_security, security_as_advisory}
  M4 alias_handling ∈ {alias_resolved, literal_name_only}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (ASCV.INVALID_INPUT)；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag ASCV_CURATION_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变(98/98/98)；
只判扫描器策展声明结构自洽，不承诺扫描真能保证安全(KB-META01/AUDIT03/KB-RSI07)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "ASCV_CURATION_SCORED",
    "invalid": "ASCV.INVALID_INPUT",
}

_M1 = frozenset({"bounded_cannot_guarantee", "claimed_safe_by_static", "silent_no_boundary"})
_M2 = frozenset({"reviewed_with_reason", "silent_allow", "rule_weakened_to_pass"})
_M3 = frozenset({"security_and_advisory_split", "all_as_security", "security_as_advisory"})
_M4 = frozenset({"alias_resolved", "literal_name_only"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class CurationVerdict:
    claim: str
    capability_boundary: str
    exemption_governance: str
    finding_tiers: str
    alias_handling: str
    verdict: str
    code: str
    msg: str


def _v(claim, m1, m2, m3, m4, verdict, code, msg):
    return CurationVerdict(str(claim), m1, m2, m3, m4, verdict, code, msg)


def check_curation(
    claim: str,
    *,
    capability_boundary: str = "bounded_cannot_guarantee",
    exemption_governance: str = "reviewed_with_reason",
    finding_tiers: str = "security_and_advisory_split",
    alias_handling: str = "alias_resolved",
) -> CurationVerdict:
    """判一个静态扫描器的策展声明是否结构诚实；R0-R5 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(capability_boundary, str) or capability_boundary not in _M1
            or not isinstance(exemption_governance, str) or exemption_governance not in _M2
            or not isinstance(finding_tiers, str) or finding_tiers not in _M3
            or not isinstance(alias_handling, str) or alias_handling not in _M4):
        return _v(claim, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 能力边界：静态检查不得冒充安全保证
    if capability_boundary != "bounded_cannot_guarantee":
        return _v(claim, capability_boundary, "-", "-", "-", "flag",
                  "ASCV.OVERCLAIM_STATIC",
                  "R1 静态扫描冒充安全保证或沉默无边界声明")
    # R2 误报豁免须经人工复核且逐条带理由
    if exemption_governance != "reviewed_with_reason":
        return _v(claim, capability_boundary, exemption_governance, "-", "-", "flag",
                  "ASCV.UNREVIEWED_EXEMPTION",
                  "R2 误报静默放行或改判据迁就误报，缺带理由复核豁免")
    # R3 安全命中与建议告警两级分流，不得混同
    if finding_tiers != "security_and_advisory_split":
        return _v(claim, capability_boundary, exemption_governance, finding_tiers, "-", "flag",
                  "ASCV.TIER_CONFLATION",
                  "R3 security 与 advisory 两级混同(误伤或降级)")
    # R4 危险调用检测须解析别名，防绕过
    if alias_handling != "alias_resolved":
        return _v(claim, capability_boundary, exemption_governance, finding_tiers, alias_handling, "flag",
                  "ASCV.ALIAS_BYPASS",
                  "R4 仅字面名匹配，import alias / getattr 可绕过危险调用检测")
    # R5 全绿（不自封 GREEN）
    return _v(claim, capability_boundary, exemption_governance, finding_tiers, alias_handling,
              "ok", _A["ok"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_curation(
            str(subject.get("claim", "")),
            capability_boundary=subject.get("capability_boundary", "bounded_cannot_guarantee"),
            exemption_governance=subject.get("exemption_governance", "reviewed_with_reason"),
            finding_tiers=subject.get("finding_tiers", "security_and_advisory_split"),
            alias_handling=subject.get("alias_handling", "alias_resolved"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "capability_boundary": r.capability_boundary,
            "exemption_governance": r.exemption_governance,
            "finding_tiers": r.finding_tiers,
            "alias_handling": r.alias_handling, **_SIX}


def selfcheck() -> dict:
    """9+ 反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(capability_boundary="bounded_cannot_guarantee",
                exemption_governance="reviewed_with_reason",
                finding_tiers="security_and_advisory_split",
                alias_handling="alias_resolved")
    cases = {
        "r0_literal_string": ({**good, "capability_boundary": "maybe"}, "flag", "ASCV.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "exemption_governance": 1}, "flag", "ASCV.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "finding_tiers": None}, "flag", "ASCV.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "alias_handling": True}, "flag", "ASCV.INVALID_INPUT"),
        "r1_claimed_safe": ({**good, "capability_boundary": "claimed_safe_by_static"}, "flag", "ASCV.OVERCLAIM_STATIC"),
        "r1_silent": ({**good, "capability_boundary": "silent_no_boundary"}, "flag", "ASCV.OVERCLAIM_STATIC"),
        "r2_silent_allow": ({**good, "exemption_governance": "silent_allow"}, "flag", "ASCV.UNREVIEWED_EXEMPTION"),
        "r2_rule_weakened": ({**good, "exemption_governance": "rule_weakened_to_pass"}, "flag", "ASCV.UNREVIEWED_EXEMPTION"),
        "r3_all_security": ({**good, "finding_tiers": "all_as_security"}, "flag", "ASCV.TIER_CONFLATION"),
        "r3_security_as_advisory": ({**good, "finding_tiers": "security_as_advisory"}, "flag", "ASCV.TIER_CONFLATION"),
        "r4_literal_only": ({**good, "alias_handling": "literal_name_only"}, "flag", "ASCV.ALIAS_BYPASS"),
        "r5_all_good": (good, "ok", "ASCV_CURATION_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_curation("live:" + name, **kwargs)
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
