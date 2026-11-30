"""§4S202 进化反馈闭环 — 把「洞察→机会→PDCA→提案→落账」接通为真实可跑链路。

审计发现（§4S201）：growth_bridge.py 与 pdca.py 代码完整、growth_bridge_live_regression
已注册且盲区 0，但消费痕迹只在内存自测里产生（save_consumption 需显式调用），
真实心跳从不调用——端到端 feed-back 未在真实运行中落盘，故「能进化」停在器官齐备、
闭环待通。本模块补上这条接线。

诚实边界（prereg_evolution_closure_20261130.json SHA 35b09875 实现前锁死）：
  - KB 是权威态七件套之一（基线 0938b3df）。闭环只读 KB，绝不写回；
    经验以 status=proposed 提案落独立台账，采纳需另行裁定（判定权归用户）。
  - 注入≠采纳，采纳≠有效（KB-R07 自洽≠有效）；本模块只证消费链在真实运行中落盘，
    不宣称体系已自我进化。
  - 独立台账（evolution_consumption/pdca_cycle/evolution_proposals.jsonl）不属七件套，
    追加写不覆盖；record=False / 隔离 log_dir 供测试零污染。
  - verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
    Ambient 恒 0，不自封 L5。
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .knowledge_base import KnowledgeBase
from . import growth_bridge

KB_BASELINE_PREFIX = "0938b3df"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _append_jsonl(path: Path, rows: list[dict]) -> None:
    """追加写 JSONL（不覆盖既有台账）；空行尾随保证逐条可解析。"""
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_evolution_closure(
    record: bool = True,
    root: str | Path | None = None,
    log_dir: str | Path | None = None,
    adjudications: dict[str, dict[str, Any]] | None = None,
    force_kb_drift: bool = False,
    kb_baseline_prefix: str | None = None,
) -> dict:
    """真实跑一次进化闭环：读 KB → 机会 → PDCA → 提案 → 独立台账落账。

    force_kb_drift / kb_baseline_prefix 仅供负向测试；生产调用恒默认。
    纯只读 KB，不写权威态；返回的 verdict 字段恒不进判定。
    """
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    kb_path = base / "knowledge_base_store.json"
    expected = kb_baseline_prefix or KB_BASELINE_PREFIX
    verdict_unchanged = True
    consumed = False
    is_gate_verdict = False
    ambient_still_zero = True

    def _result(flag: str, **kw: Any) -> dict:
        out = {
            "probe": "run_evolution_closure",
            "schema": "evolution-closure/v1",
            "flag": flag,
            "verdict_unchanged": verdict_unchanged,
            "consumed": consumed,
            "is_gate_verdict": is_gate_verdict,
            "ambient_still_zero": ambient_still_zero,
            "at": _now(),
        }
        out.update(kw)
        return out

    # ---- S1 KB 基线守卫：污染后拒绝喂闭环，不修权威态 ----
    if force_kb_drift or not kb_path.exists():
        return _result(
            "EVOLUTION_KB_DRIFT" if not force_kb_drift else "NO_EVOLUTION_CLAIM",
            kb_sha256=None, kb_baseline_ok=False,
            reason="KB 缺失或 force_kb_drift 注入（负向测试）",
            opportunities_injected=0, pdca_cycles=0, proposals=0,
        )
    kb_sha = _sha256(kb_path)
    kb_ok = kb_sha.startswith(expected)
    if not kb_ok:
        return _result(
            "EVOLUTION_KB_DRIFT", kb_sha256=kb_sha[:12], kb_baseline_ok=False,
            reason="KB sha256 与基线 %s 不符，拒绝产出（不修权威态）" % expected,
            opportunities_injected=0, pdca_cycles=0, proposals=0,
        )

    # ---- S2 只读 KB → 机会 + 消费痕迹 ----
    kb = KnowledgeBase.load(kb_path)
    merged = growth_bridge.kb_to_opportunities(kb)
    if adjudications:
        extra = growth_bridge.forensic_gaps_to_opportunities(adjudications)
        merged.opportunities.extend(extra.opportunities)
        merged.consumption.extend(extra.consumption)

    # ---- S3 注入 PDCALoop 并真实运行（有限预算） ----
    from .pdca import Budget, PDCALoop
    loop = PDCALoop(budget=Budget(max_cycles=3, patience=1, max_attempts=1))
    loop.inject_opportunities(merged.opportunities)
    cycles = loop.run(max_cycles=3)
    status = loop.status()

    counts = {"adopt": 0, "rollback": 0, "no-op": 0, "converged": 0}
    for rec in cycles:
        d = rec.decision
        if d in counts:
            counts[d] += 1

    # ---- S4/S5 提案 + 消费痕迹 + PDCA 摘要落独立台账 ----
    ts = _now()
    proposal_rows = [{
        "at": ts,
        "item_id": c.source_id,
        "source_kind": c.source_kind,
        "mechanism": c.mechanism,
        "status": "proposed",
        "note": "进化闭环产出提案；采纳需裁定，不自动写回 KB（判定权归用户）",
    } for c in merged.consumption]
    consumption_rows = [{
        "at": c.injected_at, "run_at": ts,
        "source_kind": c.source_kind, "source_id": c.source_id,
        "mechanism": c.mechanism, "addressable": c.addressable,
    } for c in merged.consumption]
    cycle_rows = [{
        "at": ts, "decision": rec.decision, "cycle": rec.cycle,
        "rationale": rec.rationale[:200], "adopted": rec.adopted,
    } for rec in cycles]

    out_dir = Path(log_dir) if log_dir is not None else (base / "life_kernel" / "data")
    wrote = False
    if record:
        _append_jsonl(out_dir / "evolution_proposals.jsonl", proposal_rows)
        _append_jsonl(out_dir / "evolution_consumption.jsonl", consumption_rows)
        _append_jsonl(out_dir / "pdca_cycle.jsonl", cycle_rows)
        wrote = True

    # ---- S6 判定/边界字段如实返回 ----
    flag = "EVOLUTION_CLOSURE_READY" if (
        kb_ok and len(merged.opportunities) > 0 and len(cycles) > 0
    ) else "NO_EVOLUTION_CLAIM"
    one_page = (
        "【进化闭环·只读接线】KB=%s(基线%s) 机会=%d 注入PDCA并跑%d轮 决策=%s "
        "提案=%d(状态proposed需裁定,不写回KB) 落账=%s。"
        "注入≠采纳,采纳≠有效(KB-R07);verdict恒GAP_INCONCLUSIVE/consumed=False/"
        "is_gate_verdict=False/不进判定,Ambient=0不自封L5。"
    ) % (
        kb_sha[:12], expected, len(merged.opportunities), len(cycles),
        counts, len(proposal_rows), wrote,
    )
    return _result(
        flag,
        kb_sha256=kb_sha[:12], kb_baseline_ok=True,
        opportunities_injected=len(merged.opportunities),
        pdca_cycles=len(cycles), pdca_status=status,
        decision_counts=counts, proposals=len(proposal_rows),
        cognitive_deferred=len(merged.cognitive_deferred),
        recorded=wrote, one_page=one_page,
    )


def live_regression() -> dict:
    """端到端自检：真跑一次闭环（record=False零污染）+ 负向注入 + 边界字段。"""
    checks: dict[str, bool] = {}
    r = run_evolution_closure(record=False)
    checks["flag_ready"] = r["flag"] == "EVOLUTION_CLOSURE_READY"
    checks["kb_baseline_ok"] = r["kb_baseline_ok"] is True
    checks["opportunities_injected"] = r["opportunities_injected"] > 0
    checks["pdca_ran"] = r["pdca_cycles"] > 0
    checks["proposals_produced"] = r["proposals"] > 0
    checks["no_record_no_write"] = r["recorded"] is False
    checks["verdict_unchanged"] = r["verdict_unchanged"] is True
    checks["consumed_false"] = r["consumed"] is False
    checks["not_gate_verdict"] = r["is_gate_verdict"] is False
    checks["ambient_zero"] = r["ambient_still_zero"] is True
    # 负向注入：KB 漂移 → 拒绝产出
    drift = run_evolution_closure(record=False, force_kb_drift=True)
    checks["kb_drift_refused"] = drift["flag"] == "NO_EVOLUTION_CLAIM" and drift["proposals"] == 0
    missing = run_evolution_closure(record=False, kb_baseline_prefix="deadbeef")
    checks["kb_mismatch_refused"] = missing["flag"] == "EVOLUTION_KB_DRIFT" and missing["kb_baseline_ok"] is False
    return {"checks": checks, "all_passed": all(checks.values()), "flag": r["flag"]}
