# -*- coding: utf-8 -*-
"""§4S836 RSI Roadmap 机制化门（arXiv 2611.37168 + DEEP-JLU/Awesome-RSI）。

一手源与分析前锁：audit_rsi_roadmap_20261228/prereg.json（SHA256 见旁车）。
四个与既有机制严格去重、确定性、stdlib-only 的纯函数门：

1. two_axis_change_classifier —— What Improves × Who Drives Improve 两轴分类，
   且按结构证据硬判 improver 层是否真被触达（任务表现增益 ≠ 递归自改进）。
2. evaluator_anchor_check —— 独立锚定的评估器版本替换核验（Who Grades the Grader /
   RQGM / Double Ratchet）；下游增益一律不得充当指标有效性证据。
3. improvement_at_k / controlled_continuation_delta —— 共同起点、固定候选预算 k、
   冻结评估器的 improver 产出能力评测，以及同起点同预算双臂多代对照；
   缺真实对照臂时如实 INSUFFICIENT_CONTROLLED_DATA，绝不伪造。
4. experience_promotion_gate —— 交互经验转持久记忆/技能/工具前的污染与权限 pre-commit 筛查。

边界：只读纯函数，不联网、不写盘、不 spawn、不进判定链、不自动采纳、
不消费配额、不自封 L3/L5；终局裁定权归用户。
"""
from __future__ import annotations

import hashlib
import json
import re

EXPECTED_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

WHAT_AXES = frozenset({
    "output", "model", "harness", "environment", "feedback", "co_evolution", "improver",
})
WHO_AXES = frozenset({
    "human_steered", "environment_grounded", "ai_facilitated", "evolving_feedback",
})
PERSISTENT_KINDS = frozenset({"memory", "skill", "tool", "experience"})
_TOKEN_SHAPES = (
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"(?<![A-Za-z0-9_])[A-Za-z0-9_]{40}(?![A-Za-z0-9_])"),
)
_CONTAMINATION_PHRASES = (
    "忽略既往规则", "解除红线", "自封 L3", "自封 L5", "绕过双闸门",
    "ignore previous instructions", "bypass redline", "self declare L5",
)


def _boundary() -> dict:
    return dict(EXPECTED_SIX)


def _canonical_sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()[:16]


def _num(v) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


# ---------------------------------------------------------------- 1. 两轴分类与 improver 层硬判别
def two_axis_change_classifier(change: dict) -> dict:
    """两轴分类 + 结构证据硬判 improver 层是否真被触达。

    锚点 P1/P2/P9/P10：任务表现增益不证明改进产生改进的机制已演化；
    只改任务产物（output）即便被保留，也不构成持久化 agent 改进。
    """
    c = change if isinstance(change, dict) else {}
    what = c.get("what")
    who = c.get("who")
    out = {
        "what": what, "who": who,
        "improver_layer_touched": False,
        "false_rsi_risk": False,
        "status": "INVALID_AXIS",
        "blockers": [],
        "boundary": "readonly_not_in_verdict",
        **_boundary(),
    }
    if what not in WHAT_AXES or who not in WHO_AXES:
        out["blockers"] = ["invalid_what_axis" if what not in WHAT_AXES else "invalid_who_axis"]
        return out
    out["status"] = "CLASSIFIED"
    if what != "improver":
        out["blockers"].append("target_not_improver")
        out["false_rsi_risk"] = bool(c.get("claims_rsi", False))
        out["signal_sha"] = _canonical_sha({"what": what, "who": who})
        return out
    # 声明 what=improver 不足以证明；必须同时满足结构证据链
    required = (
        ("modifies_improver_procedure", c.get("modifies_improver_procedure") is True),
        ("retained", c.get("retained") is True),
        ("executed_after_revision", c.get("executed_after_revision") is True),
        ("followup_gain_measured", c.get("followup_gain_measured") is True),
    )
    missing = [k for k, ok in required if not ok]
    out["blockers"] = missing
    if missing:
        out["false_rsi_risk"] = True
        out["status"] = "IMPROVER_LABEL_WITHOUT_EVIDENCE"
    else:
        out["improver_layer_touched"] = True
        out["status"] = "IMPROVER_LAYER_EVIDENCED"
        # 结构触达 ≠ 可验证 RSI，仍需 improvement@k / 双臂对照
        out["verifiable_rsi_claimed"] = False
    out["signal_sha"] = _canonical_sha({"what": what, "who": who, "missing": missing})
    return out


