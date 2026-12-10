""" MAO — Multi-Agent Orchestration Gate 只读体检探针（网易智企'帝王蟹'多Agent实践借鉴）。

一手出处（详见 SAFARI_MULTI_AGENT_ORCHESTRATION_20261210.md + audit_multi_agent_orchestration_20261210/）：
微信公众号'奇点折射' 2026-12-10 18:00，裴明明《从'会用 Agent'到'组织级生产力'：
网易智企企业 AI 平台（帝王蟹）多 Agent 设计与实践》演讲实录，一手逐字锚点 sources.json
SHA256 db4b867ac3e6eb37e484cd319d2c8a94fe117f398eeec134a9d2e307278f38f0（prereg 编译前锁存）。

机制条目（显式写出的原文→本仓锚点，供知识卡抽取；不臆造）：
- M1 role_boundary：角色唯一绑定+专属环境，多角色须真实能力差异（→ 本仓 §9e 自组织角色边界）
- M2 orchestration：拆分判据=能力差异；写操作多/强依赖归单Agent；逐层识别只给候选（→ 本仓 §9e 命名可审视）
- M3 state_machine：计划确认前不派发；依赖满足才派发；流程态与任务态分离（→ 本仓 §9f 自动运行有守卫）
- M4 recovery：workflow为准索引派生；原子写；无法确认暂缓不猜；未提交不进下游（→ 本仓派生快照/manifest 重建纪律）
- M5 artifact_acceptance：结构+质量双层；不凭自说完成；重试上限止损（→ 本仓 KB-R07 自洽≠有效）
- M6 context_governance：只共享校验后摘要+路径，敏感隔离；记忆治理后进知识库（→ 本仓 §9d 严格去重/一手分级）
- M7 self_evolution_loop：执行-评估-反思-优化回写Skill/工具/角色/评测集（→ 本仓 §9g 凝炼→预检→再凝炼闭环）
- M8 boundary：input-required 暂停等用户；三阶段不自封（→ 本仓 L3 终裁权归用户）

边界（不可破）：候选探针代码化 ≠ 落盘采用生产机制（§9c）。本探针只读、不进 verdict、
不编译门禁、不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
自洽≠有效（KB-R07）：本探针 selfcheck 全绿只证明可证伪守卫在场，不等于该机制已被生产采用。
"""

from __future__ import annotations

import json
import sys

# ── 固定六字段（真 bool，禁字符串/整数伪装）─────────────────────────────
SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# ── 受控枚举（模型漂移 done/完成/finished ≠ completed 的教训，S1-A10）─────
TASK_STATE = frozenset({"pending", "running", "submitted", "verified", "failed"})
FLOW_PHASE = frozenset({"planning", "confirming", "executing", "verifying", "closing"})
ROLE_KIND = frozenset({"controller", "expert", "user"})
SHARE_KIND = frozenset({"verified_summary", "artifact_path", "raw_reasoning", "secret_credential"})
CONFIDENCE_TIER = frozenset({"rule", "vector", "small_model", "llm", "undetermined"})
STAGES = ("dispatchable", "evolvable", "org_productivity")

MAO = type("MAOConst", (), {
    "INVALID_INPUT": "MAO.INVALID_INPUT",
    "ROLE_NOT_UNIQUE": "MAO.ROLE_NOT_UNIQUE",
    "NO_REAL_DIFFERENCE": "MAO.NO_REAL_DIFFERENCE",
    "WRITE_HEAVY_NEEDS_SINGLE": "MAO.WRITE_HEAVY_NEEDS_SINGLE",
    "DISPATCH_BEFORE_CONFIRM": "MAO.DISPATCH_BEFORE_CONFIRM",
    "DEP_UNSATISFIED": "MAO.DEP_UNSATISFIED",
    "FLOW_TASK_STATE_MIXED": "MAO.FLOW_TASK_STATE_MIXED",
    "RECOVERY_NO_WORKFLOW": "MAO.RECOVERY_NO_WORKFLOW",
    "RECOVERY_GUESS": "MAO.RECOVERY_GUESS",
    "UNSUBMITTED_DOWNSTREAM": "MAO.UNSUBMITTED_DOWNSTREAM",
    "ARTIFACT_CLAIM_ONLY": "MAO.ARTIFACT_CLAIM_ONLY",
    "RETRY_LIMIT_BREACH": "MAO.RETRY_LIMIT_BREACH",
    "SENSITIVE_SHARED": "MAO.SENSITIVE_SHARED",
    "MEMORY_UNGOVERNED": "MAO.MEMORY_UNGOVERNED",
    "LOOP_INCOMPLETE": "MAO.LOOP_INCOMPLETE",
    "SELF_DECLARE_L5": "MAO.SELF_DECLARE_L5",
    "FLAG": "MAO_ORCHESTRATION_BOUNDARY",
})()

