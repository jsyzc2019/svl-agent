# -*- coding: utf-8 -*-
"""FUF 首个不可恢复失败步测试（§4S894 原型 v0）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from svagent.first_unrecovered_failure_gate import first_unrecovered_failure  # noqa: E402


def _ev(cid, ok, obj="", step=None, ts=""):
    e = {"check_id": cid, "ok": ok, "obj": obj, "ts": ts}
    if step is not None:
        e["step"] = step
    return e


def test_01_no_live_input():
    r = first_unrecovered_failure([])
    assert r["status"] == "NO_LIVE_INPUT" and r["found"] is False


def test_02_all_ok_no_critical():
    evs = [_ev("g1", True), _ev("g2", True)]
    r = first_unrecovered_failure(evs)
    assert r["status"] == "NO_CRITICAL_FAILURE" and r["found"] is False


def test_03_recovered_failure_is_not_critical():
    evs = [_ev("g", False, obj="o1"), _ev("g", True, obj="o1")]
    r = first_unrecovered_failure(evs)
    assert r["found"] is False and r["status"] == "NO_CRITICAL_FAILURE"


def test_04_first_unrecovered_is_reported():
    evs = [
        _ev("g1", True),
        _ev("g2", False, obj="o1"),   # 未修复 → critical
        _ev("g3", False, obj="o2"),   # 更晚的失败不覆盖
        _ev("g3", True, obj="o2"),    # g3 修复但不改变 g2 的 critical 地位
    ]
    r = first_unrecovered_failure(evs)
    assert r["found"] is True
    assert r["check_id"] == "g2" and r["step"] == 1 and r["obj"] == "o1"
    assert r["events_after_critical"] == 2


def test_05_repair_requires_same_check_and_obj():
    evs = [_ev("g2", False, obj="o1"), _ev("g2", True, obj="o2"), _ev("other", True, obj="o1")]
    r = first_unrecovered_failure(evs)
    assert r["found"] is True and r["check_id"] == "g2"


def test_06_later_failure_after_repaired_earlier_becomes_critical():
    evs = [_ev("g1", False, obj="o1"), _ev("g1", True, obj="o1"), _ev("g2", False, obj="o2")]
    r = first_unrecovered_failure(evs)
    assert r["found"] is True and r["check_id"] == "g2" and r["step"] == 2


def test_06b_first_step_critical_even_if_nothing_after():
    evs = [_ev("g", False)]
    r = first_unrecovered_failure(evs)
    assert r["found"] is True and r["events_after_critical"] == 0


def test_07_six_fields_constant():
    for evs in ([], [_ev("g", True)], [_ev("g", False, obj="o")]):
        r = first_unrecovered_failure(evs)
        assert r["verdict_unchanged"] is True
        assert r["consumed"] is False and r["is_gate_verdict"] is False
        assert r["ambient_still_zero"] is True and r["enters_verdict"] is False
        assert r["never_self_declare_L5"] is True


def test_08_normalize_contract_matches_dew_cross_check():
    # FUF 自包含 _normalize 与 DEW 契约一致性：同一乱序流两模块排序结果一致
    from svagent.drift_early_warning_probe import normalize_events
    evs = [_ev("b", False, step=1, ts="t2"), "junk", _ev("a", True, step=0, ts="t1"),
           {"check_id": 3, "ok": True}]
    f_norm, f_inv = __import__("svagent.first_unrecovered_failure_gate", fromlist=["_normalize"])._normalize(evs)
    d_norm, d_inv = normalize_events(evs)
    assert f_inv == d_inv == 2
    assert [(e["check_id"], e["step"]) for e in f_norm] == [(e["check_id"], e["step"]) for e in d_norm]
