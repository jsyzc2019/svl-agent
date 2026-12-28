#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S834 大任务承接 12 项能力的**唯一结构化事件写入口**（P1）。

设计纪律：
  - 事件台账 `life_kernel/data/agent_handover_events.jsonl` 命中 LEDGER_RE，
    不进 RELEASE_MANIFEST、不进增量推送，与 runner 台账同惯例；
  - append-only：写入前校验历史行合法且六字段守恒，按 dedup_key 严格去重；
  - 只接受结构化 payload，拒绝自由文本冒充事实；门函数对缺字段 fail-closed；
  - 不联网、不 spawn、不 import life_kernel、不进 verdict、不 consumed、
    不自动采纳、不改判定三值与六字段；终裁权在用户。

事件名与 `tools/agent_handover_gates._MECHANISM_SIGNALS` 对齐，
使 `posture()` 与 12 行看板读取同一批真实事件，不产生第二真相源。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import agent_handover_gates as G  # noqa: E402

SCHEMA = "agent-handover-event/v1"
DEFAULT_EVENTS_REL = "life_kernel/data/agent_handover_events.jsonl"

# 事件名 → (tip, 建议门函数)。门函数由看板按事件实际调用，此处仅作白名单与归属校验。
EVENT_SPECS = {
    "M1_VERIFICATION_READINESS": (1, "assess_verification_readiness"),
    "M2_CLASS_FIX": (2, "evaluate_class_fix"),
    "M3_OUTCOME_CONTRACT": (3, "outcome_contract"),
    "M3_GOAL_MEASUREMENT": (3, "goal_met"),
    "M4_CLARIFICATION": (4, "clarification_gate"),
    "M4_DEVIATION": (4, "deviation_ledger"),
    "M5_REFUTATION": (5, "adversarial_verify"),
    "M6_FINISH_GATE": (6, "finish_gate"),
    "M7_CORRECTION": (7, "correction_to_rule"),
    "M7_MEMORY_BUDGET": (7, "memory_budget_status"),
    "M8_PERMISSION_DECISION": (8, "evaluate_permission"),
    "M8_POLICY_HYGIENE": (8, "policy_hygiene"),
    "M9_HANDOFF_PACKET": (9, "handoff_packet"),
    "M9_PARALLEL_SESSIONS": (9, "parallel_session_conflicts"),
    "M10_SCHEDULED_RUN": (10, "scheduler_evidence_only"),
    "M10_MAINTENANCE_RESULT": (10, "evaluate_maintenance_result"),
    "M11_SHIP_PREFLIGHT": (11, "ship_preflight"),
    "M12_REVIEW_TRIAGE": (12, "review_triage"),
}


class CollectorError(ValueError):
    """事件结构或台账完整性不满足硬约束。"""