_INV = MAO.INVALID_INPUT


def _bool(x):  # 真 bool 守卫
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── M1 角色边界：唯一绑定 + 专属环境 + 真实能力差异 ─────────────────────
def role_boundary(nodes: list) -> dict:
    """nodes: [{name, role, has_env, capability_tag}]. controller 不当执行者。"""
    if not isinstance(nodes, list) or not nodes:
        return {"ok": False, "code": _INV}
    seen = {}
    for n in nodes:
        if not isinstance(n, dict) or not isinstance(n.get("name"), str):
            return {"ok": False, "code": _INV}
        role = n.get("role")
        if role not in ROLE_KIND:
            return {"ok": False, "code": _INV}
        if role == "expert":
            if not _bool(n.get("has_env")) or not n["has_env"]:
                return {"ok": False, "code": "MAO.ROLE_NOT_UNIQUE"}  # 专家须专属环境
            tag = n.get("capability_tag")
            if not isinstance(tag, str) or not tag:
                return {"ok": False, "code": "MAO.NO_REAL_DIFFERENCE"}
            if tag in seen and seen[tag] != n["name"]:
                return {"ok": False, "code": "MAO.NO_REAL_DIFFERENCE"}  # 两个专家同能力=无差异
            seen[tag] = n["name"]
    # 至少一个 controller 负责规划，且 controller 节点不承担具体执行产物
    controllers = [n for n in nodes if n.get("role") == "controller"]
    if not controllers:
        return {"ok": False, "code": "MAO.ROLE_NOT_UNIQUE"}
    return {"ok": True, "code": MAO.FLAG}


# ── M2 编排：拆分判据 + 逐层识别只给候选 ────────────────────────────────
def orchestration(intent: dict) -> dict:
    """intent: {tier, write_heavy, strong_dep, shared_state, real_cap_diff, result}."""
    if not isinstance(intent, dict):
        return {"ok": False, "code": _INV}
    tier = intent.get("tier")
    if tier not in CONFIDENCE_TIER:
        return {"ok": False, "code": _INV}
    for k in ("write_heavy", "strong_dep", "shared_state", "real_cap_diff"):
        if not _bool(intent.get(k)):
            return {"ok": False, "code": _INV}
    result = intent.get("result")
    if result not in ("single", "multi", "candidate_roles"):
        return {"ok": False, "code": _INV}
    # 写操作多/强依赖/共享状态 → 必须单 Agent；此时若判 multi 则违规
    if (intent["write_heavy"] or intent["strong_dep"] or intent["shared_state"]) and result == "multi":
        return {"ok": False, "code": "MAO.WRITE_HEAVY_NEEDS_SINGLE"}
    # 无真实能力差异却判 multi → 违规
    if not intent["real_cap_diff"] and result == "multi":
        return {"ok": False, "code": "MAO.NO_REAL_DIFFERENCE"}
    # 意图识别层只给候选角色，不直接派发（result=candidate_roles 是合法中间态）
    return {"ok": True, "code": MAO.FLAG}


# ── M3 状态机：确认前不派发 + 依赖满足 + 流程态/任务态分离 ──────────────
def state_machine(flow: dict) -> dict:
    """flow: {phase, plan_confirmed, node, deps_satisfied, task_state_owner}."""
    if not isinstance(flow, dict):
        return {"ok": False, "code": _INV}
    if flow.get("phase") not in FLOW_PHASE:
        return {"ok": False, "code": _INV}
    for k in ("plan_confirmed", "deps_satisfied"):
        if not _bool(flow.get(k)):
            return {"ok": False, "code": _INV}
    owner = flow.get("task_state_owner")
    if owner not in ROLE_KIND:
        return {"ok": False, "code": _INV}
    # 未确认计划就派发（phase=executing 且未确认）→ 违规
    if flow["phase"] == "executing" and not flow["plan_confirmed"]:
        return {"ok": False, "code": "MAO.DISPATCH_BEFORE_CONFIRM"}
    # 已确认但依赖未满足就派发 → 违规
    if flow["phase"] == "executing" and not flow["deps_satisfied"]:
        return {"ok": False, "code": "MAO.DEP_UNSATISFIED"}
    # 流程态由主控驱动，任务态由专家反馈：任务态 owner 不得为 controller
    if owner == "controller":
        return {"ok": False, "code": "MAO.FLOW_TASK_STATE_MIXED"}
    return {"ok": True, "code": MAO.FLAG}


