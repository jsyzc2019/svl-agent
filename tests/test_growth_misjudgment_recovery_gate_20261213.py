"""§4S640 GMDR 增长任务误判恢复判据守卫测试（2026-12-13）。

覆盖：D1-D5 正反例/越界/三态/优先级；执行器守恒/重试/静默丢弃检测/enum 守卫/不改入参/
证据边界；prereg/sources SHA 锁定零改；逐字锚点全命中；冻结面/六字段/自封边界。
"""
import ast
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))

import svagent.growth_misjudgment_recovery_gate as g

A = g._A
SIX = g.SIX_FIELDS
BASE = ROOT / "audit_fable_difficulty_recovery_20261213"


# -------------------------------------------------------------- D1 误判可推翻
def test_d1_positive():
    assert g.check_d1(g._pos_d1())["code"] == A["ok"]


@pytest.mark.parametrize("field,val,code", [
    ("overturn_state", "HELD_TERMINAL", A["d1_terminal"]),
    ("overturn_state", "UNCONDITIONAL_FLIP", A["d1_uncond"]),
    ("overturned_by_evidence", False, A["d1_uncond"]),
    ("evidence_kind", "MAGIC", A["d1_badevid"]),
])
def test_d1_reds(field, val, code):
    assert g.check_d1({**g._pos_d1(), field: val})["code"] == code


