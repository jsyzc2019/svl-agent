#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S816 分析前锁锚点生成：逐字节唯一命中（count==1），零豁免。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
A = ROOT / "audit_self_evolution_refactor_20261227"

CANDIDATES = [
    ("SEV-01", "tools/evolution_governance.py",
     'checks["no_auto_accepted_event"] = not any(r.get("auto_accepted") is True for r in rows)'),
    ("SEV-02", "tools/evolution_governance.py",
     'def propose(rows: Iterable[dict], *, kind: str, source: str, rationale: str,'),
    ("SEV-03", "tools/evolution_governance.py",
     'def observe(rows: Iterable[dict], pid: str, *, observed_fixed: list[str],'),
    ("SEV-04", "tools/evolution_governance.py",
     'def meta_cycle(rows: Iterable[dict], *, fast_cycle_count: int,'),
    ("SEV-05", "tools/evolution_governance.py",
     'def append_events(events: Iterable[dict], path: str | None = None) -> int:'),
    ("SEV-06", "tools/evolution_governance.py",
     'def pairwise_regression(before: dict | None, after: dict,'),
    ("SEV-07", "tools/heartbeat_evolution.py",
     'def criterion_improve_once(now_iso: str, night_key: str, *, dry_run: bool = False,'),
    ("SEV-08", "tools/heartbeat_evolution.py",
     'def run_beat_evolution(now=None, *, dry_run: bool = False, force: bool = False,'),
    ("SEV-09", "tools/heartbeat_evolution.py",
     'def select_action(records: list, night_key: str, *, force: bool = False) -> dict:'),
    ("SEV-10", "tools/heartbeat_evolution.py",
     'def night_slot(now=None) -> dict:'),
    ("SEV-11", "tools/heartbeat_evolution.py", "DAILY_QUOTA = 2"),
    ("SEV-12", "tools/heartbeat_evolution.py", "NIGHT_START_HOUR = 22  # Asia/Shanghai"),
    ("SEV-13", "tools/evolution_cycle.py", "def heuristic_infra_posture() -> dict:"),
    ("SEV-14", "tools/evolution_cycle.py", "def accept(pytest_log: Path | None = None) -> dict:"),
    ("SEV-15", "tools/meta_improver_pair.py", 'SCORING_FIELDS = ("recurring_proposal_will_repeat",'),
    ("SEV-16", "tools/meta_improver_pair.py",
     'IMPROVER_V1_SHA256 = hashlib.sha256(V1_RULE_TEXT.encode("utf-8")).hexdigest()'),
    ("SEV-17", "tools/meta_improver_pair.py", "def verify_real_pair_control(control: dict | None) -> bool:"),
    ("SEV-18", "tools/heuristic_infra_evolution.py",
     'def rsi_meta_contract(meta_state: dict, *, ablation: str = "full") -> dict:'),
    ("SEV-19", "AGENTS.md", "## 7. 自进化优先原则（用户裁定 2026-12-27 01:06 GMT+8）"),
    ("SEV-20", "AGENTS.md", "- 指令: must:fix_capability_blockers_but_never_self_release_redlines"),
    ("SEV-21", "OPERATING_AUTHORITY.md",
     "## 6. 自进化优先原则的效力边界（用户裁定 2026-12-27 01:06 GMT+8 增补）"),
    ("SEV-22", "AGENT_CONVENTIONS.md", "### §9k 真实驱动判据（§4S815 补则，承接 §9j）"),
    ("SEV-23", "WORK_ITEMS.md",
     "> 北极星目标（用户 2026-11-22 明确）：**成为强智慧、强能力的自学习 / 自组织 / 自进化 Agent**。"),
    ("SEV-24", "audit_meta_level_gain_real_drive_20261227/prereg.json",
     '"strict_criteria_exact_zero_tolerance"'),
]


def main() -> int:
    anchors = []
    for aid, rel, text in CANDIDATES:
        content = (ROOT / rel).read_text(encoding="utf-8")
        count = content.count(text)
        if count != 1:
            raise SystemExit(f"ANCHOR_NOT_UNIQUE {aid} count={count} text={text!r}")
        anchors.append({"id": aid, "file": rel, "text": text})
    p = A / "anchors.json"
    p.write_text(json.dumps({
        "schema": "verbatim_anchor_ledger_v1", "count": len(anchors),
        "all_passed": True, "anchors": anchors}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    scope = {
        "schema": "anchor_scope_v1",
        "current_source_ids": [a["id"] for a in anchors],
        "defect_evidence_locked_ids": [],
        "baseline_value_locked_ids": [],
        "note": "分析前锁：全部锚点逐字节唯一命中（count==1），零豁免；合法演进后涉改行按分级退役机制移入 defect_evidence_locked_ids",
    }
    (A / "anchor_scope.json").write_text(
        json.dumps(scope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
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
    print(json.dumps({"anchors": len(anchors), "prereg_sha8": v["prereg_sha8"],
                      "anchors_sha8": v["anchors_sha8"], "all_ok": v["all_ok"],
                      "bad": v["bad_anchors"]}, ensure_ascii=False, indent=2))
    return 0 if v["all_ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