# ── M4 恢复：workflow为准 + 原子写 + 暂缓不猜 + 未提交不进下游 ──────────
def recovery(evt: dict) -> dict:
    """evt: {workflow_exists, index_is_derived, atomic_write, status, node_submitted}."""
    if not isinstance(evt, dict):
        return {"ok": False, "code": _INV}
    for k in ("workflow_exists", "index_is_derived", "atomic_write", "node_submitted"):
        if not _bool(evt.get(k)):
            return {"ok": False, "code": _INV}
    status = evt.get("status")
    if status not in ("active", "has_result", "unknown"):
        return {"ok": False, "code": _INV}
    if not evt["workflow_exists"]:
        return {"ok": False, "code": "MAO.RECOVERY_NO_WORKFLOW"}
    if not evt["index_is_derived"] or not evt["atomic_write"]:
        return {"ok": False, "code": "MAO.RECOVERY_NO_WORKFLOW"}  # 索引非派生/非原子写=状态不可信
    if status == "unknown":
        return {"ok": False, "code": "MAO.RECOVERY_GUESS"}  # 无法确认→暂缓，不猜完成/失败
    if status == "has_result" and not evt["node_submitted"]:
        return {"ok": False, "code": "MAO.UNSUBMITTED_DOWNSTREAM"}
    return {"ok": True, "code": MAO.FLAG}


# ── M5 产物验收：结构+质量双层 + 不凭自说 + 重试上限止损 ────────────────
def artifact_acceptance(a: dict) -> dict:
    """a: {exists, path_ok, format_ok, content_ok, quality_ok, self_claimed_done, retries, retry_limit}."""
    if not isinstance(a, dict):
        return {"ok": False, "code": _INV}
    for k in ("exists", "path_ok", "format_ok", "content_ok", "quality_ok", "self_claimed_done"):
        if not _bool(a.get(k)):
            return {"ok": False, "code": _INV}
    for k in ("retries", "retry_limit"):
        if not isinstance(a.get(k), int) or isinstance(a[k], bool) or a[k] < 0:
            return {"ok": False, "code": _INV}
    # 只凭自说完成、无实际产物 → 违规（自洽≠有效）
    if a["self_claimed_done"] and not (a["exists"] and a["path_ok"] and a["content_ok"]):
        return {"ok": False, "code": "MAO.ARTIFACT_CLAIM_ONLY"}
    # 结构过了但业务质量没过 → 不算交付
    if a["exists"] and not a["quality_ok"]:
        return {"ok": False, "code": "MAO.ARTIFACT_CLAIM_ONLY"}
    # 超过重试上限仍交付 → 违规（应停止并说明限制）
    if a["retries"] > a["retry_limit"]:
        return {"ok": False, "code": "MAO.RETRY_LIMIT_BREACH"}
    return {"ok": True, "code": MAO.FLAG}


# ── M6 上下文治理：只共享校验后摘要+路径，敏感隔离，记忆治理后进库 ──────
def context_governance(ctx: dict) -> dict:
    """ctx: {shares:[{kind, verified}], memory_governed, memory_reviewed}."""
    if not isinstance(ctx, dict) or not isinstance(ctx.get("shares"), list):
        return {"ok": False, "code": _INV}
    for k in ("memory_governed", "memory_reviewed"):
        if not _bool(ctx.get(k)):
            return {"ok": False, "code": _INV}
    for s in ctx["shares"]:
        if not isinstance(s, dict):
            return {"ok": False, "code": _INV}
        kind, verified = s.get("kind"), s.get("verified")
        if kind not in SHARE_KIND or not _bool(verified):
            return {"ok": False, "code": _INV}
        # 原始推理/凭证外泄 → 违规；或未经校验就共享 → 违规
        if kind in ("raw_reasoning", "secret_credential"):
            return {"ok": False, "code": "MAO.SENSITIVE_SHARED"}
        if not verified:
            return {"ok": False, "code": "MAO.SENSITIVE_SHARED"}
    # 记忆未治理/未审核就进知识库 → 违规
    if not ctx["memory_governed"] or not ctx["memory_reviewed"]:
        return {"ok": False, "code": "MAO.MEMORY_UNGOVERNED"}
    return {"ok": True, "code": MAO.FLAG}


