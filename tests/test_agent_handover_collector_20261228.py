# -*- coding: utf-8 -*-
"""§4S834 守卫：P0 真实派生 + P1 结构化事件采集器与 9 项缺输入接线（三态 + 消融）。"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import agent_handover_board as B  # noqa: E402
from tools import agent_handover_collector as C  # noqa: E402

SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


def _six_ok(row: dict) -> bool:
    return row.get("verdict") == "GAP_INCONCLUSIVE" and all(row.get(k) == v for k, v in SIX.items())


def _emit_all(path: Path) -> dict:
    """写入覆盖 9 项缺输入能力的真实结构化事件（PASS 样本）。"""
    C.emit("M2_CLASS_FIX", {
        "request": {"statement": "eliminate crash class", "scope": "class",
                    "required_access": ["crash_reports"]},
        "access": ["crash_reports"],
        "result": {"incidents_total": 10, "incidents_diagnosed": 10, "root_causes": 2,
                   "root_causes_reproduced": 2, "root_causes_fixed": 2, "tests_added": 2},
    }, path=path, dedup_key="k-m2")
    contract = {"objective": "export 20k readings under 100ms", "metric": "latency_ms",
                "target": {"op": "<=", "value": 100}, "baseline": 320,
                "verification": {"command": "python3.11 -m pytest -q"},
                "preserve": ["output_identical"]}
    C.emit("M3_OUTCOME_CONTRACT", contract, path=path, dedup_key="k-m3c")
    C.emit("M3_GOAL_MEASUREMENT", {
        "contract": contract,
        "measurement": {"verification_passed": True, "evidence_command": "python3.11 -m pytest -q",
                        "metric_value": 82, "baseline_value": 320, "preserved_ok": True},
    }, path=path, dedup_key="k-m3m")
    C.emit("M4_CLARIFICATION", {"questions": [
        {"id": "q1", "question": "which scope?", "design_affecting": True,
         "best_guess": "module", "answered": True, "answer": "module"},
    ]}, path=path, dedup_key="k-m4c")
    C.emit("M4_DEVIATION", {"entries": [
        {"what": "used conservative fallback", "why": "permission denied", "safer_choice": True},
    ], "observed_deviations": 1}, path=path, dedup_key="k-m4d")
    C.emit("M5_REFUTATION", {
        "findings": [{"id": "f1", "claim": "crash in parser"}],
        "refutations": [{"finding_id": "f1", "isolated_agent": True,
                         "command_run": "python3.11 -m pytest tests/test_parser.py",
                         "outcome": "SURVIVED"}],
        "claimed_confirmed": ["f1"],
    }, path=path, dedup_key="k-m5")
    C.emit("M7_CORRECTION", {"corrections": [
        {"signature": "anchor_drift", "kind": "instruction", "location_hint": "AGENTS.md"},
        {"signature": "anchor_drift", "kind": "instruction", "location_hint": "AGENTS.md"},
    ]}, path=path, dedup_key="k-m7")
    C.emit("M8_POLICY_HYGIENE", {"defaults_present": True, "scope": "local",
                                 "cloud": False, "soft_deny": [], "permissions_deny": [],
                                 "critical_paths": []}, path=path, dedup_key="k-m8h")
    C.emit("M8_PERMISSION_DECISION", {
        "request": {"action": "edit", "target": "life_kernel/kernel.py", "source": "auto_mode"},
        "policy": {"permissions_deny": [{"action": "edit", "pattern": "life_kernel/*"}]},
    }, path=path, dedup_key="k-m8p")
    C.emit("M10_MAINTENANCE_RESULT",
           {"task": {"required_consecutive_passes": 20, "connectors": ["ci"],
                     "needed_connectors": ["ci"]},
            "result": {"reproduced": True, "fail_before_fix": True,
                       "consecutive_passes_after": 20, "checked": ["flaky_test"]}},
           path=path, dedup_key="k-m10")
    C.emit("M12_REVIEW_TRIAGE", {
        "changes": [{"path": "svagent/auth_gate.py", "kind": "auth",
                     "lines_added": 12, "reversible": False}],
        "self_report": {
            "reported_checks": [{"name": "pytest", "command": "python3.11 -m pytest -q", "ran": True}],
            "actual_commands": ["python3.11 -m pytest -q"],
            "unchecked": ["ui_smoke"], "decisions": ["auto_adopt_allowed=False"],
            "hardest_to_undo": "svagent/auth_gate.py",
            "independent_rerun": {"check": "manifest_verify", "ran": True},
        },
    }, path=path, dedup_key="k-m12")
    C.emit("M6_FINISH_GATE", {
        "state": {"baseline_green": True, "block_count": 0},
        "checks": [{"name": "pytest", "kind": "test", "ok": True},
                   {"name": "status_quick", "kind": "assert", "ok": True}],
    }, path=path, dedup_key="k-m6")
    return C.read_events(path)


def test_01_collector_schema_six_fields_and_dedup(tmp_path):
    p = tmp_path / "agent_handover_events.jsonl"
    r1 = C.emit("M7_MEMORY_BUDGET", {"current_lines": 83, "procedural_lines": 0},
                path=p, dedup_key="k1")
    r2 = C.emit("M7_MEMORY_BUDGET", {"current_lines": 83, "procedural_lines": 0},
                path=p, dedup_key="k1")
    assert r1["status"] == "APPENDED" and r2["status"] == "DUPLICATE"
    assert len(p.read_text(encoding="utf-8").splitlines()) == 1
    ev = C.read_events(p)["events"][0]
    assert ev["schema"] == C.SCHEMA and ev["tip"] == 7 and _six_ok(ev)
    assert ev["auto_adopt_allowed"] is False and ev["auto_accepted"] is False
    assert ev["payload_sha256"] and ev["dedup_key"] == "k1"


def test_02_collector_rejects_bad_events_and_corrupted_ledger(tmp_path):
    p = tmp_path / "agent_handover_events.jsonl"
    for bad in [
        {"schema": "wrong"},
        {**C.make_event("M7_MEMORY_BUDGET", {"a": 1}), "verdict": "L3_CONFIRMED"},
        {**C.make_event("M7_MEMORY_BUDGET", {"a": 1}), "auto_adopt_allowed": True},
        {**C.make_event("M7_MEMORY_BUDGET", {"a": 1}), "consumed": True},
        {**C.make_event("M7_MEMORY_BUDGET", {"a": 1}), "tip": 9},
        {**C.make_event("M7_MEMORY_BUDGET", {"a": 1}), "payload": "free text"},
        {"schema": C.SCHEMA, "event": "UNKNOWN_EVENT", "tip": 1},
    ]:
        try:
            C.validate_event(bad)
            raise AssertionError("should reject: %r" % (bad,))
        except C.CollectorError:
            pass
    p.write_text('{"broken": true}\n', encoding="utf-8")
    assert C.read_events(p)["invalid_lines"]
    try:
        C.emit("M7_MEMORY_BUDGET", {"current_lines": 10}, path=p)
        raise AssertionError("must fail closed on corrupted ledger")
    except C.CollectorError:
        pass
    assert p.read_text(encoding="utf-8").strip() == '{"broken": true}'


def test_03_p0_no_hardcoded_runtime_or_baseline():
    src = (ROOT / "tools/agent_handover_board.py").read_text(encoding="utf-8")
    assert '"runtime_checks": [{"kind": "launch", "ok": True}]' not in src
    assert 'finish_gate({"baseline_green": True, "block_count": 0}' not in src
    assert B.memory_budget_lines(ROOT) == len((ROOT / "AGENTS.md").read_text(encoding="utf-8").splitlines())
    sched = B.scheduler_consecutive_ok(ROOT)
    assert sched["total_rows"] >= 0 and isinstance(sched["by_role"], dict)
    assert isinstance(B.consecutive_block_count(ROOT), int)
    changes = B.classify_incremental_changes(ROOT, ["tools/status.py", "life_kernel/kernel.py"])
    assert {c["path"]: c["reversible"] for c in changes} == {
        "tools/status.py": True, "life_kernel/kernel.py": False}
    assert all(c["line_count_method"] == "full_file_line_count_not_diff" for c in changes)


def test_04_p1_events_drive_all_nine_missing_tips(tmp_path):
    p = tmp_path / "agent_handover_events.jsonl"
    ev_data = _emit_all(p)
    assert len(ev_data["events"]) == 12 and not ev_data["invalid_lines"]
    b = B.build_board(ROOT, events_path=p, tests_green=True, runtime_ok=True,
                      baseline_green=True, block_count=0)
    rows = {r["tip"]: r for r in b["rows"]}
    assert [r["tip"] for r in b["rows"]] == list(range(1, 13))
    for tip in (1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12):
        assert rows[tip]["outcome"] == "PASS", (tip, rows[tip])
    assert rows[9]["outcome"] == "NO_LIVE_INPUT"  # 无 .git，真实不可用
    assert b["event_count"] == 12 and b["event_integrity_ok"] is True
    for r in b["rows"]:
        assert _six_ok(r) and r["auto_adopt_allowed"] is False and r["auto_accepted"] is False
    assert B.compact(b)["event_count"] == 12


def test_05_p1_ablation_without_events_returns_no_live_input(tmp_path):
    p = tmp_path / "there_is_no_ledger.jsonl"
    b = B.build_board(ROOT, events_path=p)
    rows = {r["tip"]: r for r in b["rows"]}
    for tip in (2, 3, 4, 5, 6, 8, 9, 10, 12):
        assert rows[tip]["outcome"] == "NO_LIVE_INPUT", (tip, rows[tip])
        assert rows[tip]["missing_input"]
    assert rows[7]["outcome"] == "PASS"  # P0 真实读 AGENTS.md 行数，不依赖事件
    assert rows[11]["outcome"] in ("PASS", "GAP")  # P0 真实增量集船闸
    assert b["event_count"] == 0


def test_06_p1_violations_fail_closed(tmp_path):
    p = tmp_path / "agent_handover_events.jsonl"
    # M2 未解释个案
    C.emit("M2_CLASS_FIX", {"request": {"scope": "class"}, "access": [],
                            "result": {"incidents_total": 5, "incidents_diagnosed": 3,
                                       "root_causes": 1, "root_causes_fixed": 1, "tests_added": 1}},
           path=p, dedup_key="bad-m2")
    # M3 合同成立但无 measurement → 不得 PASS
    C.emit("M3_OUTCOME_CONTRACT", {"objective": "speedup", "metric": "ms",
                                   "target": {"op": "<=", "value": 100}, "baseline": 200,
                                   "verification": {"command": "pytest -q"}},
           path=p, dedup_key="bad-m3")
    # M5 虚报 confirmed 且无有效证伪尝试
    C.emit("M5_REFUTATION", {"findings": [{"id": "f9", "claim": "x"}],
                             "claimed_confirmed": ["f9"]}, path=p, dedup_key="bad-m5")
    # M12 缺独立复跑
    C.emit("M12_REVIEW_TRIAGE", {
        "changes": [{"path": "a.py", "kind": "other", "reversible": True}],
        "self_report": {"reported_checks": [], "unchecked": [], "decisions": [],
                        "hardest_to_undo": "a.py"},
    }, path=p, dedup_key="bad-m12")
    rows = {r["tip"]: r for r in B.build_board(ROOT, events_path=p)["rows"]}
    assert rows[2]["outcome"] == "GAP"
    assert rows[3]["outcome"] == "GAP" and rows[3]["missing_input"]
    assert rows[5]["outcome"] == "GAP"
    assert rows[12]["outcome"] == "GAP" and "NO_INDEPENDENT_RERUN" in rows[12]["evidence"][-1]


def test_07_collector_purity_ast_and_wiring():
    src = (ROOT / "tools/agent_handover_collector.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
    mods = set()
    for n in imports:
        if isinstance(n, ast.Import):
            mods.update(a.name.split(".")[0] for a in n.names)
        elif n.module:
            mods.add(n.module.split(".")[0])
    assert not (mods & {"socket", "urllib", "requests", "subprocess", "os", "life_kernel"})
    assert '"w"' not in src and "'w'" not in src  # append-only
    for rel, token in [
        ("tools/evolution_cycle.py", "emit_finalize_events"),
        ("tools/unified_scheduler.py", "emit_scheduler_event"),
        ("tools/push_incremental.py", "emit_push_event"),
        ("tools/heartbeat_evolution.py", "emit_heartbeat_budget_event"),
    ]:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert token in text, (rel, token)
    push = (ROOT / "tools/push_incremental.py").read_text(encoding="utf-8")
    assert push.index("emit_push_event") < push.index("DRY_RUN_SAFE")
    assert push.index("if not args.dry_run:") < push.index("emit_push_event")


def test_08_collector_cli_dry_run(tmp_path):
    import subprocess
    payload = tmp_path / "payload.json"
    payload.write_text(json.dumps({"current_lines": 83, "procedural_lines": 0}), encoding="utf-8")
    r = subprocess.run([sys.executable, "tools/agent_handover_collector.py",
                        "--event", "M7_MEMORY_BUDGET", "--payload-file", str(payload),
                        "--events-path", str(tmp_path / "ev.jsonl"), "--dry-run"],
                       cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "DRY_RUN_VALIDATED" in r.stdout
    assert not (tmp_path / "ev.jsonl").exists()


def test_09_event_integrity_fail_closed(tmp_path):
    p = tmp_path / "agent_handover_events.jsonl"
    _emit_all(p)
    with p.open("a", encoding="utf-8") as fh:
        fh.write('{"corrupted_line": 1}\n')
    b = B.build_board(ROOT, events_path=p)
    assert b["event_integrity_ok"] is False and b["event_invalid_lines"] == 1
    assert all(r["outcome"] != "PASS" for r in b["rows"])


def test_10_refuse_write_outside_ledger_dir():
    bad = ROOT / "agent_handover_events.jsonl"
    try:
        C.emit("M7_MEMORY_BUDGET", {"current_lines": 83, "procedural_lines": 0},
               path=bad, dedup_key="bad-path")
        raise AssertionError("must refuse write outside ledger/temp dir")
    except C.CollectorError as e:
        assert "refuse to write" in str(e)
    assert not bad.exists()
