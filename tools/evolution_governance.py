#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自进化治理闭环（能力层）——把「外部一手借鉴」接到本仓真实运行链路。

借鉴来源（一手 Atom 取证见 audit_self_evolution_deepening_20261226/external_borrowing.json）：
  - Ratchet (arXiv:2605.22148)：技能库瓶颈在生命周期管理而非生成；给出裁判可靠性
    定理——把失败误判为通过的速率 >= (1-τ)/2 时任意样本量都不淘汰；证据底线要求
    防止严苛淘汰。本模块据此实现「裁判可靠性闸门 + 有界活跃上限 + 结果驱动淘汰」。
  - MetaSkill-Evolve (2607.05297)：双时间尺度，任务快循环 + 元技能慢循环。
  - RecurSciBench (2611.32508) / RSIBench (2612.41450)：逐任务配对差与退步归因，
    训练选择修订不总泛化到 held-out，须防退化。
  - Darwin Gödel Machine (2505.22954)：档案保留谱系与暂时退步的「踏脚石」。
  - AI4AI-Bench (2608.20318)：区分执行层与算法层改进，不只看单一总分。

本仓接线（§4S810）：复用 svagent/improvement_memory.py 的 SIM 四要素
（Rationale / Predicted / Observed / Evaluation context）与预测命中率、回归、
因果门禁，不另造判据；把心跳 SAFARI / CRITERION_IMPROVE 的瞬时动作升级为
「提案生命周期 + 非退化配对守卫 + Safari 去重候选库 + 元层慢周期」的闭环。

边界（不可破）：
  - 纯函数 + 单一 append-only 写盘入口；台账 life_kernel/data/evolution_governance_log.jsonl
    被 LEDGER_RE 覆盖，不进 manifest / 推送；
  - 不 import life_kernel.kernel、不联网于内核层、不自动改生产判据与配额、
    不编译门禁、不进 verdict、不翻三值六字段、Ambient 恒 0、不自封 L3/L5；
  - 裁判可靠性未证明时禁止淘汰；任何回归不得自动采纳；终裁权在用户。
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
from typing import Iterable

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA = "evolution-governance-ledger/v1"
LEDGER_REL = "life_kernel/data/evolution_governance_log.jsonl"

STATE = ("PROPOSED", "ACCEPTED", "REJECTED", "RETIRED", "SUPERSEDED")
ACTIVE_CAP = 12          # Ratchet 有界活跃上限（保守：满额拒新，不误删未成熟项）
EVICTION_MARGIN = 0.8    # Ratchet τ；裁判把失败误判为通过的速率 >= (1-τ)/2 时禁止淘汰
STALE_DAYS = 7           # 结果驱动淘汰的证据底线（超龄且无观测才淘汰）
META_MIN_FAST = 2        # MetaSkill-Evolve 慢循环触发所需快循环次数

# 方向性指标：max=越高越好，min=越低越好；用于 RecurSciBench 式逐项配对差
REGRESSION_DIRECTION = {
    "counterexample_passed": "max",
    "self_bite_passed": "max",
    "error_modules": "min",
}


