"""机制自动化端到端自检 runner 测试（§4S176+，prereg 1d91a045… 编译产物）。"""
import pytest

import svagent
from svagent.mechanism_selfcheck import (
    run_mechanism_selfcheck, detect_registration_blindspot,
    _check_boundaries, MechanismSelfCheckVerdict, BlindspotAudit,
)


class _FakeModule:
    """伪模块：承载注入的 live_regression 函数，供 runner 的 registry 指向。"""
    pass


def _inject_registry(monkeypatch, functions):
    """把若干伪 live_regression 函数注入 svagent 模块并构造 registry。"""
    fake = _FakeModule()
    reg = {}
    for name, fn in functions.items():
        setattr(svagent, name, fn)
        reg[name] = ("fake", name)
        monkeypatch.setattr(svagent, name, fn, raising=False)
    return reg


def test_selfcheck_real_all_pass_green():
    v = run_mechanism_selfcheck()
    assert v.flag == "LIVE_SELFCHECK_GREEN"
    assert v.overall_healthy is True
    assert v.total == v.n_pass == 47
    assert v.boundary_violations == ()
    assert v.verdict_unchanged is True and v.ambient_still_zero is True
    assert v.consumed is False and v.is_gate_verdict is False


def test_selfcheck_contract_notes_is_seven():
    # 预注册列 8 个，其中 diagnostic_mode_honesty 用 all_pass(已识别)，实际 7 个
    v = run_mechanism_selfcheck()
    assert len(v.contract_notes) == 7
    assert "sync_plan_guard_live_regression" in v.contract_notes
    assert "diagnostic_mode_honesty_live_regression" not in v.contract_notes


def test_selfcheck_deterministic_order():
    a = run_mechanism_selfcheck()
    b = run_mechanism_selfcheck()
    assert [c.key for c in a.cases] == [c.key for c in b.cases]


def test_boundary_violation_consumed_true(monkeypatch):
    def bad():
        return {"flag": "X", "all_passed": True, "consumed": True}
    reg = _inject_registry(monkeypatch, {"fake_consumed_live_regression": bad})
    v = run_mechanism_selfcheck(registry=reg)
    assert v.overall_healthy is False
    assert v.flag == "LIVE_SELFCHECK_RED"
    assert any("BOUNDARY_VIOLATION" == c.status for c in v.cases)
    assert any("consumed" in x for x in v.boundary_violations)


def test_boundary_violation_nested(monkeypatch):
    def bad_nested():
        return {"case_A": {"flag": "OK", "verdict_unchanged": False},
                "case_B": {"flag": "OK", "is_gate_verdict": True}}
    reg = _inject_registry(monkeypatch, {"fake_nested_live_regression": bad_nested})
    v = run_mechanism_selfcheck(registry=reg)
    assert v.flag == "LIVE_SELFCHECK_RED"
    assert len(v.boundary_violations) >= 2


def test_pass_field_false_not_green(monkeypatch):
    def failing():
        return {"all_passed": False}
    reg = _inject_registry(monkeypatch, {"fake_fail_live_regression": failing})
    v = run_mechanism_selfcheck(registry=reg)
    assert v.overall_healthy is False
    assert v.flag == "LIVE_SELFCHECK_RED"


def test_exception_case_does_not_block_others(monkeypatch):
    def boom():
        raise RuntimeError("synthetic failure")
    def good():
        return {"all_passed": True}
    reg = _inject_registry(monkeypatch, {
        "fake_boom_live_regression": boom,
        "fake_good_live_regression": good,
    })
    v = run_mechanism_selfcheck(registry=reg)
    statuses = {c.key: c.status for c in v.cases}
    assert statuses["fake_boom_live_regression"] == "ERROR"
    assert statuses["fake_good_live_regression"] == "PASS"
    assert v.total == 2 and v.n_pass == 1


def test_bad_return(monkeypatch):
    def not_dict():
        return ["not", "dict"]
    reg = _inject_registry(monkeypatch, {"fake_bad_live_regression": not_dict})
    v = run_mechanism_selfcheck(registry=reg)
    assert v.cases[0].status == "BAD_RETURN"


def test_all_pass_alias_recognized(monkeypatch):
    def alias():
        return {"all_pass": True, "flag": "OK"}
    reg = _inject_registry(monkeypatch, {"fake_alias_live_regression": alias})
    v = run_mechanism_selfcheck(registry=reg)
    c = v.cases[0]
    assert c.status == "PASS" and c.has_pass_field is True
    assert c.pass_value is True


