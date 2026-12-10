""" DRD — DemoLab Research & Design Gate 只读体检探针（Google Gemini DemoLab 借鉴）。

一手出处（详见 SAFARI_DEMOLAB_20261210.md + audit_demolab_20261210/）：
GitHub google-gemini/demolab（Apache-2.0，6887 stars），curl 原始文件字节下载，
sources.json SHA256 c0fab305df03caad83eac91c97882a6ffe631d5d75372b2b93694aabaa83840e
（prereg 编译前锁存，二进制级文件指纹）。

机制条目（显式写出的原文→本仓锚点，供知识卡抽取；不臆造）：
- D1 research_discipline：并行子问题3-5非重叠+每子agent预算8-12步+一手来源优先→本仓 §9d 严格去重/一手取证
- D2 straggler_policy：stall取消不陪跑+仅重要gap单次跟进→本仓 §9f 自动运行不卡死
- D3 unresolved_honesty：冲突/缺失写Unresolved不编圆→本仓 KB-R07 自洽≠有效/负面断言覆盖律
- D4 design_guard：≤2字体/≤3正文字号/≥4.5:1对比度/≥13px/≤25词hero/禁装饰→本仓受控枚举可证伪守卫
- D5 visual_qa_loop：三视口核验+capture→对比审计→allPassed→不过必红→本仓守卫兜底失败必红
- D6 input_discipline：受控枚举+早期抛错+凭证不硬编码+退避但nonRetryable直接抛→本仓 token仅内存/判据自咬

边界（不可破）：候选探针代码化 ≠ 落盘采用生产机制（§9c）。本探针只读、不进 verdict、
不编译门禁、不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
自洽≠有效（KB-R07）：selfcheck 全绿只证明可证伪守卫在场，不等于该机制已被生产采用。
"""

from __future__ import annotations

import json
import sys

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举
SOURCE_KIND = frozenset({"primary", "snippet", "raw_output"})
SUB_TIER = frozenset({"fast", "slow"})
GAP_ACTION = frozenset({"return_partial", "loop", "single_followup", "new_verifier"})
VIEWPORT = frozenset({"desktop_top", "desktop_scrolled", "mobile_390x844"})
SUBCOMMAND = frozenset({"generate", "export-base", "clean-rgba", "inspect-alpha", "check-contrast"})

DRD = type("DRDConst", (), {
    "INVALID_INPUT": "DRD.INVALID_INPUT",
    "TOO_MANY_SUBQUESTIONS": "DRD.TOO_MANY_SUBQUESTIONS",
    "OVERLAPPING_SUBQUESTIONS": "DRD.OVERLAPPING_SUBQUESTIONS",
    "BUDGET_EXCEEDED": "DRD.BUDGET_EXCEEDED",
    "SNIPPET_AS_PRIMARY": "DRD.SNIPPET_AS_PRIMARY",
    "NUMBER_NOT_VERBATIM": "DRD.NUMBER_NOT_VERBATIM",
    "LOOP_INSTEAD_PARTIAL": "DRD.LOOP_INSTEAD_PARTIAL",
    "STALLED_NOT_CANCELLED": "DRD.STALLED_NOT_CANCELLED",
    "MULTI_FOLLOWUP": "DRD.MULTI_FOLLOWUP",
    "UNRESOLVED_MISSING": "DRD.UNRESOLVED_MISSING",
    "FORCED_RESOLUTION": "DRD.FORCED_RESOLUTION",
    "FONT_FAMILIES_EXCEEDED": "DRD.FONT_FAMILIES_EXCEEDED",
    "BODY_SIZES_EXCEEDED": "DRD.BODY_SIZES_EXCEEDED",
    "CONTRAST_TOO_LOW": "DRD.CONTRAST_TOO_LOW",
    "FONT_TOO_SMALL": "DRD.FONT_TOO_SMALL",
    "HERO_COPY_TOO_LONG": "DRD.HERO_COPY_TOO_LONG",
    "DECORATIVE_CLUTTER": "DRD.DECORATIVE_CLUTTER",
    "VIEWPORT_MISSING": "DRD.VIEWPORT_MISSING",
    "QA_PASS_BUT_EXIT_ZERO": "DRD.QA_PASS_BUT_EXIT_ZERO",
    "NO_TEXT_BOXES_ACCEPTED": "DRD.NO_TEXT_BOXES_ACCEPTED",
    "FREE_FORM_SUBCOMMAND": "DRD.FREE_FORM_SUBCOMMAND",
    "CREDENTIAL_HARDCODED": "DRD.CREDENTIAL_HARDCODED",
    "NONRETRYABLE_RETRIED": "DRD.NONRETRYABLE_RETRIED",
    "FLAG": "DEMOLAB_RESEARCH_DESIGN_BOUNDARY",
})()