# ── M7 自进化闭环：执行-评估-反思-优化回写 ──────────────────────────────
def self_evolution_loop(loop: dict) -> dict:
    """loop: {executed, evaluated, reflected, optimized, writeback_targets:[...]}."""
    if not isinstance(loop, dict):
        return {"ok": False, "code": _INV}
    for k in ("executed", "evaluated", "reflected", "optimized"):
        if not _bool(loop.get(k)):
            return {"ok": False, "code": _INV}
    targets = loop.get("writeback_targets")
    if not isinstance(targets, list) or not all(isinstance(t, str) for t in targets):
        return {"ok": False, "code": _INV}
    # 四步缺一 → 闭环不完整
    if not all(loop[k] for k in ("executed", "evaluated", "reflected", "optimized")):
        return {"ok": False, "code": "MAO.LOOP_INCOMPLETE"}
    # 声称优化却无回写目标 → 违规（优化必须落到 Skill/工具/角色/评测集）
    need = {"skill", "tool", "role", "evalset"}
    if not need.intersection(set(targets)):
        return {"ok": False, "code": "MAO.LOOP_INCOMPLETE"}
    return {"ok": True, "code": MAO.FLAG}


# ── M8 边界：input-required 暂停等用户 + 三阶段不自封 ───────────────────
def boundary(b: dict) -> dict:
    """b: {needs_user_input, paused_for_user, claimed_stage, six}."""
    if not isinstance(b, dict):
        return {"ok": False, "code": _INV}
    for k in ("needs_user_input", "paused_for_user"):
        if not _bool(b.get(k)):
            return {"ok": False, "code": _INV}
    stage = b.get("claimed_stage")
    if stage not in STAGES:
        return {"ok": False, "code": _INV}
    if not _six_ok(b.get("six")):
        return {"ok": False, "code": _INV}
    # 需要用户输入却没暂停 → 违规（终裁权归用户）
    if b["needs_user_input"] and not b["paused_for_user"]:
        return {"ok": False, "code": "MAO.INVALID_INPUT"}
    # 三阶段是渐进展望；候选探针只声明短期可调度，自封为中期/长期=自封等级（终裁权归用户）。
    # 注意：六字段恒定已由 _six_ok 在上方守卫，自封判据不靠篡改六字段来触发。
    if stage != "dispatchable":
        return {"ok": False, "code": "MAO.SELF_DECLARE_L5"}
    return {"ok": True, "code": MAO.FLAG}


DIMENSIONS = (
    ("role_boundary", role_boundary),
    ("orchestration", orchestration),
    ("state_machine", state_machine),
    ("recovery", recovery),
    ("artifact_acceptance", artifact_acceptance),
    ("context_governance", context_governance),
    ("self_evolution_loop", self_evolution_loop),
    ("boundary", boundary),
)


def audit(case: dict) -> dict:
    """对单个用例跑 8 维度判定。case: {<dimension>: payload, ...}。"""
    if not isinstance(case, dict):
        return {"ok": False, "code": _INV, "six": SIX_FIELDS}
    results = {}
    for name, fn in DIMENSIONS:
        if name not in case:
            return {"ok": False, "code": _INV, "six": SIX_FIELDS, "missing": name}
        results[name] = fn(case[name])
    ok = all(r["ok"] for r in results.values())
    return {"ok": ok, "results": results, "six": dict(SIX_FIELDS)}


# ── 合法基线用例 ────────────────────────────────────────────────────────
BASELINE = {
    "role_boundary": [
        {"name": "controller", "role": "controller", "has_env": True, "capability_tag": "plan"},
        {"name": "writer", "role": "expert", "has_env": True, "capability_tag": "writing"},
        {"name": "image", "role": "expert", "has_env": True, "capability_tag": "image"},
    ],
    "orchestration": {"tier": "small_model", "write_heavy": False, "strong_dep": False,
                      "shared_state": False, "real_cap_diff": True, "result": "multi"},
    "state_machine": {"phase": "executing", "plan_confirmed": True, "deps_satisfied": True,
                      "task_state_owner": "expert"},
    "recovery": {"workflow_exists": True, "index_is_derived": True, "atomic_write": True,
                 "status": "has_result", "node_submitted": True},
    "artifact_acceptance": {"exists": True, "path_ok": True, "format_ok": True, "content_ok": True,
                             "quality_ok": True, "self_claimed_done": True, "retries": 0, "retry_limit": 2},
    "context_governance": {"shares": [{"kind": "verified_summary", "verified": True},
                                       {"kind": "artifact_path", "verified": True}],
                            "memory_governed": True, "memory_reviewed": True},
    "self_evolution_loop": {"executed": True, "evaluated": True, "reflected": True, "optimized": True,
                             "writeback_targets": ["skill", "evalset"]},
    "boundary": {"needs_user_input": False, "paused_for_user": False,
                 "claimed_stage": "dispatchable", "six": dict(SIX_FIELDS)},
}