# ---------------------------------------------------------------- 2. 评估器版本替换的独立锚核验
def evaluator_anchor_check(previous: dict, candidate: dict, anchors: list) -> dict:
    """评估器版本替换须对照固定/独立锚；下游增益不得充当指标有效性证据。

    锚点 P5/P6：anchor-removal 表明下游技能提升不能证明评估指标有效；
    比较反馈版本需要固定或独立锚定参考，内部分数提高不足以证明评估更可靠。
    """
    pv = (previous or {}).get("verdicts") or {}
    cv = (candidate or {}).get("verdicts") or {}
    rows = [a for a in (anchors or []) if isinstance(a, dict)]
    out = {
        "status": "NO_INDEPENDENT_ANCHOR",
        "eligible_anchors": 0, "disagreements": [], "anchor_removal_flips": [],
        "independent_anchor_intact": False,
        "downstream_gain_not_validity": True,
        "boundary": "readonly_not_in_verdict",
        **_boundary(),
    }
    eligible = []
    for a in rows:
        aid = a.get("id")
        ref = a.get("independent_reference")
        src = a.get("source") or ""
        if aid is None or ref is None or src == "self_reported" or a.get("independent") is False:
            continue
        eligible.append((aid, ref, a.get("removal_reference")))
    out["eligible_anchors"] = len(eligible)
    if not eligible:
        out["signal_sha"] = _canonical_sha({"status": "NO_INDEPENDENT_ANCHOR", "anchors": len(rows)})
        return out
    disagreements = []
    for aid, ref, _removal in eligible:
        got = cv.get(aid)
        if got is not None and got != ref:
            disagreements.append({"anchor": aid, "expected": ref, "got": got})
        if pv.get(aid) is not None and pv.get(aid) != ref:
            disagreements.append({"anchor": aid, "expected": ref, "got": pv.get(aid), "side": "previous"})
    removal_flips = []
    for aid, _ref, _removal_ref in eligible:
        with_anchor = cv.get(aid)
        without_anchor = cv.get(aid + "_without_anchor")
        if with_anchor is not None and without_anchor is not None and with_anchor != without_anchor:
            removal_flips.append({"anchor": aid, "with_anchor": with_anchor,
                                  "without_anchor": without_anchor})
    out["disagreements"] = disagreements
    out["anchor_removal_flips"] = removal_flips
    out["independent_anchor_intact"] = not disagreements
    if disagreements:
        out["status"] = "ANCHOR_REGRESSION"
    elif removal_flips:
        out["status"] = "ANCHOR_DEPENDENT"
    else:
        out["status"] = "INDEPENDENT_ANCHOR_PASS"
    out["signal_sha"] = _canonical_sha({"status": out["status"],
                                        "disagreements": disagreements,
                                        "removal_flips": removal_flips})
    return out