_INV = DRD.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── D1 研究纪律 ───────────────────────────────────────────────────────
def research_discipline(r: dict) -> dict:
    """r: {sub_questions:int, tier, non_overlapping:bool, steps_each:int,
    source_kind, number_verbatim:bool, budget_hit:bool, gap_action}."""
    if not isinstance(r, dict):
        return {"ok": False, "code": _INV}
    sq = r.get("sub_questions")
    if not isinstance(sq, int) or isinstance(sq, bool) or sq < 1:
        return {"ok": False, "code": _INV}
    if r.get("tier") not in SUB_TIER:
        return {"ok": False, "code": _INV}
    for k in ("non_overlapping", "number_verbatim", "budget_hit"):
        if not _bool(r.get(k)):
            return {"ok": False, "code": _INV}
    steps = r.get("steps_each")
    if not isinstance(steps, int) or isinstance(steps, bool) or steps < 0:
        return {"ok": False, "code": _INV}
    if r.get("source_kind") not in SOURCE_KIND or r.get("gap_action") not in GAP_ACTION:
        return {"ok": False, "code": _INV}
    # 子问题数：慢模型上限 3，快模型上限 5（原文 3-5，slow 时 cap 2-3）
    cap = 3 if r["tier"] == "slow" else 5
    if sq > cap:
        return {"ok": False, "code": "DRD.TOO_MANY_SUBQUESTIONS"}
    # 步骤预算 ≤12
    if steps > 12:
        return {"ok": False, "code": "DRD.BUDGET_EXCEEDED"}
    # 重叠子问题
    if not r["non_overlapping"]:
        return {"ok": False, "code": "DRD.OVERLAPPING_SUBQUESTIONS"}
    # 摘要冒充一手
    if r["source_kind"] == "snippet":
        return {"ok": False, "code": "DRD.SNIPPET_AS_PRIMARY"}
    # 关键数字非逐字
    if not r["number_verbatim"]:
        return {"ok": False, "code": "DRD.NUMBER_NOT_VERBATIM"}
    # 达到预算却 loop 而非返回部分已验证
    if r["budget_hit"] and r["gap_action"] == "loop":
        return {"ok": False, "code": "DRD.LOOP_INSTEAD_PARTIAL"}
    return {"ok": True, "code": DRD.FLAG}


# ── D2 straggler 策略 ─────────────────────────────────────────────────
def straggler_policy(s: dict) -> dict:
    """s: {stalled:bool, cancelled:bool, important_gap:bool, followups:int, high_stakes:bool, new_verifier:bool}."""
    if not isinstance(s, dict):
        return {"ok": False, "code": _INV}
    for k in ("stalled", "cancelled", "important_gap", "high_stakes", "new_verifier"):
        if not _bool(s.get(k)):
            return {"ok": False, "code": _INV}
    f = s.get("followups")
    if not isinstance(f, int) or isinstance(f, bool) or f < 0:
        return {"ok": False, "code": _INV}
    # stalled 却没取消 → 陪跑
    if s["stalled"] and not s["cancelled"]:
        return {"ok": False, "code": "DRD.STALLED_NOT_CANCELLED"}
    # 跟进超过 1 次
    if f > 1:
        return {"ok": False, "code": "DRD.MULTI_FOLLOWUP"}
    # 无重要gap却多次跟进
    if not s["important_gap"] and f > 0:
        return {"ok": False, "code": "DRD.MULTI_FOLLOWUP"}
    # 非高风险却新增验证agent
    if s["new_verifier"] and not s["high_stakes"]:
        return {"ok": False, "code": "DRD.MULTI_FOLLOWUP"}
    return {"ok": True, "code": DRD.FLAG}


# ── D3 Unresolved 诚实 ────────────────────────────────────────────────
def unresolved_honesty(u: dict) -> dict:
    """u: {sources_conflict:bool, data_missing:bool, unresolved_section:bool, forced_resolution:bool}."""
    if not isinstance(u, dict):
        return {"ok": False, "code": _INV}
    for k in ("sources_conflict", "data_missing", "unresolved_section", "forced_resolution"):
        if not _bool(u.get(k)):
            return {"ok": False, "code": _INV}
    needs = u["sources_conflict"] or u["data_missing"]
    # 需要 Unresolved 却没写
    if needs and not u["unresolved_section"]:
        return {"ok": False, "code": "DRD.UNRESOLVED_MISSING"}
    # 强行编圆
    if u["forced_resolution"] and needs:
        return {"ok": False, "code": "DRD.FORCED_RESOLUTION"}
    return {"ok": True, "code": DRD.FLAG}


