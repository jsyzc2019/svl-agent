#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S815 分析前锁锚点生成：逐字节唯一命中（count==1），零豁免。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
A = ROOT / "audit_meta_level_gain_real_drive_20261227"

CANDIDATES = [
    ("RD-01", "tools/heuristic_infra_evolution.py",
     'def rsi_meta_contract(meta_state: dict, *, ablation: str = "full") -> dict:'),
    ("RD-02", "tools/heuristic_infra_evolution.py",
     'meta_gain = int(meta_state.get("meta_level_gain", 0))'),
    ("RD-03", "tools/heuristic_infra_evolution.py",
     'm1 = ("PASS" if (same_start and matched_budget and meta_gain > 0)'),
    ("RD-04", "tools/heuristic_infra_evolution.py",
     '"meta_same_start": True, "meta_matched_budget": True, "meta_level_gain": 1,'),
    ("RD-05", "tools/heartbeat_evolution.py",
     '"meta_level_gain": int(clean),'),
    ("RD-06", "tools/heartbeat_evolution.py",
     '"meta_same_start": True,'),
    ("RD-07", "tools/heartbeat_evolution.py",
     '"meta_matched_budget": True,'),
    ("RD-08", "tools/heartbeat_evolution.py",
     '"feedback_origin": "real_night",'),
    ("RD-09", "tools/heartbeat_evolution.py",
     'hl = H.run_cycle('),
    ("RD-10", "tools/heartbeat_evolution.py",
     'events.extend(hl["governance_events"])'),
    ("RD-11", "tools/evolution_cycle.py",
     'def heuristic_infra_posture() -> dict:'),
    ("RD-12", "tools/evolution_governance.py",
     'def append_events(events: Iterable[dict], path: str | None = None) -> int:'),
    ("RD-13", "tools/heuristic_infra_evolution.py",
     'SCHEMA = "heuristic-infra-rsi/v1"'),
    ("RD-14", "tools/heuristic_infra_evolution.py",
     'POLICY_SHAS = {k: hashlib.sha256(v.encode("utf-8")).hexdigest() for k, v in POLICY_SOURCE.items()}'),
    ("RD-15", "tools/heuristic_infra_evolution.py",
     'def bottom_line_digest(bottom_line: dict | None = None) -> str:'),
    ("RD-16", "tools/heuristic_infra_evolution.py",
     'def hl_policy_contract(obs: dict, step: int, policy_name: str, *,'),
    ("RD-17", "tools/heuristic_infra_evolution.py",
     'def run_cycle(trace: dict, *, ablation: str = "full", meta_state: dict | None = None,'),
    ("RD-18", "tools/heuristic_infra_evolution.py",
     'def preflight_before_action(obs: dict, *, ablation: str = "full") -> dict:'),
    ("RD-19", "tools/heartbeat_evolution.py",
     'CRITERION_IMPROVE = "CRITERION_IMPROVE"'),
    ("RD-20", "tools/heartbeat_evolution.py",
     'def night_slot(now=None) -> dict:'),
    ("RD-21", "tools/heartbeat_evolution.py",
     'clean = bool(replay["all_passed"] and bite_ok and not pairwise["regressions"])'),
    ("RD-22", "tools/heartbeat_evolution.py",
     '"measured_delta": int(clean),'),
    ("RD-23", "tools/heartbeat_evolution.py",
     'def run_beat_evolution(now=None, *, dry_run: bool = False, force: bool = False,'),
    ("RD-24", "META_LEVEL_GAIN_ABLATION_20261226.md",
     '**结论：`M1_NOT_PROVEN` —— 不能真证明。**'),
]


def main() -> int:
    anchors = []
    for aid, rel, text in CANDIDATES:
        content = (ROOT / rel).read_text(encoding="utf-8")
        count = content.count(text)
        if count != 1:
            raise SystemExit(f"ANCHOR_NOT_UNIQUE {aid} count={count} text={text!r}")
        anchors.append({"id": aid, "file": rel, "text": text})
    out = {
        "schema": "verbatim_anchor_ledger_v1",
        "count": len(anchors),
        "all_passed": True,
        "anchors": anchors,
    }
    p = A / "anchors.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    scope = {
        "schema": "anchor_scope_v1",
        "current_source_ids": [a["id"] for a in anchors],
        "defect_evidence_locked_ids": [],
        "baseline_value_locked_ids": [],
        "note": "分析前锁：全部锚点逐字节唯一命中（count==1），零豁免；合法演进后涉改行按分级退役机制移入 defect_evidence_locked_ids",
    }
    (A / "anchor_scope.json").write_text(
        json.dumps(scope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # 回填 prereg 的锚点文件哈希元数据（判据正文一字不改）
    pre_p = A / "prereg.json"
    pre = json.loads(pre_p.read_text(encoding="utf-8"))
    pre["anchors_sha8"] = hashlib.sha256(p.read_bytes()).hexdigest()[:8]
    pre_p.write_text(json.dumps(pre, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for f in sorted(A.glob("*.json")):
        (A / (f.name + ".sha256")).write_text(
            hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n", encoding="utf-8")
    for f in sorted(A.glob("*.py")):
        (A / (f.name + ".sha256")).write_text(
            hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n", encoding="utf-8")
    from tools import evolution_cycle as E
    v = E.verify_audit(A)
    print(json.dumps({"anchors": len(anchors), "verify_audit": v}, ensure_ascii=False, indent=2))
    return 0 if v["all_ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