def test_d1_oos_tri_badinput():
    assert g.check_d1({**g._pos_d1(), "overturn_state": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d1({**g._pos_d1(), "overturned_by_evidence": 1})["code"] == A["invalid"]
    assert g.check_d1({**g._pos_d1(), "overturned_by_evidence": "True"})["code"] == A["invalid"]
    assert g.check_d1(None)["code"] == A["invalid"]


# -------------------------------------------------------------- D2 重分配守恒
def test_d2_positive():
    assert g.check_d2(g._pos_d2())["code"] == A["ok"]


@pytest.mark.parametrize("field,val,code", [
    ("conservation", "BROKEN", A["d2_broken"]),
    ("conservation", "FABRICATED", A["d2_fabricate"]),
    ("reallocated_from", [], A["d2_source"]),
    ("reallocated_from", [1], A["d2_source"]),
    ("conserved_true", False, A["d2_broken"]),
])
def test_d2_reds(field, val, code):
    assert g.check_d2({**g._pos_d2(), field: val})["code"] == code


def test_d2_oos_tri():
    assert g.check_d2({**g._pos_d2(), "conservation": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d2({**g._pos_d2(), "conserved_true": 1})["code"] == A["invalid"]
    assert g.check_d2([])["code"] == A["invalid"]


# -------------------------------------------------------------- D3 防过早放弃
def test_d3_positive_retried():
    assert g.check_d3({"retried": True, "abandon_reason": None})["code"] == A["ok"]


def test_d3_positive_explicit_reason():
    assert g.check_d3({"retried": False, "abandon_reason": "BUDGET_EXHAUSTED"})["code"] == A["ok"]


def test_d3_silent_drop_red():
    assert g.check_d3({"retried": False, "abandon_reason": None})["code"] == A["d3_silent"]


@pytest.mark.parametrize("r", ["MAGIC", "throughput", 1])
def test_d3_bad_reason_red(r):
    assert g.check_d3({"retried": False, "abandon_reason": r})["code"] == A["d3_badreason"]


def test_d3_bad_tri_and_input():
    assert g.check_d3({"retried": 1, "abandon_reason": None})["code"] == A["invalid"]
    assert g.check_d3([])["code"] == A["invalid"]


def test_d3_retried_with_bad_reason_red():
    assert g.check_d3({"retried": True, "abandon_reason": "MAGIC"})["code"] == A["d3_badreason"]


# -------------------------------------------------------------- D4 决策可追溯
def test_d4_positive():
    assert g.check_d4(g._pos_d4())["code"] == A["ok"]


@pytest.mark.parametrize("field,val,code", [
    ("reason", "  ", A["d4_noreason"]),
    ("snapshot_present", False, A["d4_nosnap"]),
    ("replayable", False, A["d4_notreplay"]),
])
def test_d4_reds(field, val, code):
    assert g.check_d4({**g._pos_d4(), field: val})["code"] == code


def test_d4_bad_tri_input_reason_type():
    assert g.check_d4({**g._pos_d4(), "replayable": 1})["code"] == A["invalid"]
    assert g.check_d4({**g._pos_d4(), "reason": None})["code"] == A["d4_noreason"]
    assert g.check_d4("x")["code"] == A["invalid"]


# -------------------------------------------------------------- D5 证据边界
def test_d5_positive():
    assert g.check_d5(g._pos_d5())["code"] == A["ok"]


@pytest.mark.parametrize("field,val,code", [
    ("scope", "REAL_CAPABILITY", A["d5_impersonate"]),
    ("scope", "UNLABELED", A["d5_badscope"]),
    ("self_declared_superior", True, A["d5_selfdeclare"]),
])
def test_d5_reds(field, val, code):
    assert g.check_d5({**g._pos_d5(), field: val})["code"] == code


def test_d5_oos_tri():
    assert g.check_d5({**g._pos_d5(), "scope": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d5({**g._pos_d5(), "self_declared_superior": 1})["code"] == A["invalid"]
    assert g.check_d5(None)["code"] == A["invalid"]


# -------------------------------------------------------------- audit 短路序
def _all_ok_checks():
    return (g.check_d1(g._pos_d1()), g.check_d2(g._pos_d2()), g.check_d3(g._pos_d3()),
            g.check_d4(g._pos_d4()), g.check_d5(g._pos_d5()))


def test_audit_all_ok_first_red_none():
    r = g.audit(SIX, *_all_ok_checks())
    assert r["first_red"] == "NONE" and r["flag"] == A["flag"]


def test_audit_priority_order():
    c1, c2, c3, c4, c5 = _all_ok_checks()
    r = g.audit(SIX, g.check_d1({**g._pos_d1(), "overturn_state": "HELD_TERMINAL"}),
                g.check_d2({**g._pos_d2(), "conservation": "BROKEN"}), c3, c4, c5)
    assert r["first_red"] == A["d1_terminal"]
    r = g.audit(SIX, c1, g.check_d2({**g._pos_d2(), "conservation": "FABRICATED"}),
                g.check_d3({"retried": False, "abandon_reason": None}), c4, c5)
    assert r["first_red"] == A["d2_fabricate"]
    r = g.audit(SIX, c1, c2, g.check_d3({"retried": False, "abandon_reason": None}),
                g.check_d4({**g._pos_d4(), "reason": ""}), c5)
    assert r["first_red"] == A["d3_silent"]
    r = g.audit(SIX, c1, c2, c3, g.check_d4({**g._pos_d4(), "snapshot_present": False}),
                g.check_d5({**g._pos_d5(), "scope": "REAL_CAPABILITY"}))
    assert r["first_red"] == A["d4_nosnap"]


def test_audit_invalid_input_and_six_guard():
    c1, c2, c3, c4, c5 = _all_ok_checks()
    assert g.audit({}, c1, c2, c3, c4, c5)["first_red"] == "SIX_FIELDS_INVALID"
    assert g.audit({**SIX, "extra": True}, c1, c2, c3, c4, c5)["first_red"] == "SIX_FIELDS_INVALID"
    assert g.audit(SIX, {"code": A["invalid"]}, c2, c3, c4, c5)["first_red"] == "D1_INVALID_INPUT"


def test_audit_boundary_fields_fixed():
    r = g.audit(SIX, *_all_ok_checks())
    assert r["verdict"] == "GAP_INCONCLUSIVE"
    assert r["enters_verdict"] is False and r["consumed"] is False
    assert r["is_gate_verdict"] is False and r["ambient_still_zero"] is True
    assert r["never_self_declare_L5"] is True


def test_six_ok_rejects_flip():
    assert g._six_ok(SIX)
    assert not g._six_ok({**SIX, "consumed": True})
    assert not g._six_ok({**SIX, "enters_verdict": False, "verdict_unchanged": False})
    assert not g._six_ok({k: 1 for k in SIX})


# -------------------------------------------------------------- 执行器
def test_executor_conservation():
    r = g.reallocate({"a": "c1", "b": "c2"}, {"c1", "c2", "h3"})
    assert r["conserved_true"] is True and r["held_before"] == r["held_after"] == 3
    assert r["conservation"] == "CONSERVED"


def test_executor_retried_window():
    assert g.reallocate({"a": "c1"}, {"c1"}, window=2)["retried"] is True
    assert g.reallocate({"a": "c1"}, {"c1"}, window=0)["retried"] is False


def test_executor_silent_drop_detected_by_d3():
    r = g.reallocate({"a": "c1"}, {"c1"}, window=0, abandon_reason=None)
    assert g.check_d3(r)["code"] == A["d3_silent"]


def test_executor_explicit_abandon_ok():
    r = g.reallocate({"a": "c1"}, {"c1"}, window=0, abandon_reason="BUDGET_EXHAUSTED")
    assert g.check_d3(r)["code"] == A["ok"]


@pytest.mark.parametrize("kw,val", [
    ("evidence", "MAGIC"),
    ("abandon_reason", "MAGIC"),
])
def test_executor_enum_guard(kw, val):
    with pytest.raises(ValueError):
        g.reallocate({"a": "c1"}, {"c1"}, **{kw: val})


def test_executor_negative_window_guard():
    with pytest.raises(ValueError):
        g.reallocate({"a": "c1"}, {"c1"}, window=-1)


def test_executor_does_not_mutate_input():
    held = {"langlands_tunnell": "captain"}
    ids = {"captain", "helper"}
    g.reallocate(held, ids)
    assert held == {"langlands_tunnell": "captain"} and ids == {"captain", "helper"}


def test_executor_scope_structural_only():
    r = g.reallocate({"a": "c1"}, {"c1"})
    assert r["scope"] == "STRUCTURAL_ONLY" and r["evidence_scope"] == "structural_only"
    assert r["self_declared_superior"] is False


def test_executor_full_pipeline_boundary():
    r = g.reallocate({"a": "c1", "b": "c2"}, {"c1", "c2"}, reason="throughput higher")
    res = g.audit(SIX, g.check_d1(r), g.check_d2(r), g.check_d3(r),
                  g.check_d4(r), g.check_d5(r))
    assert res["first_red"] == "NONE"
    assert res["verdict"] == "GAP_INCONCLUSIVE" and res["enters_verdict"] is False


# -------------------------------------------------------------- prereg/sources 锁定
def test_prereg_sources_locked_zero_change():
    prereg = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert prereg["locked_before_code"] is True
    assert prereg["verdict"] == "GAP_INCONCLUSIVE"
    assert prereg["locked_sources_sha256"] == hashlib.sha256(
        (BASE / "sources.json").read_bytes()).hexdigest()
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    for src in sources["sources"]:
        fp = ROOT / src["path"]
        assert fp.is_file()
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == src["sha256"]


def test_verbatim_anchors_all_hit():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    html = (BASE / "downloads" / "fable52_primary.html").read_text(encoding="utf-8")
    assert sources["verbatim_anchors"]
    for a in sources["verbatim_anchors"]:
        assert a in html, a[:70]


# -------------------------------------------------------------- selfcheck/live/纪律
def test_selfcheck_and_live_green():
    sc, lv = g.selfcheck(), g.live()
    assert sc["clean"] is True and sc["flag"] == "GMDR_SELFCHECK_GREEN"
    assert lv["clean"] is True and lv["flag"] == "GMDR_LIVE_GREEN"
    assert lv["first_red"] == "NONE"
    assert lv["dims"]["d5"] == A["ok"]


def test_no_live_regression_no_lazy():
    src = (ROOT / "svagent" / "growth_misjudgment_recovery_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in funcs
    assert "_LAZY" not in funcs
    # 按函数定义查，不做字符串子串匹配（docstring 的"不定义 live_regression"会命中，§4S636 僵尸判据坑）


def test_no_network_no_spawn():
    src = (ROOT / "svagent" / "growth_misjudgment_recovery_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            assert all(a.name.split(".")[0] not in {"requests", "urllib", "socket", "subprocess"}
                       for a in n.names)
        if isinstance(n, ast.ImportFrom) and n.module:
            assert n.module.split(".")[0] not in {"requests", "urllib", "socket", "subprocess"}
    # live() 用 open 只读文件、main() 用 print 输出是范式允许；禁的是网络/spawn/写盘
    assert "subprocess" not in src and "os.system" not in src and "Popen" not in src


def test_frozen_face_untouched():
    frozen = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in frozen.items():
        h = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert h.startswith(prefix), (rel, h[:8])
