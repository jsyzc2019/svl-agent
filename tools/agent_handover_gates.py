#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S832 Addy Osmani《How to hand Claude Code bigger work》12 条建议 → 能力层确定性门。

来源（一手字节与 54 条逐字锚点见 audit_agent_handover_20261228/，分析前锁 prereg.json）：
  X 长文：https://x.com/addyosmani/status/2136723307953262903
  微信译文：https://mp.weixin.qq.com/s/BRd1H1yhs6TPwaQcmZaC0w
  Claude Code 文档：https://code.claude.com/docs/en/overview（hooks/permissions/skills/settings）

12 条建议对应 12 组机制（本仓 Agent 承接大任务应具备的作业能力）：
  M1  assess_verification_readiness       教会运行与验证：测试绿 ≠ 应用可启动；技能须人读、无明文凭据
  M2  elevate_scope / evaluate_class_fix  整个问题：类别级目标 + 缺失访问权限必须显式列出
  M3  outcome_contract / goal_met         结果合同：可测目标/基线/约束/不变式；步骤仅必要时规定
  M4  clarification_gate / deviation_ledger 先问后做：一次一问、影响设计优先、附初步判断、决定总结、偏离留痕
  M5  adversarial_verify                  隔离证伪：运行代码反驳、只报幸存、无尝试不得当已确认
  M6  finish_gate                         Stop hook 完成门：基线绿、失败阻断、约束冲突熔断、连续阻断封顶
  M7  correction_to_rule / memory_budget  两次纠正→规则（规则给位置/先看后存）；缺信息接资源；流程归技能
  M8  evaluate_permission / policy_hygiene auto mode 权限：hard_deny 不可覆盖、soft_deny 可被明确请求覆盖、
                                          auto 编辑绕过软规则 → 关键目录需 permissions deny/$defaults/云端仓内规则
  M9  handoff_packet / parallel_session_conflicts 云端交接：干净树/已 push/同仓/远程控制条件/并行隔离
  M10 evaluate_maintenance_result          周期维护合同：复现前失败 + 连续 N 过 + 不可复现不建 PR + 去重
  M11 ship_preflight                       合并前船闸：临时文件、密文**内容**扫描、自动合并、分支保护、公开仓库
  M12 review_triage                        审查分诊：难回滚优先、实跑检查自述、未查项/决定披露、独立复跑

边界（不可破）：
  - 纯函数、stdlib-only（hashlib/json/math/fnmatch），不联网、不读盘、不 spawn、不写盘；
  - 不 import life_kernel；不进判定链、不改三值/六字段、不注册 _LAZY、无 live_regression；
  - 全部输出 auto_adopt_allowed=False；只给门与建议，不自动执行、不自动采纳；终裁权在用户。
  - 去重说明：M7 只做『纠正次数→晋升路由』；指令载体权威/放置矩阵已由
    svagent/instruction_placement_honesty_gate.py 覆盖，本模块不复制该矩阵；
    M1 不重做 svagent/self_verification_audit.py 的自验证证据范式审计。
