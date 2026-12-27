#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S827 Harness Loop 归因与受控修改：快手电商导购 Harness Loop 实践的确定性落地。

来源（一手文本 audit_harness_loop_kuaishou_20261227/sources/article_webfetch.txt，40 锚点逐字唯一命中）：
  - A23/A24/A25 归因三步：分类约束（先收敛到 ≤2 模块）→ 定向取证 → 共因归并
  - A21 修复倾向：模型总想往 System Prompt 加约束 / 调大上限 / 加重试，不追根因层
  - A26 分层修复：Prompt 约束 / Skill 流程 / Tool 校验 / Harness 机制
  - A27/A28/A29 受控修改：独立沙箱 + 分层修改（文本类可自改；Context/Memory 策略须人工审查）
  - A30–A34 验证三件事：独立 Bad Case 集（不得回喂分析集）/ 全量回归 / 稳定性指标（时延·成本）
  - A13 轨迹前置处理：先提取异常节点、做初步归因、把共性信息先消费掉
  - A39/A40 共因泛化：修的是共因还是特例（单例不得冒充共因修复）

纪律：
  - 纯函数、确定性、仅 stdlib（hashlib/json），零网络/IO/spawn/LLM 字面；
  - 阈值只取原文定性结构（≤2 模块、≥2 独立实例），不吸收任何外部性能数值；
  - 不编译门禁、不进 verdict、不注册 _LAZY、无 live_regression、不改冻结五件套；
  - 不自动改生产判据；六字段边界固定；终裁权在用户。
