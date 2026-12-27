#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S830 LoopForge RSI 工作台机制借鉴落地（能力层，确定性纯函数）。

借鉴来源：Tencent/LoopForge（commit e66fbac189bbf11379da13cd62c5954df6e6687c）
  docs/rsi-workbench.md + internal/evolution/{sop_metrics,improver,trial,replay}.go
  + internal/engine/evolution_replay.go（一手取证与 45 条逐字锚点见
  audit_loopforge_rsi_20261227/；分析前锁 prereg.json）。

落地的六组机制（对应本仓缺口 G1–G10）：
  1. 有序优化优先级 P1>P2>…（normalize_preferences / preference_guidance / pick_bottleneck）
  2. 文本级静态护栏 StaticCheck（static_check：空/未改/超长/缩水>2/3/占位符缺失）
  3. 无收益指数休眠退避（apply_outcome / next_sleep_days / is_sleeping / wake_policy）
  4. 灰度试验（canary_bucket FNV-1a 分流 / prob_worse Beta 后验 / judge_canary 四态 / P1 效率闸门）
  5. 历史回放双闸门与隔离准入（replay_summary / replay_admission，fail-closed）
  6. 治理配套：不可变资产版本与追加式回滚（append_asset_version / rollback_asset）、
     失败防抖/待积累样本保留（optimize_trigger / settle_proposal）、Token 预算预检、
     阶段判定（determine_stage）、启发式 0-100 评分（heuristic_score，忠实源码公式）

边界（不可破）：
  - 纯函数、stdlib-only（hashlib/json/math/datetime），不联网、不读盘、不 spawn、不写盘；
  - 不 import life_kernel；不进判定链、不改三值/六字段、不注册 _LAZY、无 live_regression；
  - 输出 auto_adopt_allowed=False：本模块不自动改任何资产/判据，终裁权在用户。
  - 诚实记录：上游文档宣称启发式评分满足「失败<返工<一次成功」；按源码公式可构造
    反例（返工上界 69 > 一次成功下界 65），由 upstream_score_order_check() 复现。
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math

SCHEMA = "rsi-evolution-loop/v1"

EXPECTED_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

PREFERENCES = ("tokens", "tools", "duration", "clean")
EFFICIENCY_PREFERENCES = ("tokens", "tools", "duration")
PREF_LABELS = {
    "tokens": "减少 Token 消耗",
    "tools": "减少工具调用次数",
    "duration": "缩短执行耗时",
    "clean": "提高一次成功率",
}

SLEEP_BACKOFF_DAYS = (1, 3, 7, 14)
NO_GAIN_SLEEP_THRESHOLD = 3

DEFAULT_CANARY_PERCENT = 50
DEFAULT_CANARY_MIN_RUNS = 5
MIN_CANARY_PERCENT = 10
MAX_CANARY_PERCENT = 90
MAX_CANARY_MIN_RUNS = 50
CANARY_EARLY_STOP_RUNS = 3
CANARY_EARLY_STOP_PROB = 0.95
CANARY_FAIL_PROB = 0.8
CANARY_GOAL_TOKEN_MIN_DROP_PCT = 5.0
CANARY_GOAL_TOOL_MIN_DROP_PCT = 5.0
CANARY_GOAL_TOOL_MIN_ABS_DROP = 0.8
CANARY_GOAL_DURATION_MIN_DROP_PCT = 5.0

REPLAY_GOAL_TOKEN_MIN_DROP_PCT = 8.0
REPLAY_GOAL_TOOL_MIN_DROP_PCT = 10.0
REPLAY_GOAL_TOOL_MIN_ABS_DROP = 1.0
REPLAY_GOAL_DURATION_MIN_DROP_PCT = 8.0

MAX_CANDIDATE_BYTES = 60000
MIN_SHRINK_BASE_RUNES = 200

STAGE_MONITOR = "MONITOR"
STAGE_OPTIMIZE = "OPTIMIZE"
STAGE_GRAY = "GRAY"
DRAFTING_STATES = ("DRAFTING", "VALIDATING", "PENDING")
CANARY_STATE = "CANARY"

CANARY_RUNNING = "RUNNING"
CANARY_PASSED = "PASSED"
CANARY_FAILED = "FAILED"

VERSION_SOURCES = ("initial", "release", "manual_edit", "chatbot_edit", "rollback")
DEFAULT_BATCH_SIZE = 10
MAX_BATCH_SIZE = 100
DEFAULT_COOLDOWN_SEC = 600


def _boundary() -> dict:
    d = {"verdict": "GAP_INCONCLUSIVE"}
    d.update(EXPECTED_SIX)
    return d