def test_no_pass_field_only_boundary(monkeypatch):
    # flag 类结果不做真伪判断，仅边界合规即 PASS
    def flag_only():
        return {"flag": "SOME_CLASSIFICATION", "counts": {"X": 1}}
    reg = _inject_registry(monkeypatch, {"fake_flag_live_regression": flag_only})
    v = run_mechanism_selfcheck(registry=reg)
    assert v.cases[0].status == "PASS"
    assert "fake_flag_live_regression" in v.contract_notes


def test_boundary_fields_self():
    v = run_mechanism_selfcheck()
    assert v.verdict_unchanged is True and v.ambient_still_zero is True
    assert v.consumed is False and v.is_gate_verdict is False


def test_lazy_import():
    assert callable(svagent.run_mechanism_selfcheck)
    assert svagent.MechanismSelfCheckVerdict is MechanismSelfCheckVerdict


# === 方案 B：只读 AST 盲区检测（prereg 694c308a…）===

def test_blindspot_real_scan_counts():
    a = detect_registration_blindspot()
    assert a.defined_count == 60
    assert a.registered_count == 45
    assert a.covered_count == 45
    assert len(a.unregistered) == 15
    assert len(a.ghost) == 0
    assert len(a.aliases) == 2


def test_blindspot_real_names():
    a = detect_registration_blindspot()
    u = a.unregistered
    assert "svagent.benchleaking_honesty" in u
    assert "svagent.skill_lifecycle_honesty" in u
    assert "svagent.heartbeat_observable_crosscheck" not in u  # 标准入口已被覆盖


def test_blindspot_defined_superset_registry_subset():
    # defined={a,b,c}, registered={a} -> unregistered={b,c}, ghost={}
    reg = {"a_lr": ("svagent.a", "live_regression")}
    a = detect_registration_blindspot(registry=reg,
                                      defined_modules={"svagent.a", "svagent.b", "svagent.c"})
    assert a.unregistered == ("svagent.b", "svagent.c")
    assert a.ghost == ()


def test_blindspot_registered_superset_defined_subset():
    # defined={a}, registered={a,z} -> ghost={z}, unregistered={}
    reg = {"a_lr": ("svagent.a", "live_regression"),
           "z_lr": ("svagent.z", "live_regression")}
    a = detect_registration_blindspot(registry=reg, defined_modules={"svagent.a"})
    assert a.unregistered == ()
    assert a.ghost == ("svagent.z",)


def test_blindspot_alias_not_counted():
    # key 含 live_regression 但 attr 是具名函数 -> 计入 aliases，不计盲区/幽灵
    reg = {"sync_plan_guard_live_regression": ("svagent.x", "sync_plan_guard_live_regression")}
    a = detect_registration_blindspot(registry=reg, defined_modules={"svagent.x"})
    assert len(a.aliases) == 1 and "sync_plan_guard_live_regression" in a.aliases[0]
    assert a.unregistered == ("svagent.x",)  # 具名入口不算覆盖标准 live_regression
    assert a.ghost == ()


def test_blindspot_does_not_change_health():
    # 盲区存在不影响整体健康：真实运行仍 GREEN、47/47
    v = run_mechanism_selfcheck()
    assert v.flag == "LIVE_SELFCHECK_GREEN"
    assert v.total == v.n_pass == 47
    assert len(v.blindspot_unregistered) == 15


def test_blindspot_one_page_anchor():
    v = run_mechanism_selfcheck()
    assert "unregistered=15" in v.one_page
    assert "ghost=0" in v.one_page
    assert "BLINDSPOT:" in v.one_page


def test_blindspot_boundary_fields():
    a = detect_registration_blindspot()
    assert a.verdict_unchanged is True and a.ambient_still_zero is True
    assert a.consumed is False and a.is_gate_verdict is False
    v = run_mechanism_selfcheck()
    assert v.verdict_unchanged is True and v.ambient_still_zero is True
    assert v.consumed is False and v.is_gate_verdict is False


def test_blindspot_readonly_no_disk_write(tmp_path):
    # 用临时目录（含一个 def live_regression 的假源码）验证只读扫描
    import os
    (tmp_path / "probe.py").write_text("def live_regression():\n    return {'all_passed': True}\n",
                                       encoding="utf-8")
    before = (tmp_path / "probe.py").read_text(encoding="utf-8")
    a = detect_registration_blindspot(source_dir=str(tmp_path))
    after = (tmp_path / "probe.py").read_text(encoding="utf-8")
    assert before == after  # 未改写
    assert a.defined_count == 1


def test_blindspot_lazy_import():
    assert callable(svagent.detect_registration_blindspot)
    assert svagent.BlindspotAudit is BlindspotAudit
