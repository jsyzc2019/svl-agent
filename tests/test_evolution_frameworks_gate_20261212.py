"""Agent 自进化四框架决策链边界探针（EVO-FW）守卫测试 2026-12-12。

纪律（复用 §4S627/628/629/630 踩坑教训）：
- 六字段严格等于固定值且全 bool（不写 all(x is True)——六字段有真有假）
- 四维正反例 + 越界 + 优先级短路 + audit 短路；audit 吃 check 结果非 subject
- 真空测试排除本轮新增探针（防 docstring 自命中）
- prereg/sources 先于代码锁定、sources SHA 匹配、逐字锚点在一手源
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

import svagent.evolution_frameworks_gate as EF  # noqa: E402
from svagent.evolution_frameworks_gate import (  # noqa: E402
    audit, check_h1, check_h2, check_h3, check_h4, selfcheck, live,
    _pos_h1, _pos_h2, _pos_h3, _pos_h4, _six_ok, SIX_FIELDS, _A,
    LAYER, ADJUDICATION, CURRICULUM, EXECUTION, BRAKE, RETEST,
    HARNESS_ARCH, SCOPE_ORDER, VERDICT_MODE,
)

BASE = ROOT / "audit_evolution_frameworks_20261212"
PRE = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
SRC = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# A. prereg / sources 先锁
# ---------------------------------------------------------------------------
def test_01_prereg_locked_before_code():
    assert PRE["locked_before_code"] is True
    assert PRE["verdict"] == "CODE_INTEGRATED_CANDIDATE"


def test_02_sources_sha_match_prereg():
    assert PRE["locked_sources_sha256"] == _sha(BASE / "sources.json")


def test_03_four_sources_all_present_and_hashed():
    assert len(SRC["sources"]) == 4
    tiers = [s["provenance_tier"] for s in SRC["sources"]]
    assert tiers.count("binary_exact") == 3
    assert tiers.count("text_normalized") == 1
    for s in SRC["sources"]:
        f = BASE / Path(s["path"]).name
        assert f.exists()
        assert _sha(f) == s["sha256"]
        assert f.stat().st_size == s["bytes"]


def test_04_prereg_dimensions_exact():
    assert list(PRE["dimensions"].keys()) == ["H1", "H2", "H3", "H4"]


def test_05_prereg_six_fields_exact():
    assert PRE["boundary"]["six_fields"] == SIX_FIELDS


def test_06_user_verbatim_anchors_present():
    txt = (BASE / "user_prompt_verbatim.txt").read_text(encoding="utf-8")
    for anchor in ("Harness²", "Evo²", "RRSI", "OO-Harness",
                   "分层解耦", "聚合决策", "换检验泛化", "Loop Engineering", "Graph Engineering"):
        assert anchor in txt


# ---------------------------------------------------------------------------
# B. 六字段 + 受控枚举
# ---------------------------------------------------------------------------
def test_10_six_fields_exact_and_bool():
    assert EF.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(type(v) is bool for v in EF.SIX_FIELDS.values())


def test_11_six_ok_rejects_flips_extra_and_int():
    assert _six_ok(SIX_FIELDS)
    assert not _six_ok({**SIX_FIELDS, "consumed": 0})
    assert not _six_ok({**SIX_FIELDS, "extra": True})
    assert not _six_ok({k: v for k, v in SIX_FIELDS.items() if k != "enters_verdict"})


@pytest.mark.parametrize("enum,vals", [
    (LAYER, {"general_variable", "domain_knowledge", "conflated", "none"}),
    (ADJUDICATION, {"global_aggregate", "single_trace_direct", "extreme_driven", "none"}),
    (CURRICULUM, {"four_stage_positive_only", "all_traces", "positive_only_unverified", "none"}),
    (EXECUTION, {"verified_landed", "cosmetic_only", "not_checked"}),
    (BRAKE, {"dual_side", "proposer_only", "selector_only", "none"}),
    (RETEST, {"holdout_shift", "same_set_only", "not_retested"}),
    (HARNESS_ARCH, {"oop_base_router", "silo_per_scenario", "flat_no_router", "none"}),
    (SCOPE_ORDER, {"base_first", "specialized_first", "none"}),
])
def test_12_enums_exact(enum, vals):
    assert set(enum) == vals


# ---------------------------------------------------------------------------
# C. H1 Harness² 决策链
# ---------------------------------------------------------------------------
def test_20_h1_positive_and_domain_layer():
    assert check_h1(_pos_h1())["code"] == _A["ok"]
    assert check_h1({**_pos_h1(), "layer": "domain_knowledge"})["code"] == _A["ok"]


@pytest.mark.parametrize("patch,code", [
    ({"model_frozen": False}, "model_tuned"),
    ({"trace_mined": False}, "model_tuned"),
    ({"layer": "conflated"}, "layers_conflated"),
    ({"other_layer_fixed": False}, "layers_conflated"),
    ({"adjudication": "single_trace_direct"}, "single_trace_direct"),
    ({"adjudication": "extreme_driven"}, "extreme_driven"),
    ({"single_trace_weight_capped": False}, "extreme_driven"),
])
def test_21_h1_negative(patch, code):
    assert check_h1({**_pos_h1(), **patch})["code"] == _A[code]


def test_22_h1_invalid_guard():
    assert check_h1(None)["code"] == _A["invalid"]
    assert check_h1({**_pos_h1(), "layer": "bogus"})["code"] == _A["invalid"]
    assert check_h1({**_pos_h1(), "model_frozen": 1})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# D. H2 Evo² 决策链
# ---------------------------------------------------------------------------
def test_30_h2_positive():
    assert check_h2(_pos_h2())["code"] == _A["ok"]


@pytest.mark.parametrize("patch,code", [
    ({"curriculum": "all_traces"}, "all_traces_trained"),
    ({"negative_gain_kept": True}, "negative_gain_kept"),
    ({"curriculum": "positive_only_unverified"}, "negative_gain_kept"),
    ({"execution": "cosmetic_only"}, "cosmetic_change"),
    ({"execution": "not_checked"}, "cosmetic_change"),
    ({"meta_skill_abstracted": False}, "no_transfer_abstraction"),
])
def test_31_h2_negative(patch, code):
    assert check_h2({**_pos_h2(), **patch})["code"] == _A[code]


def test_32_h2_invalid_guard():
    assert check_h2([])["code"] == _A["invalid"]
    assert check_h2({**_pos_h2(), "execution": "bogus"})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# E. H3 RRSI 决策链
# ---------------------------------------------------------------------------
def test_40_h3_positive():
    assert check_h3(_pos_h3())["code"] == _A["ok"]


@pytest.mark.parametrize("patch,code", [
    ({"brake": "proposer_only"}, "single_side_only"),
    ({"brake": "selector_only"}, "single_side_only"),
    ({"change_logged": False}, "unlogged_change"),
    ({"retest": "same_set_only"}, "same_set_only"),
    ({"retest": "not_retested"}, "same_set_only"),
    ({"shift_stable": False}, "shift_fragile"),
])
def test_41_h3_negative(patch, code):
    assert check_h3({**_pos_h3(), **patch})["code"] == _A[code]


def test_42_h3_invalid_guard():
    assert check_h3(None)["code"] == _A["invalid"]
    assert check_h3({**_pos_h3(), "brake": "bogus"})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# F. H4 OO-Harness 决策链
# ---------------------------------------------------------------------------
def test_50_h4_positive():
    assert check_h4(_pos_h4())["code"] == _A["ok"]


@pytest.mark.parametrize("patch,code", [
    ({"encapsulation": False}, "oop_absent"),
    ({"inheritance": False}, "oop_absent"),
    ({"polymorphism": False}, "oop_absent"),
    ({"declared_only": True}, "declarative_only"),
    ({"harness_arch": "silo_per_scenario"}, "silo_harness"),
    ({"harness_arch": "flat_no_router"}, "no_router"),
    ({"scope_order": "specialized_first"}, "specialized_first"),
])
def test_51_h4_negative(patch, code):
    assert check_h4({**_pos_h4(), **patch})["code"] == _A[code]


def test_52_h4_invalid_guard():
    assert check_h4(None)["code"] == _A["invalid"]
    assert check_h4({**_pos_h4(), "scope_order": "bogus"})["code"] == _A["invalid"]
    assert check_h4({**_pos_h4(), "inheritance": 1})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# G. audit 短路 + 优先级（audit 吃 check 结果）
# ---------------------------------------------------------------------------
def _r(patch_h1=None, patch_h2=None, patch_h3=None, patch_h4=None):
    return (
        check_h1({**_pos_h1(), **(patch_h1 or {})}),
        check_h2({**_pos_h2(), **(patch_h2 or {})}),
        check_h3({**_pos_h3(), **(patch_h3 or {})}),
        check_h4({**_pos_h4(), **(patch_h4 or {})}),
    )


def test_60_audit_all_ok():
    r1, r2, r3, r4 = _r()
    res = audit(SIX_FIELDS, r1, r2, r3, r4)
    assert res["first_red"] == "NONE"
    assert res["flag"] == _A["flag"]
    assert res["verdict"] == "GAP_INCONCLUSIVE"
    assert all(res[k] == v for k, v in SIX_FIELDS.items())


def test_61_six_invalid_short_circuit():
    res = audit({}, *_r())
    assert res["first_red"] == "SIX_FIELDS_INVALID"


def test_62_priority_h4_over_all():
    r1, r2, r3, r4 = _r(patch_h1={"model_frozen": False}, patch_h3={"shift_stable": False},
                        patch_h4={"scope_order": "specialized_first"})
    assert audit(SIX_FIELDS, r1, r2, r3, r4)["first_red"] == _A["specialized_first"]


def test_63_priority_h3_over_h2_h1():
    r1, r2, r3, r4 = _r(patch_h1={"model_frozen": False}, patch_h2={"meta_skill_abstracted": False},
                        patch_h3={"shift_stable": False})
    assert audit(SIX_FIELDS, r1, r2, r3, r4)["first_red"] == _A["shift_fragile"]


def test_64_priority_h2_over_h1():
    r1, r2, r3, r4 = _r(patch_h1={"model_frozen": False}, patch_h2={"meta_skill_abstracted": False})
    assert audit(SIX_FIELDS, r1, r2, r3, r4)["first_red"] == _A["no_transfer_abstraction"]


def test_65_audit_nondict_guard():
    r1, r2, r3, r4 = _r()
    assert audit(SIX_FIELDS, None, r2, r3, r4)["first_red"] == "NON_DICT"


# ---------------------------------------------------------------------------
# H. selfcheck / live
# ---------------------------------------------------------------------------
def test_70_selfcheck_green():
    sc = selfcheck()
    assert sc["clean"] is True
    assert sc["flag"] == "EVOFW_SELFCHECK_GREEN"
    assert sc["shots"] >= 50


def test_71_live_green_readonly():
    lv = live()
    assert lv["clean"] is True
    assert lv["flag"] == "EVOFW_LIVE_GREEN"
    assert lv["detail"]["live_trilemma_unchanged"] is True
    assert lv["detail"]["live_no_egress_literal"] is True
    assert lv["detail"]["live_no_live_regression"] is True


# ---------------------------------------------------------------------------
# I. 红线：AST 真空 + 不联网 + 不注册 _LAZY + 冻结面
# ---------------------------------------------------------------------------
def test_80_no_live_regression_no_egress_ast():
    tree = ast.parse((ROOT / "svagent" / "evolution_frameworks_gate.py").read_text(encoding="utf-8"))
    fns = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in fns
    assert "_LAZY" not in fns
    banned_mods = {"urllib", "requests", "socket", "subprocess", "multiprocessing", "http", "ftplib"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            assert all(a.name.split(".")[0] not in banned_mods for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            assert n.module.split(".")[0] not in banned_mods


def test_81_not_registered_in_lazy_registry():
    # 全仓 _LAZY 注册表不含本探针模块名（排除本轮测试自身）
    hits = []
    for p in ROOT.rglob("*.py"):
        if "evolution_frameworks_gate" in str(p) or "test_evolution_frameworks" in str(p):
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if "_LAZY" in txt and "evolution_frameworks_gate" in txt:
            hits.append(str(p))
    assert hits == []


def test_82_frozen_surface_unchanged():
    expect = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expect.items():
        assert _sha(ROOT / rel).startswith(prefix)


def test_83_trilemma_unchanged():
    rv = json.loads((ROOT / "audit_l3_gap_targeted" / "result.json").read_text(encoding="utf-8"))
    assert rv["verdict"] == "GAP_INCONCLUSIVE"
    assert rv["l3_claimed"] is False
    assert rv["absolute_claimed"] is False
