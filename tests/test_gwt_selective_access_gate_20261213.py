"""GWT 选择性访问判据 GSA 守卫测试 2026-12-13（可证伪验证）。

纪律（复用 §4S628-636 踩坑教训）：
- 六字段严格等于固定值且全 bool（不写 all(x is True)——六字段有真有假）
- 五维正反例 + 越界 + INVALID 哨兵 + 整数/字面串伪装拒收 + 优先级短路（d5→d4→d3→d2→d1）
- audit 吃 check 结果非 subject（否则缺 code 触发 DIM_RESULT_MISSING）
- prereg/sources 先于代码锁定、sources SHA 匹配、逐字锚点在一手 HTML
- 反僵尸：live() 必须真跑本仓机制画像、awake_parts > 0
- 白名单转常可证伪：HC 从 DORMANT→强制真跑，n_real_run<=max_replay 契约不破，
  whitelist_forced 来源诚实，不伪造 AWAKE
- 真空测试排除本轮新增探针（防 docstring 自命中）
- _LAZY 不注册、只读无联网 spawn、冻结面零漂移、三值未动
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT))

import svagent  # noqa: E402
import svagent.gwt_selective_access_gate as GSA  # noqa: E402
import svagent.sleep_consolidation_gate as SCG  # noqa: E402
from svagent.gwt_selective_access_gate import (  # noqa: E402
    audit, check_d1, check_d2, check_d3, check_d4, check_d5,
    selfcheck, live, SIX_FIELDS, _A, ACCESS_KIND, SUBSTRATE, PARTICIPATION, STAGE,
)

BASE = ROOT / "audit_gwt_selective_access_20261213"
PRE = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
SRC = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
INV = _A["invalid"]


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _all_ok():
    p = GSA._pos()
    return (check_d1(p), check_d2(p), check_d3(p), check_d4(p), check_d5(p))


# ── A. prereg / sources 先锁 ──────────────────────────────────────────────
def test_01_prereg_locked_before_code():
    assert PRE["locked_before_code"] is True
    assert PRE["verdict"] == "CODE_INTEGRATED_CANDIDATE"


def test_02_sources_sha_match():
    assert PRE["locked_sources_sha256"] == _sha(BASE / "sources.json")
    for x in SRC["sources"]:
        assert _sha(ROOT / x["path"]) == x["sha256"], x["id"]


def test_03_source_anchors_in_fulltext():
    fulltext = (BASE / "downloads" / "S_gwt_paper.html").read_text(encoding="utf-8")
    for a in PRE["source_anchors_verbatim"][:8]:
        assert a in fulltext, a


def test_04_abs_metadata():
    abstract = (BASE / "downloads" / "S_gwt_abs.html").read_text(encoding="utf-8")
    assert "Submitted on 19 Nov 2026" in abstract
    assert "Jiahao Huang" in abstract and "Jun Wang" in abstract


# ── B. 六字段真 bool ──────────────────────────────────────────────────────
def test_10_six_fields_exact():
    assert SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(isinstance(v, bool) for v in SIX_FIELDS.values())


def test_11_six_int_true_rejected():
    assert not GSA._six_ok({**SIX_FIELDS, "verdict_unchanged": 1})


def test_12_six_str_true_rejected():
    assert not GSA._six_ok({**SIX_FIELDS, "ambient_still_zero": "True"})


def test_13_six_missing_extra_rejected():
    assert not GSA._six_ok({"verdict_unchanged": True})
    assert not GSA._six_ok({**SIX_FIELDS, "extra": True})


# ── C. D1 accessibility vs selection ─────────────────────────────────────
def test_20_d1_ok():
    assert check_d1({"access_kind": "SELECTIVE_ACCESSED", "query_dependent": True})["code"] == _A["ok"]


def test_21_accessible_only_red():
    assert check_d1({"access_kind": "ACCESSIBLE_ONLY"})["code"] == _A["d1_accessible_only"]


def test_22_select_no_query_red():
    assert check_d1({"access_kind": "SELECTIVE_ACCESSED", "query_dependent": False})["code"] == _A["d1_select_no_query"]


def test_23_select_bad_bool_invalid():
    for bad in (1, "yes", None, []):
        assert check_d1({"access_kind": "SELECTIVE_ACCESSED", "query_dependent": bad})["code"] == INV


def test_24_oos_and_sentinel():
    assert check_d1({"access_kind": "MAGIC"})["code"] == INV
    assert check_d1({"access_kind": 1})["code"] == INV
    assert check_d1({"access_kind": "GSA.INVALID_INPUT"})["code"] == INV
    assert check_d1([])["code"] == INV


# ── D. D2 / D3 / D4 ──────────────────────────────────────────────────────
def test_30_d2_shared_vs_private():
    assert check_d2({"substrate": "SHARED_VOCAB", "vocab_anchor": True})["code"] == _A["ok"]
    assert check_d2({"substrate": "PRIVATE_SPECIFIC"})["code"] == _A["d2_private"]
    assert check_d2({"substrate": "SHARED_VOCAB", "vocab_anchor": False})["code"] == _A["d2_shared_no_vocab"]


def test_31_d2_bad_bool():
    assert check_d2({"substrate": "SHARED_VOCAB", "vocab_anchor": 1})["code"] == INV
    assert check_d2({"substrate": "MAGIC"})["code"] == INV
    assert check_d2(None)["code"] == INV


def test_32_d3_display_board_red():
    assert check_d3({"participation": "DISPLAY_BOARD"})["code"] == _A["d3_display_board"]


def test_33_d3_counter_needs_output_change():
    assert check_d3({"participation": "COUNTERFACTUAL_CONFIRMED", "output_changed": True})["code"] == _A["ok"]
    assert check_d3({"participation": "COUNTERFACTUAL_CONFIRMED", "output_changed": False})["code"] == _A["d3_counter_no_output"]
    assert check_d3({"participation": "COUNTERFACTUAL_CONFIRMED", "output_changed": 1})["code"] == INV
    assert check_d3("DISPLAY_BOARD")["code"] == INV


def test_34_d4_development_order():
    assert check_d4({"stage": "ACCESS_FIRST"})["code"] == _A["ok"]
    assert check_d4({"stage": "SIMULTANEOUS"})["code"] == _A["d4_simultaneous"]
    assert check_d4({"stage": "SELECT_FIRST"})["code"] == _A["d4_select_first"]
    assert check_d4({"stage": "MAGIC"})["code"] == INV
    assert check_d4(1)["code"] == INV


# ── E. D5 consistency + audit priority ───────────────────────────────────
def test_40_d5_first_red():
    p = GSA._pos()
    assert check_d5(p)["code"] == _A["ok"]
    assert check_d5({**p, "query_dependent": False})["code"] == _A["d5_select_no_query"]
    assert check_d5({**p, "vocab_anchor": False})["code"] == _A["d5_shared_no_anchor"]
    assert check_d5({**p, "output_changed": False})["code"] == _A["d5_participate_no_intervene"]
    assert check_d5([])["code"] == INV


def test_41_audit_priority():
    r1, r2, r3, r4, r5 = _all_ok()
    assert audit(SIX_FIELDS, r1, r2, r3, r4, r5)["first_red"] == "NONE"
    p = GSA._pos()
    bad5 = check_d5({**p, "query_dependent": False})
    bad4 = check_d4({"stage": "SELECT_FIRST"})
    bad3 = check_d3({"participation": "DISPLAY_BOARD"})
    bad2 = check_d2({"substrate": "PRIVATE_SPECIFIC"})
    bad1 = check_d1({"access_kind": "ACCESSIBLE_ONLY"})
    # d5 优先于一切
    assert audit(SIX_FIELDS, bad1, bad2, bad3, bad4, bad5)["first_red"] == _A["d5_select_no_query"]
    # d4 优先于 d3/d2/d1
    assert audit(SIX_FIELDS, bad1, bad2, bad3, bad4, r5)["first_red"] == _A["d4_select_first"]
    # d3 优先于 d2/d1
    assert audit(SIX_FIELDS, bad1, bad2, bad3, r4, r5)["first_red"] == _A["d3_display_board"]
    # d2 优先于 d1
    assert audit(SIX_FIELDS, bad1, bad2, r3, r4, r5)["first_red"] == _A["d2_private"]
    # d1 末位
    assert audit(SIX_FIELDS, bad1, r2, r3, r4, r5)["first_red"] == _A["d1_accessible_only"]


def test_42_audit_six_invalid_and_verdict():
    r1, r2, r3, r4, r5 = _all_ok()
    assert audit({**SIX_FIELDS, "consumed": 1}, r1, r2, r3, r4, r5)["first_red"] == "SIX_FIELDS_INVALID"
    res = audit(SIX_FIELDS, r1, r2, r3, r4, r5)
    assert res["verdict"] == "GAP_INCONCLUSIVE" and res["flag"] == _A["flag"]
    assert audit(SIX_FIELDS, r1, r2, r3, r4, {})["first_red"] == "DIM_RESULT_MISSING"


# ── F. selfcheck / live / 反僵尸 ─────────────────────────────────────────
def test_50_selfcheck_all_green():
    r = selfcheck()
    assert r["flag"] == "GSA_SELFCHECK_GREEN" and r["clean"] is True
    assert all(r["detail"].values())


def test_51_live_all_green_anti_zombie():
    r = live()
    assert r["flag"] == "GSA_LIVE_GREEN" and r["clean"] is True
    assert r["awake_parts"] > 0
    assert all(r["detail"].values())


# ── G. 白名单转常可证伪（本轮核心）────────────────────────────────────────
def test_60_whitelist_is_controlled_frozenset():
    wl = SCG.FORCED_REPLAY_WHITELIST
    assert isinstance(wl, frozenset) and all(isinstance(x, str) for x in wl)
    assert "heterogeneous_compute_gate" in wl
    assert "science_interaction_gate" not in wl  # 只纳入用户裁定的 HC，不擅自扩大


def test_61_hc_forced_replay_within_quota():
    s = SCG.live_sweep(max_replay=12, timeout_sec=6.0)
    hc = next(p for p in s["portraits"] if p["module"] == "heterogeneous_compute_gate")
    assert hc["whitelist_forced"] is True
    assert hc["real_run"] is True
    assert hc["replay_outcome"] == "CLEAN_GREEN"
    assert hc["grade"] == "AWAKE"
    assert s["n_real_run"] <= 12


def test_62_whitelist_small_quota_contract():
    s = SCG.live_sweep(max_replay=3, timeout_sec=6.0)
    assert s["n_real_run"] <= 3
    hc = next(p for p in s["portraits"] if p["module"] == "heterogeneous_compute_gate")
    assert hc["real_run"] is True  # 白名单优先，3 名额内仍被叫醒


def test_63_whitelist_provenance_honest():
    s = SCG.live_sweep(max_replay=12, timeout_sec=6.0)
    assert "heterogeneous_compute_gate" in s["forced_whitelist"]
    assert "heterogeneous_compute_gate" in s["whitelist_replayed"]
    for p in s["portraits"]:
        if p["whitelist_forced"] and p["real_run"]:
            assert p["replay_outcome"] in ("CLEAN_GREEN", "SCORED", "NO_CLEAN_FIELD", "TIMEOUT", "ERROR")
            assert p["elapsed_ms"] is not None and p["elapsed_ms"] >= 0


def test_64_grade_partition_conserved_with_whitelist():
    s = SCG.live_sweep(max_replay=12, timeout_sec=6.0)
    total = s["n_awake"] + s["n_scored"] + s["n_no_contract"] + s["n_dormant"]
    assert total == s["scanned_modules"] == len(s["portraits"])
    assert s["n_awake"] >= 2  # aixdecision + HC 被叫醒


# ── H. 证据链 / 冻结面 / 三值 / 只读 / _LAZY ──────────────────────────────
def test_70_no_lazy():
    assert "gwt_selective_access_gate" not in svagent._LAZY
    assert "heterogeneous_compute_gate" not in svagent._LAZY


def test_71_no_egress_ast():
    for rel in ("svagent/gwt_selective_access_gate.py", "svagent/sleep_consolidation_gate.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        banned_mods = {"urllib", "requests", "socket", "subprocess", "multiprocessing", "http", "ftplib"}
        banned_calls = {"system", "Popen", "spawn", "check_output", "urlopen"}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                assert not any(a.name.split(".")[0] in banned_mods for a in n.names)
            elif isinstance(n, ast.ImportFrom) and n.module:
                assert n.module.split(".")[0] not in banned_mods
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                assert n.func.attr not in banned_calls


def test_72_no_live_regression():
    src = (ROOT / "svagent" / "gwt_selective_access_gate.py").read_text(encoding="utf-8")
    fn_names = {n.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef)}
    assert "live_regression" not in fn_names


def test_73_frozen_bytes_unchanged():
    frozen = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in frozen.items():
        assert _sha(ROOT / rel).startswith(prefix), rel
    lines = (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400]
    assert hashlib.sha256(b"".join(lines)).hexdigest().startswith("b7a34ffd")


def test_74_trilemma_unchanged():
    rv = json.loads((ROOT / "audit_l3_gap_targeted" / "result.json").read_text(encoding="utf-8"))
    assert rv["verdict"] == "GAP_INCONCLUSIVE"
    assert rv.get("l3_claimed") is False and rv.get("absolute_claimed") is False
