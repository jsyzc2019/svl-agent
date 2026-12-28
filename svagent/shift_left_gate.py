# -*- coding: utf-8 -*-
"""§4S839 Shift-Left 缺陷修复门（Addy Osmani 推文/博客/agent-skills 深研借鉴）。

一手源与分析前锁：audit_shift_left_20261228/prereg.json（SHA256 见旁车）、
audit_shift_left_20261228/verbatim_anchors.json（51 条逐字唯一锚点，全部 count=1）。
一手材料：X 推文 2137071457217786299、博客《Agentic Code Quality》(2026-08-08)、
仓库 addyosmani/agent-skills（constraint-driven-development / floor-guard /
quality-gate.mjs / quality-gate-test.js / debugging-and-error-recovery / TDD /
definition-of-done / code-review-and-quality）。

核心原则（推文原话）：
  "A line in CLAUDE.md is a request. A failing build is a check."
  "Fix this and shift left. What could have caught this before I did? Add that,
   and show me that it fails without your fix."

严格去重（不重造既有门）：
  - svagent/instruction_placement_honesty_gate.py（IPH）判指令载体/范围/稀释，
    不判缺陷捕获阶段，也不要求可执行检查与红绿见证；
  - tools/agent_handover_gates.py::correction_to_rule 只做重复纠正→规则/技能晋升计数，
    不要求「检查在无修复版本上失败」；
  - tools/agent_handover_gates.py::finish_gate / adversarial_verify 判任务完成证据；
  - 本模块补的是「缺陷 → 最早可自动检查层级 → 红→绿见证 → 被覆盖指令删除」的闭环。

五个确定性纯函数（stdlib-only，不联网、不写盘、不 spawn）：
  1. select_earliest_check —— 检查阶梯 type_check < lint_rule < unit_guard <
     property_test < ci_gate < review，选最早能捕获该缺陷的检查；
  2. validate_witness —— 仅接受 without_fix=failed 且 with_fix=passed；
     未见其失败即不是检查；
  3. validate_record —— 缺陷修复记录必须带可自动执行的 check_kind（不得停在 review）、
     check_ref、最早可能层级与红绿见证；
  4. prompt_contract —— 输出项目 0 原话模板与四步动作；
  5. prune_instructions —— 已被检查覆盖的请求型 AGENTS.md/CLAUDE.md 行建议删除，
     只保留检查表达不了的上下文与主观判断。

边界：只读纯函数，不进判定链、不自动采纳、不消费配额、不自封 L3/L5；终局裁定权归用户。
"""
from __future__ import annotations

import hashlib

EXPECTED_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 项目 0 原话（逐字保留，不翻译不改写）
SHIFT_LEFT_PROMPT = (
    "Fix this and shift left. What could have caught this before I did? "
    "Add that, and show me that it fails without your fix."
)

# 检查阶梯：越靠前越早、越便宜、越靠近写代码时刻
CHECK_LADDER = (
    ("type_check", 0, "on_save"),
    ("lint_rule", 1, "on_save"),
    ("unit_guard", 2, "task_end"),
    ("property_test", 3, "task_end"),
    ("ci_gate", 4, "ci"),
    ("review", 5, "human"),
)
KIND_RANK = {kind: rank for kind, rank, _ in CHECK_LADDER}
KIND_CHECKPOINT = {kind: cp for kind, _, cp in CHECK_LADDER}
AUTOMATED_KINDS = frozenset(k for k, _, _ in CHECK_LADDER if k != "review")
INSTRUCTION_KINDS = frozenset({"request", "context", "subjective"})


def _boundary() -> dict:
    return dict(EXPECTED_SIX)


def _non_adopt() -> dict:
    return {"auto_accepted": False, "auto_adopt_allowed": False, **_boundary()}