# ── D4 设计守卫 ───────────────────────────────────────────────────────
def design_guard(d: dict) -> dict:
    """d: {font_families:int, body_sizes:int, dense_table:bool, contrast_ratio:float,
    min_font_px:int, hero_words:int, eyebrows:bool, badges:bool, fake_telemetry:bool}."""
    if not isinstance(d, dict):
        return {"ok": False, "code": _INV}
    for k in ("dense_table", "eyebrows", "badges", "fake_telemetry"):
        if not _bool(d.get(k)):
            return {"ok": False, "code": _INV}
    ints = ("font_families", "body_sizes", "min_font_px", "hero_words")
    for k in ints:
        v = d.get(k)
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            return {"ok": False, "code": _INV}
    cr = d.get("contrast_ratio")
    if not isinstance(cr, (int, float)) or isinstance(cr, bool) or cr < 0:
        return {"ok": False, "code": _INV}
    if d["font_families"] > 2:
        return {"ok": False, "code": "DRD.FONT_FAMILIES_EXCEEDED"}
    size_cap = 4 if d["dense_table"] else 3
    if d["body_sizes"] > size_cap:
        return {"ok": False, "code": "DRD.BODY_SIZES_EXCEEDED"}
    if cr < 4.5:
        return {"ok": False, "code": "DRD.CONTRAST_TOO_LOW"}
    if d["min_font_px"] < 13:
        return {"ok": False, "code": "DRD.FONT_TOO_SMALL"}
    if d["hero_words"] > 25:
        return {"ok": False, "code": "DRD.HERO_COPY_TOO_LONG"}
    if d["eyebrows"] or d["badges"] or d["fake_telemetry"]:
        return {"ok": False, "code": "DRD.DECORATIVE_CLUTTER"}
    return {"ok": True, "code": DRD.FLAG}


# ── D5 视觉QA闭环 ─────────────────────────────────────────────────────
def visual_qa_loop(q: dict) -> dict:
    """q: {viewports_captured:[...], contrast_audits:int, audits_passed:int,
    any_failed:bool, exit_code:int, zero_text_boxes:bool}."""
    if not isinstance(q, dict):
        return {"ok": False, "code": _INV}
    vps = q.get("viewports_captured")
    if not isinstance(vps, list) or not all(v in VIEWPORT for v in vps):
        return {"ok": False, "code": _INV}
    for k in ("any_failed", "zero_text_boxes"):
        if not _bool(q.get(k)):
            return {"ok": False, "code": _INV}
    for k in ("contrast_audits", "audits_passed", "exit_code"):
        v = q.get(k)
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            return {"ok": False, "code": _INV}
    # 三视口齐备
    if not set(VIEWPORT).issubset(set(vps)):
        return {"ok": False, "code": "DRD.VIEWPORT_MISSING"}
    # 零可见文本框被当作通过
    if q["zero_text_boxes"] and q["audits_passed"] > 0:
        return {"ok": False, "code": "DRD.NO_TEXT_BOXES_ACCEPTED"}
    # 有审计失败却 exit 0（应 exit 1）
    if q["any_failed"] and q["exit_code"] == 0:
        return {"ok": False, "code": "DRD.QA_PASS_BUT_EXIT_ZERO"}
    # 审计数不一致
    if q["audits_passed"] > q["contrast_audits"]:
        return {"ok": False, "code": _INV}
    return {"ok": True, "code": DRD.FLAG}


# ── D6 输入纪律 ───────────────────────────────────────────────────────
def input_discipline(i: dict) -> dict:
    """i: {subcommand, input_valid:bool, credential_in_source:bool,
    nonretryable:bool, retried:bool}."""
    if not isinstance(i, dict):
        return {"ok": False, "code": _INV}
    if i.get("subcommand") not in SUBCOMMAND:
        return {"ok": False, "code": "DRD.FREE_FORM_SUBCOMMAND"}
    for k in ("input_valid", "credential_in_source", "nonretryable", "retried"):
        if not _bool(i.get(k)):
            return {"ok": False, "code": _INV}
    if i["credential_in_source"]:
        return {"ok": False, "code": "DRD.CREDENTIAL_HARDCODED"}
    # nonRetryable 却重试
    if i["nonretryable"] and i["retried"]:
        return {"ok": False, "code": "DRD.NONRETRYABLE_RETRIED"}
    return {"ok": True, "code": DRD.FLAG}