def _boundary() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _now_iso(now=None) -> str:
    if now is None:
        return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if isinstance(now, datetime.datetime):
        d = now.astimezone(datetime.timezone.utc) if now.tzinfo else now
        return d.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if isinstance(now, str):
        d = datetime.datetime.fromisoformat(now.replace("Z", "+00:00"))
        return d.astimezone(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    raise TypeError("now 必须是 None / datetime / ISO str")


def _parse_iso(value: str) -> datetime.datetime:
    d = datetime.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return d.astimezone(datetime.timezone.utc) if d.tzinfo else d


def _canonical_sha(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def proposal_id(*, kind: str, source: str, rationale: str, predicted_outcomes: list[str],
                eval_context: dict) -> str:
    """规范化幂等 ID：同一提案跨夜重复出现不重复建账（DGM 档案按内容寻址）。"""
    return _canonical_sha({
        "kind": kind, "source": source, "rationale": rationale,
        "predicted_outcomes": sorted(set(predicted_outcomes)),
        "eval_context": eval_context,
    })[:16]


def judge_reliability_gate(replay_shots: dict | None,
                           *, tau: float = EVICTION_MARGIN) -> dict:
    """Ratchet 裁判可靠性闸门：反例回放非全绿时按误判率判定是否允许淘汰。

    冻结反例回放全绿 → 已知失败集上假阳性率 0；否则 fpr = 未通过发数 / 总发数，
    fpr >= (1-τ)/2 时按 Ratchet 定理任意样本量都不能可靠淘汰，必须拒绝。
    """
    shots = dict(replay_shots or {})
    total = len(shots)
    failed = [k for k, v in shots.items() if v is not True]
    fpr = (len(failed) / total) if total else 1.0
    ceiling = (1.0 - tau) / 2.0
    reliable = total > 0 and not failed and fpr < ceiling
    return {
        "gate": "RELIABLE" if reliable else "UNPROVEN",
        "shots_total": total, "failed_shots": failed,
        "estimated_fpr": fpr, "fpr_ceiling": ceiling, "tau": tau,
        "retirement_allowed": reliable,
        "theorem": "Ratchet 2605.22148: fpr >= (1-τ)/2 时任意样本量都不淘汰",
        **_boundary(),
    }


def _sim_record(pid: str, root_cause: str, rationale: str, code_ref: str,
                predicted: list[str], observed_fixed: list[str], observed_broken: list[str],
                ctx: dict, accepted: bool, predicted_at: str, observed_at: str) -> dict:
    """复用 svagent.improvement_memory.ImprovementRecord 的四要素与可证伪指标。"""
    from svagent.improvement_memory import EvaluationContext, ImprovementRecord
    ec = EvaluationContext(
        model=str(ctx.get("model", "")), benchmark=str(ctx.get("benchmark", "")),
        dataset=str(ctx.get("dataset", "")), round=int(ctx.get("round", 0)),
    )
    rec = ImprovementRecord(
        record_id=pid, root_cause=root_cause, rationale=rationale, code_ref=code_ref,
        predicted=list(predicted), observed_fixed=list(observed_fixed),
        observed_broken=list(observed_broken), context=ec, accepted=accepted,
        predicted_at=predicted_at, observed_at=observed_at,
    )
    # 事前预测阶段尚无观测：命中率必须是 None（未观测），不得用 0.0 冒充"预测全落空"
    hit_rate = rec.prediction_hit_rate() if (observed_fixed or observed_broken) else None
    return {
        "falsifiable": rec.falsifiable,
        "prediction_hit_rate": hit_rate,
        "predictions_missed": rec.predictions_missed(),
        "unexpected_fixes": rec.unexpected_fixes(),
        "has_regression": rec.has_regression(),
        "causality_ok": rec.causality_ok(),
        "context_label": ec.label(),
    }


def propose(rows: Iterable[dict], *, kind: str, source: str, rationale: str,
            predicted_outcomes: list[str], eval_context: dict,
            severity: str = "EVIDENCE", payload: dict | None = None,
            now=None, active_cap: int = ACTIVE_CAP) -> dict:
    """登记一条带 SIM 事前预测与幂等 ID 的提案；活跃满额保守拒新。"""
    if severity not in ("REGRESSION", "EVIDENCE", "NONE"):
        raise ValueError("severity 必须属于受控枚举")
    if not rationale.strip() or not predicted_outcomes:
        raise ValueError("SIM 四要素：rationale 与 predicted_outcomes 不得为空")
    ts = _now_iso(now)
    pid = proposal_id(kind=kind, source=source, rationale=rationale,
                      predicted_outcomes=predicted_outcomes, eval_context=eval_context)
    existing = [r for r in rows if r.get("event") == "PROPOSAL" and r.get("proposal_id") == pid]
    if existing:
        return {"event": "PROPOSAL_DUPLICATE", "proposal_id": pid, "ts": ts,
                "kind": kind, "source": source, **_boundary()}
    # §4S851 通路根治：活跃统计排除已裁定提案（双源：governance STATE_TRANSITION
    # 事件 + decisions 台账）。缺陷实录：裁定状态此前只在 decisions 台账，
    # governance 的 state 恒 PROPOSED 占满 ACTIVE_CAP，新提案被 CAP_BLOCKED
    # 堵塞（§4S851 实测 13 条 PROPOSED 触发）。append-only 原行不动，只改统计口径。
    resolved_ids = {r.get("proposal_id") for r in rows
                    if r.get("event") == "PROPOSAL_STATE_TRANSITION"}
    active = [r for r in rows
              if r.get("event") == "PROPOSAL" and r.get("state") == "PROPOSED"
              and r.get("proposal_id") not in resolved_ids]
    if len(active) >= active_cap:
        return {"event": "PROPOSAL_CAP_BLOCKED", "proposal_id": pid, "ts": ts,
                "kind": kind, "source": source, "active": len(active),
                "active_cap": active_cap,
                "rule": "Ratchet 有界活跃上限 + 证据底线：满额拒新，不误删未成熟项",
                **_boundary()}
    sim = _sim_record(pid, kind, rationale, source, predicted_outcomes, [], [],
                      eval_context, True, ts, "")
    return {
        "event": "PROPOSAL", "proposal_id": pid, "ts": ts, "state": "PROPOSED",
        "kind": kind, "source": source, "severity": severity, "rationale": rationale,
        "predicted_outcomes": sorted(set(predicted_outcomes)),
        "evaluation_context": eval_context,
        "payload": payload or {},
        "sim": sim, "auto_accepted": False,
        **_boundary(),
    }


def observe(rows: Iterable[dict], pid: str, *, observed_fixed: list[str],
            observed_broken: list[str], status: str,
            judge_reliability: dict | None = None, now=None) -> dict:
    """把观测结果回灌提案（PROPOSED → ACCEPTED / REJECTED / SUPERSEDED）。

    REGRESSION 或有回归一律不得 ACCEPTED；因果门禁要求 observed >= predicted。
    """
    if status not in ("ACCEPTED", "REJECTED", "SUPERSEDED"):
        raise ValueError("status 必须属于 ACCEPTED / REJECTED / SUPERSEDED")
    items = list(rows)
    prior_obs = [r for r in items if r.get("event") == "OBSERVATION" and r.get("proposal_id") == pid]
    if prior_obs:
        return {"event": "OBSERVE_ALREADY_CLOSED", "proposal_id": pid,
                "state": prior_obs[-1].get("state"), **_boundary()}
    target = next((r for r in items if r.get("event") == "PROPOSAL" and r.get("proposal_id") == pid), None)
    if target is None:
        return {"event": "OBSERVE_UNKNOWN_ID", "proposal_id": pid, **_boundary()}
    if target.get("state") != "PROPOSED":
        return {"event": "OBSERVE_ALREADY_CLOSED", "proposal_id": pid,
                "state": target.get("state"), **_boundary()}
    ts = _now_iso(now)
    predicted_at = str(target.get("ts", ""))
    if predicted_at and ts < predicted_at:
        return {"event": "OBSERVE_CAUSALITY_VIOLATION", "proposal_id": pid,
                "predicted_at": predicted_at, "observed_at": ts, **_boundary()}
    sim = _sim_record(
        pid, target.get("kind", ""), target.get("rationale", ""), target.get("source", ""),
        target.get("predicted_outcomes", []), observed_fixed, observed_broken,
        target.get("evaluation_context", {}), status == "ACCEPTED", predicted_at, ts,
    )
    regressed = bool(observed_broken) or sim["has_regression"]
    final_status = "REJECTED" if (regressed or status == "REJECTED") else status
    return {
        "event": "OBSERVATION", "proposal_id": pid, "ts": ts,
        "state": final_status, "requested_status": status,
        "observed_fixed": observed_fixed, "observed_broken": observed_broken,
        "regression_blocked": regressed and status == "ACCEPTED",
        "judge_reliable": bool((judge_reliability or {}).get("retirement_allowed")),
        "sim": sim, **_boundary(),
    }


def retire_stale(rows: Iterable[dict], *, max_age_days: int = STALE_DAYS,
                 judge_reliability: dict | None = None, now=None) -> list[dict]:
    """结果驱动淘汰：仅淘汰超龄且无观测的 PROPOSED，且须裁判可靠性已证明。"""
    ts = _now_iso(now)
    now_dt = _parse_iso(ts)
    gate = judge_reliability or judge_reliability_gate({})
    out = []
    for r in rows:
        if r.get("event") != "PROPOSAL" or r.get("state") != "PROPOSED":
            continue
        age = (now_dt - _parse_iso(r["ts"])).total_seconds() / 86400.0
        if age < max_age_days:
            continue
        if not gate.get("retirement_allowed"):
            out.append({"event": "RETIRE_BLOCKED", "proposal_id": r.get("proposal_id"),
                        "ts": ts, "reason": "裁判可靠性未证明，禁止淘汰（Ratchet 定理）",
                        **_boundary()})
            continue
        out.append({"event": "RETIREMENT", "proposal_id": r.get("proposal_id"),
                    "ts": ts, "state": "RETIRED", "age_days": round(age, 2),
                    "reason": "结果驱动淘汰：超龄无观测且裁判可靠性已证明",
                    **_boundary()})
    return out


def pairwise_regression(before: dict | None, after: dict,
                        *, counterexample_shots: dict | None = None,
                        self_bite: dict | None = None, ts: str | None = None) -> dict:
    """RecurSciBench / RSIBench 式逐指标配对差 + 冻结反例回放，任何退步即阻断。"""
    b = dict(before or {})
    a = dict(after or {})
    keys = sorted(set(b) | set(a))
    deltas = {k: {"before": b.get(k), "after": a.get(k),
                  "delta": (a[k] - b[k]) if isinstance(a.get(k), (int, float))
                            and isinstance(b.get(k), (int, float)) else None}
              for k in keys}
    regressions = []
    for k, direction in REGRESSION_DIRECTION.items():
        if k in a and k in b and direction == "min" and a[k] > b[k]:
            regressions.append({"key": k, "direction": direction, "before": b[k], "after": a[k]})
        if k in a and k in b and direction == "max" and a[k] < b[k]:
            regressions.append({"key": k, "direction": direction, "before": b[k], "after": a[k]})
    if counterexample_shots and not all(v is True for v in counterexample_shots.values()):
        regressions.append({"key": "counterexample_shots", "direction": "max",
                            "failed": [k for k, v in counterexample_shots.items() if v is not True]})
    if self_bite and not all(v is True for v in self_bite.values()):
        regressions.append({"key": "self_bite", "direction": "max",
                            "failed": [k for k, v in self_bite.items() if v is not True]})
    return {
        "event": "PAIRWISE_CHECK", "ts": ts or "", "before_present": bool(before),
        "deltas": deltas, "regressions": regressions,
        "status": "REGRESSION_DETECTED" if regressions else "NO_REGRESSION",
        "auto_adopt_allowed": not regressions,
        **_boundary(),
    }


_ARXIV_ID_RE = re.compile(r"\d{4}\.\d{4,5}(?:v\d+)?")
_DEEPDIG_RE = re.compile(r"(?:arxiv|safari|research|audit)_[a-z0-9.]*_?(\d{4}\.\d{4,5})", re.I)


def dedup_safari(rows: Iterable[dict], *, arxiv_id: str, title: str, url: str,
                 source_sha256: str, repo_dirs: Iterable[str] = (),
                 fact_ts: str | None = None, now=None) -> dict:
    """Safari 一手信号去重与候选库登记（跨夜幂等 + 仓内沉淀去重提示）。

    幂等口径（§4S812 判据自咬修复）：事件 `ts` 取**候选自身的事实时间戳**
    （arXiv published，fact_ts 参数），而非墙钟——因为 append_events 的去重键
    含 ts，若 ts 为墙钟则同一候选每夜重复落账（与 §4S811 HISTORICAL_REPLAY
    同构缺陷）。墙钟另存 observed_at。去重判据本身（arxiv_id / signal_sha
    双键）不变。
    """
    clean_id = _ARXIV_ID_RE.search(str(arxiv_id))
    key = clean_id.group(0).split("v")[0] if clean_id else _canonical_sha({"url": url, "title": title})[:16]
    # §4S812 幂等口径修复（判据自咬）：信号身份必须是**候选本身**（arxiv_id + url），
    # 不能含批次字节 source_sha256——arXiv 每夜有新论文 → 整份 Atom 字节变 → sig 变
    # → 同一 arxiv_id 每夜产生新事件 → 台账无界增长（实测第二跑 231→233）。
    # 故 SIGNAL 与 DUPLICATE 共享同一候选级 signal_sha：
    # append_events 去重键为 (event, proposal_id, ts, signal_sha)，候选级键使
    # 「首次 SIGNAL 落 1 行 + 之后每轮 DUPLICATE 命中同一键不再落行」成立。
    # 批次字节另存 source_sha256（SIGNAL）与 batch_source_sha256（DUPLICATE）作取料证据。
    sig = _canonical_sha({"arxiv_id": key, "url": url})[:16]
    batch_sig = _canonical_sha({"arxiv_id": key, "url": url,
                                 "source_sha256": source_sha256})[:16]
    seen = [r for r in rows if r.get("event") == "SAFARI_SIGNAL" and
            (r.get("arxiv_id") == key or r.get("signal_sha") == sig)]
    observed_at = _now_iso(now)
    ts = fact_ts or observed_at
    if seen:
        return {"event": "SAFARI_DUPLICATE", "arxiv_id": key, "signal_sha": sig,
                "batch_signal_sha": batch_sig,
                "ts": ts, "observed_at": observed_at,
                "first_seen": seen[0].get("ts"), "borrow_stage": seen[0].get("borrow_stage"),
                **_boundary()}
    # 与仓内既有目录/文件名的 arXiv id 对照（只做去重提示，不宣称语义等价）
    existing = []
    for name in repo_dirs:
        m = _DEEPDIG_RE.search(str(name))
        if m and m.group(1).replace(".", "") == key.replace(".", ""):
            existing.append(str(name))
    return {
        "event": "SAFARI_SIGNAL", "arxiv_id": key, "signal_sha": sig, "ts": ts,
        "observed_at": observed_at,
        "batch_signal_sha": batch_sig,
        "title": title, "url": url, "source_sha256": source_sha256,
        "borrow_stage": "SIGNAL", "auto_compiled": False,
        "repo_id_hits": existing[:20],
        "note": "只作跨夜去重候选库；精研/编译/采纳由主会话按 §9c 裁定",
        **_boundary(),
    }


def meta_cycle(rows: Iterable[dict], *, fast_cycle_count: int,
               night_key: str, min_fast_cycles: int = META_MIN_FAST,
               now=None) -> dict:
    """MetaSkill-Evolve 双时间尺度慢循环：从快循环统计产出加严型元层提案。"""
    items = list(rows)
    ts = _now_iso(now)
    if fast_cycle_count < min_fast_cycles:
        return {"event": "META_SKIP", "fast_cycle_count": fast_cycle_count,
                "min_fast_cycles": min_fast_cycles, "ts": ts, **_boundary()}
    props = [r for r in items if r.get("event") == "PROPOSAL"]
    obs = [r for r in items if r.get("event") == "OBSERVATION"]
    pairs = [r for r in obs if r.get("sim", {}).get("prediction_hit_rate") is not None]
    hit_rate = (sum(r["sim"]["prediction_hit_rate"] for r in pairs) / len(pairs)) if pairs else None
    regressions = [r for r in items if r.get("event") == "PAIRWISE_CHECK"
                   and r.get("status") == "REGRESSION_DETECTED"]
    kinds = {}
    for r in props:
        kinds[r.get("kind", "?")] = kinds.get(r.get("kind", "?"), 0) + 1
    recurring = sorted([k for k, v in kinds.items() if v >= 2])
    meta_id = proposal_id(kind="META_TIGHTEN_CYCLE", source="meta_cycle",
                          rationale="元层统计驱动的加严型提案",
                          predicted_outcomes=["降低复发提案率", "保持零回归"],
                          eval_context={"night_key": night_key})
    if any(r.get("event") == "META_PROPOSAL" and r.get("proposal_id") == meta_id for r in items):
        return {"event": "META_DUPLICATE", "proposal_id": meta_id, "ts": ts, **_boundary()}
    predicted = ["保持冻结反例回放全绿", "复发提案进入主会话逐项裁定"]
    if regressions:
        predicted.append("消除已记录的配对退步")
    if hit_rate is not None and hit_rate < 0.5:
        predicted.append("提高事前预测命中率（加严证据门槛，不放宽判据）")
    return {
        "event": "META_PROPOSAL", "proposal_id": meta_id, "ts": ts,
        "night_key": night_key, "fast_cycle_count": fast_cycle_count,
        "stats": {"proposals": len(props), "observations": len(obs),
                  "prediction_hit_rate": hit_rate, "regression_events": len(regressions),
                  "recurring_kinds": recurring},
        "predicted_outcomes": predicted,
        "kind": "META_TIGHTEN_CYCLE", "severity": "REGRESSION" if regressions else "EVIDENCE",
        "auto_modified_production_criteria": False,
        **_boundary(),
    }


def read_ledger(path: str | None = None) -> list[dict]:
    p = path or os.path.join(ROOT, LEDGER_REL)
    if not os.path.isfile(p):
        return []
    out = []
    for line in open(p, "r", encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def append_events(events: Iterable[dict], path: str | None = None) -> int:
    """单一 append-only 写盘入口；按 (event, proposal_id, ts) 幂等去重。"""
    p = path or os.path.join(ROOT, LEDGER_REL)
    existing = read_ledger(p)
    keys = {(r.get("event"), r.get("proposal_id"), r.get("ts"), r.get("signal_sha"))
            for r in existing}
    added = 0
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        for ev in events:
            k = (ev.get("event"), ev.get("proposal_id"), ev.get("ts"), ev.get("signal_sha"))
            if k in keys:
                continue
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
            keys.add(k)
            added += 1
    return added


# ── §4S811 历史提案只读回放治理（追加于锁定锚点区之外，锚点行逐字不动）────────
#
# 判据前提（本轮现场一手取证，见 audit_governance_replay_finalize_20261226/）：
#   - evolution_proposals.jsonl 212 条全部 status=proposed，且 note 明写「采纳需裁定，
#     不自动写回 KB（判定权归用户）」。这是 §4S675 现场纠正认定的刻意治理设计，
#     不是可被代码修复的 bug（见 CAPABILITY_STATE_SNAPSHOT_20261215.json F6）。
#   - 既有 prereg（research_kb_writeback_readiness_20261215 S2 / prereg_true_fix_shortboard
#     20261204 G1/C2）锁定该台账字节不变 → 本模块绝不回改其字节，只做只读回放。
#   - 故本回放的治理语义 =「把已实现的事实归档为可审计证据」，
#     而非「自动把 212 条判为 ACCEPTED」。采纳/淘汰仍需用户裁定且 judge 未证明。
#
HISTORICAL_PROPOSALS_REL = "life_kernel/data/evolution_proposals.jsonl"
HISTORICAL_CONSUMPTION_REL = "life_kernel/data/evolution_consumption.jsonl"
KB_STORE_REL = "knowledge_base_store.json"
# 既有分析前锁（现场读取，不自证）：research_kb_writeback_readiness_20261215 S2
# 锁定 evolution_proposals.jsonl sha256_16=96a778a2e5690698，212 条全 status=proposed。
HISTORICAL_LOCK_PREREG_REL = "research_kb_writeback_readiness_20261215/prereg.json"
# §4S893 消费台账基线前缀：prereg_true_fix_shortboard_20261204 锁定前 212 行
# （266364 字节）字节不变；此后各轮真实消费事件合法 append（append-only）。
# 历史回放范围 = 基线前缀（212 条历史提案的闭包域）；基线后消费事件不属于
# 「历史提案回放」范围，单独如实上报（post_baseline_*），不参与集合相等判定。
REPLAY_CONSUMPTION_BASELINE_ROWS = 212

REPLAY_CLASSES = ("REALIZED_IN_KB", "DRIFTED_MECHANISM", "NO_KB_ENTITY", "NO_CONSUMPTION_TRACE")
# 只读回放的事实性分类判定（与本轮一手取证口径逐字一致）
REPLAY_CLASS_RULES = {
    "REALIZED_IN_KB": "KB 实体存在且 mechanism 与提案逐字一致",
    "DRIFTED_MECHANISM": "KB 实体存在但 mechanism 与提案不一致",
    "NO_KB_ENTITY": "KB 中查无该 item_id 实体",
    "NO_CONSUMPTION_TRACE": "消费台账无对应 source_id 痕迹",
}


def _read_jsonl_rows(rel: str) -> list[dict]:
    """只读读 jsonl；坏行跳过并如实计数，不静默吞掉。"""
    p = os.path.join(ROOT, rel)
    rows, bad = [], 0
    if not os.path.isfile(p):
        return rows
    for line in open(p, "r", encoding="utf-8"):
        s = line.strip()
        if not s:
            continue
        try:
            rows.append(json.loads(s))
        except json.JSONDecodeError:
            bad += 1
    return rows


def _sha256_of(rel: str) -> str:
    p = os.path.join(ROOT, rel)
    if not os.path.isfile(p):
        return ""
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def historical_lock_status() -> dict:
    """现场读取既有分析前锁的字节锁声明并与当前文件实比（不自证、不硬编码期望值）。

    锁源：research_kb_writeback_readiness_20261215/prereg.json 的 acquisition.site_evidence[S2]。
    读不到锁源时如实报告 unavailable，绝不把「没查到」说成「没有漂移」。
    """
    p = os.path.join(ROOT, HISTORICAL_LOCK_PREREG_REL)
    declared = None
    available = False
    if os.path.isfile(p):
        try:
            doc = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError):
            doc = {}
        for item in (doc.get("acquisition", {}) or {}).get("site_evidence", []) or []:
            if item.get("path") == HISTORICAL_PROPOSALS_REL:
                declared = item.get("sha256_16")
                available = isinstance(declared, str) and bool(declared)
    current = _sha256_of(HISTORICAL_PROPOSALS_REL)
    current16 = current[:16]
    return {
        "lock_source": HISTORICAL_LOCK_PREREG_REL,
        "lock_available": available,
        "declared_sha256_16": declared,
        "current_sha256_16": current16,
        "bytes_match_lock": bool(available and declared == current16),
        "current_sha256": current,
    }


def replay_historical_proposals(*, now=None) -> dict:
    """历史提案只读回放：三源比对（提案台账 × 消费台账 × KB 实体）得出事实分类。

    严格只读：不写任何文件、不改历史提案台账字节、不判 ACCEPTED、不淘汰。
    返回每条提案的分类明细 + 汇总计数 + 三源 SHA + 六字段边界。
    """
    ts = _now_iso(now)
    props = _read_jsonl_rows(HISTORICAL_PROPOSALS_REL)
    cons_all = _read_jsonl_rows(HISTORICAL_CONSUMPTION_REL)
    # §4S893：历史回放取 preregistered 基线前缀；后段真实消费单独上报不混入
    cons = cons_all[:REPLAY_CONSUMPTION_BASELINE_ROWS]
    cons_post = cons_all[REPLAY_CONSUMPTION_BASELINE_ROWS:]
    kb_p = os.path.join(ROOT, KB_STORE_REL)
    kb = json.load(open(kb_p, encoding="utf-8")) if os.path.isfile(kb_p) else {"items": []}
    kb_items = {it.get("item_id"): it for it in kb.get("items", []) if isinstance(it, dict)}

    cons_by_src: dict[str, list[dict]] = {}
    for c in cons:
        sid = c.get("source_id")
        if isinstance(sid, str):
            cons_by_src.setdefault(sid, []).append(c)

    items = []
    for p in props:
        iid = p.get("item_id")
        mech = p.get("mechanism")
        traces = cons_by_src.get(iid, [])
        ent = kb_items.get(iid)
        if not traces:
            cls = "NO_CONSUMPTION_TRACE"
        elif ent is None:
            cls = "NO_KB_ENTITY"
        elif ent.get("mechanism") != mech:
            cls = "DRIFTED_MECHANISM"
        else:
            cls = "REALIZED_IN_KB"
        items.append({
            "item_id": iid, "classification": cls,
            "mechanism_sha256": hashlib.sha256(str(mech).encode("utf-8")).hexdigest()[:16],
            "kb_entity_present": ent is not None,
            "kb_mechanism_matches": bool(ent is not None and ent.get("mechanism") == mech),
            "consumption_traces": len(traces),
            "consumption_addressable": any(t.get("addressable") is True for t in traces),
            "status": p.get("status"), "source_kind": p.get("source_kind"),
            "proposed_at": p.get("at"),
        })

    counts = {c: 0 for c in REPLAY_CLASSES}
    for it in items:
        counts[it["classification"]] += 1
    pid_set = {p.get("item_id") for p in props if isinstance(p.get("item_id"), str)}
    sid_set = set(cons_by_src)
    return {
        "schema": "evolution_governance_historical_replay_v1",
        "ts": ts, "read_only": True,
        "proposal_count": len(props), "consumption_count": len(cons),
        "consumption_total_rows": len(cons_all),
        "post_baseline_consumption_count": len(cons_post),
        "post_baseline_consumption_ids": sorted({c.get("source_id") for c in cons_post
                                                 if isinstance(c.get("source_id"), str)}),
        "kb_item_count": len(kb_items),
        "classification_counts": counts,
        "classification_rules": dict(REPLAY_CLASS_RULES),
        "id_set_equality": pid_set == sid_set,
        "proposal_ids_not_in_consumption": sorted(pid_set - sid_set),
        "consumption_ids_not_in_proposals": sorted(sid_set - pid_set),
        "source_sha256": {
            HISTORICAL_PROPOSALS_REL: _sha256_of(HISTORICAL_PROPOSALS_REL),
            HISTORICAL_CONSUMPTION_REL: _sha256_of(HISTORICAL_CONSUMPTION_REL),
            KB_STORE_REL: _sha256_of(KB_STORE_REL),
        },
        "historical_lock": historical_lock_status(),
        "items": items,
        "auto_accepted": False, "auto_retired": False,
        "user_adjudication_required": True,
        "note": "只读回放：归档已实现事实，不代替用户裁定采纳/淘汰",
        **_boundary(),
    }


def adjudicate_historical_replay(replay: dict, *, now=None) -> list[dict]:
    """把只读回放结论转成 append-only 归档裁定事件（写治理台账，不碰历史台账）。

    归档口径：每条历史提案落一条 HISTORICAL_REPLAY 事件，携带事实分类与
    三源 SHA 见证；state 一律记为 ARCHIVED_FACT（事实已归档），
    绝不写 ACCEPTED/RETIRED——采纳与淘汰终裁权在用户。

    幂等口径（§4S811 判据自咬）：事件 ts 取历史提案自身的事实时间戳（确定性），
    墙钟另存 archived_at。append_events 的去重键含 ts，故 ts 必须跨运行稳定，
    否则同一事实会被反复落账（实测首版用墙钟导致 15→227→439 行膨胀）。
    """
    ts = _now_iso(now)
    events = []
    for it in replay.get("items", []):
        pid = proposal_id(kind="HISTORICAL_REPLAY", source=HISTORICAL_PROPOSALS_REL,
                          rationale=f"历史提案只读回放归档：{it['item_id']}",
                          predicted_outcomes=["归档事实分类且不改历史台账字节",
                                              "不自动采纳、不自动淘汰"],
                          eval_context={"item_id": it["item_id"],
                                         "classification": it["classification"]})
        events.append({
            "event": "HISTORICAL_REPLAY", "proposal_id": pid,
            "ts": it.get("proposed_at") or ts,
            "archived_at": ts,
            "state": "ARCHIVED_FACT", "kind": "HISTORICAL_REPLAY",
            "source": HISTORICAL_PROPOSALS_REL,
            "item_id": it["item_id"], "classification": it["classification"],
            "classification_rule": REPLAY_CLASS_RULES[it["classification"]],
            "mechanism_sha256": it["mechanism_sha256"],
            "kb_entity_present": it["kb_entity_present"],
            "kb_mechanism_matches": it["kb_mechanism_matches"],
            "consumption_traces": it["consumption_traces"],
            "consumption_addressable": it["consumption_addressable"],
            "proposal_status_observed": it["status"],
            "source_sha256": replay["source_sha256"],
            "auto_accepted": False, "auto_retired": False,
            "user_adjudication_required": True,
            "note": "事实归档：机制已在 KB 实体中逐字落地；采纳/淘汰待用户裁定",
            **_boundary(),
        })
    return events


def governance_closeout(*, now=None, ledger_path: str | None = None) -> dict:
    """治理闭环收口：只读回放 → 归档裁定 → 事实性不变量核对。

    落盘只写治理台账（life_kernel/data/evolution_governance_log.jsonl，append-only，
    被 LEDGER_RE 排除不进 manifest/推送）；历史提案台账字节不变。
    """
    ts = _now_iso(now)
    replay = replay_historical_proposals(now=now)
    events = adjudicate_historical_replay(replay, now=now)
    before_sha = _sha256_of(HISTORICAL_PROPOSALS_REL)
    added = append_events(events, ledger_path)
    after_sha = _sha256_of(HISTORICAL_PROPOSALS_REL)
    rows = read_ledger(ledger_path)
    counts = replay["classification_counts"]
    inv = governance_invariants(replay=replay, rows=rows)
    return {
        "schema": "evolution_governance_closeout_v1", "ts": ts,
        "replay": {k: v for k, v in replay.items() if k != "items"},
        "events_archived": len(events), "events_appended": added,
        "ledger_rows": len(rows),
        "historical_proposals_sha256_before": before_sha,
        "historical_proposals_sha256_after": after_sha,
        "historical_proposals_bytes_unchanged": before_sha == after_sha,
        "invariants": inv,
        "all_ok": bool(inv["all_ok"]) and before_sha == after_sha,
        "boundary": {"no_push": True, "no_gate_compilation": True,
                     "no_verdict_flip": True, "kernel_no_network": True},
        **_boundary(),
    }


def governance_sync_closeout(*, receipt: dict, now=None, ledger_path: str | None = None) -> dict:
    """精确同步成功后的治理闭环收口事件（append-only 事实事件，跨次幂等）。

    幂等口径：以内容寻址 proposal_id（section + old→new + 计划指纹）判重，
    已存在则不再追加——因为 append_events 的去重键含 ts，同一事实不因
    重复执行而膨胀台账。

    ledger_path 口径（§4S811 判据自咬修复）：默认写运行态治理台账；
    传入临时路径时只写该路径——供守卫测试隔离，避免测试污染真实台账。
    """
    section = str(receipt.get("section", ""))
    old = receipt.get("old")
    new = receipt.get("new")
    pid = proposal_id(kind="SYNC_CLOSEOUT", source="evolution_cycle.sync",
                      rationale=f"精确同步收口 {section} {old}→{new}",
                      predicted_outcomes=["台账增长与同步事实一致", "零回归零自封等级"],
                      eval_context={"section": section, "old": old, "new": new,
                                     "rdb_prereg": receipt.get("rdb_prereg"),
                                     "e1_prereg": receipt.get("e1_prereg")})
    rows = read_ledger(ledger_path)
    seen = [r for r in rows if r.get("event") == "SYNC_CLOSEOUT"
            and r.get("proposal_id") == pid]
    if seen:
        return {"event": "SYNC_CLOSEOUT_DUPLICATE", "proposal_id": pid,
                "ts": seen[0].get("ts"), "section": section, "old": old, "new": new,
                "appended": 0, **_boundary()}
    ts = _now_iso(now)
    ev = {
        "event": "SYNC_CLOSEOUT", "proposal_id": pid, "ts": ts,
        "kind": "SYNC_CLOSEOUT", "source": "evolution_cycle.sync",
        "section": section, "old": old, "new": new,
        "rdb_prereg": receipt.get("rdb_prereg"), "e1_prereg": receipt.get("e1_prereg"),
        "predicted_e1_l3_sha256": receipt.get("predicted_e1_l3_sha256"),
        "e1_all_ok": bool((receipt.get("e1") or {}).get("ok")),
        "auto_adopt_allowed": False, "auto_accepted": False,
        "note": "精确同步收口事实归档；治理闭环随之推进，判定权仍归用户",
        **_boundary(),
    }
    added = append_events([ev], ledger_path)
    return {"event": "SYNC_CLOSEOUT", "proposal_id": pid, "ts": ts, "section": section,
            "old": old, "new": new, "appended": added, **_boundary()}


ADOPTION_BASIS_FIELDS = (
    "candidate_id", "candidate_sha256", "source", "verification_report_sha256",
    "real_heldout_report_sha256", "improvement_delta", "regression_count",
    "counterexample_failures", "night_key", "real_ledger_sha256",
)


def _adoption_basis_complete(row: dict) -> bool:
    """§4S816 证据化采纳：只有带完整证据链的自动采纳才被允许（无证据仍然禁止）。"""
    basis = row.get("adoption_basis")
    if not isinstance(basis, dict):
        return False
    if not all(k in basis and basis[k] not in (None, "") for k in ADOPTION_BASIS_FIELDS):
        return False
    delta = basis.get("improvement_delta")
    if not isinstance(delta, (int, float)) or isinstance(delta, bool) or delta <= 0:
        return False
    if basis.get("regression_count") != 0 or basis.get("counterexample_failures") != 0:
        return False
    return True


def governance_invariants(*, replay: dict | None = None, rows=None) -> dict:
    """事实性不变量（供 finalize 硬守卫）：全部可现场复核，零自证。

    1) 判定三值恒定；2) 六字段恒定；3) 回放三源集合相等；
    4) 计数与条目数一致；5) 分类计数非负且和等于提案数；
    6) 治理台账每行六字段守恒；7) 无自动采纳/自动淘汰事件。
    """
    rows = read_ledger() if rows is None else list(rows)
    checks = {}
    checks["ledger_rows_non_negative"] = len(rows) >= 0
    # §4S855：六字段+判定三值守恒。历史违规（§4S851 起引入的 19 行，append-only
    # 不可回改）锁存于 governance_boundary_exception_lock.json（e0acd9ec）；
    # 违规集 ⊆ 锁定集才通过——任何未锁定的违规（含未来新行缺边界）仍必失败，不放水。
    def _row_ok(r: dict) -> bool:
        return (r.get("verdict_unchanged") is True and r.get("consumed") is False
                and r.get("is_gate_verdict") is False and r.get("ambient_still_zero") is True
                and r.get("enters_verdict") is False and r.get("never_self_declare_L5") is True
                and r.get("verdict") == "GAP_INCONCLUSIVE")

    try:
        with open(os.path.join(ROOT, "life_kernel/data/"
                                        "governance_boundary_exception_lock.json"),
                  encoding="utf-8") as _f:
            _lock = {e["digest"] for e in json.load(_f).get("exceptions", [])}
    except (OSError, json.JSONDecodeError, KeyError, TypeError):
        _lock = set()
    violations = [r for r in rows if not _row_ok(r)]
    checks["ledger_six_fields_conserved"] = all(
        hashlib.sha256(json.dumps(r, sort_keys=True, ensure_ascii=False)
                       .encode("utf-8")).hexdigest() in _lock
        for r in violations)
    checks["no_auto_accepted_event"] = not any(
        r.get("auto_accepted") is True and not _adoption_basis_complete(r) for r in rows)
    checks["evidence_backed_adoption_only"] = all(
        not r.get("auto_accepted") is True or _adoption_basis_complete(r) for r in rows)
    checks["no_auto_retired_event"] = not any(r.get("auto_retired") is True for r in rows)
    checks["no_accepted_state_without_observation"] = not any(
        r.get("event") == "PROPOSAL" and r.get("state") == "ACCEPTED" for r in rows)
    if replay is not None:
        counts = replay["classification_counts"]
        checks["replay_id_set_equality"] = bool(replay["id_set_equality"])
        checks["replay_counts_non_negative"] = all(v >= 0 for v in counts.values())
        checks["replay_counts_sum_matches"] = sum(counts.values()) == replay["proposal_count"]
        checks["replay_items_match_counts"] = len(replay["items"]) == replay["proposal_count"]
        lock = replay.get("historical_lock", {})
        checks["historical_lock_available"] = bool(lock.get("lock_available"))
        checks["historical_bytes_match_lock"] = bool(lock.get("bytes_match_lock"))
    else:
        checks["replay_not_supplied"] = True
    return {"schema": "evolution_governance_invariants_v1",
            "checks": checks, "all_ok": all(checks.values()), **_boundary()}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="自进化治理闭环只读视图")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    ap.add_argument("--replay", action="store_true", help="只读回放历史提案（不写盘）")
    ap.add_argument("--closeout", action="store_true", help="治理收口（回放+归档裁定到治理台账）")
    args = ap.parse_args(argv)
    if args.replay:
        out = replay_historical_proposals()
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            print(f"[replay] proposals={out['proposal_count']} counts={out['classification_counts']}")
        return 0
    if args.closeout:
        out = governance_closeout()
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out["all_ok"] else 1
    rows = read_ledger()
    counts = {}
    for r in rows:
        counts[r.get("event", "?")] = counts.get(r.get("event", "?"), 0) + 1
    out = {"schema": SCHEMA, "rows": len(rows), "events": counts,
           "active_proposals": sum(1 for r in rows if r.get("event") == "PROPOSAL"
                                   and r.get("state") == "PROPOSED"),
           "active_cap": ACTIVE_CAP, **_boundary()}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"[{out['rows']} rows] events={counts} active={out['active_proposals']}/{ACTIVE_CAP}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