def _canonical_sha(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _parse_iso(value) -> datetime.datetime:
    if isinstance(value, datetime.datetime):
        d = value
    elif isinstance(value, str):
        d = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    else:
        raise TypeError("now 必须是 ISO 字符串或 datetime")
    if d.tzinfo is None:
        d = d.replace(tzinfo=datetime.timezone.utc)
    return d.astimezone(datetime.timezone.utc)


def _iso(d: datetime.datetime) -> str:
    return d.astimezone(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


# ---------------------------------------------------------------- 1. 优先级偏好

def normalize_preferences(prefs) -> list:
    """过滤未知项、去重保序；空集回退默认 P1=tokens（对齐 NormalizeSOPPreferences）。"""
    out = []
    for raw in prefs or []:
        k = str(raw).strip().lower()
        if k in PREFERENCES and k not in out:
            out.append(k)
    return out or ["tokens"]


def preference_guidance(prefs) -> dict:
    """把有序偏好转成显式分层指令（冲突按顺位，且不得破坏正确性与验收门禁）。"""
    norm = normalize_preferences(prefs)
    labels = [PREF_LABELS[k] for k in norm]
    chain = " > ".join(f"P{i + 1} {lab}" for i, lab in enumerate(labels))
    if len(labels) == 1:
        text = (f"首要目标（P1）：{labels[0]}。本轮改动必须重点围绕该维度给出实质、可验证的改进，"
                "同时不得破坏产物正确性与验收门禁。")
    else:
        secondary = "、".join(f"P{i + 1} {labels[i]}" for i in range(1, len(labels)))
        text = (f"优化优先级（冲突时严格按顺位保障）：{chain}。首要目标（P1 {labels[0]}）必须优先获得实质性收益；"
                f"次要目标（{secondary}）仅在不损害更高优先级收益的前提下顺带优化；"
                "若目标存在权衡冲突，优先保障靠前顺位，且始终不得破坏产物正确性与验收门禁。")
    return {"schema": SCHEMA + "/preference-guidance", "preferences": norm,
            "priority_text": chain, "guidance": text, "primary": norm[0],
            "secondary": norm[1:]}


def _actor_metrics(actor: dict) -> dict:
    runs = int(actor.get("runs") or 0)
    if runs > 0:
        tokens = float(actor.get("tokens") or 0) / runs
        tools = float(actor.get("tools") or 0) / runs
        duration = float(actor.get("duration_s") or 0) / runs
        clean_rate = float(actor.get("clean") or 0) / runs
    else:
        tokens = float(actor.get("tokens") or 0)
        tools = float(actor.get("tools") or 0)
        duration = float(actor.get("duration_s") or 0)
        clean_rate = float(actor.get("clean_rate") or 0.0)
    return {"avg_tokens": tokens, "avg_tools": tools, "avg_duration_s": duration,
            "clean_rate": clean_rate}


def pick_bottleneck(actors, prefs) -> dict:
    """按 P1→P2→… 顺位比较各角色消耗，锁定最关键的优化角色（相同则按名字稳定排序）。"""
    norm = normalize_preferences(prefs)
    items = list(actors or [])
    if not items:
        return {"schema": SCHEMA + "/bottleneck", "preferences": norm, "bottleneck": None,
                "ranking": [], "reason": "NO_ACTORS"}
    scored = []
    for a in items:
        m = _actor_metrics(a)
        key = []
        for p in norm:
            if p == "tokens":
                key.append(-m["avg_tokens"])
            elif p == "tools":
                key.append(-m["avg_tools"])
            elif p == "duration":
                key.append(-m["avg_duration_s"])
            else:  # clean: 越低越差
                key.append(m["clean_rate"])
        scored.append((tuple(key), str(a.get("name")), m, a))
    scored.sort(key=lambda x: (x[0], x[1]))
    ranking = [{"name": n, "metrics": m, "priority_key": list(k)} for k, n, m, _ in scored]
    return {"schema": SCHEMA + "/bottleneck", "preferences": norm,
            "bottleneck": scored[0][1], "ranking": ranking}


# ---------------------------------------------------------------- 2. 文本静态护栏

def _placeholders(text: str) -> list:
    out, i, n = [], 0, len(text)
    while i < n - 1:
        if text[i] == "{" and text[i + 1] == "{":
            j = i + 2
            while j < n and (text[j].isascii() and (text[j].isalpha() or text[j] == "_")):
                j += 1
            if j > i + 2 and j + 1 < n and text[j] == "}" and text[j + 1] == "}":
                out.append(text[i:j + 2])
                i = j + 2
                continue
        i += 1
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def static_check(base: str, candidate: str) -> dict:
    """对齐上游 StaticCheck：拒绝空正文/未改动/超长/缩水>2/3/丢失占位符（顺序一致）。"""
    b = (base or "").strip()
    c = (candidate or "").strip()
    violations = []
    if c == "":
        violations.append({"code": "EMPTY", "detail": "新正文为空"})
    elif c == b:
        violations.append({"code": "UNCHANGED", "detail": "新正文与当前版本相同"})
    else:
        if len(c.encode("utf-8")) > MAX_CANDIDATE_BYTES:
            violations.append({"code": "OVERSIZED",
                               "detail": f"新正文超过 {MAX_CANDIDATE_BYTES} 字节"})
        if len(b) >= MIN_SHRINK_BASE_RUNES and len(c) * 3 < len(b):
            violations.append({"code": "SHRUNK",
                               "detail": "新正文比当前版本短了三分之二以上，疑似丢失内容"})
        missing = [p for p in _placeholders(b) if p not in c]
        if missing:
            violations.append({"code": "MISSING_PLACEHOLDER", "detail": "丢失占位符 " + ",".join(missing),
                               "missing": missing})
    codes = [v["code"] for v in violations]
    return {"schema": SCHEMA + "/static-check", "ok": not violations,
            "code": codes[0] if codes else "OK", "codes": codes, "violations": violations,
            "base_runes": len(b), "candidate_runes": len(c),
            "candidate_bytes": len(c.encode("utf-8"))}


# ---------------------------------------------------------------- 3. 无收益休眠退避

def new_policy() -> dict:
    return {"enabled": True, "consecutive_no_gain": 0, "sleep_stage": 0,
            "sleeping_until": None, "sleep_reason": ""}


def next_sleep_days(stage: int) -> int:
    idx = max(1, int(stage)) - 1
    return SLEEP_BACKOFF_DAYS[min(idx, len(SLEEP_BACKOFF_DAYS) - 1)]


def is_sleeping(policy: dict, now) -> bool:
    until = policy.get("sleeping_until")
    if not until:
        return False
    return _parse_iso(now) < _parse_iso(until)


def apply_outcome(policy: dict, *, gained: bool, now, reason: str = "") -> dict:
    """收益清零；无收益连续 >=3 进入/加深休眠，退避 1→3→7→封顶 14 天。"""
    p = dict(policy or new_policy())
    if gained:
        p["consecutive_no_gain"] = 0
        p["sleep_stage"] = 0
        p["sleeping_until"] = None
        p["sleep_reason"] = ""
        return p
    p["consecutive_no_gain"] = int(p.get("consecutive_no_gain") or 0) + 1
    if p["consecutive_no_gain"] >= NO_GAIN_SLEEP_THRESHOLD:
        p["sleep_stage"] = int(p.get("sleep_stage") or 0) + 1
        days = next_sleep_days(p["sleep_stage"])
        until = _parse_iso(now) + datetime.timedelta(days=days)
        p["sleeping_until"] = _iso(until)
        base = f"连续 {p['consecutive_no_gain']} 次优化未产生有效收益，已自动休眠 {days} 天（可随时手动重新开启）"
        r = (reason or "").strip()
        p["sleep_reason"] = (base + "：" + r[:80]) if r else base
    return p


def wake_policy(policy: dict) -> dict:
    p = dict(policy or new_policy())
    p["enabled"] = True
    p["consecutive_no_gain"] = 0
    p["sleep_stage"] = 0
    p["sleeping_until"] = None
    p["sleep_reason"] = ""
    return p


# ---------------------------------------------------------------- 4. 启发式评分

def _round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def _round1(x: float) -> float:
    return math.floor(x * 10.0 + 0.5) / 10.0


def _smooth_decay(max_pts: float, value: float, half: float) -> float:
    if value <= 0 or half <= 0:
        return max_pts
    return max_pts / (1.0 + (value / half) ** 1.2)


def heuristic_score(status: str, *, repeats: int = 0, tool_fails: int = 0,
                    tokens=None, tools=None, duration_s=None) -> dict:
    """0-100 fallback 评分（忠实上游 computeRunHeuristicScoreFloat 公式）。"""
    if status not in ("clean", "reworked", "failed"):
        raise ValueError("status 必须是 clean/reworked/failed")
    step_pts = float(max(0, 15 - int(repeats) * 5))
    tool_rel = float(max(0, 10 - int(tool_fails) * 3))
    eff = 0.0
    if status in ("clean", "reworked"):
        eff += 7.5 if (tokens is None or float(tokens) <= 0) else _smooth_decay(15.0, float(tokens), 120000.0)
        eff += 5.0 if (tools is None or float(tools) <= 0) else _smooth_decay(10.0, float(tools), 10.0)
        eff += 5.0 if (duration_s is None or float(duration_s) <= 0) else _smooth_decay(10.0, float(duration_s), 60.0)
    if status == "clean":
        raw = 40.0 + step_pts + tool_rel + eff
    elif status == "reworked":
        raw = 28.0 + step_pts + tool_rel + 0.6 * eff
    else:
        raw = 8.0 + 0.4 * (step_pts + tool_rel)
    score = max(0, min(100, _round_half_up(raw)))
    return {"schema": SCHEMA + "/heuristic-score", "status": status, "score": score,
            "raw": round(raw, 4),
            "parts": {"step_pts": step_pts, "tool_rel_pts": tool_rel, "eff_pts": round(eff, 4)},
            "auto_adopt_allowed": False}


def upstream_score_order_check() -> dict:
    """核验上游宣称：源码公式下「失败<返工<一次成功」并不恒成立（如实记录反例）。"""
    failed_max = heuristic_score("failed", repeats=0, tool_fails=0)["score"]
    reworked_min = heuristic_score("reworked", repeats=4, tool_fails=5,
                                   tokens=10 ** 9, tools=10 ** 9, duration_s=10 ** 9)["score"]
    reworked_max = heuristic_score("reworked", repeats=1, tool_fails=0,
                                   tokens=1, tools=0.1, duration_s=0.001)["score"]
    clean_min = heuristic_score("clean", repeats=0, tool_fails=0,
                                tokens=10 ** 9, tools=10 ** 7, duration_s=10 ** 7)["score"]
    clean_max = heuristic_score("clean", repeats=0, tool_fails=0,
                                tokens=1, tools=0.1, duration_s=0.001)["score"]
    clean_floor = heuristic_score("clean", repeats=0, tool_fails=0,
                                  tokens=10 ** 12, tools=10 ** 12, duration_s=10 ** 12)["score"]
    return {
        "schema": SCHEMA + "/score-order-check",
        "claimed": "failed < reworked < clean",
        "values": {"failed_max": failed_max, "reworked_min": reworked_min,
                   "reworked_max": reworked_max, "clean_min": clean_min,
                   "clean_floor": clean_floor, "clean_max": clean_max},
        "failed_below_reworked": failed_max < reworked_min,
        "reworked_below_clean": reworked_max < clean_min,
        "holds_universally": (failed_max < reworked_min) and (reworked_max < clean_min),
        "note": "失败上界 18 确实低于返工下界 28；但返工上界 69 高于一次成功下界 65，"
                "存在 [65,69] 重叠：一次成功但 token/工具/耗时极大的运行可能低于高分的返工运行。"
                "文档宣称的严格序仅在典型区间成立，不能作为全局不变量。",
    }


# ---------------------------------------------------------------- 5. 灰度（canary）

def _fnv1a_32(data: bytes) -> int:
    h = 2166136261
    for b in data:
        h ^= b
        h = (h * 16777619) & 0xFFFFFFFF
    return h


def canary_bucket(run_id: str, proposal_id: str) -> int:
    """FNV-1a(runID + '|' + proposalID) mod 100，同一 run 的臂永不改变。"""
    return _fnv1a_32((str(run_id) + "|" + str(proposal_id)).encode("utf-8")) % 100


def clamp_canary(percent, min_runs) -> tuple:
    p = DEFAULT_CANARY_PERCENT if int(percent or 0) <= 0 else int(percent)
    p = max(MIN_CANARY_PERCENT, min(MAX_CANARY_PERCENT, p))
    m = DEFAULT_CANARY_MIN_RUNS if int(min_runs or 0) <= 0 else int(min_runs)
    m = max(CANARY_EARLY_STOP_RUNS, min(MAX_CANARY_MIN_RUNS, m))
    return p, m


def canary_arm(run_id: str, proposal_id: str, *, percent: int = DEFAULT_CANARY_PERCENT) -> dict:
    p, _ = clamp_canary(percent, DEFAULT_CANARY_MIN_RUNS)
    b = canary_bucket(run_id, proposal_id)
    return {"bucket": b, "percent": p, "arm": "candidate" if b < p else "control"}


def _lbeta(a: float, b: float) -> float:
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


def prob_worse(a: dict, b: dict) -> float:
    """后验 P(p_a < p_b)：独立 Beta(1+clean, 1+runs-clean) 后验的闭式积分（对齐 Go ProbWorse）。"""
    ca, ra = int(a.get("clean") or 0), int(a.get("runs") or 0)
    cb, rb = int(b.get("clean") or 0), int(b.get("runs") or 0)
    if ra < 0 or rb < 0 or ca > ra or cb > rb:
        raise ValueError("clean 不得超过 runs 且均为非负整数")
    alpha_a, beta_a = float(1 + ca), float(1 + ra - ca)
    alpha_b, beta_b = 1 + cb, float(1 + rb - cb)
    total = 0.0
    for i in range(alpha_b):
        fi = float(i)
        total += math.exp(_lbeta(alpha_a + fi, beta_a + beta_b) - math.log(beta_b + fi)
                          - _lbeta(1 + fi, beta_b) - _lbeta(alpha_a, beta_a))
    return max(0.0, min(1.0, total))


def _primary_efficiency_pref(prefs) -> str:
    for p in (prefs or []):
        k = str(p).strip().lower()
        if k in EFFICIENCY_PREFERENCES:
            return k
    return ""


def _arm_metric(arm: dict, metric: str):
    key = {"tokens": "avg_tokens", "tools": "avg_tools", "duration": "avg_duration_s"}[metric]
    v = arm.get(key)
    if v is None or float(v) <= 0:
        return None
    return float(v)


def evaluate_canary_goal(control: dict, candidate: dict, metric: str) -> dict:
    if not metric:
        return {"has_goal": False, "metric": "", "met": False}
    cb, ca = _arm_metric(control, metric), _arm_metric(candidate, metric)
    if cb is None or ca is None or cb <= 0:
        return {"has_goal": False, "metric": metric, "met": False}
    before, after = _round1(cb), _round1(ca)
    delta_pct = _round1(((ca - cb) / cb) * 100.0)
    if metric == "tokens":
        met = delta_pct <= -CANARY_GOAL_TOKEN_MIN_DROP_PCT
    elif metric == "tools":
        met = delta_pct <= -CANARY_GOAL_TOOL_MIN_DROP_PCT or (before - after) >= CANARY_GOAL_TOOL_MIN_ABS_DROP
    else:
        met = delta_pct <= -CANARY_GOAL_DURATION_MIN_DROP_PCT
    return {"has_goal": True, "metric": metric, "before": before, "after": after,
            "delta_pct": delta_pct, "met": bool(met)}


def judge_canary(canary: dict, preferences=()) -> dict:
    """四态/早停判定：明显更差早停 → 样本不足 → 更差概率 → P1 未达标 → 达标 → 不差于当前版。"""
    cand = dict(canary.get("candidate") or {})
    ctrl = dict(canary.get("control") or {})
    _, min_runs = clamp_canary(canary.get("percent", DEFAULT_CANARY_PERCENT),
                               canary.get("min_runs", DEFAULT_CANARY_MIN_RUNS))
    pw = prob_worse(cand, ctrl)
    metric = _primary_efficiency_pref(preferences)
    goal = evaluate_canary_goal(ctrl, cand, metric)
    cr, br = int(cand.get("runs") or 0), int(ctrl.get("runs") or 0)
    if cr >= CANARY_EARLY_STOP_RUNS and br >= CANARY_EARLY_STOP_RUNS and pw >= CANARY_EARLY_STOP_PROB:
        status, reason = CANARY_FAILED, "EARLY_STOP_WORSE"
    elif cr < min_runs or br < min_runs:
        status, reason = CANARY_RUNNING, "INSUFFICIENT_RUNS"
    elif pw >= CANARY_FAIL_PROB:
        status, reason = CANARY_FAILED, "WORSE_PROB"
    elif goal.get("has_goal") and not goal["met"]:
        status, reason = CANARY_FAILED, "GOAL_MISSED"
    elif goal.get("has_goal") and goal["met"]:
        status, reason = CANARY_PASSED, "GOAL_MET"
    else:
        status, reason = CANARY_PASSED, "NOT_WORSE"
    return {"schema": SCHEMA + "/canary-judge", "status": status, "reason": reason,
            "prob_worse": round(pw, 4), "min_runs": min_runs, "goal": goal,
            "candidate_runs": cr, "control_runs": br,
            "preferences": list(preferences or ()), "auto_adopt_allowed": False}


# ---------------------------------------------------------------- 6. 回放双闸门与准入

def _evaluate_replay_goal(replays, metric: str) -> dict:
    if not metric:
        return {"has_goal": False, "metric": "", "met": False}
    befores, afters = [], []
    for r in replays:
        m = r.get("measurements") or {}
        b = (m.get("before") or {}).get(metric)
        a = (m.get("after") or {}).get(metric)
        if b is not None and a is not None and float(b) > 0:
            befores.append(float(b))
            afters.append(float(a))
    if not befores:
        return {"has_goal": False, "metric": metric, "met": False}
    before = sum(befores) / len(befores)
    after = sum(afters) / len(afters)
    delta_pct = _round1(((after - before) / before) * 100.0)
    if metric == "tokens":
        met = delta_pct <= -REPLAY_GOAL_TOKEN_MIN_DROP_PCT
    elif metric == "tools":
        met = delta_pct <= -REPLAY_GOAL_TOOL_MIN_DROP_PCT or (before - after) >= REPLAY_GOAL_TOOL_MIN_ABS_DROP
    else:
        met = delta_pct <= -REPLAY_GOAL_DURATION_MIN_DROP_PCT
    return {"has_goal": True, "metric": metric, "before": _round1(before), "after": _round1(after),
            "delta_pct": delta_pct, "met": bool(met), "n": len(befores)}


def replay_summary(replays, preferences=()) -> dict:
    """对齐上游 SummarizeWithPreferences：结果断言 + 修复/回归 + P1 效率目标 的双闸门。"""
    items = list(replays or [])
    out = {"schema": SCHEMA + "/replay-summary", "total": len(items), "finished": 0,
           "assertions_failed": 0, "fixed": 0, "regressed": 0, "blocked": 0,
           "changed": 0, "unchanged": 0, "fixable": 0, "passed": False,
           "reason": "", "auto_adopt_allowed": False}
    if not items:
        out.update({"passed": False, "reason": "NO_SAMPLES"})
        return out
    fixable = 0
    for r in items:
        if r.get("group") in ("diagnosis", "holdout") and int(r.get("source_score", 2)) < 2:
            fixable += 1
    for r in items:
        if not r.get("outcome"):
            continue
        out["finished"] += 1
        if r.get("assertions_configured") and r.get("assertions_passed") is False:
            out["assertions_failed"] += 1
        oc = r.get("outcome")
        if oc == "fixed":
            out["fixed"] += 1
        elif oc == "regressed":
            out["regressed"] += 1
        elif oc == "blocked":
            out["blocked"] += 1
        elif oc == "changed":
            out["changed"] += 1
        else:
            out["unchanged"] += 1
    out["fixable"] = fixable
    if out["finished"] < out["total"]:
        out.update({"passed": False, "reason": "IN_PROGRESS"})
        return out
    judged = out["total"] - out["blocked"]
    goal = _evaluate_replay_goal(items, _primary_efficiency_pref(preferences))
    out["goal"] = goal
    if out["assertions_failed"] > 0:
        out.update({"passed": False, "reason": "ASSERTIONS_FAILED"})
    elif judged == 0:
        out.update({"passed": False, "reason": "ALL_BLOCKED"})
    elif fixable == 0 and out["regressed"] == 0 and goal.get("has_goal"):
        out.update({"passed": bool(goal["met"]),
                    "reason": "PASSED_GOAL_MET" if goal["met"] else "GOAL_MISSED"})
    elif fixable == 0 and out["regressed"] == 0 and out["changed"] > 0:
        out.update({"passed": True, "reason": "FEEDBACK_CHANGED"})
    elif fixable == 0 and out["regressed"] == 0:
        out.update({"passed": True, "reason": "FEEDBACK_NO_REGRESSION"})
    elif fixable == 0:
        out.update({"passed": False, "reason": "FEEDBACK_REGRESSED"})
    elif out["fixed"] >= 1 and out["regressed"] <= 1 and out["fixed"] > out["regressed"]:
        out.update({"passed": True, "reason": "FIXED_TOLERABLE_REGRESS"})
    elif out["fixed"] == 0:
        out.update({"passed": False, "reason": "NO_FIX"})
    else:
        out.update({"passed": False, "reason": "TOO_MANY_REGRESS"})
    return out


def _is_command_gate(gate: dict) -> bool:
    mode = str(gate.get("mode") or "").strip().lower()
    if mode == "command":
        return True
    if mode == "":
        return any(str(c).strip() for c in (gate.get("commands") or []))
    return False


def replay_admission(workflow: dict, agents: dict, execution: dict | None = None) -> dict:
    """历史回放隔离准入（fail-closed）：任何未识别/未隔离配置一律拒绝。"""
    wf = dict(workflow or {})
    ag = dict(agents or {})
    ex = dict(execution or {})
    rejected = []

    def rej(code, detail):
        rejected.append({"code": code, "detail": detail})

    if wf.get("repo_bound"):
        rej("REPO_BOUND", "绑定代码仓库（Git / MR）的流程拒绝回放")
    for asset in (wf.get("candidate_assets") or []):
        kind = str(asset.get("kind") or "").strip().lower()
        scope = str(asset.get("scope") or "").strip().lower()
        if kind not in ("prompt", "rule") or scope != "private":
            rej("ASSET_SCOPE_FORBIDDEN", f"候选资产 {asset.get('id')} kind={kind} scope={scope} 非项目私有 Prompt/规则")
    nodes = wf.get("nodes") or []
    for node in nodes:
        nid = node.get("id")
        ntype = str(node.get("type") or "").strip().lower()
        if node.get("credential_env"):
            rej("CREDENTIAL_ENV", f"节点 {nid} 使用外部凭据")
        if ntype == "approval":
            continue
        if ntype not in ("agent", ""):
            rej("NODE_TYPE_UNSUPPORTED", f"节点 {nid} 类型 {ntype} 不在回放范围（仅 Agent 与审批）")
            continue
        agent = ag.get(node.get("agent_id"))
        if not isinstance(agent, dict):
            rej("AGENT_NOT_FOUND", f"节点 {nid} 的角色 {node.get('agent_id')} 不存在")
            continue
        if agent.get("hooks"):
            rej("AGENT_HOOKS", f"角色 {node.get('agent_id')} 含生命周期脚本")
        for gate in (agent.get("verification") or []):
            mode = str(gate.get("mode") or "").strip().lower()
            if mode == "mr":
                rej("MR_GATE", f"角色 {node.get('agent_id')} 含 MR 验证门禁")
            if _is_command_gate(gate):
                isolated = (str(ex.get("mode") or "").strip().lower() == "docker"
                            and not ex.get("privileged")
                            and ex.get("isolated_command_gate_supported") is True
                            and not ex.get("remote_runner"))
                if not isolated:
                    rej("COMMAND_GATE_NOT_ISOLATED",
                        f"角色 {node.get('agent_id')} 的命令验收门禁缺少云端口非特权断网沙箱隔离")
    return {"schema": SCHEMA + "/replay-admission", "allowed": not rejected,
            "fail_closed": True, "rejected": rejected,
            "reason_codes": [r["code"] for r in rejected],
            "checked_nodes": len(nodes), "auto_adopt_allowed": False}


# ---------------------------------------------------------------- 7. 治理配套

def append_asset_version(history, *, body: str, source: str, actor: str, now, note: str = "") -> dict:
    """追加不可变版本：不修改旧记录、版本号严格递增、内容寻址 sha256。"""
    hist = [dict(h) for h in (history or [])]
    if source not in VERSION_SOURCES:
        raise ValueError("未知版本来源: " + str(source))
    for i, h in enumerate(hist):
        if int(h.get("version", -1)) != i + 1:
            raise ValueError("历史版本号不连续，拒绝追加")
    new_version = len(hist) + 1
    rec = {"version": new_version, "body": body, "source": source, "actor": str(actor),
           "now": _iso(_parse_iso(now)), "note": str(note or ""),
           "content_sha256": hashlib.sha256((body or "").encode("utf-8")).hexdigest()}
    hist.append(rec)
    return {"history": hist, "record": rec, "appended_version": new_version}


def rollback_asset(history, *, to_version: int, actor: str, now) -> dict:
    """回滚 = 追加一条 source=rollback 的新版本（不覆盖、不删除任何历史版本）。"""
    hist = list(history or [])
    target = next((h for h in hist if int(h.get("version", -1)) == int(to_version)), None)
    if target is None:
        raise ValueError("不存在目标版本 v" + str(to_version))
    out = append_asset_version(hist, body=target["body"], source="rollback", actor=actor,
                               now=now, note=f"rollback_of=v{int(to_version)}")
    out["record"]["rollback_of"] = int(to_version)
    return out


def verify_immutable_history(history) -> dict:
    hist = list(history or [])
    problems = []
    for i, h in enumerate(hist):
        if int(h.get("version", -1)) != i + 1:
            problems.append(f"version_gap@{i}")
        if h.get("source") not in VERSION_SOURCES:
            problems.append(f"bad_source@{i}")
        exp = hashlib.sha256(str(h.get("body") or "").encode("utf-8")).hexdigest()
        if h.get("content_sha256") != exp:
            problems.append(f"content_sha_mismatch@{i}")
    if len({int(h.get("version", -1)) for h in hist}) != len(hist):
        problems.append("duplicate_version")
    return {"ok": not problems, "problems": problems, "length": len(hist),
            "head_version": hist[-1]["version"] if hist else None,
            "rollback_entries": sum(1 for h in hist if h.get("source") == "rollback")}


def settle_proposal(pending_runs: int, *, succeeded: bool) -> dict:
    """提案结束时：只有成功才消费已积累的待优化运行；失败保留（防抖不丢样本）。"""
    return {"pending_runs": 0 if succeeded else int(pending_runs), "preserved": not succeeded}


def optimize_trigger(*, pending_runs: int, batch_size: int, now, last_failed_at=None,
                     new_runs_since_failure: int = 0, manual_retry: bool = False,
                     sleeping: bool = False, cooldown_sec: int = DEFAULT_COOLDOWN_SEC) -> dict:
    """批次触发 + 失败冷却重试 + 休眠闸门（不消费样本，只给判定）。"""
    bs = int(batch_size) if int(batch_size or 0) > 0 else DEFAULT_BATCH_SIZE
    bs = min(bs, MAX_BATCH_SIZE)
    if sleeping:
        return {"trigger": False, "reason": "SLEEPING", "batch_size": bs}
    if int(pending_runs) < bs:
        return {"trigger": False, "reason": "INSUFFICIENT_PENDING", "batch_size": bs,
                "pending_runs": int(pending_runs)}
    if manual_retry:
        return {"trigger": True, "reason": "MANUAL_RETRY", "batch_size": bs}
    if last_failed_at:
        elapsed = (_parse_iso(now) - _parse_iso(last_failed_at)).total_seconds()
        if elapsed < cooldown_sec and int(new_runs_since_failure) <= 0:
            return {"trigger": False, "reason": "COOLDOWN", "batch_size": bs,
                    "cooldown_remaining_sec": int(cooldown_sec - elapsed)}
        return {"trigger": True, "reason": "RETRY_AFTER_FAILURE", "batch_size": bs}
    return {"trigger": True, "reason": "BATCH_READY", "batch_size": bs}


def budget_precheck(*, spent_today: float, spent_month: float,
                    daily_limit=None, monthly_limit=None) -> dict:
    """日/月 Token 预算预检；limit 取 None 或 <=0 视为不限额（不暂停）。"""
    reasons = []
    if daily_limit is not None and float(daily_limit) > 0 and float(spent_today) >= float(daily_limit):
        reasons.append("DAILY_EXCEEDED")
    if monthly_limit is not None and float(monthly_limit) > 0 and float(spent_month) >= float(monthly_limit):
        reasons.append("MONTHLY_EXCEEDED")
    return {"allowed": not reasons, "paused": bool(reasons), "reasons": reasons,
            "spent_today": float(spent_today), "spent_month": float(spent_month),
            "daily_limit": daily_limit, "monthly_limit": monthly_limit}


def determine_stage(proposals) -> dict:
    """阶段判定：存在 CANARY 提案 → GRAY；存在 DRAFTING/VALIDATING/PENDING → OPTIMIZE；否则 MONITOR。"""
    items = list(proposals or [])
    if not items:
        return {"stage": STAGE_MONITOR, "proposal_id": None, "last_proposal_id": None}
    ordered = sorted(items, key=lambda p: (str(p.get("updated_at") or ""),
                                           str(p.get("created_at") or "")), reverse=True)
    for p in ordered:
        if str(p.get("status") or "").upper() == CANARY_STATE:
            return {"stage": STAGE_GRAY, "proposal_id": p.get("id"), "last_proposal_id": p.get("id")}
    for p in ordered:
        if str(p.get("status") or "").upper() in DRAFTING_STATES:
            return {"stage": STAGE_OPTIMIZE, "proposal_id": p.get("id"), "last_proposal_id": p.get("id")}
    return {"stage": STAGE_MONITOR, "proposal_id": None, "last_proposal_id": ordered[0].get("id")}


# ---------------------------------------------------------------- 8. 真实台账只读姿态

def posture(governance_rows, heartbeat_rows) -> dict:
    """从真实治理/心跳台账只读派生 RSI 回路姿态（不写盘、不改判据、不自动采纳）。"""
    gov = list(governance_rows or [])
    hb = list(heartbeat_rows or [])
    outcomes = [r for r in gov if r.get("event") in ("EVO_JUDGEMENT", "EVO_ADOPTED")]
    consecutive = 0
    for r in reversed(outcomes):
        gained = (r.get("event") == "EVO_ADOPTED") or (r.get("event") == "EVO_JUDGEMENT" and r.get("adopted") is True)
        if gained:
            break
        consecutive += 1
    stage = 0
    if consecutive >= NO_GAIN_SLEEP_THRESHOLD:
        # 连续段每满 3 次晋升一档（与上游 ApplyOutcome 的逐次累加同向）
        stage = 1 + (consecutive - NO_GAIN_SLEEP_THRESHOLD) // NO_GAIN_SLEEP_THRESHOLD
    last_gain = None
    if outcomes:
        last = outcomes[-1]
        last_gain = (last.get("event") == "EVO_ADOPTED") or (last.get("event") == "EVO_JUDGEMENT" and last.get("adopted") is True)
    proposal_rows = sum(1 for r in gov if r.get("event") == "PROPOSAL")
    stage_events = [r for r in gov if str(r.get("event") or "").startswith("RSI_LOOP_")
                    and r.get("stage") in (STAGE_MONITOR, STAGE_OPTIMIZE, STAGE_GRAY)]
    canary_events = [r for r in gov if r.get("event") == "RSI_LOOP_CANARY"]
    body = {
        "schema": SCHEMA + "/posture",
        "status": "OBSERVED",
        "raw_rows": len(gov) + len(hb),
        "governance_rows": len(gov),
        "heartbeat_rows": len(hb),
        "proposal_rows": proposal_rows,
        "evo_outcome_rows": len(outcomes),
        "consecutive_no_gain": consecutive,
        "sleep_stage": stage,
        "sleep_backoff_days": next_sleep_days(stage) if stage > 0 else 0,
        "sleep_posture": "SLEEPING_SIMULATED" if stage > 0 else "AWAKE",
        "last_outcome_gained": last_gain,
        "stage_hint": (determine_stage([{"id": r.get("proposal_id"), "status": r.get("stage"),
                                         "updated_at": r.get("ts"), "created_at": r.get("ts")}
                                        for r in stage_events])["stage"] if stage_events else STAGE_MONITOR),
        "stage_hint_source": "rsi_loop_stage_events" if stage_events else "no_rsi_loop_stage_events_in_governance_ledger",
        "canary_trials_observed": len(canary_events),
        "default_preferences": ["tokens"],
        "preferences_defaulted": True,
        "auto_adopt_allowed": False,
        "auto_accepted": False,
    }
    body["signal_sha"] = _canonical_sha({k: body[k] for k in (
        "raw_rows", "governance_rows", "heartbeat_rows", "consecutive_no_gain",
        "sleep_stage", "stage_hint", "auto_adopt_allowed")})
    return body


# ---------------------------------------------------------------- 9. 消融矩阵（模块内声明，runner 实测）

def ablation_matrix() -> list:
    return [
        {"id": "E1", "mechanism": "P1>P2 优先级与瓶颈选择", "without": "按单一指标或错误顺位选瓶颈"},
        {"id": "E2", "mechanism": "文本 StaticCheck", "without": "缩水/缺占位符候选被放行"},
        {"id": "E3", "mechanism": "无收益指数休眠退避", "without": "连续无收益仍每轮重试"},
        {"id": "E4", "mechanism": "灰度 Beta 护栏 + P1 目标闸门", "without": "明显更差或未达 P1 仍判通过"},
        {"id": "E5", "mechanism": "回放双闸门（断言/回归/P1 目标）", "without": "有回归或 P1 未达仍判通过"},
        {"id": "E6", "mechanism": "回放隔离准入 fail-closed", "without": "仓库/脚本/非隔离门禁被放行"},
        {"id": "E7", "mechanism": "不可变版本 + 追加式回滚", "without": "回滚覆盖旧版导致历史丢失"},
        {"id": "E8", "mechanism": "失败防抖（保留待积累样本）", "without": "失败清零待优化运行"},
        {"id": "E9", "mechanism": "Token 预算预检", "without": "超月预算仍触发优化"},
    ]


if __name__ == "__main__":
    print(json.dumps({"schema": SCHEMA, "policies": list(PREFERENCES),
                      "sleep_backoff_days": list(SLEEP_BACKOFF_DAYS),
                      "score_order": upstream_score_order_check()}, ensure_ascii=False, indent=2))
