# -*- coding: utf-8 -*-
"""§4S833 守卫：按《能力对照表》把 12 项能力接入自动化脚本（看板/心跳/验收/推送/状态）。"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import agent_handover_board as B  # noqa: E402

SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


def _six_ok(row: dict) -> bool:
    return row.get("verdict") == "GAP_INCONCLUSIVE" and all(row.get(k) == v for k, v in SIX.items())


def _rows(path: str) -> list[dict]:
    p = ROOT / path
    if not p.is_file():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def test_01_schema_rows_and_six_fields():
    b = B.build_board()
    assert b["schema"] == "agent-handover-board/v1"
    assert [r["tip"] for r in b["rows"]] == list(range(1, 13))
    s = b["summary"]
    assert s["rows"] == 12 and s["gates_implemented"] == 12
    assert s["pass"] + s["gap"] + s["no_live_input"] == 12
    assert s["evaluated"] == s["pass"] + s["gap"]
    assert s["auto_adopt_allowed"] is False and b["auto_adopt_allowed"] is False
    for r in b["rows"]:
        assert r["auto_adopt_allowed"] is False and r["auto_accepted"] is False
        assert _six_ok(r)
        assert r["outcome"] in ("PASS", "GAP", "NO_LIVE_INPUT")
        assert isinstance(r["evidence"], list) and r["evidence"]
        assert isinstance(r["automation"], list) and r["automation"]
    assert B.build_board() == b


def test_02_table_row_to_gate_mapping_complete():
    from tools import agent_handover_gates as G
    expect = {
        1: "assess_verification_readiness",
        2: "elevate_scope / evaluate_class_fix",
        3: "outcome_contract / goal_met",
        4: "clarification_gate / deviation_ledger",
        5: "adversarial_verify",
        6: "finish_gate",
        7: "correction_to_rule / memory_budget_status",
        8: "evaluate_permission / policy_hygiene",
        9: "handoff_packet / parallel_session_conflicts",
        10: "evaluate_maintenance_result",
        11: "ship_preflight",
        12: "review_triage",
    }
    rows = {r["tip"]: r for r in B.build_board()["rows"]}
    for tip, gate in expect.items():
        assert rows[tip]["gate"] == gate
    for fn in ("assess_verification_readiness", "elevate_scope", "evaluate_class_fix",
               "outcome_contract", "goal_met", "clarification_gate", "deviation_ledger",
               "adversarial_verify", "finish_gate", "correction_to_rule",
               "memory_budget_status", "evaluate_permission", "policy_hygiene",
               "handoff_packet", "parallel_session_conflicts", "evaluate_maintenance_result",
               "ship_preflight", "review_triage"):
        assert callable(getattr(G, fn)), fn


def test_03_tests_green_feeds_m1_m6():
    # §4S834 P0 收紧：M1 需真实 runtime_ok，M6 需真实 baseline_green（不接受硬编码常量）
    p = {r["tip"]: r for r in B.build_board(
        tests_green=True, runtime_ok=True, baseline_green=True, block_count=0)["rows"]}
    assert p[1]["outcome"] == "PASS" and p[6]["outcome"] == "PASS"
    assert p[6]["status"] == "ALLOW_FINISH"
    f = {r["tip"]: r for r in B.build_board(
        tests_green=False, runtime_ok=True, baseline_green=True, block_count=0)["rows"]}
    assert f[1]["outcome"] == "GAP" and f[6]["outcome"] == "GAP"
    assert f[6]["status"] == "BLOCK"
    # 仅有 tests_green 而无 runtime_ok/baseline_green：M1 报 TESTS_ONLY_APP_UNVERIFIED（不把常量当事实）
    only = {r["tip"]: r for r in B.build_board(tests_green=True)["rows"]}
    assert only[1]["outcome"] == "GAP" and only[1]["status"] == "TESTS_ONLY_APP_UNVERIFIED"
    assert only[6]["outcome"] == "NO_LIVE_INPUT"
    # 无 pytest 输入时如实 NO_LIVE_INPUT，不伪造 PASS/GAP
    n = {r["tip"]: r for r in B.build_board(tests_green=None)["rows"]}
    assert n[1]["outcome"] == "NO_LIVE_INPUT" and n[6]["outcome"] == "NO_LIVE_INPUT"
    assert n[1]["missing_input"] and n[6]["missing_input"]


def test_04_preflight_content_scan_and_clean(tmp_path):
    (tmp_path / "clean.py").write_text("print('ok')\n", encoding="utf-8")
    ok = B.preflight_files(tmp_path, ["clean.py"])
    assert ok["ok"] is True and ok["scanned"] == 1 and ok["secret_findings"] == []
    assert ok["status"] == "READY_FOR_PR"

    fake = "ghp" + "_" + ("A" * 36)
    (tmp_path / "leak.py").write_text("TOKEN = " + repr(fake) + "\n", encoding="utf-8")
    bad = B.preflight_files(tmp_path, ["leak.py"])
    assert bad["ok"] is False and "SECRET_CONTENT_DETECTED" in bad["violations"]
    assert [x["path"] for x in bad["secret_findings"]] == ["leak.py"]

    # 只按文件名不会发现：内容扫描必须是显式做的（CONTENT_SCAN_MISSING 反例见 gates 守卫）
    assert bad["content_scan_performed"] is True


def test_05_preflight_temp_file_and_missing_file(tmp_path):
    (tmp_path / "build.tmp").write_text("scratch\n", encoding="utf-8")
    pf = B.preflight_files(tmp_path, ["build.tmp"])
    assert pf["ok"] is False and "TEMP_FILE_INCLUDED" in pf["violations"]
    miss = B.preflight_files(tmp_path, ["nope.py"])
    assert miss["ok"] is True and miss["skipped"][0]["reason"] == "NOT_A_FILE"


def test_06_board_read_only():
    files = [ROOT / "life_kernel/data/evolution_governance_log.jsonl",
             ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl",
             ROOT / "RELEASE_MANIFEST.json"]
    before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()}
    B.build_board()
    B.build_board(tests_green=True)
    after = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()}
    assert before == after


def test_07_heartbeat_event_carries_board(tmp_path):
    from tools import heartbeat_evolution as HE
    from tools import evolution_governance as G
    gov = tmp_path / "evolution_governance_log.jsonl"
    hb = tmp_path / "heartbeat_evolution_log.jsonl"
    rows = []
    for i in range(3):
        s = {"event": "EVO_JUDGEMENT", "ts": f"2026-12-26T1{i}:00:00Z", "night_key": "2026-12-26",
             "adopted": False, "status": "JUDGED", "criteria": {}, "auto_accepted": False,
             "proposal_id": None, "signal_sha": f"seed{i}"}
        s.update(SIX)
        s["verdict"] = "GAP_INCONCLUSIVE"
        rows.append(s)
    rows.append({"event": "SYNC_CLOSEOUT", "ts": "2026-12-27T00:00:00Z", "section": "§4S832",
                 "old": 166, "new": 167, "proposal_id": "p1",
                 "verdict": "GAP_INCONCLUSIVE", **SIX})
    gov.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    ev = HE.criterion_improve_once("2026-12-27T21:00:00Z", "2026-12-28",
                                   governance_path=str(gov), heartbeat_path=str(hb), vendor_channel=None)
    assert ev["status"] == "SUCCESS"
    events = [e for e in ev["governance_events"] if e.get("event") == "AGENT_HANDOVER_POSTURE"]
    assert len(events) == 1
    e = events[0]
    assert _six_ok(e) and e["auto_accepted"] is False and e["auto_adopt_allowed"] is False
    assert e["board_rows"] == 12 and len(e["board_outcomes"]) == 12
    assert e["board_pass"] + e["board_gap"] + e["board_no_live_input"] == 12
    assert e["board_auto_adopt_allowed"] is False and e["board_sha"]
    assert ev["self_evolution"]["agent_handover"]["board"]["rows"] == 12
    assert G.append_events(ev["governance_events"], str(gov)) >= 1


def test_08_posture_and_accept_surface():
    from tools import evolution_cycle as E
    p = E.heuristic_infra_posture()
    assert "agent_handover_board_violations" in p
    assert p["agent_handover_board_violations"] == 0 and p["all_ok"] is True
    a = E.accept()
    assert a["handover_board_ok"] is True
    assert a["handover_board"]["rows"] == 12
    assert a["handover_board"]["auto_adopt_allowed"] is False
    assert a["all_ok"] is True


def test_09_status_cli_handover_board():
    r = subprocess.run([sys.executable, "tools/status.py", "--handover-board"],
                       cwd=str(ROOT), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-400:]
    assert "合计 rows=12" in r.stdout and "NO_LIVE_INPUT" in r.stdout


def test_10_push_script_has_preflight_fail_closed():
    src = (ROOT / "tools/push_incremental.py").read_text(encoding="utf-8")
    assert "preflight_files" in src and "PREFLIGHT_BLOCKED" in src
    # 先闸后推：preflight 必须在 plan_sync 与 execute_sync 之前
    i_pre = src.index("preflight_files")
    assert i_pre < src.index("plan_sync") < src.index("S.execute_sync")


def test_11_quick_runs_handover_board():
    import tools.status as S
    ok, detail = S.do_quick(verbose=False)
    assert ok is True
    hb = detail["handover_board"]
    assert hb["rows"] == 12 and hb["ok"] is True and hb["sha"]
    assert hb["pass"] + hb["gap"] + hb["no_live_input"] == 12