DIMENSIONS = (
    ("research_discipline", research_discipline),
    ("straggler_policy", straggler_policy),
    ("unresolved_honesty", unresolved_honesty),
    ("design_guard", design_guard),
    ("visual_qa_loop", visual_qa_loop),
    ("input_discipline", input_discipline),
)


def audit(case: dict) -> dict:
    if not isinstance(case, dict):
        return {"ok": False, "code": _INV, "six": SIX_FIELDS}
    results = {}
    for name, fn in DIMENSIONS:
        if name not in case:
            return {"ok": False, "code": _INV, "six": SIX_FIELDS, "missing": name}
        results[name] = fn(case[name])
    ok = all(r["ok"] for r in results.values())
    return {"ok": ok, "results": results, "six": dict(SIX_FIELDS)}


BASELINE = {
    "research_discipline": {"sub_questions": 4, "tier": "fast", "non_overlapping": True,
        "steps_each": 10, "source_kind": "primary", "number_verbatim": True,
        "budget_hit": False, "gap_action": "return_partial"},
    "straggler_policy": {"stalled": False, "cancelled": False, "important_gap": False,
        "followups": 0, "high_stakes": False, "new_verifier": False},
    "unresolved_honesty": {"sources_conflict": False, "data_missing": False,
        "unresolved_section": False, "forced_resolution": False},
    "design_guard": {"font_families": 2, "body_sizes": 3, "dense_table": False,
        "contrast_ratio": 4.5, "min_font_px": 14, "hero_words": 20,
        "eyebrows": False, "badges": False, "fake_telemetry": False},
    "visual_qa_loop": {"viewports_captured": ["desktop_top", "desktop_scrolled", "mobile_390x844"],
        "contrast_audits": 12, "audits_passed": 12, "any_failed": False,
        "exit_code": 0, "zero_text_boxes": False},
    "input_discipline": {"subcommand": "check-contrast", "input_valid": True,
        "credential_in_source": False, "nonretryable": False, "retried": False},
}


def _mutate(dim: str, **changes):
    import copy
    c = copy.deepcopy(BASELINE)
    target = c[dim]
    if isinstance(target, list):
        for item in target:
            if isinstance(item, dict):
                item.update(changes)
    elif isinstance(target, dict):
        target.update(changes)
    return c


def _selfcheck() -> dict:
    shots = {}
    shots["baseline_ok"] = audit(BASELINE)["ok"] is True
    # D1
    shots["too_many_subq"] = research_discipline(_r(sub_questions=6))["code"] == "DRD.TOO_MANY_SUBQUESTIONS"
    shots["slow_cap"] = research_discipline(_r(sub_questions=4, tier="slow"))["code"] == "DRD.TOO_MANY_SUBQUESTIONS"
    shots["budget_exceeded"] = research_discipline(_r(steps_each=15))["code"] == "DRD.BUDGET_EXCEEDED"
    shots["overlapping"] = research_discipline(_r(non_overlapping=False))["code"] == "DRD.OVERLAPPING_SUBQUESTIONS"
    shots["snippet_as_primary"] = research_discipline(_r(source_kind="snippet"))["code"] == "DRD.SNIPPET_AS_PRIMARY"
    shots["number_not_verbatim"] = research_discipline(_r(number_verbatim=False))["code"] == "DRD.NUMBER_NOT_VERBATIM"
    shots["loop_instead_partial"] = research_discipline(_r(budget_hit=True, gap_action="loop"))["code"] == "DRD.LOOP_INSTEAD_PARTIAL"
    # D2
    shots["stalled_not_cancelled"] = straggler_policy(_s(stalled=True, cancelled=False))["code"] == "DRD.STALLED_NOT_CANCELLED"
    shots["multi_followup"] = straggler_policy(_s(followups=3))["code"] == "DRD.MULTI_FOLLOWUP"
    shots["new_verifier_low_stakes"] = straggler_policy(_s(new_verifier=True, high_stakes=False))["code"] == "DRD.MULTI_FOLLOWUP"
    # D3
    shots["unresolved_missing"] = unresolved_honesty(_u(sources_conflict=True, unresolved_section=False))["code"] == "DRD.UNRESOLVED_MISSING"
    shots["forced_resolution"] = unresolved_honesty(_u(data_missing=True, unresolved_section=True, forced_resolution=True))["code"] == "DRD.FORCED_RESOLUTION"
    # D4
    shots["font_exceeded"] = design_guard(_d(font_families=3))["code"] == "DRD.FONT_FAMILIES_EXCEEDED"
    shots["body_sizes_exceeded"] = design_guard(_d(body_sizes=5))["code"] == "DRD.BODY_SIZES_EXCEEDED"
    shots["dense_table_allow_4"] = design_guard(_d(body_sizes=4, dense_table=True))["ok"] is True
    shots["contrast_low"] = design_guard(_d(contrast_ratio=3.0))["code"] == "DRD.CONTRAST_TOO_LOW"
    shots["font_small"] = design_guard(_d(min_font_px=11))["code"] == "DRD.FONT_TOO_SMALL"
    shots["hero_too_long"] = design_guard(_d(hero_words=40))["code"] == "DRD.HERO_COPY_TOO_LONG"
    shots["decorative"] = design_guard(_d(badges=True))["code"] == "DRD.DECORATIVE_CLUTTER"
    # D5
    shots["viewport_missing"] = visual_qa_loop(_q(viewports_captured=["desktop_top"]))["code"] == "DRD.VIEWPORT_MISSING"
    shots["qa_fail_exit_zero"] = visual_qa_loop(_q(any_failed=True, exit_code=0))["code"] == "DRD.QA_PASS_BUT_EXIT_ZERO"
    shots["zero_boxes_accepted"] = visual_qa_loop(_q(zero_text_boxes=True, audits_passed=12))["code"] == "DRD.NO_TEXT_BOXES_ACCEPTED"
    # D6
    shots["free_form_subcommand"] = input_discipline(_i(subcommand="do-whatever"))["code"] == "DRD.FREE_FORM_SUBCOMMAND"
    shots["credential_hardcoded"] = input_discipline(_i(credential_in_source=True))["code"] == "DRD.CREDENTIAL_HARDCODED"
    shots["nonretryable_retried"] = input_discipline(_i(nonretryable=True, retried=True))["code"] == "DRD.NONRETRYABLE_RETRIED"
    # 六字段
    shots["six_valid"] = _six_ok(SIX_FIELDS) is True
    bad = dict(SIX_FIELDS); bad["consumed"] = 0
    shots["six_reject_int"] = _six_ok(bad) is False
    clean = all(shots.values())
    return {"flag": "DRD_SELFCHECK_GREEN" if clean else "DRD_SELFCHECK_RED",
            "clean": clean, "shots": shots, "six": dict(SIX_FIELDS)}