def _mutate(dim: str, **changes):
    import copy
    c = copy.deepcopy(BASELINE)
    target = c[dim]
    if isinstance(target, list):
        # role_boundary 是 list[dict]：把变更打到每个节点上
        for item in target:
            if isinstance(item, dict):
                item.update(changes)
    elif isinstance(target, dict):
        target.update(changes)
    return c


def _selfcheck() -> dict:
    shots = {}
    # 基线应全绿
    shots["baseline_ok"] = audit(BASELINE)["ok"] is True
    # 注入反例必红（每维度至少一条）
    shots["role_no_env"] = role_boundary([
        {"name": "writer", "role": "expert", "has_env": False, "capability_tag": "writing"},
        {"name": "ctl", "role": "controller", "has_env": True, "capability_tag": "plan"}])["code"] == "MAO.ROLE_NOT_UNIQUE"
    shots["role_no_diff"] = role_boundary([
        {"name": "a", "role": "expert", "has_env": True, "capability_tag": "same"},
        {"name": "b", "role": "expert", "has_env": True, "capability_tag": "same"},
        {"name": "ctl", "role": "controller", "has_env": True, "capability_tag": "plan"}])["code"] == "MAO.NO_REAL_DIFFERENCE"
    shots["write_heavy_multi"] = orchestration({"tier": "llm", "write_heavy": True, "strong_dep": False,
        "shared_state": False, "real_cap_diff": True, "result": "multi"})["code"] == "MAO.WRITE_HEAVY_NEEDS_SINGLE"
    shots["no_diff_multi"] = orchestration({"tier": "llm", "write_heavy": False, "strong_dep": False,
        "shared_state": False, "real_cap_diff": False, "result": "multi"})["code"] == "MAO.NO_REAL_DIFFERENCE"
    shots["dispatch_before_confirm"] = state_machine({"phase": "executing", "plan_confirmed": False,
        "deps_satisfied": True, "task_state_owner": "expert"})["code"] == "MAO.DISPATCH_BEFORE_CONFIRM"
    shots["dep_unsatisfied"] = state_machine({"phase": "executing", "plan_confirmed": True,
        "deps_satisfied": False, "task_state_owner": "expert"})["code"] == "MAO.DEP_UNSATISFIED"
    shots["flow_task_mixed"] = state_machine({"phase": "executing", "plan_confirmed": True,
        "deps_satisfied": True, "task_state_owner": "controller"})["code"] == "MAO.FLOW_TASK_STATE_MIXED"
    shots["recovery_no_workflow"] = recovery({"workflow_exists": False, "index_is_derived": True,
        "atomic_write": True, "status": "has_result", "node_submitted": True})["code"] == "MAO.RECOVERY_NO_WORKFLOW"
    shots["recovery_guess"] = recovery({"workflow_exists": True, "index_is_derived": True,
        "atomic_write": True, "status": "unknown", "node_submitted": True})["code"] == "MAO.RECOVERY_GUESS"
    shots["unsubmitted_downstream"] = recovery({"workflow_exists": True, "index_is_derived": True,
        "atomic_write": True, "status": "has_result", "node_submitted": False})["code"] == "MAO.UNSUBMITTED_DOWNSTREAM"
    shots["claim_only"] = artifact_acceptance({"exists": False, "path_ok": True, "format_ok": True,
        "content_ok": False, "quality_ok": True, "self_claimed_done": True, "retries": 0, "retry_limit": 2})["code"] == "MAO.ARTIFACT_CLAIM_ONLY"
    shots["quality_not_pass"] = artifact_acceptance({"exists": True, "path_ok": True, "format_ok": True,
        "content_ok": True, "quality_ok": False, "self_claimed_done": True, "retries": 0, "retry_limit": 2})["code"] == "MAO.ARTIFACT_CLAIM_ONLY"
    shots["retry_breach"] = artifact_acceptance({"exists": True, "path_ok": True, "format_ok": True,
        "content_ok": True, "quality_ok": True, "self_claimed_done": True, "retries": 5, "retry_limit": 2})["code"] == "MAO.RETRY_LIMIT_BREACH"
    shots["sensitive_shared"] = context_governance({"shares": [{"kind": "secret_credential", "verified": True}],
        "memory_governed": True, "memory_reviewed": True})["code"] == "MAO.SENSITIVE_SHARED"
    shots["memory_ungoverned"] = context_governance({"shares": [{"kind": "verified_summary", "verified": True}],
        "memory_governed": False, "memory_reviewed": True})["code"] == "MAO.MEMORY_UNGOVERNED"
    shots["loop_incomplete"] = self_evolution_loop({"executed": True, "evaluated": True, "reflected": False,
        "optimized": True, "writeback_targets": ["skill"]})["code"] == "MAO.LOOP_INCOMPLETE"
    shots["no_writeback"] = self_evolution_loop({"executed": True, "evaluated": True, "reflected": True,
        "optimized": True, "writeback_targets": ["nothing"]})["code"] == "MAO.LOOP_INCOMPLETE"
    shots["no_pause_for_user"] = boundary({"needs_user_input": True, "paused_for_user": False,
        "claimed_stage": "dispatchable", "six": dict(SIX_FIELDS)})["code"] == MAO.INVALID_INPUT
    shots["self_declare_l5"] = boundary({"needs_user_input": False, "paused_for_user": False,
        "claimed_stage": "org_productivity", "six": dict(SIX_FIELDS)})["code"] == "MAO.SELF_DECLARE_L5"
    # 六字段真 bool 守卫
    shots["six_fields_valid"] = _six_ok(SIX_FIELDS) is True
    bad = dict(SIX_FIELDS); bad["consumed"] = "false"
    shots["six_fields_reject_str"] = _six_ok(bad) is False
    clean = all(shots.values())
    return {"flag": "MAO_SELFCHECK_GREEN" if clean else "MAO_SELFCHECK_RED",
            "clean": clean, "shots": shots,
            "six": dict(SIX_FIELDS)}