def _sha256_raw(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def default_events_path(root: Path | None = None) -> Path:
    return (Path(root) if root else ROOT) / DEFAULT_EVENTS_REL


def validate_event(ev: dict) -> dict:
    """严格校验单条事件；任何字段缺失/越界/六字段破坏即拒。"""
    if not isinstance(ev, dict):
        raise CollectorError("event must be dict")
    if ev.get("schema") != SCHEMA:
        raise CollectorError("schema mismatch")
    name = str(ev.get("event") or "")
    if name not in EVENT_SPECS:
        raise CollectorError(f"unknown event: {name}")
    tip, _gate = EVENT_SPECS[name]
    if ev.get("tip") != tip:
        raise CollectorError(f"tip mismatch for {name}: {ev.get('tip')}")
    if not str(ev.get("ts") or "").strip():
        raise CollectorError("ts required")
    if not str(ev.get("dedup_key") or "").strip():
        raise CollectorError("dedup_key required")
    payload = ev.get("payload")
    if not isinstance(payload, dict) or not payload:
        raise CollectorError("structured non-empty payload required")
    if ev.get("verdict") != "GAP_INCONCLUSIVE":
        raise CollectorError("verdict must stay GAP_INCONCLUSIVE")
    if ev.get("auto_adopt_allowed") is not False or ev.get("auto_accepted") is not False:
        raise CollectorError("auto_adopt_allowed/auto_accepted must be False")
    for k, v in G.EXPECTED_SIX.items():
        if ev.get(k) is not v:
            raise CollectorError(f"six-field violation: {k}")
    out = dict(ev)
    out["payload_sha256"] = _sha256_raw(_canonical(payload).encode("utf-8"))
    return out


def make_event(event: str, payload: dict, *, ts: str | None = None,
               dedup_key: str | None = None) -> dict:
    """构造并通过校验一条事件（不写盘）。"""
    if event not in EVENT_SPECS:
        raise CollectorError(f"unknown event: {event}")
    body = {
        "schema": SCHEMA,
        "event": event,
        "tip": EVENT_SPECS[event][0],
        "gate": EVENT_SPECS[event][1],
        "ts": ts or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dedup_key": "",
        "payload": payload,
        "verdict": "GAP_INCONCLUSIVE",
        "auto_adopt_allowed": False,
        "auto_accepted": False,
    }
    body.update(G.EXPECTED_SIX)
    psha = _sha256_raw(_canonical(payload).encode("utf-8"))
    body["dedup_key"] = str(dedup_key or "") or f"{event}:{psha[:16]}"
    return validate_event(body)


def read_events(path: Path | None = None) -> dict:
    """只读解析事件台账；坏行显式暴露，不静默丢弃（负面断言覆盖律）。"""
    p = Path(path) if path else default_events_path()
    if not p.is_file():
        return {"available": False, "path": str(p), "events": [],
                "invalid_lines": [], "raw_lines": 0}
    events, invalid = [], []
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            ev = validate_event(json.loads(line))
            events.append(ev)
        except (ValueError, CollectorError) as e:
            invalid.append({"line": i, "error": str(e)[:160]})
    return {"available": True, "path": str(p), "events": events,
            "invalid_lines": invalid, "raw_lines": len(lines)}


def _assert_safe_path(p: Path) -> None:
    """硬守卫：事件台账只允许落在 runner 台账目录或测试临时目录，绝不污染 manifest 面。"""
    rp = p.resolve()
    if rp.parent == (ROOT / "life_kernel" / "data").resolve():
        return
    s = str(rp)
    if s.startswith("/tmp/") or "/pytest-of-" in s:
        return
    raise CollectorError(f"refuse to write event ledger outside ledger/temp dir: {rp}")


def append_event(ev: dict, path: Path | None = None) -> dict:
    """append-only 写入：先校验全量历史行与六字段、再按 dedup_key 去重追加。"""
    ev = validate_event(ev)
    p = Path(path) if path else default_events_path()
    _assert_safe_path(p)
    if p.exists():
        existing = read_events(p)
        if existing["invalid_lines"]:
            raise CollectorError(f"existing ledger corrupted: {existing['invalid_lines'][:2]}")
        for old in existing["events"]:
            if old.get("dedup_key") == ev["dedup_key"]:
                return {"status": "DUPLICATE", "path": str(p), "dedup_key": ev["dedup_key"],
                        "ledger_lines": existing["raw_lines"], "auto_adopt_allowed": False}
        for old in existing["events"]:
            if old.get("payload_sha256") == ev["payload_sha256"] and old.get("event") == ev["event"]:
                return {"status": "DUPLICATE", "path": str(p), "dedup_key": ev["dedup_key"],
                        "reason": "SAME_EVENT_SAME_PAYLOAD",
                        "ledger_lines": existing["raw_lines"], "auto_adopt_allowed": False}
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(ev, ensure_ascii=False, sort_keys=True) + "\n"
    with p.open("a", encoding="utf-8") as fh:
        fh.write(line)
    return {"status": "APPENDED", "path": str(p), "dedup_key": ev["dedup_key"],
            "event": ev["event"], "tip": ev["tip"], "payload_sha256": ev["payload_sha256"],
            "auto_adopt_allowed": False}


def emit(event: str, payload: dict, *, path: Path | None = None,
         ts: str | None = None, dedup_key: str | None = None) -> dict:
    """构造 + 校验 + 追加一条事件（唯一推荐写入口）。"""
    ev = make_event(event, payload, ts=ts, dedup_key=dedup_key)
    if not ev["dedup_key"]:
        ev["dedup_key"] = f"{event}:{ev['payload_sha256'][:16]}"
        ev = validate_event(ev)
    return append_event(ev, path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="12 项能力结构化事件采集器（append-only）")
    ap.add_argument("--event", required=True, choices=sorted(EVENT_SPECS))
    ap.add_argument("--payload-file", required=True, help="结构化 JSON 文件路径（不接受自由文本）")
    ap.add_argument("--events-path", default=None, help="事件台账路径（默认 life_kernel/data/agent_handover_events.jsonl）")
    ap.add_argument("--dry-run", action="store_true", help="只校验并预览，不写盘")
    args = ap.parse_args(argv)
    payload = json.loads(Path(args.payload_file).read_text(encoding="utf-8"))
    ev = make_event(args.event, payload)
    ev["dedup_key"] = ev["dedup_key"] or f"{args.event}:{ev['payload_sha256'][:16]}"
    ev = validate_event(ev)
    if args.dry_run:
        print(json.dumps({"status": "DRY_RUN_VALIDATED", "event": ev["event"],
                          "tip": ev["tip"], "payload_sha256": ev["payload_sha256"]},
                         ensure_ascii=False))
        return 0
    res = append_event(ev, Path(args.events_path) if args.events_path else None)
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