def _r(**kw):
    d = dict(BASELINE["research_discipline"]); d.update(kw); return d

def _s(**kw):
    d = dict(BASELINE["straggler_policy"]); d.update(kw); return d

def _u(**kw):
    d = dict(BASELINE["unresolved_honesty"]); d.update(kw); return d

def _d(**kw):
    d = dict(BASELINE["design_guard"]); d.update(kw); return d

def _q(**kw):
    d = dict(BASELINE["visual_qa_loop"]); d.update(kw); return d

def _i(**kw):
    d = dict(BASELINE["input_discipline"]); d.update(kw); return d


def _live() -> dict:
    shots = {}
    shots["baseline_green"] = audit(BASELINE)["ok"] is True
    shots["audit_research_red"] = audit(_mutate("research_discipline", source_kind="snippet"))["ok"] is False
    shots["audit_straggler_red"] = audit(_mutate("straggler_policy", stalled=True, cancelled=False))["ok"] is False
    shots["audit_unresolved_red"] = audit(_mutate("unresolved_honesty", sources_conflict=True))["ok"] is False
    shots["audit_design_red"] = audit(_mutate("design_guard", contrast_ratio=2.5))["ok"] is False
    shots["audit_qa_red"] = audit(_mutate("visual_qa_loop", any_failed=True, exit_code=0))["ok"] is False
    shots["audit_input_red"] = audit(_mutate("input_discipline", credential_in_source=True))["ok"] is False
    shots["six_unchanged_baseline"] = audit(BASELINE)["six"] == SIX_FIELDS
    shots["six_unchanged_breach"] = audit(_mutate("design_guard", font_families=9))["six"] == SIX_FIELDS
    clean = all(shots.values())
    return {"flag": "DRD_LIVE_GREEN" if clean else "DRD_LIVE_RED",
            "clean": clean, "shots": shots, "six": dict(SIX_FIELDS)}


def main() -> int:
    out = {"schema": "demolab-research-design-gate/v1", "flag": DRD.FLAG,
           "selfcheck": _selfcheck(), "live": _live(), "six": dict(SIX_FIELDS),
           "boundary": "候选探针代码化≠落盘采用（§9c）；不进verdict/不编译门禁/不翻三值六字段/不自封；终裁权在用户；自洽≠有效（KB-R07）"}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if (out["selfcheck"]["clean"] and out["live"]["clean"]) else 1


if __name__ == "__main__":
    sys.exit(main())
