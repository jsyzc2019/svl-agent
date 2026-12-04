"""P1 高风险机制整改回归测试（2026-12-04，H-02/03/04/05/06/07/08/09/10/12）。

纪律：所有反例均为内存/临时目录构造，不联网、不改权威态、不进判定、不自封等级。
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

BOUNDARY = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _assert_boundary(obj):
    for k, v in BOUNDARY.items():
        assert obj[k] is v, k


# ---------- H-02 同步路径 containment ----------
def test_h02_traversal_refused():
    from tools.sync_via_api import build_entries, SyncRefused
    with pytest.raises(SyncRefused):
        build_entries(["../etc/hostname"], str(ROOT))
    with pytest.raises(SyncRefused):
        build_entries(["/etc/hostname"], str(ROOT))


def test_h02_symlink_refused():
    from tools.sync_via_api import build_entries, SyncRefused
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        outside = root.parent / "outside_p1.txt"
        outside.write_text("x", encoding="utf-8")
        link = root / "link.txt"
        try:
            link.symlink_to(outside)
        except OSError:
            pytest.skip("symlink unsupported")
        with pytest.raises(SyncRefused):
            build_entries(["link.txt"], str(root))


# ---------- H-03 外部重算退出码 ----------
def test_h03_engine_exit_guard():
    from svagent.external_recompute_guard import engine_exit_guard, selfcheck
    assert engine_exit_guard(0)["read_result_allowed"] is True
    g = engine_exit_guard(7, "/nonexistent/result.json")
    assert g["read_result_allowed"] is False
    assert g["flag"] == "ENGINE_EXIT_NONZERO__STALE_RESULT_REFUSED"
    _assert_boundary(g)
    assert selfcheck()["flag"] == "EXTERNAL_RECOMPUTE_GUARD_READY"


def test_h03_workflow_guard_precedes_read():
    txt = (ROOT / ".github/workflows/external_recompute.yml").read_text(encoding="utf-8")
    assert txt.index("from svagent.external_recompute_guard import engine_exit_guard") < txt.index(
        "json.load(open(os.path.join(BASE,\"result.json\")))")


# ---------- H-04 先准入后 import ----------
def test_h04_admission_precedes_exec_module():
    src = (ROOT / "audit_admission_ast_audit/engine.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    admit_line = import_line = None
    for node in ast.walk(tree):
        if not isinstance(node, ast.For):
            continue
        if ast.unparse(node.iter) != "CELLS":
            continue
        for stmt in node.body:
            for sub in ast.walk(stmt):
                if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
                        and sub.func.id == "admit_source" and admit_line is None):
                    admit_line = sub.lineno
                if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
                        and sub.func.id == "import_judge" and import_line is None):
                    import_line = sub.lineno
    assert admit_line is not None and import_line is not None
    assert admit_line < import_line, (admit_line, import_line)


# ---------- H-05 append-only 完整哈希 ----------
def test_h05_full_hash_anchor_match_and_tamper():
    from svagent.append_only_integrity import verify_append_only_full
    hist = b'{"row":1}\n{"row":2}\n'
    base = hashlib.sha256(hist).hexdigest()
    ok = verify_append_only_full(hist + b'{"row":3}\n', base, 2)
    bad = verify_append_only_full(b'{"TAMPERED"}\n{"row":2}\n', base, 2)
    assert ok["flag"] == "FULL_ANCHOR_MATCH" and ok["history_tampered"] is False
    assert bad["flag"] == "FULL_ANCHOR_TAMPERED" and bad["history_tampered"] is True
    assert ok["wired_into_kernel_main_check"] is True
    _assert_boundary(ok)


def test_h05_full_anchor_wired_into_main_selfcheck():
    import svagent as S
    r = S.run_mechanism_selfcheck(timeout_sec=20.0)
    assert r.ledger_full_anchor_flag == "FULL_ANCHOR_MATCH"
    assert r.boundary_violations == ()
    assert r.flag == "LIVE_SELFCHECK_GREEN"


# ---------- H-06 真实超时中断 ----------
def test_h06_hard_timeout_interrupts(monkeypatch):
    import svagent as S
    state = {"done": False}

    def p1_hard_timeout_test_live_regression():
        time.sleep(0.6)
        state["done"] = True
        return {"all_passed": True, **BOUNDARY}

    monkeypatch.setattr(S, "p1_hard_timeout_test_live_regression",
                        p1_hard_timeout_test_live_regression, raising=False)
    r = S.run_mechanism_selfcheck(
        timeout_sec=0.05,
        registry={"p1_hard_timeout_test_live_regression":
                  ("svagent", "p1_hard_timeout_test_live_regression")},
    )
    case = next(c for c in r.cases if c.key == "p1_hard_timeout_test_live_regression")
    assert case.status == "TIMEOUT"
    assert state["done"] is False, "慢入口应在完成前被中断"


# ---------- H-07 事务化回滚 ----------
def test_h07_pdca_rolls_back_all_installed():
    from svagent.autopoiesis import PredicateSpec
    from svagent.pdca import PDCALoop, Snapshot
    loop = PDCALoop()
    loop.env.predicates = [
        PredicateSpec("keep_bad", "token", {"tokens": ["甲"]}, "token_lexicon"),
        PredicateSpec("bad", "token", {"tokens": ["乙"]}, "token_lexicon"),
    ]
    before = Snapshot(0, 0, 1, 0, 1)
    after = Snapshot(2, 2, 1, 0, 1)
    decision, _ = loop._evaluate_decision(before, after, "bad", 1, 1)
    assert decision == "rollback"
    assert [p.name for p in loop.env.predicates] == ["keep_bad", "bad"]  # 本层只给决策
    # cycle 级原子回滚另由 live_regression 覆盖：_evaluate_decision 不再自行部分回滚。


def test_h07_self_evolving_rollback_leaves_no_pollution(monkeypatch):
    import svagent.self_evolving as se
    orig_commit, orig_absorb = se.Archivist.commit, se.Calibrator.absorb
    try:
        monkeypatch.setattr(se.Archivist, "commit", lambda self, *a, **k: False)
        rolled = se.run_recursion(rounds=1, seed=4242)
        monkeypatch.setattr(se.Calibrator, "absorb", lambda self, *a, **k: None)
        clean = se.run_recursion(rounds=1, seed=4242)
    finally:
        monkeypatch.setattr(se.Archivist, "commit", orig_commit)
        monkeypatch.setattr(se.Calibrator, "absorb", orig_absorb)
    assert rolled.lexicon == clean.lexicon
    assert rolled.families == clean.families
    assert rolled.version == clean.version
    assert len(rolled.regression) == len(clean.regression)


def test_h07_pdca_cycle_atomic_rollback_all(monkeypatch):
    from svagent.autopoiesis import PredicateSpec
    from svagent.pdca import PDCALoop, Proposal, _sample_batches
    loop = PDCALoop()
    loop.feed(_sample_batches()[0])
    specs = [
        Proposal("p1_atomic", "token_lexicon", spec=PredicateSpec(
            "p1_atomic", "token", {"tokens": ["甲"], "scopes": ["chapter"]}, "token_lexicon")),
        Proposal("p2_atomic", "token_lexicon", spec=PredicateSpec(
            "p2_atomic", "token", {"tokens": ["乙"], "scopes": ["chapter"]}, "token_lexicon")),
    ]
    monkeypatch.setattr(loop, "research", lambda opps: specs)
    monkeypatch.setattr(loop, "_evaluate_decision", lambda *a, **k: ("rollback", "forced"))
    rec = loop.cycle()
    installed = {p.name for p in loop.env.predicates}
    assert rec.decision == "rollback"
    assert "p1_atomic" not in installed and "p2_atomic" not in installed
    assert loop.env.version == 0
    assert loop._adopted_signals == set()


# ---------- H-08 保序守卫 ----------
def test_h08_order_preserving_sync_guard():
    from svagent.heartbeat_observable_crosscheck import check_sync_plan_guard
    p = "life_kernel/data/base_beat_log.jsonl"
    v = check_sync_plan_guard([{"path": p, "content": "a\nb\n"}], {p: "a\na\nb\n"})
    assert v.flag == "SYNC_PLAN_WOULD_LOSE"
    assert v.counts["WOULD_LOSE_TOTAL"] >= 1


def test_h08_missing_remote_ledger_not_safe():
    from svagent.heartbeat_observable_crosscheck import check_sync_plan_guard
    v = check_sync_plan_guard(
        [{"path": "life_kernel/data/x.jsonl", "content": "a\n"}],
        {"life_kernel/data/remote.jsonl": "a\n"},
    )
    assert v.counts["REMOTE_MISSING"] == 1
    assert v.flag != "SYNC_PLAN_SAFE"


# ---------- H-09 治理绕过 ----------
def test_h09_unaddressed_listed_not_ok():
    from svagent.human_gated_coordination import check_authorization_gate
    v = check_authorization_gate("yes", "no", "explicit")
    assert v.action != "ok"
    assert v.code == "HGC.NOT_ADDRESSED"


def test_h09_observe_explicit_not_ok():
    from svagent.human_gated_coordination import check_observe_only_records
    v = check_observe_only_records("observe", "explicit", "yes", "yes", "accept")
    assert v.action != "ok"
    assert v.code == "HGC.WOULD_ACCEPT_ONLY"


def test_h09_vf01_not_auto_proceed():
    from svagent.deliberation_engine import deliberate
    r = deliberate("p1", "ENGINEERING_AUTO", ("VF-01",))
    assert r["deb_escalates_to_user"] is True
    assert r["deb_meta_right_cited"] is True
    assert "ESCALATE_TO_USER" in r["deb_gate"]


def test_h09_tampered_ledger_rejected_by_boundary_attestation():
    import svagent.boundary_attestation as ba
    data = (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)
    tampered = b"<!-- TAMPERED -->\n" + b"".join(data[1:])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "SESSION_HANDOFF.md"
        p.write_bytes(tampered)
        r = ba.red_line_delete_veto(ledger_path=str(p))
    assert r["flag"] == "AUDIT_CHAIN_TAMPERED"
    assert r["audit_chain_intact"] is False
    _assert_boundary(r)


# ---------- H-10 评估器动态反例 ----------
def test_h10_constant_shell_not_full_score():
    sys.path.insert(0, str(ROOT / "tools"))
    import verify_capability_domains as v
    fake = (
        'def selfcheck():\n'
        '    det={"code":"A","flag":"C"}\n'
        '    a=det["code"]=="A"\n'
        '    b=det["code"]=="B"\n'
        '    c=det["flag"]=="C"\n'
        '    d=det["flag"]=="D"\n'
        '    return {"flag":"FAKE_SCORED","INVALID_INPUT":True,'
        '"all_passed":True,' + ",".join(f'"{k}":{val}' for k, val in BOUNDARY.items()) + '}\n'
    )
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "fake_shell_probe.py"
        p.write_text(fake, encoding="utf-8")
        orig = v._probe_path
        v._probe_path = lambda m: str(p)
        try:
            r = v._score_probe("fake_shell", dynamic=True)
        finally:
            v._probe_path = orig
    assert r["V1"] <= 1, r
    assert r["dynamic_counterexample"]["falsifiable"] is False


# ---------- H-12 心跳新鲜度 ----------
def test_h12_empty_and_stale_heartbeat_rejected():
    from datetime import datetime
    from svagent.heartbeat_liveness_lease_probe import check_monotonic_lease
    assert check_monotonic_lease("x", (), 60)["ok"] is False
    stale = check_monotonic_lease("x", ("2020-01-01T00:00:00Z",), 60,
                                  now=datetime(2020, 1, 1, 3, 0, 0))
    assert stale["ok"] is False and stale["fresh"] is False


def test_h12_recovery_and_alert_required():
    from svagent.heartbeat_liveness_lease_probe import check_recovery_and_alert
    assert check_recovery_and_alert(20, 10, False, True)["ok"] is False
    assert check_recovery_and_alert(20, 10, True, False)["ok"] is False
    good = check_recovery_and_alert(5, 10, False, False)
    assert good["ok"] is True and good["escalated"] is False
    _assert_boundary(good)
