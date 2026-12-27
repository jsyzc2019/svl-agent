#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S831 LoopForge 深挖第二层机制借鉴落地（能力层，确定性纯函数）。

借鉴来源：Tencent/LoopForge（commit e66fbac189bbf11379da13cd62c5954df6e6687c）第二层深挖：
  internal/engine/workflow_routing.go（内容指纹 + 漂移守卫 + 声明—引用一致性校验）
  internal/evolution/assertions.go（Layer 2 结果断言 + 断言回测 + 不可满足诊断 + 保守建议）
  internal/evolution/triage.go（Beta 后验基线 + 『还差多少次运行才能判定』）
  internal/evolution/trace_evidence.go（工具调用签名归一化 + 重复调用折叠）
  internal/knowledge/crypto.go（凭据 AAD 绑定归属 + 输出脱敏）、internal/engine/assets.go（能力缺失显式警告）
  docs/validation.md（验收记录反夸大范式）、scripts/probe-cli-auth-control.py（假凭据隔离实验）
一手取证与 46 条逐字锚点见 audit_loopforge_deep_20261227/；分析前锁 prereg.json。

落地的六组机制（对应本仓缺口 G1–G8）：
  M1 判据回测与不可满足诊断：criterion_backtest / diagnose_unsatisfiable / suggest_conservative_criteria
  M2 可执行内容指纹与漂移守卫：content_fingerprint / replay_drift_guard（fail-closed）
  M3 声明—引用一致性校验：validate_references
  M4 Beta 后验与判定所需样本量：triage_baseline / beta_cdf / beta_quantile / posterior_summary / runs_to_decide
  M5 工具调用签名归一化与重复折叠：normalize_tool_signature / collapse_tool_calls
  M6 能力缺失的显式降级声明：capability_degradation_notice

边界（不可破）：
  - 纯函数、stdlib-only（hashlib/json/math/datetime），不联网、不读盘、不 spawn、不写盘；
  - 不 import life_kernel；不进判定链、不改三值/六字段、不注册 _LAZY、无 live_regression；
  - 全部输出 auto_adopt_allowed=False；终裁权在用户。
  - 诚实记录：本轮**放弃**落地「换序双评采纳门禁」——本仓 judge_invariance_probe 已有同构的
    换序不变性诊断，重复造轮子违反去重纪律（见 prereg dedup.not_landed_because_duplicate）。
