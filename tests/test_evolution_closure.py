"""§4S202 进化反馈闭环测试（prereg 35b09875 实现前锁死）。

证明：消费链在真实运行中落盘、KB 权威态不被改写、判定/边界字段不越界。
诚实：证明的是「可被消费+落账」，不是「改进真实生效」(KB-R07)。
"""
import os
import sys
import hashlib
import importlib.util

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, os.pardir))
sys.path.insert(0, ROOT)

from svagent.evolution_closure import (  # noqa: E402
    run_evolution_closure, live_regression, KB_BASELINE_PREFIX,
)


def _kb_sha():
    return hashlib.sha256(open(os.path.join(ROOT, "knowledge_base_store.json"), "rb").read()).hexdigest()


def test_01_prereg_sha_locked():
    p = os.path.join(ROOT, "prereg_evolution_closure_20261130.json")
    assert hashlib.sha256(open(p, "rb").read()).hexdigest().startswith("35b09875")


def test_02_live_regression_all_passed():
    r = live_regression()
    assert r["all_passed"] is True
    assert r["flag"] == "EVOLUTION_CLOSURE_READY"


def test_03_real_closure_ready():
    r = run_evolution_closure(record=False)
    assert r["flag"] == "EVOLUTION_CLOSURE_READY"
    assert r["kb_baseline_ok"] is True
    assert r["opportunities_injected"] > 0
    assert r["pdca_cycles"] > 0
    assert r["proposals"] > 0
    assert r["decision_counts"]["adopt"] + r["decision_counts"]["rollback"] >= 0  # 结构存在


def test_04_kb_never_rewritten(tmp_path):
    before = _kb_sha()
    run_evolution_closure(record=True, log_dir=str(tmp_path))  # 真跑一次落隔离账
    after = _kb_sha()
    assert before == after, "闭环不得改写 KB 权威态"
    assert after.startswith(KB_BASELINE_PREFIX)


def test_05_boundary_fields():
    r = run_evolution_closure(record=False)
    assert r["verdict_unchanged"] is True
    assert r["consumed"] is False
    assert r["is_gate_verdict"] is False
    assert r["ambient_still_zero"] is True


def test_06_kb_drift_refused():
    r = run_evolution_closure(record=False, force_kb_drift=True)
    assert r["flag"] == "NO_EVOLUTION_CLAIM"
    assert r["proposals"] == 0
    m = run_evolution_closure(record=False, kb_baseline_prefix="deadbeef")
    assert m["flag"] == "EVOLUTION_KB_DRIFT"
    assert m["kb_baseline_ok"] is False


def test_07_record_false_no_write(tmp_path):
    r = run_evolution_closure(record=False, log_dir=str(tmp_path))
    assert r["recorded"] is False
    assert list(tmp_path.iterdir()) == [], "record=False 不得写任何台账"


def test_08_ledgers_append_and_traced(tmp_path):
    run_evolution_closure(record=True, log_dir=str(tmp_path))
    props = tmp_path / "evolution_proposals.jsonl"
    cons = tmp_path / "evolution_consumption.jsonl"
    cyc = tmp_path / "pdca_cycle.jsonl"
    assert props.exists() and cons.exists() and cyc.exists()
    import json
    p0 = json.loads(props.read_text(encoding="utf-8").splitlines()[0])
    assert p0["status"] == "proposed"
    assert p0["item_id"].startswith("KB-") or p0["item_id"].startswith("X.")
    c0 = json.loads(cons.read_text(encoding="utf-8").splitlines()[0])
    assert c0["source_kind"] in ("knowledge_base", "forensic_gap")


def test_09_blindspot_registration():
    from svagent.mechanism_selfcheck import detect_registration_blindspot
    a = detect_registration_blindspot()
    assert "svagent.evolution_closure" not in a.unregistered
    assert a.unregistered == ()