def _sha16(obj) -> str:
    return hashlib.sha256(
        __import__("json").dumps(obj, sort_keys=True, ensure_ascii=False,
                                 separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:16]


def _prompt_result(status: str, **kw) -> dict:
    return {"schema": "shift-left-prompt/v1", "status": status, **kw, **_non_adopt()}


def _witness_result(status: str, realm: str, reason: str, **kw) -> dict:
    return {
        "schema": "shift-left-witness/v1",
        "status": status,
        "realm": realm,
        "witness_proven": status == "WITNESS_PROVEN",
        "reason": reason,
        **kw,
        **_non_adopt(),
    }


# ---------------------------------------------------------------------------
# M1 检查阶梯与最早检查选择
# ---------------------------------------------------------------------------
def select_earliest_check(candidates: list[dict]) -> dict:
    """从候选检查中选最早能捕获缺陷者；畸形候选 fail-closed。"""
    if not isinstance(candidates, list) or not candidates:
        return {"schema": "shift-left-select/v1", "status": "INVALID_INPUT",
                "reason": "candidates must be a non-empty list", **_non_adopt()}
    valid = []
    invalid = []
    for i, c in enumerate(candidates):
        if not isinstance(c, dict):
            invalid.append(f"candidate[{i}] not dict")
            continue
        kind = c.get("kind")
        if not isinstance(kind, str) or kind not in KIND_RANK:
            invalid.append(f"candidate[{i}] unknown kind={kind!r}")
            continue
        catches = c.get("catches")
        exists = c.get("exists", False)
        if not isinstance(catches, bool) or not isinstance(exists, bool):
            invalid.append(f"candidate[{i}] catches/exists must be bool")
            continue
        ref = c.get("ref")
        if ref is not None and not isinstance(ref, str):
            invalid.append(f"candidate[{i}] ref must be str or null")
            continue
        valid.append({"kind": kind, "rank": KIND_RANK[kind], "catches": catches,
                      "exists": exists, "ref": (ref or "").strip() or None})
    if invalid:
        return {"schema": "shift-left-select/v1", "status": "INVALID_CANDIDATE",
                "invalid": invalid, **_non_adopt()}
    catching = [c for c in valid if c["catches"]]
    if not catching:
        return {"schema": "shift-left-select/v1", "status": "NO_CATCHING_CHECK",
                "considered": len(valid), "action": "DESIGN_NEW_CHECK",
                "ladder": [k for k, _, _ in CHECK_LADDER], **_non_adopt()}
    # 最早层级优先；同层优先已存在；再按 ref 字典序稳定
    catching.sort(key=lambda c: (c["rank"], not c["exists"], c["ref"] or ""))
    best = catching[0]
    return {
        "schema": "shift-left-select/v1",
        "status": "SELECTED",
        "kind": best["kind"],
        "rung": best["rank"],
        "checkpoint": KIND_CHECKPOINT[best["kind"]],
        "already_exists": best["exists"],
        "ref": best["ref"],
        "action": "USE_EXISTING_CHECK" if best["exists"] else "ADD_CHECK",
        "earlier_than_any_test": best["kind"] in ("type_check", "lint_rule"),
        "considered": len(valid),
        **_non_adopt(),
    }


# ---------------------------------------------------------------------------
# M2 红→绿见证门：未见其失败即不是检查
# ---------------------------------------------------------------------------
def validate_witness(witness: dict | None) -> dict:
    """只接受真实红→绿：without_fix=failed（断言失败）且 with_fix=passed。"""
    if not isinstance(witness, dict):
        return _witness_result("WITNESS_MISSING", "none", "witness is not an object")
    without = witness.get("without_fix")
    with_fix = witness.get("with_fix")
    if not isinstance(without, str) or not isinstance(with_fix, str):
        return _witness_result("WITNESS_MISSING", "schema",
                               "without_fix/with_fix must be strings")
    w = without.strip().lower()
    f = with_fix.strip().lower()
    rc_w = witness.get("without_fix_exit_code")
    rc_f = witness.get("with_fix_exit_code")

    if w in ("", "missing", "not_run", "none"):
        return _witness_result("WITNESS_MISSING_RED", "red", "without_fix not run")
    if w == "passed":
        return _witness_result("WITNESS_MISSING_RED", "red",
                               "check passed without the fix; it proves nothing")
    if w in ("error", "collection_error", "invalid", "timeout"):
        return _witness_result("WITNESS_INVALID_RED", "red",
                               "without_fix errored instead of failing an assertion")
    if w != "failed":
        return _witness_result("WITNESS_INVALID_RED", "red",
                               f"unknown without_fix status={without!r}")
    if isinstance(rc_w, bool) or (rc_w is not None and not isinstance(rc_w, int)):
        return _witness_result("WITNESS_INVALID_RED", "red",
                               "without_fix_exit_code must be int or null")
    if rc_w == 0:
        return _witness_result("WITNESS_INVALID_RED", "red",
                               "without_fix says failed but exit code is 0")

    if f in ("", "missing", "not_run", "none"):
        return _witness_result("WITNESS_MISSING_GREEN", "green", "with_fix not run")
    if f != "passed":
        return _witness_result("WITNESS_NOT_GREEN", "green",
                               f"with_fix status={with_fix!r}, expected passed")
    if isinstance(rc_f, bool) or (rc_f is not None and not isinstance(rc_f, int)):
        return _witness_result("WITNESS_INVALID_GREEN", "green",
                               "with_fix_exit_code must be int or null")
    if rc_f not in (0, None):
        return _witness_result("WITNESS_INVALID_GREEN", "green",
                               "with_fix says passed but exit code is non-zero")

    return _witness_result("WITNESS_PROVEN", "green_after_red",
                           "check fails without fix and passes with fix",
                           without_fix=w, with_fix=f,
                           command=witness.get("command"))


# ---------------------------------------------------------------------------
# M3 缺陷修复记录校验
# ---------------------------------------------------------------------------
def validate_record(record: dict | None) -> dict:
    """校验一条 shift-left 记录；缺红绿见证、停在 review 或未左移到最早层级即拒。"""
    reasons: list[str] = []
    if not isinstance(record, dict):
        return {"schema": "shift-left-record-check/v1", "status": "REJECTED",
                "reasons": ["record_not_object"], "witness": "WITNESS_MISSING",
                "check_rung": None, **_non_adopt()}
    for field in ("defect", "caught_at", "check_kind", "check_ref"):
        v = record.get(field)
        if not isinstance(v, str) or not v.strip():
            reasons.append(f"missing_{field}")
    kind = record.get("check_kind")
    rank = None
    if isinstance(kind, str) and kind:
        if kind not in KIND_RANK:
            reasons.append(f"unknown_check_kind:{kind}")
        elif kind not in AUTOMATED_KINDS:
            reasons.append("review_is_not_a_check")
        else:
            rank = KIND_RANK[kind]
    earliest = record.get("earliest_possible_kind")
    if earliest is not None:
        if not isinstance(earliest, str) or earliest not in KIND_RANK:
            reasons.append(f"unknown_earliest_possible_kind:{earliest!r}")
        elif rank is not None:
            if rank > KIND_RANK[earliest]:
                reasons.append(f"not_shifted_earliest:chosen={kind},earliest={earliest}")
            elif rank < KIND_RANK[earliest]:
                reasons.append(f"inconsistent_earliest:chosen={kind},earliest={earliest}")
    wit = validate_witness(record.get("witness"))
    if wit["status"] != "WITNESS_PROVEN":
        reasons.append(f"witness:{wit['status']}")
    status = "ACCEPTED" if not reasons else "REJECTED"
    out = {
        "schema": "shift-left-record-check/v1",
        "status": status,
        "reasons": sorted(set(reasons)),
        "check_kind": kind if isinstance(kind, str) else None,
        "check_rung": rank,
        "check_ref": record.get("check_ref") if isinstance(record.get("check_ref"), str) else None,
        "witness": wit["status"],
        "red_green_proven": wit["witness_proven"],
        "fingerprint": _sha16(record),
        **_non_adopt(),
    }
    return out


# ---------------------------------------------------------------------------
# M4 项目 0 原话模板与四步动作
# ---------------------------------------------------------------------------
def prompt_contract(observed_error: str, *, caught_at: str | None = None) -> dict:
    """输出用户项目 0 的原话模板与可执行四步；输入为空即 INVALID_INPUT。"""
    if not isinstance(observed_error, str) or not observed_error.strip():
        return _prompt_result("INVALID_INPUT", reason="observed_error must be non-empty str")
    steps = [
        {"step": 1, "action": "问最早捕获点",
         "detail": "什么检查能在人工评审之前捕获它？按 type_check < lint_rule < unit_guard < property_test < ci_gate 选最早可行层"},
        {"step": 2, "action": "加检查",
         "detail": "优先改类型/静态规则；不行再加回归守卫；把检查放进 agent 会真实运行的路径"},
        {"step": 3, "action": "证红→绿",
         "detail": "在未修复版本上运行新检查并看到失败（真实断言失败，不是导入错误），在修复版本上运行并看到通过"},
        {"step": 4, "action": "删被覆盖的指令",
         "detail": "AGENTS.md/CLAUDE.md 里被新检查覆盖的请求行删除，只留检查表达不了的上下文与主观判断"},
    ]
    return _prompt_result(
        "READY",
        prompt=SHIFT_LEFT_PROMPT,
        observed_error=observed_error.strip(),
        caught_at=(caught_at.strip() if isinstance(caught_at, str) and caught_at.strip() else None),
        steps=steps,
        check_contract="only_accept_red_green_witness",
    )


# ---------------------------------------------------------------------------
# M5 被检查覆盖的指令行删除建议
# ---------------------------------------------------------------------------
def prune_instructions(instructions: list[dict], checks: list[dict]) -> dict:
    """请求型指令若已被检查覆盖则建议删除；上下文/主观判断保留。"""
    if not isinstance(instructions, list) or not isinstance(checks, list):
        return {"schema": "shift-left-prune/v1", "status": "INVALID_INPUT",
                "reason": "instructions and checks must be lists", **_non_adopt()}
    normalized = []
    for i, c in enumerate(checks):
        if not isinstance(c, dict) or not isinstance(c.get("ref"), str) or not c["ref"].strip():
            return {"schema": "shift-left-prune/v1", "status": "INVALID_CHECK",
                    "reason": f"checks[{i}] needs non-empty ref", **_non_adopt()}
        covers = c.get("covers")
        if isinstance(covers, str):
            covers = [covers]
        if not isinstance(covers, list) or not covers or not all(
                isinstance(x, str) and x.strip() for x in covers):
            return {"schema": "shift-left-prune/v1", "status": "INVALID_CHECK",
                    "reason": f"checks[{i}] covers must be non-empty str list", **_non_adopt()}
        normalized.append({"ref": c["ref"].strip(), "covers": [x.strip() for x in covers]})

    decisions = []
    counts = {"DELETE_COVERED_BY_CHECK": 0, "KEEP_CONTEXT": 0,
              "KEEP_SUBJECTIVE": 0, "KEEP_UNCOVERED_REQUEST": 0}
    for i, ins in enumerate(instructions):
        if not isinstance(ins, dict) or not isinstance(ins.get("text"), str) or not ins["text"].strip():
            return {"schema": "shift-left-prune/v1", "status": "INVALID_INSTRUCTION",
                    "reason": f"instructions[{i}] needs non-empty text", **_non_adopt()}
        kind = ins.get("kind", "request")
        if not isinstance(kind, str) or kind not in INSTRUCTION_KINDS:
            return {"schema": "shift-left-prune/v1", "status": "INVALID_INSTRUCTION",
                    "reason": f"instructions[{i}] unknown kind={kind!r}", **_non_adopt()}
        text_l = ins["text"].lower()
        covered_by = sorted({
            c["ref"] for c in normalized
            if any(phrase.lower() in text_l for phrase in c["covers"])
        })
        if kind == "request" and covered_by:
            action = "DELETE_COVERED_BY_CHECK"
        elif kind == "context":
            action = "KEEP_CONTEXT"
        elif kind == "subjective":
            action = "KEEP_SUBJECTIVE"
        else:
            action = "KEEP_UNCOVERED_REQUEST"
        counts[action] += 1
        decisions.append({
            "id": ins.get("id") if isinstance(ins.get("id"), str) else f"L{i+1}",
            "kind": kind,
            "action": action,
            "covered_by": covered_by,
            "text": ins["text"].strip(),
        })
    return {
        "schema": "shift-left-prune/v1",
        "status": "EVALUATED",
        "counts": counts,
        "decisions": decisions,
        **_non_adopt(),
    }