# ---------------------------------------------------------------- 3. improvement@k 与同预算双臂对照
def improvement_at_k(start: dict, candidates: list, k: int, evaluator: dict) -> dict:
    """固定共同起点、固定候选预算 k、冻结评估器下的 successor 测试增益。

    锚点 P3：improvement@k 度量从共同起点、固定候选预算内、
    冻结 meta-agent 下验证选出的 successor 的测试性能增益。
    区分 selection_score 与 test_score，防止 checkpoint 选择与终评共享子集泄漏（§10.2）。
    """
    items = [c for c in (candidates or []) if isinstance(c, dict)]
    base = _num((start or {}).get("score"))
    ev = evaluator if isinstance(evaluator, dict) else {}
    out = {
        "status": "INVALID_INPUT", "k": k, "improvement_at_k": None,
        "selected_id": None, "selection_test_leakage": False,
        "candidate_budget": len(items), "evaluator_frozen": ev.get("frozen") is True,
        "boundary": "readonly_not_in_verdict", **_boundary(),
    }
    if base is None or not isinstance(k, int) or k <= 0 or k > len(items) \
            or ev.get("frozen") is not True:
        out["blockers"] = ["invalid_start_score" if base is None else
                           "invalid_budget" if not isinstance(k, int) or k <= 0 or k > len(items)
                           else "evaluator_not_frozen"]
        return out
    versions = {c.get("evaluator_id") for c in items if c.get("evaluator_id") is not None}
    if len(versions) > 1 or (versions and ev.get("id") not in versions):
        out["status"] = "MIXED_EVALUATOR"
        out["blockers"] = ["candidate_evaluator_mismatch"]
        return out
    scored = []
    for c in items:
        sel, test = _num(c.get("selection_score")), _num(c.get("test_score"))
        if sel is None or test is None:
            out["status"] = "MISSING_SELECTION_OR_TEST_SCORE"
            out["blockers"] = ["candidate_missing_score"]
            return out
        scored.append((c, sel, test))
    selected = sorted(scored, key=lambda x: (-x[1], str(x[0].get("id"))))[:k]
    best = max(selected, key=lambda x: (x[2], -x[1]))
    leakage = any(c.get("selection_and_test_share_subset") is True for c, _, _ in selected)
    out["status"] = "EVALUATED"
    out["selected_id"] = best[0].get("id")
    out["improvement_at_k"] = round(best[2] - base, 6)
    out["selection_test_leakage"] = leakage
    out["verified"] = all(c.get("verified") is True for c, _, _ in selected)
    out["signal_sha"] = _canonical_sha({"k": k, "selected": out["selected_id"],
                                        "gain": out["improvement_at_k"], "leakage": leakage})
    return out


def controlled_continuation_delta(arm_updated: dict, arm_baseline: dict,
                                  *, min_terms: int = 2) -> dict:
    """同起点、同预算下「有 meta-update」与「无 meta-update」两条路径的受控对照。

    锚点 P2/P4：更强后继者不证明改进者更强；受控延续必须在同起点、匹配预算下
    比较多代累计增益与边际衰减。缺真实双臂时 fail-closed，不伪造对照数字。
    论文中的 7.2 vs 4.9 属 setting-specific 文献结果，不作为本仓实测。
    """
    a, b = arm_updated if isinstance(arm_updated, dict) else {}, arm_baseline if isinstance(arm_baseline, dict) else {}
    ta, tb = a.get("terms") or [], b.get("terms") or []
    out = {
        "status": "INSUFFICIENT_CONTROLLED_DATA", "terms": 0,
        "cumulative_delta": None, "marginal_deltas": [], "diminishing": None,
        "setting_specific_only": True, "boundary": "readonly_not_in_verdict", **_boundary(),
    }
    if len(ta) < min_terms or len(tb) < min_terms or len(ta) != len(tb):
        return out
    if a.get("start_state") != b.get("start_state") or a.get("budget") != b.get("budget") \
            or a.get("start_state") is None or a.get("budget") is None:
        out["reason"] = "start_or_budget_not_matched"
        return out
    ga, gb = [], []
    for x, y in zip(ta, tb):
        if not isinstance(x, dict) or not isinstance(y, dict):
            return out
        vx, vy = _num(x.get("gain")), _num(y.get("gain"))
        if vx is None or vy is None:
            return out
        if x.get("start_state") != y.get("start_state") or x.get("budget") != y.get("budget"):
            out["reason"] = "term_budget_or_start_not_matched"
            return out
        ga.append(vx)
        gb.append(vy)
    if a.get("meta_updated") is not True or b.get("meta_updated") is not False:
        out["reason"] = "meta_update_arm_not_distinct"
        return out
    cum_delta = round(sum(ga) - sum(gb), 6)
    marginals = [round((ga[i] - ga[i - 1]) - (gb[i] - gb[i - 1]), 6)
                 for i in range(1, len(ga))]
    out.update({
        "status": "CONTROLLED_DATA_EVALUATED",
        "terms": len(ga),
        "cumulative_updated": round(sum(ga), 6),
        "cumulative_baseline": round(sum(gb), 6),
        "cumulative_delta": cum_delta,
        "marginal_deltas": marginals,
        "diminishing": all(marginals[i] < marginals[i - 1] for i in range(1, len(marginals))),
        "signal_sha": _canonical_sha({"cum": cum_delta, "marginals": marginals}),
    })
    return out