"""
from __future__ import annotations

import hashlib
import json
import math

SCHEMA = "deep-mechanisms/v1"

EXPECTED_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# ---- M1 判据回测 ----
CRITERION_KINDS = ("equals", "not_equals", "ge", "le", "gt", "lt", "in", "not_in",
                   "contains", "exists", "truthy")
BACKTEST_VERDICTS = ("USABLE", "UNSATISFIABLE", "TAUTOLOGY", "UNTESTED")

# ---- M2 内容指纹 ----
DEFAULT_IGNORED_FINGERPRINT_FIELDS = ("description", "version", "updated_at", "created_at",
                                      "display_name", "note", "comment")

# ---- M3 声明—引用一致性 ----
REFERENCE_VIOLATION_CODES = (
    "DUPLICATE_EDGE_ID", "DEFAULT_EDGE_HAS_CONDITION", "CONDITION_REQUIRES_SUCCESS",
    "EMPTY_ROUTE_LABEL", "DUPLICATE_ROUTE_LABEL", "UNDECLARED_REFERENCE",
    "INVALID_JSON_POINTER", "NON_SCALAR_COMPARISON", "AMBIGUOUS_SCOPE_REFERENCE",
    "INVALID_DEFAULT_TARGET", "UNSUPPORTED_CONDITION_TYPE",
)

# ---- M4 分诊与样本量 ----
TRIAGE_PRIOR_STRENGTH = 10.0
TRIAGE_FIX_PROB = 0.9
TRIAGE_NOISE_PROB = 0.6
TRIAGE_MIN_WEEKLY_EXCESS = 1.0
TRIAGE_MAX_DECIDE_RUNS = 300
TRIAGE_DEFAULT_WINDOW_DAYS = 14
TRIAGE_REWORK_WEIGHT = 0.5

# ---- M5 工具轨迹折叠 ----
HEAVY_CALL_DURATION_MS = 3000
HEAVY_CALL_OUTPUT_BYTES = 8000
MAX_TRACE_ITEMS = 6


def _boundary() -> dict:
    d = {"verdict": "GAP_INCONCLUSIVE"}
    d.update(EXPECTED_SIX)
    return d


def _canonical_sha(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


# ============================================================ M1 判据回测

def _lookup(obj, path: str):
    cur = obj
    if path in ("", None):
        return cur, True
    for part in str(path).split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, (list, tuple)) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None, False
    return cur, True


def _compare(kind: str, got, expected) -> bool:
    if kind == "equals":
        return got == expected
    if kind == "not_equals":
        return got != expected
    if kind == "ge":
        return got is not None and got >= expected
    if kind == "le":
        return got is not None and got <= expected
    if kind == "gt":
        return got is not None and got > expected
    if kind == "lt":
        return got is not None and got < expected
    if kind == "in":
        return isinstance(expected, (list, tuple, set)) and got in expected
    if kind == "not_in":
        return isinstance(expected, (list, tuple, set)) and got not in expected
    if kind == "contains":
        return got is not None and str(expected) in str(got)
    if kind == "exists":
        return got is not None
    if kind == "truthy":
        return bool(got)
    raise ValueError("未知判据类型: " + str(kind))


def criterion_backtest(criterion: dict, samples) -> dict:
    """在真实样本上回测单条判据：区分可满足 / 不可满足 / 无区分度 / 未测。"""
    kind = str(criterion.get("kind") or "equals")
    path = str(criterion.get("path") or "")
    expected = criterion.get("expected")
    tested = passed = 0
    failures = []
    for s in samples or []:
        fields = s.get("fields") if isinstance(s, dict) else None
        if fields is None:
            continue
        got, found = _lookup(fields, path)
        if kind != "exists" and not found:
            continue
        tested += 1
        ok = _compare(kind, got, expected)
        if ok:
            passed += 1
        elif len(failures) < 3:
            failures.append({"sample": str(s.get("id")), "got": got})
    rate = (passed / tested) if tested else 0.0
    if tested == 0:
        verdict = "UNTESTED"
    elif passed == 0:
        verdict = "UNSATISFIABLE"
    elif passed == tested:
        verdict = "TAUTOLOGY"
    else:
        verdict = "USABLE"
    return {"schema": SCHEMA + "/criterion-backtest", "id": criterion.get("id"),
            "kind": kind, "path": path, "expected": expected,
            "tested": tested, "passed": passed, "rate": round(rate, 6),
            "verdict": verdict, "failures": failures, "auto_adopt_allowed": False}


def diagnose_unsatisfiable(criteria, samples) -> list:
    """0/N 的判据：不可满足清单（对应上游『暂停后台自动优化』的触发条件）。"""
    out = []
    for c in criteria or []:
        bt = criterion_backtest(c, samples)
        if bt["verdict"] == "UNSATISFIABLE":
            out.append({"id": bt["id"], "tested": bt["tested"], "passed": bt["passed"],
                        "detail": "0/%d 历史样本通过，判据当前不可满足" % bt["tested"],
                        "action": "PAUSE_AUTOMATION_UNTIL_FIXED"})
        elif bt["verdict"] == "TAUTOLOGY":
            out.append({"id": bt["id"], "tested": bt["tested"], "passed": bt["passed"],
                        "detail": "%d/%d 恒成立，无区分度（可作不变量，不能作判据）" % (bt["passed"], bt["tested"]),
                        "action": "KEEP_AS_INVARIANT_NOT_CRITERION"})
    return out


def suggest_conservative_criteria(samples, *, max_samples: int = 5) -> list:
    """只从『所有采样样本都相同』的字段反推保守判据（上游交集式建议）。"""
    rows = [s for s in (samples or []) if isinstance(s, dict) and isinstance(s.get("fields"), dict)]
    rows = rows[:max_samples]
    if not rows:
        return []
    keys = set()
    for r in rows:
        keys.update(r["fields"].keys())
    out = []
    for k in sorted(keys):
        values = []
        ok = True
        for r in rows:
            v, found = _lookup(r["fields"], k)
            if not found:
                ok = False
                break
            values.append(v)
        if not ok or len(values) != len(rows):
            continue
        first = values[0]
        if all(v == first for v in values):
            out.append({"id": "suggest:" + k, "kind": "equals", "path": k, "expected": first,
                        "support": len(rows), "source": "intersection_of_clean_runs"})
    return out


# ============================================================ M2 内容指纹与漂移守卫

def content_fingerprint(spec, *, ignore_fields=DEFAULT_IGNORED_FINGERPRINT_FIELDS) -> str:
    """可执行内容指纹：剔除纯展示字段与时间戳后做规范化 sha256。"""
    if not isinstance(spec, dict):
        return _canonical_sha(spec)
    payload = {k: v for k, v in spec.items() if k not in set(ignore_fields)}
    return _canonical_sha(payload)


def replay_drift_guard(expected_fingerprint: str, current_spec) -> dict:
    """复用/重跑前的漂移守卫：指纹不一致或缺指纹一律 fail-closed 拒绝。"""
    current = content_fingerprint(current_spec)
    if not expected_fingerprint:
        return {"schema": SCHEMA + "/drift-guard", "allowed": False,
                "reason": "MISSING_EXPECTED_FINGERPRINT",
                "current_fingerprint": current, "expected": None,
                "detail": "未保存原配置指纹，无法安全复用；请新建运行", "auto_adopt_allowed": False}
    if expected_fingerprint != current:
        return {"schema": SCHEMA + "/drift-guard", "allowed": False,
                "reason": "FINGERPRINT_DRIFT",
                "current_fingerprint": current, "expected": expected_fingerprint,
                "detail": "配置内容已变更，拒绝复用/重跑；请恢复原配置或新建运行",
                "auto_adopt_allowed": False}
    return {"schema": SCHEMA + "/drift-guard", "allowed": True, "reason": "FINGERPRINT_MATCH",
            "current_fingerprint": current, "expected": expected_fingerprint,
            "detail": "配置内容未变，允许复用", "auto_adopt_allowed": False}


# ============================================================ M3 声明—引用一致性

def _is_json_scalar(value) -> bool:
    return value is None or isinstance(value, (bool, int, float, str))


def validate_references(graph: dict) -> dict:
    """声明—引用一致性：被引用的对象必须先在来源节点声明，否则 fail-closed 拒绝。"""
    g = graph or {}
    nodes = {n.get("id"): n for n in (g.get("nodes") or []) if isinstance(n, dict)}
    edges = g.get("edges") or []
    violations = []
    explained = []

    def add(code, detail, **extra):
        item = {"code": code, "detail": detail}
        item.update(extra)
        violations.append(item)

    edge_ids = {}
    labels = {}
    defaults = {}
    conditions = {}
    for i, edge in enumerate(edges):
        if not isinstance(edge, dict):
            continue
        eid = edge.get("id")
        src = edge.get("source")
        cond = edge.get("condition")
        if eid:
            bucket = edge_ids.setdefault(src, {})
            if eid in bucket:
                add("DUPLICATE_EDGE_ID", "节点 %s 的路由边 ID %r 重复" % (src, eid))
            bucket[eid] = True
        if edge.get("default"):
            if cond is not None:
                add("DEFAULT_EDGE_HAS_CONDITION", "默认边 %s 不得带条件" % eid)
            defaults[src] = edge.get("target")
        if cond is None:
            continue
        conditions[src] = True
        when = edge.get("when")
        if when and when != "success":
            add("CONDITION_REQUIRES_SUCCESS", "边 %s 的条件要求上游成功" % eid)
        ctype = cond.get("type")
        if ctype == "route":
            values = cond.get("values") or []
            if not values:
                add("EMPTY_ROUTE_LABEL", "边 %s 没有路由标签" % eid)
            seen = labels.setdefault(src, set())
            for v in values:
                if not str(v).strip():
                    add("EMPTY_ROUTE_LABEL", "边 %s 含空路由标签" % eid)
                elif v in seen:
                    add("DUPLICATE_ROUTE_LABEL", "节点 %s 的路由标签 %r 重复" % (src, v))
                else:
                    seen.add(v)
        elif ctype == "artifact":
            node = nodes.get(src) or {}
            declared = node.get("artifact_outputs") or []
            art = cond.get("artifact")
            aliases = (nodes.get(src) or {}).get("explained_aliases") or {}
            if art in aliases:
                explained.append({"source": src, "referenced": art, "actual": aliases[art],
                                  "reason": str(aliases[art])})
            elif art not in declared:
                add("UNDECLARED_REFERENCE",
                    "边 %s 引用未声明对象 %r（节点 %s 声明: %s）" % (eid, art, src, ", ".join(map(str, declared))),
                    source=src, artifact=art)
            pointer = cond.get("pointer") or ""
            if pointer and not pointer.startswith("/"):
                add("INVALID_JSON_POINTER", "边 %s 的 JSON Pointer 非法" % eid)
            if not _is_json_scalar(cond.get("equals")):
                add("NON_SCALAR_COMPARISON", "边 %s 的比较值必须是 JSON 标量" % eid)
        else:
            add("UNSUPPORTED_CONDITION_TYPE", "边 %s 的条件类型 %r 不支持" % (eid, ctype))
        scope = (nodes.get(src) or {}).get("execution_scope")
        if scope == "repositories" and ctype in ("route", "artifact"):
            add("AMBIGUOUS_SCOPE_REFERENCE", "边 %s 的条件在仓库级作用域下歧义，拒绝" % eid)
    for nid, target in (g.get("defaults") or {}).items():
        if nid not in defaults or nid not in conditions:
            add("INVALID_DEFAULT_TARGET", "节点 %s 的默认目标不自洽（需同时存在默认边与条件边）" % nid)
    codes = sorted({v["code"] for v in violations})
    return {"schema": SCHEMA + "/reference-validation", "ok": not violations,
            "violations": violations, "violation_codes": codes,
            "explained_aliases": explained,
            "checked_nodes": len(nodes), "checked_edges": len(edges),
            "auto_adopt_allowed": False}


PATH_EXTENSIONS = (".json", ".py", ".md", ".txt", ".sha256", ".yaml", ".yml", ".csv", ".html", ".htm")


def looks_like_path(token: str) -> bool:
    """只把『纯路径样式』的 token 当作引用：不含空白/中文标点，且有已知扩展名。"""
    if not token or len(token) > 200:
        return False
    if any(ch.isspace() for ch in token):
        return False
    if any(ord(ch) > 0x2E80 for ch in token):  # CJK 及其他表意文字 → 散文，不是路径
        return False
    if any(ch in token for ch in "（）()【】《》，。；：、"):
        return False
    return token.endswith(PATH_EXTENSIONS)


def extract_reference_paths(doc) -> list:
    """从任意 JSON 文档中抽出『路径样式』的字符串（供调用方构造声明—引用图）。"""
    out = []

    def walk(node):
        if isinstance(node, str):
            if looks_like_path(node) and node not in out:
                out.append(node)
        elif isinstance(node, dict):
            for v in node.values():
                walk(v)
        elif isinstance(node, (list, tuple)):
            for v in node:
                walk(v)

    walk(doc)
    return out


# ============================================================ M4 Beta 后验与样本量

def triage_baseline(n: float, k: float) -> float:
    """项目级问题率基线：钳制在 [0.02, 0.9]，样本不足时回退 0.1。"""
    if n < 1:
        return 0.1
    return min(0.9, max(0.02, float(k) / float(n)))


def _betacf(a: float, b: float, x: float) -> float:
    maxit, eps, fpmin = 300, 3.0e-16, 1.0e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, maxit + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < eps:
            break
    return h


def beta_cdf(x: float, a: float, b: float) -> float:
    """正则化不完全 Beta 函数 I_x(a,b)（连分式展开，纯确定性）。"""
    if a <= 0 or b <= 0:
        raise ValueError("a,b 必须为正")
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lb + a * math.log(x) + b * math.log(1.0 - x)) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lb + b * math.log(1.0 - x) + a * math.log(x)) * _betacf(b, a, 1.0 - x) / b


def beta_quantile(p: float, a: float, b: float, *, tol: float = 1e-9) -> float:
    """Beta 分位数（二分法，确定性）。"""
    if not (0.0 < p < 1.0):
        raise ValueError("p 必须在 (0,1)")
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if beta_cdf(mid, a, b) < p:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2.0


def posterior_summary(n: float, k: float, p0: float, *, prior_strength: float = TRIAGE_PRIOR_STRENGTH) -> dict:
    """经验贝叶斯：先验强度 m 倍基线，后验 Beta(m*p0+k, m*(1-p0)+n-k)。"""
    m = float(prior_strength)
    a = m * float(p0) + float(k)
    b = m * (1.0 - float(p0)) + max(0.0, float(n) - float(k))
    return {"schema": SCHEMA + "/triage-posterior", "n": float(n), "k": float(k), "p0": float(p0),
            "a": a, "b": b, "rate": a / (a + b),
            "low": beta_quantile(0.05, a, b), "high": beta_quantile(0.95, a, b),
            "prob_worse": 1.0 - beta_cdf(float(p0), a, b),
            "prior_strength": m, "auto_adopt_allowed": False}


def runs_to_decide(a: float, b: float, p0: float, *, threshold: float = TRIAGE_FIX_PROB,
                   max_runs: int = TRIAGE_MAX_DECIDE_RUNS) -> int:
    """在后验均值速率下，还差多少次运行才能达到判定阈值（0 表示均值不高于基线或超出上限）。"""
    mean = a / (a + b)
    if mean <= p0:
        return 0

    def reach(r: int) -> bool:
        fr = float(r)
        return 1.0 - beta_cdf(float(p0), a + fr * mean, b + fr * (1.0 - mean)) >= threshold

    if not reach(max_runs):
        return 0
    lo, hi = 0, int(max_runs)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if reach(mid):
            hi = mid
        else:
            lo = mid
    return hi


def triage_verdict(post: dict, *, weekly_excess: float = 0.0) -> dict:
    """分诊分级：fix / watch / noise（概率 × 影响面）。"""
    pw = post["prob_worse"]
    if pw >= TRIAGE_FIX_PROB and weekly_excess >= TRIAGE_MIN_WEEKLY_EXCESS:
        verdict = "FIX"
    elif pw >= TRIAGE_FIX_PROB:
        verdict = "WATCH"
    elif pw >= TRIAGE_NOISE_PROB:
        verdict = "WATCH"
    else:
        verdict = "NOISE"
    return {"schema": SCHEMA + "/triage-verdict", "verdict": verdict,
            "prob_worse": pw, "weekly_excess": weekly_excess,
            "score": pw * max(0.0, weekly_excess), "auto_adopt_allowed": False}


# ============================================================ M5 工具调用折叠

def normalize_tool_signature(tool: str, target: str) -> str:
    """调用签名归一化：小写 + 折叠空白；无目标参数时返回空（不把无参通用工具当重复）。"""
    t = str(tool or "").strip().lower()
    if not t:
        return ""
    arg = " ".join(str(target or "").split()).lower()
    if not arg:
        return ""
    return t + "|" + arg


def collapse_tool_calls(events, *, heavy_output_bytes: int = HEAVY_CALL_OUTPUT_BYTES,
                        heavy_duration_ms: int = HEAVY_CALL_DURATION_MS,
                        max_items: int = MAX_TRACE_ITEMS) -> dict:
    """把工具遥测折叠成签名级统计：重复调用次数、失败聚合、重调用清单。"""
    rows = list(events or [])
    sig_stats = {}
    total = failures = 0
    for e in rows:
        if not isinstance(e, dict):
            continue
        total += 1
        sig = normalize_tool_signature(e.get("tool"), e.get("target"))
        failed = bool(e.get("failed"))
        if failed:
            failures += 1
        if not sig:
            continue
        st = sig_stats.setdefault(sig, {"signature": sig, "count": 0, "failures": 0,
                                        "output_bytes": 0, "heavy": 0})
        st["count"] += 1
        if failed:
            st["failures"] += 1
        ob = int(e.get("output_bytes") or 0)
        st["output_bytes"] += ob
        dm = int(e.get("duration_ms") or 0)
        if ob >= heavy_output_bytes or dm >= heavy_duration_ms:
            st["heavy"] += 1
    repeated = sorted((s for s in sig_stats.values() if s["count"] > 1),
                      key=lambda s: (-s["count"], s["signature"]))
    failed_sigs = sorted((s for s in sig_stats.values() if s["failures"] > 0),
                         key=lambda s: (-s["failures"], s["signature"]))
    distinct = len(sig_stats)
    return {"schema": SCHEMA + "/tool-call-collapse", "status": "OBSERVED" if rows else "NOT_OBSERVED",
            "total_calls": total, "distinct_signatures": distinct,
            "failure_count": failures,
            "failure_rate": round(failures / total, 6) if total else 0.0,
            "max_repeat": max((s["count"] for s in sig_stats.values()), default=0),
            "repeated": repeated[:max_items], "repeated_total": len(repeated),
            "failed_signatures": failed_sigs[:max_items], "heavy_calls": [
                s["signature"] for s in sorted(sig_stats.values(), key=lambda s: -s["heavy"])[:max_items]
                if s["heavy"] > 0],
            "auto_adopt_allowed": False}


# ============================================================ M6 能力缺失的显式降级

def capability_degradation_notice(required, available) -> dict:
    """能力不可用必须显式声明，禁止静默降级。"""
    req = [str(x) for x in (required or [])]
    avail = {str(x) for x in (available or [])}
    missing = [x for x in req if x not in avail]
    notice = ("以下能力不可用，已显式降级声明：" + "、".join(missing)) if missing else ""
    return {"schema": SCHEMA + "/capability-degradation", "degraded": bool(missing),
            "required": req, "available": sorted(avail), "missing": missing,
            "notice": notice, "silently_downgraded": False, "auto_adopt_allowed": False}


# ============================================================ 真实台账只读姿态

def _sync_closeout_samples(governance_rows) -> list:
    samples = []
    for r in governance_rows or []:
        if r.get("event") != "SYNC_CLOSEOUT":
            continue
        old, new = r.get("old"), r.get("new")
        if not isinstance(old, int) or not isinstance(new, int):
            continue
        samples.append({"id": r.get("section") or r.get("proposal_id"),
                        "fields": {"old": old, "new": new, "delta": new - old,
                                   "proposal_id": r.get("proposal_id")}})
    return samples


def posture(governance_rows, heartbeat_rows) -> dict:
    """从真实台账只读派生深挖机制姿态（不写盘、不改判据、不自动采纳）。"""
    gov = list(governance_rows or [])
    hb = list(heartbeat_rows or [])

    # M1 判据回测：样本 = 历史同步收口事件（真实）
    samples = _sync_closeout_samples(gov)
    criteria = [
        {"id": "sync_delta_is_one", "kind": "equals", "path": "delta", "expected": 1},
        {"id": "audit_count_monotonic", "kind": "ge", "path": "delta", "expected": 0},
    ]
    backtests = [criterion_backtest(c, samples) for c in criteria]
    diag = diagnose_unsatisfiable(criteria, samples)

    # M4 分诊与样本量：样本 = 真实 EVO 结局序列（采纳=收益，未采纳=问题）
    evo = [r for r in gov if r.get("event") in ("EVO_JUDGEMENT", "EVO_ADOPTED")]
    n = len(evo)
    k = sum(1 for r in evo if not (r.get("event") == "EVO_ADOPTED" or
                                   (r.get("event") == "EVO_JUDGEMENT" and r.get("adopted") is True)))
    p0 = triage_baseline(n, k) if n else 0.1
    post = posterior_summary(n, k, p0) if n else None
    need = runs_to_decide(post["a"], post["b"], p0) if post else 0

    # M5 工具调用折叠：本仓台账是否含工具级遥测
    tool_events = []
    for r in hb:
        ev = r.get("evidence")
        if isinstance(ev, dict):
            tool_events.extend([e for e in (ev.get("tool_events") or []) if isinstance(e, dict)])
    collapse = collapse_tool_calls(tool_events)

    body = {
        "schema": SCHEMA + "/posture",
        "status": "OBSERVED",
        "raw_rows": len(gov) + len(hb),
        "governance_rows": len(gov),
        "heartbeat_rows": len(hb),
        "criterion_backtest": {
            "sample_count": len(samples),
            "criteria": [{"id": b["id"], "verdict": b["verdict"], "tested": b["tested"],
                          "passed": b["passed"], "rate": b["rate"]} for b in backtests],
            "diagnostics": diag,
        },
        "triage": {
            "samples": n, "problem_samples": k, "baseline_p0": p0,
            "posterior": {kk: post[kk] for kk in ("rate", "low", "high", "prob_worse")} if post else None,
            "runs_to_decide": need,
            "verdict": triage_verdict(post, weekly_excess=0.0)["verdict"] if post else "NOT_OBSERVED",
        },
        "tool_call_collapse": {
            "status": collapse["status"],
            "total_calls": collapse["total_calls"],
            "distinct_signatures": collapse["distinct_signatures"],
            "repeated_total": collapse["repeated_total"],
            "failure_count": collapse["failure_count"],
        },
        "capability_degradation": {
            "degraded": False, "missing": [],
            "notice": "",
        },
        "auto_adopt_allowed": False,
        "auto_accepted": False,
    }
    body["signal_sha"] = _canonical_sha({k: body[k] for k in (
        "raw_rows", "governance_rows", "heartbeat_rows", "criterion_backtest", "triage",
        "tool_call_collapse")})
    return body


if __name__ == "__main__":
    print(json.dumps({"schema": SCHEMA, "criterion_kinds": list(CRITERION_KINDS),
                      "reference_violation_codes": list(REFERENCE_VIOLATION_CODES),
                      "triage_constants": {"prior_strength": TRIAGE_PRIOR_STRENGTH,
                                           "fix_prob": TRIAGE_FIX_PROB,
                                           "noise_prob": TRIAGE_NOISE_PROB}},
                     ensure_ascii=False, indent=2))