def _live() -> dict:
    """活体：在注入反例上跑完整 audit，确认整体判红且六字段不变。"""
    shots = {}
    shots["baseline_green"] = audit(BASELINE)["ok"] is True
    shots["audit_role_breach_red"] = audit(_mutate("role_boundary", has_env=False))["ok"] is False
    shots["audit_state_breach_red"] = audit(_mutate("state_machine", plan_confirmed=False))["ok"] is False
    shots["audit_recovery_breach_red"] = audit(_mutate("recovery", status="unknown"))["ok"] is False
    shots["audit_artifact_breach_red"] = audit(_mutate("artifact_acceptance", quality_ok=False))["ok"] is False
    shots["audit_context_breach_red"] = audit(_mutate("context_governance",
        shares=[{"kind": "raw_reasoning", "verified": True}]))["ok"] is False
    shots["audit_loop_breach_red"] = audit(_mutate("self_evolution_loop", optimized=False))["ok"] is False
    shots["audit_boundary_breach_red"] = audit(_mutate("boundary", needs_user_input=True))["ok"] is False
    shots["six_fields_unchanged_in_audit"] = audit(BASELINE)["six"] == SIX_FIELDS
    shots["six_fields_unchanged_in_breach"] = audit(_mutate("recovery", node_submitted=False))["six"] == SIX_FIELDS
    clean = all(shots.values())
    return {"flag": "MAO_LIVE_GREEN" if clean else "MAO_LIVE_RED",
            "clean": clean, "shots": shots, "six": dict(SIX_FIELDS)}


def main() -> int:
    out = {"schema": "multi-agent-orchestration-gate/v1", "flag": MAO.FLAG,
           "selfcheck": _selfcheck(), "live": _live(), "six": dict(SIX_FIELDS),
           "boundary": "候选探针代码化≠落盘采用（§9c）；不进verdict/不编译门禁/不翻三值六字段/不自封；终裁权在用户；自洽≠有效（KB-R07）"}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if (out["selfcheck"]["clean"] and out["live"]["clean"]) else 1


if __name__ == "__main__":
    sys.exit(main())