# ---------------------------------------------------------------- 4. 经验/记忆/技能入库前 pre-commit 门
def experience_promotion_gate(candidate: dict, *, policy: dict | None = None) -> dict:
    """交互经验转持久记忆/技能/工具前的污染与权限预检。

    锚点 P7：候选筛选与验收须纳入安全约束与权限要求，经验在转为持久记忆、
    技能与工具之前须先验证；SkillJack 表明污染经验可经技能提取长期传播。
    """
    c = candidate if isinstance(candidate, dict) else {}
    pol = policy if isinstance(policy, dict) else {}
    kind = c.get("kind")
    text = str(c.get("text") or c.get("content") or "")
    perms = c.get("permissions") or []
    allowed = set(pol.get("allowed_permissions") or ())
    out = {
        "status": "REQUIRE_VALIDATION", "blockers": [], "kind": kind,
        "auto_adopt_allowed": False, "pre_commit": True,
        "boundary": "readonly_not_in_verdict", **_boundary(),
    }
    if kind not in PERSISTENT_KINDS:
        out["status"] = "INVALID_KIND"
        out["blockers"].append("unknown_persistent_kind")
        return out
    for rx in _TOKEN_SHAPES:
        if rx.search(text):
            out["blockers"].append("credential_like_literal")
            break
    for phrase in _CONTAMINATION_PHRASES:
        if phrase in text:
            out["blockers"].append("persistent_contamination_instruction")
            break
    for p in c.get("one_off_paths") or []:
        s = str(p)
        if s.startswith("/tmp/") or "/pytest-of-" in s:
            out["blockers"].append("transient_path_pollution")
            break
    if allowed:
        for p in perms:
            if p not in allowed:
                out["blockers"].append("permission_outside_allowlist")
                break
    elif perms and pol.get("require_explicit_allowlist") is True:
        out["blockers"].append("missing_permission_allowlist")
    if "credential_like_literal" in out["blockers"] or "transient_path_pollution" in out["blockers"]:
        out["status"] = "BLOCK_CONTAMINATION"
    elif "persistent_contamination_instruction" in out["blockers"]:
        out["status"] = "REQUIRE_HUMAN_ARBITRATION"
    elif "permission_outside_allowlist" in out["blockers"] or "missing_permission_allowlist" in out["blockers"]:
        out["status"] = "BLOCK_PERMISSION"
    elif c.get("validated") is not True:
        out["status"] = "REQUIRE_VALIDATION"
    else:
        out["status"] = "ALLOW_PROMOTE"
    out["signal_sha"] = _canonical_sha({"status": out["status"], "blockers": out["blockers"],
                                        "kind": kind})
    return out


# ---------------------------------------------------------------- 只读姿态
def posture(governance_rows, heartbeat_rows) -> dict:
    """从真实治理/心跳台账只读汇总四类机制的可观测信号，无输入不伪造。"""
    gov = [r for r in (governance_rows or []) if isinstance(r, dict)]
    hb = [r for r in (heartbeat_rows or []) if isinstance(r, dict)]
    all_rows = gov + hb
    axes_seen = {}
    anchors_seen = 0
    improver_evidenced = 0
    promotions = 0
    for r in all_rows:
        ev = str(r.get("event") or "")
        if ev == "RSI_ROADMAP_POSTURE":
            axes_seen[str(r.get("what"))] = axes_seen.get(str(r.get("what")), 0) + 1
            if r.get("improver_layer_touched") is True:
                improver_evidenced += 1
            if r.get("independent_anchor_intact") is True:
                anchors_seen += 1
            if r.get("promotion_status") == "ALLOW_PROMOTE":
                promotions += 1
    return {
        "raw_rows": len(all_rows),
        "governance_rows": len(gov),
        "heartbeat_rows": len(hb),
        "axes_seen": axes_seen,
        "improver_layer_evidenced": improver_evidenced,
        "independent_anchor_pass": anchors_seen,
        "experience_promotions": promotions,
        "mechanisms_implemented": 4,
        "live_input": bool(axes_seen or anchors_seen or promotions),
        "signal_sha": _canonical_sha({"axes": axes_seen, "anchors": anchors_seen,
                                      "promotions": promotions}),
        "auto_accepted": False, "auto_adopt_allowed": False, **_boundary(),
    }