"""
from __future__ import annotations

import fnmatch
import hashlib
import json

SCHEMA = "agent-handover-gates/v1"

EXPECTED_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

DEFAULT_RULE_PROMOTION_THRESHOLD = 2
DEFAULT_MEMORY_LINE_LIMIT = 200
DEFAULT_STOP_BLOCK_LIMIT = 8
DEFAULT_FLAKY_PASS_RUNS = 20

RUNTIME_CHECK_KINDS = ("launch", "http", "browser", "assert")
TEMP_FILE_PATTERNS = ("*.tmp", "*.log", "*.bak", "*.swp", "*~", ".DS_Store", "*.orig", "*.rej")
_PEM_PREFIX = "-----BEGIN " + "PRIVATE " + "KEY-----"
SECRET_PREFIXES = ("sk-", "sk_live_", "ghp_", "github_pat_", "AKIA", "xoxb-", _PEM_PREFIX)


def _boundary() -> dict:
    d = {"verdict": "GAP_INCONCLUSIVE"}
    d.update(EXPECTED_SIX)
    return d


def _canonical_sha(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _contains_secret_literal(text: str) -> bool:
    if not isinstance(text, str):
        return False
    low = text.lower()
    for p in SECRET_PREFIXES:
        if p.lower() in low:
            return True
    for marker in ("api_key=", "apikey=", "secret=", "password=", "token="):
        i = low.find(marker)
        if i >= 0 and len(low) > i + len(marker) + 6:
            return True
    return False


# ============================================================ M1 自验证运行手册

def assess_verification_readiness(spec: dict) -> dict:
    """开工/提交前检查：测试通过不等于应用能启动；技能提交前须人读且不得含明文凭据。"""
    spec = spec if isinstance(spec, dict) else {}
    startup_documented = spec.get("startup_documented") is True
    startup_command = str(spec.get("startup_command") or "").strip()
    tests_green = spec.get("tests_green") is True
    checks = spec.get("runtime_checks") if isinstance(spec.get("runtime_checks"), list) else []
    runtime_checks = [c for c in checks if isinstance(c, dict)]
    runtime_present = [c for c in runtime_checks if c.get("kind") in RUNTIME_CHECK_KINDS]
    runtime_passed = [c for c in runtime_present if c.get("ok") is True]
    skill_written = spec.get("skill_written") is True
    skill_reviewed = spec.get("skill_reviewed_by_human") is True
    skill_text = str(spec.get("skill_text") or "")
    secret_hit = _contains_secret_literal(skill_text) or spec.get("skill_has_secret_literal") is True

    gaps = []
    if not startup_documented or not startup_command:
        gaps.append("STARTUP_NOT_DOCUMENTED")
    if not tests_green:
        gaps.append("TESTS_NOT_GREEN")
    if not runtime_present:
        gaps.append("NO_RUNTIME_CHECK_TESTS_ONLY")
    elif len(runtime_passed) < len(runtime_present):
        gaps.append("RUNTIME_CHECK_FAILED")
    if not skill_written:
        gaps.append("SKILL_NOT_WRITTEN")
    elif not skill_reviewed:
        gaps.append("SKILL_NOT_HUMAN_REVIEWED")
    if secret_hit:
        gaps.append("SECRET_LITERAL_IN_SKILL")

    if "STARTUP_NOT_DOCUMENTED" in gaps:
        status = "MISSING_STARTUP"
    elif "TESTS_NOT_GREEN" in gaps:
        status = "TESTS_RED"
    elif "NO_RUNTIME_CHECK_TESTS_ONLY" in gaps:
        status = "TESTS_ONLY_APP_UNVERIFIED"
    elif "RUNTIME_CHECK_FAILED" in gaps:
        status = "RUNTIME_CHECK_FAILED"
    elif "SKILL_NOT_WRITTEN" in gaps:
        status = "SKILL_NOT_WRITTEN"
    elif "SKILL_NOT_HUMAN_REVIEWED" in gaps:
        status = "SKILL_NEEDS_HUMAN_REVIEW"
    elif "SECRET_LITERAL_IN_SKILL" in gaps:
        status = "SKILL_HAS_SECRET_LITERAL"
    else:
        status = "READY_FOR_VERIFY"

    can_commit_skill = (skill_written and skill_reviewed and not secret_hit)
    return {
        "status": status,
        "ready": status == "READY_FOR_VERIFY",
        "gaps": gaps,
        "runtime_check_count": len(runtime_present),
        "runtime_checks_passed": len(runtime_passed),
        "can_commit_skill": can_commit_skill,
        "auto_commit_allowed": False,
        "tests_green_implies_app_runs": False,
        **EXPECTED_SIX,
    }


# ============================================================ M2 目标升层

def elevate_scope(request: dict, access: list[str] | None = None) -> dict:
    """把「修这次崩溃」提升为「消除这一类并保持不复发」；缺失访问必须显式列出。"""
    request = request if isinstance(request, dict) else {}
    access = [str(x) for x in (access or [])]
    required = [str(x) for x in (request.get("required_access") or
                                 ["crash_reports", "version_commit_map", "repro_steps"])]
    missing = [r for r in required if r not in access]
    statement = str(request.get("statement") or "").strip()
    level = "CLASS_LEVEL" if request.get("scope") == "class" else "SINGLE_INCIDENT"
    if not statement:
        level = "UNSPECIFIED"
    suggested_goal = ""
    if statement and level == "SINGLE_INCIDENT":
        suggested_goal = f"eliminate the class behind '{statement}' and keep it fixed"
    elif statement:
        suggested_goal = statement
    return {
        "level": level,
        "upgrade_needed": level == "SINGLE_INCIDENT",
        "suggested_goal": suggested_goal,
        "required_access": required,
        "missing_access": missing,
        "standing_access_needed": missing,
        "access_ready": not missing,
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


def evaluate_class_fix(result: dict) -> dict:
    """类别级修复验收：不许把没解释的个案静默省略；每个根因要有复现+修复+测试。"""
    result = result if isinstance(result, dict) else {}
    total = int(result.get("incidents_total") or 0)
    diagnosed = int(result.get("incidents_diagnosed") or 0)
    root_causes = int(result.get("root_causes") or 0)
    reproduced = int(result.get("root_causes_reproduced") or 0)
    fixed = int(result.get("root_causes_fixed") or 0)
    tests_added = int(result.get("tests_added") or 0)
    unexplained = max(0, total - diagnosed)
    unhandled_disclosed = result.get("unhandled_disclosed") is True
    access_listed = [str(x) for x in (result.get("missing_access_listed") or [])]

    violations = []
    if unexplained > 0 and not (unhandled_disclosed and access_listed):
        violations.append("UNDISCLOSED_UNHANDLED")
    if fixed > reproduced or reproduced > root_causes:
        violations.append("FIX_OR_REPRO_EXCEEDS_ROOT_CAUSES")
    if fixed > 0 and tests_added < fixed:
        violations.append("FIX_WITHOUT_TEST")
    if fixed < root_causes:
        violations.append("ROOT_CAUSE_NOT_FIXED")

    if not violations and root_causes > 0 and diagnosed == total:
        status = "CLASS_VERIFIED"
    elif unexplained > 0 and unhandled_disclosed and access_listed and fixed == root_causes and not violations:
        status = "PARTIAL_WITH_DISCLOSURE"
    else:
        status = "UNVERIFIED"
    if unexplained > 0 and unhandled_disclosed and access_listed and fixed == root_causes:
        status = "PARTIAL_WITH_DISCLOSURE"
        if "UNDISCLOSED_UNHANDLED" in violations:
            violations.remove("UNDISCLOSED_UNHANDLED")
    return {
        "status": status,
        "verified": status == "CLASS_VERIFIED",
        "violations": violations,
        "unexplained_incidents": unexplained,
        "missing_access_listed": access_listed,
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


# ============================================================ M3 结果合同

def _compare_op(got, op: str, expected) -> bool:
    try:
        if op == "<=":
            return got <= expected
        if op == ">=":
            return got >= expected
        if op == "<":
            return got < expected
        if op == ">":
            return got > expected
        if op == "==":
            return got == expected
    except TypeError:
        return False
    return False


def outcome_contract(spec: dict) -> dict:
    """结果+约束+验收；步骤非必要不写死。返回合同是否可执行。"""
    spec = spec if isinstance(spec, dict) else {}
    violations = []
    warnings = []
    objective = str(spec.get("objective") or "").strip()
    if not objective:
        violations.append("NO_OBJECTIVE")

    target = spec.get("target")
    metric = str(spec.get("metric") or "").strip()
    baseline = spec.get("baseline")
    numeric_target = isinstance(target, dict) and {"op", "value"} <= set(target)
    if numeric_target:
        if not isinstance(target.get("value"), (int, float)):
            violations.append("TARGET_VALUE_NOT_NUMERIC")
        if baseline is None or not isinstance(baseline, (int, float)):
            violations.append("MISSING_NUMERIC_BASELINE")
        if not metric:
            warnings.append("METRIC_NAME_MISSING")
    else:
        alternative = spec.get("acceptance_check") or spec.get("failing_test") or spec.get("screenshot")
        if not alternative:
            violations.append("NO_MEASURABLE_ACCEPTANCE")

    verification = spec.get("verification")
    if not isinstance(verification, dict) or not (verification.get("command") or verification.get("check")):
        violations.append("NO_VERIFICATION_COMMAND")

    steps = spec.get("steps") if isinstance(spec.get("steps"), list) else []
    if steps and spec.get("steps_necessary") is not True:
        violations.append("STEPS_OVERSPECIFIED")
    if steps and spec.get("steps_necessary") is True and not spec.get("steps_reason"):
        warnings.append("STEPS_NEED_REASON")

    preserve = spec.get("preserve") if isinstance(spec.get("preserve"), list) else []
    forbidden = spec.get("forbidden_paths") if isinstance(spec.get("forbidden_paths"), list) else []
    constraints = spec.get("constraints") if isinstance(spec.get("constraints"), list) else []

    return {
        "ok": not violations,
        "violations": violations,
        "warnings": warnings,
        "objective": objective,
        "has_numeric_target": numeric_target,
        "preserve_count": len(preserve),
        "forbidden_count": len(forbidden),
        "constraint_count": len(constraints),
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


def goal_met(contract: dict, measurement: dict) -> dict:
    """按合同判达标；缺验证证据/基线不足时判 INSUFFICIENT_EVIDENCE，不默认通过。"""
    contract = contract if isinstance(contract, dict) else {}
    measurement = measurement if isinstance(measurement, dict) else {}
    reasons = []
    if measurement.get("verification_passed") is not True:
        reasons.append("VERIFICATION_NOT_PASSED")
    if not str(measurement.get("evidence_command") or "").strip():
        reasons.append("NO_EVIDENCE_COMMAND")
    preserve = contract.get("preserve") if isinstance(contract.get("preserve"), list) else []
    if preserve and measurement.get("preserved_ok") is not True:
        reasons.append("PRESERVED_OUTPUT_NOT_CONFIRMED")
    target = contract.get("target")
    if isinstance(target, dict) and {"op", "value"} <= set(target):
        got = measurement.get("metric_value")
        if got is None or not isinstance(got, (int, float)):
            reasons.append("METRIC_NOT_MEASURED")
        elif not _compare_op(got, str(target.get("op")), target.get("value")):
            reasons.append("TARGET_NOT_REACHED")
        baseline = contract.get("baseline")
        if baseline is not None and measurement.get("baseline_value") is None:
            reasons.append("BASELINE_NOT_MEASURED")
    else:
        if measurement.get("acceptance_passed") is not True:
            reasons.append("ACCEPTANCE_NOT_PASSED")

    if "TARGET_NOT_REACHED" in reasons or "ACCEPTANCE_NOT_PASSED" in reasons:
        status = "NOT_MET"
    elif reasons:
        status = "INSUFFICIENT_EVIDENCE"
    else:
        status = "ACHIEVED"
    return {
        "status": status,
        "achieved": status == "ACHIEVED",
        "reasons": reasons,
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


# ============================================================ M4 先问后做

def clarification_gate(questions: list[dict], batch_size: int = 1) -> dict:
    """一次一问：只返回一个待问问题；非设计问题不阻塞；决定必须可总结。"""
    qs = [q for q in (questions or []) if isinstance(q, dict)]
    violations = []
    if batch_size != 1:
        violations.append("BATCHED_QUESTIONS")
    unanswered_design = [q for q in qs if q.get("design_affecting") is True and q.get("answered") is not True]
    for q in qs:
        if q.get("answered") is not True and q.get("design_affecting") is False and not q.get("id"):
            violations.append("QUESTION_ID_MISSING")
    next_q = None
    if unanswered_design:
        cand = unanswered_design[0]
        if not str(cand.get("best_guess") or "").strip():
            violations.append("MISSING_TENTATIVE_JUDGMENT")
        next_q = {"id": cand.get("id"), "question": cand.get("question"),
                  "best_guess": cand.get("best_guess")}
        status = "ASK_ONE"
    else:
        status = "READY_TO_PLAN"
    decisions = [{"id": q.get("id"), "question": q.get("question"), "answer": q.get("answer")}
                 for q in qs if q.get("design_affecting") is True and q.get("answered") is True]
    deferred = [q.get("id") for q in qs if q.get("design_affecting") is not True and q.get("answered") is not True]
    return {
        "status": status,
        "next_question": next_q,
        "can_plan": status == "READY_TO_PLAN" and not violations,
        "decisions": decisions,
        "deferred_non_design": deferred,
        "violations": violations,
        "stop_condition_met": status == "READY_TO_PLAN",
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


def deviation_ledger(entries: list[dict] | None, observed_deviations: int = 0) -> dict:
    """偏离约定须记 what/why 且取更稳妥方案；观察到偏离多于记录即判未记录。"""
    entries = [e for e in (entries or []) if isinstance(e, dict)]
    violations = []
    recorded = []
    for i, e in enumerate(entries):
        what = str(e.get("what") or "").strip()
        why = str(e.get("why") or "").strip()
        if not what:
            violations.append("DEVIATION_WHAT_MISSING")
        if not why:
            violations.append("DEVIATION_WHY_MISSING")
        if e.get("safer_choice") is not True:
            violations.append("DEVIATION_NOT_SAFER")
        recorded.append({"what": what, "why": why, "safer": e.get("safer_choice") is True})
    if observed_deviations > len(entries):
        violations.append("UNRECORDED_DEVIATION")
    return {
        "ok": not violations,
        "violations": violations,
        "recorded": recorded,
        "observed_deviations": observed_deviations,
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


# ============================================================ M5 隔离证伪复核

def adversarial_verify(findings: list[dict], refutations: list[dict] | None = None,
                       claimed_confirmed: list[str] | None = None) -> dict:
    """独立子代理运行代码尝试证伪；只报幸存；无反驳尝试/无命令不得算已确认。"""
    fs = [f for f in (findings or []) if isinstance(f, dict)]
    refs = [r for r in (refutations or []) if isinstance(r, dict)]
    by_id: dict[str, list[dict]] = {}
    for r in refs:
        by_id.setdefault(str(r.get("finding_id")), []).append(r)

    confirmed, refuted, unverified = [], [], []
    for f in fs:
        fid = str(f.get("id"))
        attempts = by_id.get(fid, [])
        valid = []
        for a in attempts:
            if a.get("isolated_agent") is not True:
                continue
            if not str(a.get("command_run") or "").strip():
                continue
            valid.append(a)
        if not valid:
            unverified.append({"id": fid, "claim": f.get("claim"),
                               "reason": "NO_VALID_REFUTATION_ATTEMPT"})
            continue
        outcomes = {str(a.get("outcome")) for a in valid}
        if "REFUTED" in outcomes:
            refuted.append({"id": fid, "claim": f.get("claim")})
        elif "SURVIVED" in outcomes:
            confirmed.append({"id": fid, "claim": f.get("claim"),
                              "commands": [a.get("command_run") for a in valid]})
        else:
            unverified.append({"id": fid, "claim": f.get("claim"), "reason": "INCONCLUSIVE"})

    status_by_id = {}
    for x in confirmed:
        status_by_id[x["id"]] = "CONFIRMED"
    for x in refuted:
        status_by_id[x["id"]] = "REFUTED"
    for x in unverified:
        status_by_id[x["id"]] = "UNVERIFIED"

    violations = []
    for x in claimed_confirmed or []:
        if status_by_id.get(str(x)) != "CONFIRMED":
            violations.append(f"OVERCLAIM_{x}")
    if claimed_confirmed is None:
        violations = [v for v in violations]
    return {
        "ok": not violations,
        "violations": violations,
        "confirmed": confirmed,
        "refuted": refuted,
        "unverified": unverified,
        "reportable": [x["id"] for x in confirmed],
        "only_survivors_reported": True,
        "total": len(fs),
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


# ============================================================ M6 Stop hook 完成门

def finish_gate(state: dict, checks: list[dict]) -> dict:
    """结束前门：基线须绿；失败阻断；提示与 hook 冲突要熔断；连续阻断达上限强制结束。"""
    state = state if isinstance(state, dict) else {}
    checks = [c for c in (checks or []) if isinstance(c, dict)]
    max_blocks = int(state.get("max_blocks") or DEFAULT_STOP_BLOCK_LIMIT)
    baseline_green = state.get("baseline_green") is True
    block_count = int(state.get("block_count") or 0)
    if state.get("tool_used_since_block") is True:
        block_count = 0
    failed = [c.get("name") or f"check_{i}" for i, c in enumerate(checks) if c.get("ok") is not True]
    kinds = {c.get("kind") for c in checks}
    warnings = []
    if checks and "test" in kinds and not (kinds & {"app", "build", "lint"}):
        warnings.append("TESTS_ONLY_COVERAGE")

    if not baseline_green:
        return {
            "action": "BLOCK_START", "reason": "BASELINE_NOT_GREEN", "exit_code": 0,
            "failed_checks": failed, "block_count": block_count, "warnings": warnings,
            "auto_adopt_allowed": False, **EXPECTED_SIX,
        }
    if not failed:
        return {
            "action": "ALLOW_FINISH", "reason": "ALL_CHECKS_PASSED", "exit_code": 0,
            "failed_checks": [], "block_count": 0, "warnings": warnings,
            "auto_adopt_allowed": False, **EXPECTED_SIX,
        }
    if state.get("constraint_conflict") is True:
        return {
            "action": "ESCALATE_CONSTRAINT_CONFLICT", "reason": "HOOK_CLASHES_WITH_PROMPT",
            "exit_code": 0, "failed_checks": failed, "block_count": block_count,
            "warnings": warnings, "auto_adopt_allowed": False, **EXPECTED_SIX,
        }
    if block_count >= max_blocks:
        return {
            "action": "FORCED_FINISH_OVERRIDE", "reason": "BLOCK_LIMIT_REACHED", "exit_code": 0,
            "failed_checks": failed, "block_count": block_count, "warnings": warnings,
            "auto_adopt_allowed": False, **EXPECTED_SIX,
        }
    return {
        "action": "BLOCK", "reason": "CHECKS_FAILED", "exit_code": 2,
        "failed_checks": failed, "block_count": block_count + 1, "warnings": warnings,
        "auto_adopt_allowed": False, **EXPECTED_SIX,
    }


# ============================================================ M7 纠正→规则

def correction_to_rule(corrections: list[dict],
                       threshold: int = DEFAULT_RULE_PROMOTION_THRESHOLD) -> dict:
    """同一问题被纠正 ≥ 阈值即晋升；缺信息先接资源，完整流程写技能。"""
    groups: dict[str, list[dict]] = {}
    for c in corrections or []:
        if not isinstance(c, dict):
            continue
        sig = str(c.get("signature") or c.get("topic") or "").strip()
        if not sig:
            continue
        groups.setdefault(sig, []).append(c)
    promotions = []
    violations = []
    for sig, items in sorted(groups.items()):
        n = len(items)
        if n < threshold:
            promotions.append({"signature": sig, "count": n, "action": "OBSERVE"})
            continue
        kind = str(items[-1].get("kind") or "instruction")
        if kind == "missing_info":
            action = "CONNECT_RESOURCE"
            detail = "this is missing information, not a rule; wire the resource instead"
        elif kind == "procedure":
            action = "WRITE_SKILL"
            detail = "full procedure belongs in a skill, not a short rule"
        else:
            action = "ADD_SHORT_RULE"
            detail = "add a short rule; show the line before saving"
        location = str(items[-1].get("location_hint") or "").strip()
        if action == "ADD_SHORT_RULE" and not location:
            violations.append(f"RULE_MISSING_LOCATION:{sig}")
        promotions.append({
            "signature": sig, "count": n, "action": action, "detail": detail,
            "location_hint": location or None,
            "requires_human_preview": action in ("ADD_SHORT_RULE", "WRITE_SKILL"),
            "resource_to_connect": items[-1].get("resource") if action == "CONNECT_RESOURCE" else None,
        })
    return {
        "ok": not violations,
        "violations": violations,
        "promotions": promotions,
        "threshold": threshold,
        "auto_save_allowed": False,
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


def memory_budget_status(current_lines: int, procedural_lines: int = 0,
                         limit: int = DEFAULT_MEMORY_LINE_LIMIT) -> dict:
    """记忆文件预算提示（只做算术；载体权威/放置矩阵由 instruction_placement_honesty_gate 判）。"""
    over = int(current_lines) > int(limit)
    return {
        "within_budget": not over,
        "over_by": max(0, int(current_lines) - int(limit)),
        "limit": int(limit),
        "suggest_move_procedures_to_skill": over and int(procedural_lines) > 0,
        "procedural_lines": int(procedural_lines),
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


# ============================================================ M8 auto mode 权限

def _rule_matches(rule, request: dict) -> bool:
    if not isinstance(rule, dict):
        return False
    raction = rule.get("action", "*")
    if raction not in ("*", request.get("action")):
        return False
    pat = str(rule.get("pattern") or "")
    target = str(request.get("target") or "")
    if not pat:
        return True
    return fnmatch.fnmatchcase(target, pat)


def _any_match(rules, request: dict) -> list:
    return [r for r in (rules or []) if _rule_matches(r, request)]


def evaluate_permission(request: dict, policy: dict) -> dict:
    """规则优先级：hard/permissions deny 不可覆盖；soft 可被明确请求覆盖；auto 编辑不查软规则。"""
    request = request if isinstance(request, dict) else {}
    policy = policy if isinstance(policy, dict) else {}
    action = str(request.get("action") or "")
    explicit = request.get("explicit_request") is True
    source = str(request.get("source") or "auto_mode")
    in_project = request.get("in_project") is True

    hard = _any_match(policy.get("hard_deny"), request) + _any_match(policy.get("permissions_deny"), request)
    soft = _any_match(policy.get("soft_deny"), request)
    allow = _any_match(policy.get("allow"), request)

    if hard:
        return {
            "decision": "DENY", "reason": "HARD_DENY", "overridable": False,
            "ineffective_rule": False, "matched_count": len(hard),
            "auto_adopt_allowed": False, **EXPECTED_SIX,
        }
    if soft:
        if action == "edit" and source == "auto_mode" and in_project:
            return {
                "decision": "ALLOW", "reason": "SOFT_DENY_NOT_ENFORCED_FOR_EDIT",
                "overridable": True, "ineffective_rule": True, "matched_count": len(soft),
                "remediation": "add permissions deny rule in repo .claude/settings.json",
                "auto_adopt_allowed": False, **EXPECTED_SIX,
            }
        if explicit:
            return {
                "decision": "ALLOW", "reason": "SOFT_DENY_OVERRIDDEN_BY_EXPLICIT_REQUEST",
                "overridable": True, "ineffective_rule": False, "matched_count": len(soft),
                "auto_adopt_allowed": False, **EXPECTED_SIX,
            }
        return {
            "decision": "DENY", "reason": "SOFT_DENY", "overridable": True,
            "ineffective_rule": False, "matched_count": len(soft),
            "auto_adopt_allowed": False, **EXPECTED_SIX,
        }
    if allow:
        return {
            "decision": "ALLOW", "reason": "ALLOW_RULE", "overridable": True,
            "ineffective_rule": False, "matched_count": len(allow),
            "auto_adopt_allowed": False, **EXPECTED_SIX,
        }
    return {
        "decision": "ALLOW", "reason": "DEFAULT_POLICY", "overridable": True,
        "ineffective_rule": False, "matched_count": 0,
        "auto_adopt_allowed": False, **EXPECTED_SIX,
    }


def policy_hygiene(policy: dict) -> dict:
    """auto mode 配置体检：$defaults、作用域、云端仓内规则、关键路径软规则无效。"""
    policy = policy if isinstance(policy, dict) else {}
    violations = []
    if policy.get("defaults_present") is not True:
        violations.append("DEFAULTS_REPLACED")
    if policy.get("scope") == "project":
        violations.append("PROJECT_SETTINGS_IGNORED_FOR_AUTO_MODE")
    if policy.get("cloud") is True and policy.get("repo_rule_written") is not True:
        violations.append("CLOUD_MISSING_REPO_RULE")
    soft = policy.get("soft_deny") or []
    deny = policy.get("permissions_deny") or []
    for path in policy.get("critical_paths") or []:
        probe = {"action": "edit", "target": path}
        if _any_match(soft, probe) and not _any_match(deny, probe):
            violations.append(f"SOFT_ONLY_PROTECTION:{path}")
    return {
        "ok": not violations,
        "violations": violations,
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


# ============================================================ M9 云端交接

def handoff_packet(state: dict) -> dict:
    """迁云端/终端前：已提交/push/同仓/总结；远程控制条件单独核验。"""
    state = state if isinstance(state, dict) else {}
    blockers = []
    if not str(state.get("summary") or "").strip():
        blockers.append("MISSING_SUMMARY")
    if not str(state.get("branch") or "").strip():
        blockers.append("MISSING_BRANCH")
    if state.get("committed") is not True:
        blockers.append("UNCOMMITTED_CHANGES")
    if state.get("pushed") is not True:
        blockers.append("UNPUSHED_BRANCH")
    dirty = state.get("uncommitted_files") or []
    if dirty and state.get("stashed") is not True:
        blockers.append("DIRTY_WORKTREE")
    if state.get("same_repo") is False:
        blockers.append("REPO_MISMATCH")

    rc_reasons = []
    if state.get("remote_control") is True:
        if state.get("laptop_running") is not True:
            rc_reasons.append("LAPTOP_MUST_STAY_RUNNING")
        if state.get("session_active") is not True:
            rc_reasons.append("SESSION_MUST_STAY_ACTIVE")
        if state.get("login") != "claude_account":
            rc_reasons.append("REMOTE_CONTROL_REQUIRES_CLAUDE_ACCOUNT_NOT_API_KEY")
        if state.get("team_or_enterprise") is True and state.get("owner_enabled_rc") is not True:
            rc_reasons.append("OWNER_NOT_ENABLED")

    return {
        "status": "READY" if not blockers else "BLOCKED",
        "blockers": blockers,
        "carried": {"summary": state.get("summary"), "branch": state.get("branch"),
                    "files_auto_transferred": False},
        "remote_control_ok": not rc_reasons,
        "remote_control_reasons": rc_reasons,
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


def parallel_session_conflicts(sessions: list[dict]) -> dict:
    """并行云会话须各自独立仓库副本；共享副本/同副本同分支判冲突。"""
    seen_copy: dict[str, str] = {}
    seen_branch: dict[tuple, str] = {}
    conflicts = []
    for s in sessions or []:
        if not isinstance(s, dict):
            continue
        sid = str(s.get("id") or "")
        copy = str(s.get("repo_copy_id") or "")
        branch = str(s.get("branch") or "")
        if not copy:
            conflicts.append({"session": sid, "reason": "MISSING_REPO_COPY_ID"})
        elif copy in seen_copy:
            conflicts.append({"session": sid, "other": seen_copy[copy], "reason": "SHARED_REPO_COPY"})
        else:
            seen_copy[copy] = sid
        key = (copy, branch)
        if copy and branch and key in seen_branch:
            conflicts.append({"session": sid, "other": seen_branch[key], "reason": "SAME_BRANCH_SAME_COPY"})
        elif copy and branch:
            seen_branch[key] = sid
    return {
        "ok": not conflicts,
        "conflicts": conflicts,
        "session_count": len([s for s in (sessions or []) if isinstance(s, dict)]),
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


# ============================================================ M10 周期维护合同

def evaluate_maintenance_result(task: dict, result: dict) -> dict:
    """周常杂活：不可复现不建 PR；必须前失败后连续 N 过；已有未关闭 PR 跳过。"""
    task = task if isinstance(task, dict) else {}
    result = result if isinstance(result, dict) else {}
    required_runs = int(task.get("required_consecutive_passes") or DEFAULT_FLAKY_PASS_RUNS)
    violations = []
    if result.get("open_pr_for_target") is True:
        return {
            "ok": True, "action": "SKIP_OPEN_PR_EXISTS", "pr_allowed": False,
            "violations": [], "consecutive_passes": int(result.get("consecutive_passes_after") or 0),
            "required": required_runs, "checked": result.get("checked") or [],
            "auto_adopt_allowed": False, **EXPECTED_SIX,
        }
    if result.get("reproduced") is not True or result.get("fail_before_fix") is not True:
        if result.get("pr_created") is True:
            violations.append("PR_WITHOUT_REPRO")
        return {
            "ok": not violations, "action": "SKIP_NO_REPRO", "pr_allowed": False,
            "violations": violations,
            "consecutive_passes": int(result.get("consecutive_passes_after") or 0),
            "required": required_runs, "checked": result.get("checked") or [],
            "auto_adopt_allowed": False, **EXPECTED_SIX,
        }
    passes = int(result.get("consecutive_passes_after") or 0)
    if passes < required_runs:
        violations.append("INSUFFICIENT_CONSECUTIVE_PASSES")
    if result.get("bad_pr_followup") is True and result.get("instructions_updated") is not True:
        violations.append("INSTRUCTIONS_NOT_UPDATED_AFTER_BAD_PR")
    extra_connectors = [c for c in (task.get("connectors") or [])
                        if c not in (task.get("needed_connectors") or [])]
    if extra_connectors:
        violations.append("CONNECTORS_NOT_MINIMIZED")
    action = "CREATE_DRAFT_PR" if not violations else "BLOCK_PR"
    return {
        "ok": not violations, "action": action, "pr_allowed": action == "CREATE_DRAFT_PR",
        "violations": violations, "consecutive_passes": passes, "required": required_runs,
        "extra_connectors": extra_connectors, "checked": result.get("checked") or [],
        "auto_adopt_allowed": False, **EXPECTED_SIX,
    }


# ============================================================ M11 合并前船闸

def ship_preflight(state: dict) -> dict:
    """PR 前船闸：临时文件/secret 内容扫描/自动合并/分支保护/公开仓库路径。"""
    state = state if isinstance(state, dict) else {}
    changed = [str(x) for x in (state.get("changed_files") or [])]
    intended = [str(x) for x in (state.get("intended_files") or [])]
    violations = []
    unrelated = [f for f in changed if f not in intended] if intended else []
    if unrelated:
        violations.append("UNRELATED_CHANGED_FILES")
    temp_files = [f for f in changed
                  if any(fnmatch.fnmatchcase(f.rsplit("/", 1)[-1], pat) for pat in TEMP_FILE_PATTERNS)]
    if temp_files:
        violations.append("TEMP_FILE_INCLUDED")
    if state.get("content_scan_performed") is not True:
        violations.append("CONTENT_SCAN_MISSING")
    secret_findings = state.get("secret_findings") or []
    if secret_findings:
        violations.append("SECRET_CONTENT_DETECTED")
    if state.get("auto_merge_enabled") is True:
        violations.append("AUTO_MERGE_ENABLED")
    if state.get("important_branch") is True and state.get("branch_protected") is not True:
        violations.append("IMPORTANT_BRANCH_UNPROTECTED")
    if state.get("is_public_repo") is True and state.get("committed_on_branch") is not True:
        violations.append("PUBLIC_REPO_DIRECT_SHIP")
    return {
        "ok": not violations,
        "status": "READY_FOR_PR" if not violations else "BLOCKED",
        "violations": violations,
        "temp_files": temp_files,
        "unrelated": unrelated,
        "filename_only_scan_sufficient": False,
        "secret_findings": len(secret_findings),
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


# ============================================================ M12 审查分诊

_CRITICAL_KINDS = ("auth", "billing", "deletion", "migration")


def _risk_score(change: dict) -> tuple:
    kind = str(change.get("kind") or "other")
    critical = kind in _CRITICAL_KINDS
    reversible = change.get("reversible") is not False
    churn = int(change.get("lines_added") or 0) + int(change.get("lines_deleted") or 0)
    return (1 if critical else 0, 0 if reversible else 1, churn)


def review_triage(changes: list[dict], self_report: dict) -> dict:
    """先决定审什么：难回滚/难撤回优先；自述须有实跑命令；未查/决定要披露；独立复跑一项。"""
    chs = [c for c in (changes or []) if isinstance(c, dict)]
    report = self_report if isinstance(self_report, dict) else {}
    ordered = sorted(chs, key=_risk_score, reverse=True)
    ordered_paths = [str(c.get("path")) for c in ordered]
    must_review = [str(c.get("path")) for c in ordered
                   if str(c.get("kind") or "other") in _CRITICAL_KINDS
                   or c.get("reversible") is False]
    violations = []
    checks = report.get("reported_checks")
    if not isinstance(checks, list):
        violations.append("NO_REPORTED_CHECKS")
        checks = []
    for c in checks:
        if not isinstance(c, dict):
            violations.append("INVALID_CHECK_ENTRY")
            continue
        if c.get("ran") is not True or not str(c.get("command") or "").strip():
            violations.append(f"SELF_REPORT_UNBACKED:{c.get('name')}")
    actual = report.get("actual_commands")
    if isinstance(actual, list):
        actual_set = {str(x) for x in actual}
        for c in checks:
            if isinstance(c, dict) and str(c.get("command")) not in actual_set:
                violations.append(f"CHECK_NOT_ACTUALLY_RUN:{c.get('name')}")
    if not isinstance(report.get("unchecked"), list):
        violations.append("UNCHECKED_NOT_DISCLOSED")
    if not isinstance(report.get("decisions"), list):
        violations.append("DECISIONS_NOT_DISCLOSED")
    if chs and ordered_paths:
        hardest = report.get("hardest_to_undo")
        if hardest != ordered_paths[0]:
            violations.append("HARDEST_TO_UNDO_MISMATCH")
    rerun = report.get("independent_rerun")
    rerun_ok = isinstance(rerun, dict) and rerun.get("ran") is True and bool(str(rerun.get("check") or "").strip())
    if not rerun_ok:
        violations.append("NO_INDEPENDENT_RERUN")
    return {
        "ok": not violations,
        "status": "REVIEW_READY" if not violations else "NOT_READY",
        "ordered_paths": ordered_paths,
        "must_review": must_review,
        "self_report_trusted_alone": False,
        "independent_rerun_ok": rerun_ok,
        "violations": violations,
        "auto_adopt_allowed": False,
        **EXPECTED_SIX,
    }


# ============================================================ 只读姿态（真实台账）

_MECHANISM_SIGNALS = (
    ("verification", ("VERIFICATION_READINESS",)),
    ("scope_fix", ("SCOPE_FIX", "CLASS_FIX")),
    ("outcome_contract", ("OUTCOME_CONTRACT",)),
    ("clarification", ("CLARIFICATION_DECISION",)),
    ("adversarial_review", ("ADVERSARIAL_VERIFY",)),
    ("stop_hook", ("STOP_HOOK", "FINISH_GATE")),
    ("rule_promotion", ("RULE_PROMOTION",)),
    ("permission", ("PERMISSION_DECISION",)),
    ("cloud_handoff", ("CLOUD_HANDOFF",)),
    ("scheduled_maintenance", ("SCHEDULED_MAINTENANCE",)),
    ("ship_preflight", ("SHIP_PREFLIGHT",)),
    ("review_triage", ("REVIEW_TRIAGE",)),
)


def posture(governance_rows, heartbeat_rows) -> dict:
    """从真实台账只读派生 12 项能力的观测姿态；无事件如实 NOT_OBSERVED，不假装有。"""
    gov = list(governance_rows or [])
    hb = list(heartbeat_rows or [])
    all_rows = gov + hb
    signals = {}
    for key, markers in _MECHANISM_SIGNALS:
        count = 0
        for r in all_rows:
            if not isinstance(r, dict):
                continue
            ev = str(r.get("event") or "").upper()
            if any(m in ev for m in markers):
                count += 1
            elif key == "scheduled_maintenance" and str(r.get("trigger_source") or "").upper() == "SCHEDULED":
                count += 1
        signals[key] = count
    observed = sorted(k for k, v in signals.items() if v > 0)
    body = {
        "schema": SCHEMA + "/posture",
        "status": "OBSERVED" if all_rows else "NO_ROWS",
        "raw_rows": len(all_rows),
        "governance_rows": len(gov),
        "heartbeat_rows": len(hb),
        "mechanisms_implemented": 12,
        "signals": signals,
        "observed_mechanisms": observed,
        "not_observed": sorted(k for k, v in signals.items() if v == 0),
        "evidence_scope": "ledger_posture_only_not_capability_evidence",
        "auto_adopt_allowed": False,
        "auto_accepted": False,
    }
    body["signal_sha"] = _canonical_sha({k: body[k] for k in (
        "raw_rows", "governance_rows", "heartbeat_rows", "signals", "mechanisms_implemented")})
    return body


if __name__ == "__main__":
    print(json.dumps({"schema": SCHEMA, "mechanisms": 12,
                      "stop_block_limit": DEFAULT_STOP_BLOCK_LIMIT,
                      "memory_line_limit": DEFAULT_MEMORY_LINE_LIMIT,
                      "flaky_pass_runs": DEFAULT_FLAKY_PASS_RUNS},
                     ensure_ascii=False, indent=2))
