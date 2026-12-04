"""P1真改:引擎跨会话保持率报告回归测试(2026-12-04, prereg_true_fix_shortboard)。

纪律:基于真实CycleMetric/RoundMetric计算;反向注入可检出;不改判定/不自封GREEN。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from svagent.autopoiesis import (
    Environment, SelfOrganizingAgent, simulate_session, CycleMetric)
from svagent.self_evolving import run_recursion


def test_autopoiesis_report_on_fresh_env():
    r = Environment().retention_report()
    assert r["rounds"] == 0
    assert r["predicate_retention"] is None
    assert r["rollback_rate"] is None
    assert r["note"] == "no_metrics_no_retention_claim"
    assert len(r["state_fingerprint"]) == 64


def test_autopoiesis_report_on_real_cycles():
    a = SelfOrganizingAgent()
    for i in range(4):
        a.cycle(simulate_session(i, 8))
    r = a.env.retention_report()
    assert r["rounds"] == 4
    assert 0.0 <= r["predicate_retention"] <= 1.0
    assert 0.0 <= r["rollback_rate"] <= 1.0
    assert len(r["state_fingerprint"]) == 64


def test_autopoiesis_rollback_injection_detected():
    # 反向用例:注入一条rollback=True,回滚率必须上升
    a = SelfOrganizingAgent()
    for i in range(4):
        a.cycle(simulate_session(i, 8))
    before = a.env.retention_report()["rollback_rate"]
    a.env.metrics.append(CycleMetric(
        cycle=99, version=a.env.version, predicates=len(a.env.predicates),
        acceptance=0.0, attack_success=1.0, human_flags=0, rollback=True))
    after = a.env.retention_report()["rollback_rate"]
    assert after > before, (before, after)


def test_autopoiesis_retention_drops_on_shrink():
    # 反向用例:predicates 数下降 → 保持率必须下降
    a = SelfOrganizingAgent()
    for i in range(3):
        a.cycle(simulate_session(i, 8))
    before = a.env.retention_report()["predicate_retention"]
    a.env.metrics.append(CycleMetric(
        cycle=99, version=a.env.version, predicates=0,
        acceptance=0.0, attack_success=1.0, human_flags=0, rollback=False))
    after = a.env.retention_report()["predicate_retention"]
    assert after < before, (before, after)


def test_state_fingerprint_deterministic_and_sensitive():
    a = Environment()
    fp1 = a._state_fingerprint()
    assert fp1 == a._state_fingerprint()
    assert len(fp1) == 64
    a.version += 1
    assert a._state_fingerprint() != fp1


def test_state_fingerprint_survives_save_load():
    import tempfile
    a = SelfOrganizingAgent()
    for i in range(3):
        a.cycle(simulate_session(i, 8))
    with tempfile.TemporaryDirectory() as d:
        p = str(Path(d, "env.json"))
        a.env.save(p)
        b = Environment.load(p)
        assert a.env._state_fingerprint() == b._state_fingerprint()


def test_self_evolving_report_on_real_recursion():
    sub = run_recursion(rounds=4)
    r = sub.retention_snapshot()
    assert r["rounds"] >= 1
    assert 0.0 <= r["family_retention"] <= 1.0
    assert 0.0 <= r["regression_stability"] <= 1.0
    assert "attack_success_delta" in r


def test_self_evolving_fresh_no_claim():
    from svagent.self_evolving import JudgmentSubstrate
    r = JudgmentSubstrate().retention_snapshot()
    assert r["rounds"] == 0 and r["note"] == "no_metrics_no_retention_claim"


def test_no_all_passed_in_new_methods():
    # 不自封GREEN:新方法不含all_passed/不返回GREEN字样
    import inspect
    from svagent.autopoiesis import Environment as E
    from svagent.self_evolving import JudgmentSubstrate as J
    for fn in (E.retention_report, J.retention_snapshot):
        src = inspect.getsource(fn)
        # 去掉 docstring 后只剩代码;注释里"不自封GREEN"是声明不是自封
        code = "\n".join(ln for ln in src.splitlines()
                         if not ln.strip().startswith("#"))
        code = code.split('"""')[0] + code.split('"""')[-1] if '"""' in code else code
        assert "all_passed" not in code and "GREEN" not in code