"""
from __future__ import annotations

import hashlib
import json

SCHEMA = "harness-loop-attribution/v1"

EXPECTED_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 原文 A18/A20/A21/A22/A26 的分层修复词表（受控枚举）。
FIX_LAYERS = ("PROMPT_CONSTRAINT", "SKILL_FLOW", "TOOL_VALIDATION", "HARNESS_MECHANISM")
# 原文 A21 的「修复倾向」反射层：必须有该层直接证据才允许提出。
TENDENCY_LAYERS = ("PROMPT_CONSTRAINT", "THRESHOLD_TUNE", "LIMIT_RAISE", "RETRY_ADD")

# 原文 A27/A28：修改权限按影响范围划分（受控枚举）。
MODIFICATION_SCOPES = ("TEXT_ONLY", "STRATEGY", "FROZEN")
MODIFICATION_TIERS = ("AUTO_SANDBOX", "HUMAN_REVIEW_REQUIRED", "FORBIDDEN_AUTO")

# 本仓 Harness 模块边界（分类约束用；对应原文第一步「先把模块边界告诉它」）。
# fix_layer 表示该模块的失效主要该往哪一层修；risk 表示影响范围等级。
MODULE_BOUNDARIES = {
    "kernel": {
        "boundary": "冻结内核：判定/决策/节律/日历函数；不联网不 spawn；字节锁定",
        "fix_layer": "HARNESS_MECHANISM", "risk": "frozen",
        "evidence_queries": ["kernel:sha256", "constitution:sha256"],
    },
    "verdict": {
        "boundary": "判定三值权威源 audit_l3_gap_targeted/result.json，只读、不自封 L3/L5",
        "fix_layer": "HARNESS_MECHANISM", "risk": "frozen",
        "evidence_queries": ["result:verdict", "result:sha256"],
    },
    "explorer": {
        "boundary": "自进化主循环：配对构造 / 失败模式检测 / 规则族搜索 / 判优 / 采纳",
        "fix_layer": "HARNESS_MECHANISM", "risk": "high",
        "evidence_queries": ["governance:EVO_JUDGEMENT", "governance:EVO_ADOPTED",
                             "heartbeat_evolution:self_evolution"],
    },
    "ledger": {
        "boundary": "append-only 制御台账：提案生命周期 / 去重 / 六字段守恒 / 回放归档",
        "fix_layer": "HARNESS_MECHANISM", "risk": "high",
        "evidence_queries": ["governance:PROPOSAL", "governance:row_sha256"],
    },
    "scheduler": {
        "boundary": "统一调度器角色/周期/幂等键/配额判定（watchdog/self_heal/self_evolution/consolidation）",
        "fix_layer": "HARNESS_MECHANISM", "risk": "high",
        "evidence_queries": ["unified_scheduler:period_key", "heartbeat_evolution:quota_consumed"],
    },
    "gate": {
        "boundary": "状态/发布守卫：status.py --quick、manifest verify、accept/finalize 硬守卫",
        "fix_layer": "TOOL_VALIDATION", "risk": "high",
        "evidence_queries": ["status:quick", "manifest:verify", "accept:steps"],
    },
    "push": {
        "boundary": "远端推送双闸门通道、增量基线、凭据内存边界",
        "fix_layer": "TOOL_VALIDATION", "risk": "high",
        "evidence_queries": ["sync:plan_sync", "sync:receipt"],
    },
    "evidence": {
        "boundary": "prereg/anchors/旁车/报告证据链；分析前锁与 SHA 留痕",
        "fix_layer": "SKILL_FLOW", "risk": "medium",
        "evidence_queries": ["audit:prereg", "audit:anchors", "audit:sidecar"],
    },
    "vendor": {
        "boundary": "外部模型候选提议器：只出候选、不进判定链、失败如实记",
        "fix_layer": "PROMPT_CONSTRAINT", "risk": "low",
        "evidence_queries": ["governance:EVO_VENDOR_CALL"],
    },
    "docs": {
        "boundary": "说明/报告/工作项文本，不参与判定",
        "fix_layer": "PROMPT_CONSTRAINT", "risk": "low",
        "evidence_queries": ["docs:diff"],
    },
}

# 信号 → 模块：只认确定性词形（事件名/错误码），不做语义猜测。
SIGNAL_MODULES = {
    "EVO_JUDGEMENT": "explorer", "EVO_ADOPTED": "explorer", "EVO_EXPERIENCE": "explorer",
    "EVO_RULE_RETAIN_DECISION": "explorer", "EVO_ROLLBACK_PROPOSAL": "explorer",
    "PAIRWISE_CHECK": "explorer", "PAIRWISE_SNAPSHOT": "explorer",
    "DESTRUCTIVE_REFRAME": "explorer", "META_PROPOSAL": "explorer",
    "HL_BLIND_SELECT": "explorer", "FOUR_LAYER_EVAL": "explorer",
    "HL_HANDOFF": "explorer", "BEST_BASELINE_GATE": "explorer",
    "RSI_META_CONTRACT": "explorer", "EVO_NOT_ADOPTED": "explorer",
    "PAIRWISE_REGRESSION": "explorer", "EXPERIENCE_MISS": "explorer",
    "PROPOSAL": "ledger", "PROPOSAL_UNACCEPTED": "ledger",
    "META_DUPLICATE": "ledger", "SAFARI_DUPLICATE": "ledger",
    "PROPOSAL_DUPLICATE": "ledger", "SYNC_CLOSEOUT": "ledger",
    "SKIP_NOT_NIGHT": "scheduler", "QUOTA_FULL": "scheduler",
    "HEARTBEAT_STALL": "scheduler", "STALL": "scheduler", "HEARTBEAT_FAILED": "scheduler",
    "MANIFEST_MISMATCH": "gate", "QUICK_RED": "gate", "ACCEPT_FAIL": "gate",
    "SYNC_PLAN_INCOMPLETE": "push", "SYNC_REFUSED": "push", "PUSH_TIMEOUT": "push",
    "ANCHOR_MISS": "evidence", "PREREG_MISSING": "evidence", "SIDECAR_MISMATCH": "evidence",
    "EVO_VENDOR_CALL": "vendor", "VENDOR_CALL_FAILED": "vendor",
    "KERNEL_SHA_MISMATCH": "kernel", "VERDICT_SOURCE_DRIFT": "verdict",
}

# 原文 A27：冻结面路径（任何 scope 下都禁止自动修改）。
FROZEN_PATHS = (
    "life_kernel/kernel.py",
    "life_kernel/constitution.json",
    "authoritative_state.json",
    "audit_l3_gap_targeted/result.json",
)
FROZEN_PREFIXES = ("life_kernel/pre_patch_",)
# 影响整条链路 / 治理层：即使声明 TEXT_ONLY 也须人工审查（fail-closed）。
PROTECTED_PATHS = (
    "AGENTS.md", "OPERATING_AUTHORITY.md", "PUSH_POLICY.md", "SESSION_HANDOFF.md",
    "tools/evolution_governance.py", "tools/self_evolution_engine.py",
    "tools/unified_scheduler.py", "tools/heartbeat_evolution.py",
    "tools/status.py", "tools/release_manifest.py", "tools/evolution_cycle.py",
    "tools/sync_via_api.py", "svagent/__init__.py",
)


def _boundary() -> dict:
    d = {"verdict": "GAP_INCONCLUSIVE"}
    d.update(EXPECTED_SIX)
    return d


def _sha8(obj) -> str:
    s = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:12]


def _is_int_bool_free(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


# ---------------------------------------------------------------- 分类约束


def classify_failure(observation: dict, *, max_modules: int = 2) -> dict:
    """原文 A23 分类约束：先用模块边界把异常收敛到 ≤max_modules 个模块。

    observation 接受 {"signals": [...]} 或 {"event": ..., "error": ...}；
    无映射信号即 NEEDS_EVIDENCE（不猜模块、不摊开全量模块）。
    """
    if not isinstance(observation, dict):
        return {"status": "INVALID_INPUT", "candidates": [], "unmapped_signals": [],
                "reason": "OBSERVATION_NOT_DICT", **_boundary()}
    raw = observation.get("signals")
    if raw is None:
        raw = [observation.get(k) for k in ("event", "error", "kind") if observation.get(k)]
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        raw = []
    votes: dict = {}
    unmapped = []
    for s in raw:
        key = str(s)
        mod = SIGNAL_MODULES.get(key)
        if mod is None:
            # 容许 "EVENT:detail" 前缀词形，仍属确定性查表
            head = key.split(":", 1)[0]
            mod = SIGNAL_MODULES.get(head)
        if mod is None:
            unmapped.append(key)
            continue
        votes[mod] = votes.get(mod, 0) + 1
    if not votes:
        return {"status": "NEEDS_EVIDENCE", "candidates": [], "unmapped_signals": unmapped,
                "reason": "NO_MAPPED_SIGNAL", "max_modules": max_modules, **_boundary()}
    order = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))
    top = order[:max(1, min(int(max_modules), 2))]
    candidates = []
    for mod, n in top:
        b = MODULE_BOUNDARIES[mod]
        candidates.append({"module": mod, "votes": n, "boundary": b["boundary"],
                           "fix_layer": b["fix_layer"], "risk": b["risk"]})
    return {
        "status": "CLASSIFIED",
        "candidates": candidates,
        "unmapped_signals": unmapped,
        "truncated_modules": sorted(m for m, _ in order[len(top):]),
        "max_modules": max_modules,
        "reason": "CONVERGED_TO_MODULE_BOUNDARY",
        **_boundary(),
    }


def evidence_plan(candidates: list) -> dict:
    """原文 A24 Agent 取证：只在收敛模块内给出只读查询清单（不一次性摊全量材料）。"""
    mods = []
    for c in candidates or []:
        m = c.get("module") if isinstance(c, dict) else c
        if m in MODULE_BOUNDARIES and m not in mods:
            mods.append(m)
    queries = []
    for m in mods:
        for q in MODULE_BOUNDARIES[m]["evidence_queries"]:
            if q not in queries:
                queries.append(q)
    return {"schema": SCHEMA + "/evidence-plan", "modules": mods, "queries": queries,
            "readonly": True, "within_converged_scope": True, **_boundary()}


# ---------------------------------------------------------------- 轨迹前置处理


def _row_sha(row: dict) -> str:
    s = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def _gov_anomaly(row: dict):
    ev = row.get("event")
    if ev == "EVO_JUDGEMENT" and row.get("adopted") is False:
        crit = row.get("criteria") or {}
        failed = ",".join(sorted(k for k, v in crit.items() if v is False)) or str(row.get("status"))
        return ("explorer", "EVO_NOT_ADOPTED", failed or "CRITERIA_FAILED", 2,
                ["EVO_NOT_ADOPTED"])
    if ev == "PAIRWISE_CHECK" and (row.get("status") not in (None, "NO_REGRESSION")
                                   or row.get("regressions")):
        return ("explorer", "PAIRWISE_REGRESSION", str(row.get("status") or "REGRESSIONS"), 3,
                ["PAIRWISE_REGRESSION", "PAIRWISE_CHECK"])
    if ev == "DESTRUCTIVE_REFRAME":
        return ("explorer", "DESTRUCTIVE_REFRAME", str(row.get("kind") or "REFRAME"), 3,
                ["DESTRUCTIVE_REFRAME"])
    if ev == "EVO_EXPERIENCE" and _is_int_bool_free(row.get("scored")) and row.get("scored", 0) > 0 \
            and _is_int_bool_free(row.get("correct")) and row["correct"] < row["scored"]:
        return ("explorer", "EXPERIENCE_MISS", "EXPERIENCE_MISS", 2, ["EXPERIENCE_MISS"])
    if ev == "EVO_VENDOR_CALL":
        http = row.get("http")
        if row.get("status") not in (None, "ok", "OK") or (http not in (None, 200)):
            return ("vendor", "VENDOR_CALL_FAILED", str(row.get("status") or http), 1,
                    ["VENDOR_CALL_FAILED"])
    if ev == "EVO_ADOPTED":
        b = row.get("adoption_basis")
        if not isinstance(b, dict) or not b:
            return ("explorer", "ADOPTION_BASIS_MISSING", "ADOPTION_BASIS_MISSING", 3, [])
        delta = b.get("improvement_delta")
        if not isinstance(delta, (int, float)) or isinstance(delta, bool) or delta <= 0:
            return ("explorer", "ADOPTION_BASIS_WEAK", "NON_POSITIVE_DELTA", 3, [])
    if ev == "PROPOSAL" and row.get("auto_accepted") is False:
        return ("ledger", "PROPOSAL_UNACCEPTED", str(row.get("kind") or "UNKNOWN"), 1,
                ["PROPOSAL_UNACCEPTED", "PROPOSAL"])
    return None


def _hb_anomaly(row: dict):
    status = row.get("status")
    if status is not None and status != "SUCCESS":
        return ("scheduler", "HEARTBEAT_FAILED", str(status), 3, ["HEARTBEAT_FAILED"])
    if row.get("quota_consumed") is True and status is None:
        return ("scheduler", "HEARTBEAT_STALL", "QUOTA_CONSUMED_NO_STATUS", 2,
                ["HEARTBEAT_STALL"])
    return None


def preprocess_trajectory(governance_rows: list, heartbeat_rows: list) -> dict:
    """原文 A13 轨迹前置处理：提取异常节点 + 初步归因 + 共性折叠（不读全链路）。

    返回节点均带 (module, mechanism, trigger, severity, evidence_ref)；同一
    (source, mechanism, trigger, ts) 的重复行折叠为 1 节点并记 collapsed_count。
    """
    nodes = []
    raw_rows = 0
    for src, rows, fn in (("governance", governance_rows or [], _gov_anomaly),
                          ("heartbeat", heartbeat_rows or [], _hb_anomaly)):
        for i, row in enumerate(rows):
            raw_rows += 1
            if not isinstance(row, dict):
                continue
            hit = fn(row)
            if not hit:
                continue
            module, mech, trigger, sev, signals = hit
            ts = row.get("ts") or row.get("checked_at") or ""
            nodes.append({
                "source": src, "row_index": i, "event": row.get("event"),
                "ts": ts, "module": module, "mechanism": mech, "trigger": trigger,
                "severity": int(sev), "signals": list(signals),
                "evidence_ref": {"source": src, "row_index": i, "row_sha": _row_sha(row)},
            })
    # 共性折叠：同 (source, mechanism, trigger, ts) 只留首个节点，累加 collapsed_count
    collapsed = {}
    kept = []
    for n in nodes:
        key = (n["source"], n["mechanism"], n["trigger"], n["ts"])
        if key in collapsed:
            collapsed[key]["collapsed_count"] += 1
            collapsed[key]["row_indices"].append(n["row_index"])
            continue
        rec = dict(n)
        rec["collapsed_count"] = 1
        rec["row_indices"] = [n["row_index"]]
        rec["node_id"] = _sha8({"src": n["source"], "mech": n["mechanism"],
                                "trig": n["trigger"], "ts": n["ts"]})
        collapsed[key] = rec
        kept.append(rec)
    by_module: dict = {}
    by_mech: dict = {}
    for n in kept:
        by_module[n["module"]] = by_module.get(n["module"], 0) + n["collapsed_count"]
        by_mech[n["mechanism"]] = by_mech.get(n["mechanism"], 0) + n["collapsed_count"]
    kept.sort(key=lambda n: (n["ts"], n["source"], n["row_index"]))
    return {
        "schema": SCHEMA + "/preprocess",
        "raw_rows": raw_rows,
        "abnormal_nodes": kept,
        "node_count": len(kept),
        "observed_row_count": len(nodes),
        "collapsed_duplicates": len(nodes) - len(kept),
        "by_module": by_module,
        "by_mechanism": by_mech,
        "diagnostic_scope": "anomaly_nodes_only",
        **_boundary(),
    }


# ---------------------------------------------------------------- 共因归并


def co_cause_merge(nodes: list, *, min_distinct_cases: int = 2) -> dict:
    """原文 A25/A40 共因归并：按 (模块,失效机制,触发条件) 聚合，≥2 独立实例才算共因。

    distinct_cases 以「不同 ts 的折叠节点数」计（同一时刻重复写入不算多个案例）；
    instances 以折叠前行数计。单例只标 special_case，不得按共因修复。
    """
    groups: dict = {}
    for n in nodes or []:
        if not isinstance(n, dict):
            continue
        key = (n.get("module"), n.get("mechanism"), n.get("trigger"))
        groups.setdefault(key, []).append(n)
    cards = []
    for (module, mech, trigger), items in groups.items():
        # 以 (source, ts) 作为独立案例锚；ts 缺失时退化为 node_id
        cases = {(it.get("source"), it.get("ts") or it.get("node_id")) for it in items}
        distinct_cases = len(cases)
        instances = sum(int(it.get("collapsed_count") or 1) for it in items)
        severity = max(int(it.get("severity") or 1) for it in items)
        is_co = distinct_cases >= int(min_distinct_cases)
        card = {
            "co_cause_id": _sha8({"m": module, "mech": mech, "trig": trigger}),
            "module": module, "mechanism": mech, "trigger": trigger,
            "distinct_cases": distinct_cases, "instances": instances, "severity": severity,
            "priority_score": distinct_cases * severity,
            "is_co_cause": is_co,
            "eligible_for_general_fix": is_co,
            "generalization_required": True,
            "case_refs": sorted({f"{it.get('source')}#{it.get('row_index')}" for it in items}),
        }
        cards.append(card)
    cards.sort(key=lambda c: (-c["priority_score"], c["module"] or "",
                              c["mechanism"] or "", c["trigger"] or ""))
    co = [c for c in cards if c["is_co_cause"]]
    single = [c for c in cards if not c["is_co_cause"]]
    return {
        "schema": SCHEMA + "/co-cause",
        "cards": cards,
        "co_cause_count": len(co),
        "special_case_count": len(single),
        "min_distinct_cases": int(min_distinct_cases),
        "single_case_not_co_cause": True,
        **_boundary(),
    }


# ---------------------------------------------------------------- 修复倾向护栏


def repair_tendency_guard(proposal: dict) -> dict:
    """原文 A21/A26：反射式「加 Prompt 约束 / 调上限 / 加重试」须有该层直接证据。"""
    if not isinstance(proposal, dict):
        return {"guard_verdict": "REJECTED_INVALID", "allowed": False,
                "reasons": ["PROPOSAL_NOT_DICT"], **_boundary()}
    layer = proposal.get("change_layer")
    if layer not in FIX_LAYERS and layer not in TENDENCY_LAYERS:
        return {"guard_verdict": "REJECTED_INVALID", "allowed": False,
                "reasons": ["UNKNOWN_CHANGE_LAYER"], "change_layer": layer, **_boundary()}
    ev_layers = [x for x in (proposal.get("evidence_layers") or []) if isinstance(x, str)]
    ev_refs = [x for x in (proposal.get("evidence_refs") or []) if x]
    base = {"change_layer": layer, "evidence_layers": ev_layers,
            "evidence_ref_count": len(ev_refs), "tendency_layers": list(TENDENCY_LAYERS)}
    if not ev_refs or not ev_layers:
        return {**base, "guard_verdict": "REJECTED_NO_EVIDENCE", "allowed": False,
                "reasons": ["NO_LAYER_EVIDENCE_OR_REFS"],
                "required_next_step": "COLLECT_LAYER_EVIDENCE:" + str(layer), **_boundary()}
    if layer in TENDENCY_LAYERS and layer not in ev_layers:
        other = sorted(set(ev_layers) & set(FIX_LAYERS))
        if other:
            return {**base, "guard_verdict": "REJECTED_LAYER_MISMATCH", "allowed": False,
                    "reasons": ["EVIDENCE_POINTS_TO_OTHER_LAYER"],
                    "evidence_supported_layers": other,
                    "required_next_step": "TRACE_TO_OWNING_LAYER_EVIDENCE", **_boundary()}
        return {**base, "guard_verdict": "REJECTED_REPAIR_TENDENCY", "allowed": False,
                "reasons": ["REFLEX_LAYER_WITHOUT_DIRECT_EVIDENCE"],
                "required_next_step": "TRACE_TO_OWNING_LAYER_EVIDENCE", **_boundary()}
    return {**base, "guard_verdict": "PASS", "allowed": True, "reasons": ["LAYER_EVIDENCE_PRESENT"],
            "required_next_step": "NONE", "falsifiable_acceptance_required": True,
            **_boundary()}


# ---------------------------------------------------------------- 受控修改分层


def _is_frozen_path(path: str) -> bool:
    p = (path or "").lstrip("./")
    return p in FROZEN_PATHS or any(p.startswith(x) for x in FROZEN_PREFIXES)


def _is_protected_path(path: str) -> bool:
    p = (path or "").lstrip("./")
    return p in PROTECTED_PATHS


def _is_text_only_path(path: str) -> bool:
    """原文 A28 文本类：仅说明/笔记/审计产物/测试文本（不含受保护治理文档）。"""
    p = (path or "").lstrip("./")
    if not p or _is_protected_path(p):
        return False
    return p.endswith(".md") or p.startswith(("notes/", "docs/", "audit_", "tests/"))


def modification_tier(change: dict) -> dict:
    """原文 A27/A28/A29：按影响范围划分修改权限（fail-closed 到人工）。"""
    if not isinstance(change, dict):
        return {"tier": "HUMAN_REVIEW_REQUIRED", "auto_allowed": False,
                "reasons": ["CHANGE_NOT_DICT"], "sandbox_required": True, **_boundary()}
    paths = [str(p) for p in (change.get("paths") or []) if p]
    scope = change.get("scope")
    reasons = []
    if any(_is_frozen_path(p) for p in paths) or scope == "FROZEN":
        return {"tier": "FORBIDDEN_AUTO", "auto_allowed": False,
                "reasons": ["FROZEN_SURFACE"], "sandbox_required": True,
                "reviewer": "USER", **_boundary()}
    if scope == "STRATEGY" or any(_is_protected_path(p) for p in paths):
        reasons.append("STRATEGY_OR_PROTECTED_SURFACE")
        return {"tier": "HUMAN_REVIEW_REQUIRED", "auto_allowed": False, "reasons": reasons,
                "sandbox_required": True, "reviewer": "USER", **_boundary()}
    if scope == "TEXT_ONLY" and paths and all(_is_text_only_path(p) for p in paths):
        return {"tier": "AUTO_SANDBOX", "auto_allowed": True,
                "reasons": ["TEXT_ONLY_INSIDE_SANDBOX"], "sandbox_required": True,
                "reviewer": "NONE", **_boundary()}
    return {"tier": "HUMAN_REVIEW_REQUIRED", "auto_allowed": False,
            "reasons": ["INSUFFICIENT_SCOPE_CONFIRMATION"], "sandbox_required": True,
            "reviewer": "USER", **_boundary()}


# ---------------------------------------------------------------- 验证三件事


def independent_set_ok(analysis_case_ids: list, eval_case_ids: list) -> dict:
    """原文 A32：验证集必须与归因/分析集不相交，且非空。"""
    a = {str(x) for x in (analysis_case_ids or []) if x is not None}
    e = {str(x) for x in (eval_case_ids or []) if x is not None}
    overlap = sorted(a & e)
    ok = bool(a) and bool(e) and not overlap
    reason = ("OK" if ok else ("EMPTY_SET" if not a or not e else "OVERLAP_WITH_ANALYSIS_SET"))
    return {"ok": ok, "overlap": overlap, "analysis_count": len(a), "eval_count": len(e),
            "reason": reason, **_boundary()}


def verification_check(change: dict, *, analysis_case_ids: list, eval_case_ids: list,
                       full_regression_ok: bool, stability_metrics: dict | None,
                       improvement_delta: float) -> dict:
    """原文 A30–A34 验证三件事（结构化清单；不吸收外部数值阈值）。"""
    ind = independent_set_ok(analysis_case_ids, eval_case_ids)
    delta = improvement_delta
    improved = (isinstance(delta, (int, float)) and not isinstance(delta, bool)
                and delta > 0 and ind["ok"])
    stab = stability_metrics if isinstance(stability_metrics, dict) else {}
    latency = stab.get("latency")
    cost = stab.get("cost")
    has_metrics = (isinstance(latency, (int, float)) and not isinstance(latency, bool)
                   and isinstance(cost, (int, float)) and not isinstance(cost, bool))
    checks = {
        "independent_bad_case_set": ind["ok"],
        "bad_case_improved": bool(improved),
        "no_full_regression": full_regression_ok is True,
        "stability_metrics_present": has_metrics,
        "stability_within_bound": (has_metrics and stab.get("ok") is True),
    }
    missing = [k for k, v in checks.items() if not v]
    return {
        "schema": SCHEMA + "/verification",
        "checks": checks, "missing": missing, "all_ok": not missing,
        "independent_set": ind, "improvement_delta": improvement_delta,
        "requires_online_metrics": True,
        "note": "稳定性指标含时延与成本；缺任一即未验证（原文 A34/A35 真实反例）",
        **_boundary(),
    }


def generalization_check(co_cause: dict, observed_triggers: list, *,
                         min_triggers: int = 2) -> dict:
    """原文 A39/A40：共因修复须覆盖新的触发条件，否则只是特例。"""
    cc = co_cause if isinstance(co_cause, dict) else {}
    covered = sorted({str(t) for t in (observed_triggers or []) if t})
    is_co = cc.get("is_co_cause") is True
    ok = is_co and len(covered) >= int(min_triggers)
    return {
        "schema": SCHEMA + "/generalization",
        "generalization_verdict": "GENERALIZES" if ok else "SPECIAL_CASE_ONLY",
        "is_co_cause": is_co,
        "covered_triggers": covered,
        "min_triggers": int(min_triggers),
        "not_special_case": ok,
        **_boundary(),
    }


# ---------------------------------------------------------------- 只读姿态聚合


def harness_loop_posture(governance_rows: list, heartbeat_rows: list,
                         modes: list | None = None) -> dict:
    """只读姿态：真实台账 → 前置处理 → 共因归并 → 模块收敛；不写盘、不改判据。"""
    pre = preprocess_trajectory(governance_rows, heartbeat_rows)
    merged = co_cause_merge(pre["abnormal_nodes"])
    top = []
    for c in merged["cards"][:5]:
        hint = classify_failure({"signals": [c["mechanism"]]})
        node = dict(c)
        node["module_hint_status"] = hint["status"]
        node["module_hint_modules"] = [x["module"] for x in hint["candidates"]]
        top.append(node)
    return {
        "schema": SCHEMA + "/posture",
        "status": "OBSERVED" if pre["node_count"] else "NO_ANOMALY_OBSERVED",
        "raw_rows": pre["raw_rows"],
        "abnormal_nodes": pre["node_count"],
        "collapsed_duplicates": pre["collapsed_duplicates"],
        "by_module": pre["by_module"],
        "co_cause_count": merged["co_cause_count"],
        "special_case_count": merged["special_case_count"],
        "top_co_causes": top,
        "failure_mode_count": len(modes) if isinstance(modes, list) else None,
        "diagnostic_scope": pre["diagnostic_scope"],
        "repair_guard_layer": "HARNESS_MECHANISM",
        "auto_adopt_allowed": False,
        **_boundary(),
    }


def ablation_matrix() -> dict:
    """机制判别力矩阵：唯一变量=该机制在/不在，逐行如实给 degradation。"""
    rows = []

    # E1 分类约束：多信号混合 → 有约束收敛到 ≤2 模块（唯一命中真因）；无约束摊开全部模块
    obs = {"signals": ["HEARTBEAT_FAILED", "HEARTBEAT_STALL", "QUOTA_FULL"]}
    with_cls = classify_failure(obs)
    all_modules = len(MODULE_BOUNDARIES)
    true_module = "scheduler"
    hit_with = [c["module"] for c in with_cls["candidates"]]
    rows.append({
        "id": "E1_classification_constraint",
        "ablation": "no_classification_constraint",
        "with_mechanism": {"candidates": hit_with, "candidate_count": len(hit_with),
                           "true_module_rank": hit_with.index(true_module) + 1
                           if true_module in hit_with else None},
        "without_mechanism": {"candidates_all": all_modules, "candidate_count": all_modules,
                              "true_module_rank": "UNRANKED_AMONG_ALL"},
        "ablation_verdict": "degrades" if (true_module in hit_with and len(hit_with) <= 2) else "neutral",
    })

    # E2 共因归并：3 个独立实例同机制 + 1 个单例
    nodes = []
    for i, ts in enumerate(("2026-12-25T00:00:00Z", "2026-12-26T00:00:00Z", "2026-12-27T00:00:00Z")):
        nodes.append({"source": "governance", "row_index": i, "ts": ts, "module": "explorer",
                      "mechanism": "EVO_NOT_ADOPTED", "trigger": "heldout_not_worse",
                      "severity": 2, "collapsed_count": 1})
    nodes.append({"source": "governance", "row_index": 9, "ts": "2026-12-27T01:00:00Z",
                  "module": "ledger", "mechanism": "PROPOSAL_UNACCEPTED",
                  "trigger": "SINGLE_ONLY", "severity": 1, "collapsed_count": 1})
    merged = co_cause_merge(nodes)
    co_cards = [c for c in merged["cards"] if c["is_co_cause"]]
    rows.append({
        "id": "E2_co_cause_merge",
        "ablation": "no_co_cause_merge",
        "with_mechanism": {"co_cause_count": merged["co_cause_count"],
                           "special_case_count": merged["special_case_count"],
                           "eligible_for_general_fix": sum(1 for c in merged["cards"]
                                                           if c["eligible_for_general_fix"])},
        "without_mechanism": {"all_treated_as_special": len(nodes),
                              "eligible_for_general_fix": 0},
        "ablation_verdict": "degrades" if (merged["co_cause_count"] >= 1
                                            and merged["special_case_count"] >= 1
                                            and len(co_cards) == 1) else "neutral",
    })

    # E3 修复倾向护栏：倾向提案 vs 证据在 Tool 层
    prop = {"proposal_id": "P-E3", "change_layer": "PROMPT_CONSTRAINT",
            "evidence_layers": ["TOOL_VALIDATION"], "evidence_refs": ["gov#41"]}
    guarded = repair_tendency_guard(prop)
    rows.append({
        "id": "E3_repair_tendency_guard",
        "ablation": "no_repair_tendency_guard",
        "with_mechanism": {"guard_verdict": guarded["guard_verdict"], "allowed": guarded["allowed"]},
        "without_mechanism": {"verdict": "PASS", "allowed": True},
        "ablation_verdict": "degrades" if guarded["allowed"] is False else "neutral",
    })

    # E4 受控修改分层：Memory 策略改动 + 冻结面
    mem = modification_tier({"paths": ["tools/self_evolution_engine.py"],
                             "scope": "STRATEGY"})
    frozen = modification_tier({"paths": ["life_kernel/kernel.py"], "scope": "TEXT_ONLY"})
    rows.append({
        "id": "E4_modification_tier",
        "ablation": "no_modification_tier",
        "with_mechanism": {"strategy_tier": mem["tier"], "frozen_tier": frozen["tier"]},
        "without_mechanism": {"strategy_tier": "AUTO_DIRECT", "frozen_tier": "AUTO_DIRECT"},
        "ablation_verdict": "degrades" if (mem["tier"] == "HUMAN_REVIEW_REQUIRED"
                                            and frozen["tier"] == "FORBIDDEN_AUTO") else "neutral",
    })

    # E5 独立验证集：eval 与分析集重叠
    bad = independent_set_ok(["b1", "b2", "b3"], ["b2", "b4"])
    good = independent_set_ok(["a1", "a2"], ["v1", "v2"])
    rows.append({
        "id": "E5_independent_eval_set",
        "ablation": "no_independent_set_check",
        "with_mechanism": {"overlap_case": bad["ok"], "disjoint_case": good["ok"],
                           "overlap": bad["overlap"]},
        "without_mechanism": {"overlap_case": True, "disjoint_case": True},
        "ablation_verdict": "degrades" if (bad["ok"] is False and good["ok"] is True) else "neutral",
    })

    # E6 轨迹前置处理：同一真实形态台账，前置折叠 vs 全量读
    gov_fixture = [
        {"event": "EVO_JUDGEMENT", "adopted": False, "criteria": {"dev_not_worse": True,
         "full_real_pairs_strict_improvement": False}, "ts": "2026-12-26T00:00:00Z"},
        {"event": "EVO_JUDGEMENT", "adopted": False, "criteria": {"dev_not_worse": True,
         "full_real_pairs_strict_improvement": False}, "ts": "2026-12-27T00:00:00Z"},
        {"event": "PROPOSAL", "auto_accepted": False, "kind": "NO_CONTRACT_CANDIDATES",
         "ts": "2026-12-27T00:09:46Z"},
        {"event": "META_DUPLICATE", "ts": "2026-12-27T00:09:46Z"},
    ]
    pre = preprocess_trajectory(gov_fixture, [])
    rows.append({
        "id": "E6_trajectory_preprocess",
        "ablation": "no_preprocess",
        "with_mechanism": {"raw_rows": pre["raw_rows"], "node_count": pre["node_count"],
                           "abnormal_nodes": pre["node_count"],
                           "diagnostic_scope": pre["diagnostic_scope"]},
        "without_mechanism": {"raw_rows": pre["raw_rows"], "node_count": pre["raw_rows"],
                              "abnormal_nodes": 0, "diagnostic_scope": "full_trajectory"},
        "ablation_verdict": "degrades" if pre["node_count"] < pre["raw_rows"] and pre["node_count"] > 0 else "neutral",
    })

    return {
        "schema": SCHEMA + "/ablation-matrix",
        "rows": rows,
        "all_degrades": all(r["ablation_verdict"] == "degrades" for r in rows),
        "row_count": len(rows),
        "evidence_scope": "structural_mechanism_ablation_not_capability_evidence",
        **_boundary(),
    }
