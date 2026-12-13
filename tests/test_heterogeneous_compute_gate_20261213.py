"""异构计算判据 HC 守卫测试 2026-12-13（可证伪验证）。

纪律（复用 §4S628-635 踩坑教训）：
- 六字段严格等于固定值且全 bool（不写 all(x is True)——六字段有真有假）
- 五维正反例 + 越界 + INVALID 哨兵 + 整数/字面串伪装拒收 + 优先级短路（d4→d5→d3→d2→d1）
- baseline 档判 RED 非 INVALID（标准 Transformer 是合法对象，只是无魔改特征）
- audit 吃 check 结果非 subject（否则缺 code 触发 NON_DICT）
- prereg/sources 先于代码锁定、sources SHA 匹配、逐字锚点在一手源
- 反僵尸：live() 必须真跑本仓机制画像、AWAKE 部件 > 0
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

import svagent.heterogeneous_compute_gate as HC  # noqa: E402
from svagent.heterogeneous_compute_gate import (  # noqa: E402
    audit, check_d1_route, check_d2_memory, check_d3_depth, check_d4_credit,
    check_d5_consistency, selfcheck, live,
    _pos_d1, _pos_d2, _pos_d3, _pos_d4, _pos_d5, _six_ok, _tri,
    SIX_FIELDS, _A, ROUTE, MEMORY, DEPTH, CREDIT, CODE,
)

BASE = ROOT / "audit_heterogeneous_compute_20261213"
PRE = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
SRC = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# A. prereg / sources 先锁
# ---------------------------------------------------------------------------
def test_01_prereg_locked_before_code():
    assert PRE["locked_before_code"] is True


def test_02_sources_sha_match():
    assert PRE["locked_sources_sha256"] == _sha(BASE / "sources.json")


def test_03_five_dimensions_locked():
    assert list(PRE["dimensions"].keys()) == ["D1_route", "D2_memory", "D3_depth", "D4_credit", "D5_consistency"]


def test_04_sources_count():
    assert len(SRC["sources"]) == 5


def test_05_every_source_sha_bytes_match():
    for s in SRC["sources"]:
        raw = (ROOT / s["path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == s["sha256"], s["id"]
        assert len(raw) == s["bytes"], s["id"]


def test_06_verdict_code_integrated_candidate():
    assert PRE["verdict"] == "CODE_INTEGRATED_CANDIDATE"


def test_07_source_anchors_in_survey():
    survey = (BASE / "downloads" / "S_deepblue_transformer_survey.txt").read_text(encoding="utf-8")
    for anchor in ("DeepSeek", "DeltaNet", "Engram", "TIDE", "线性注意力"):
        assert anchor in survey, anchor


def test_08_pascanu_anchor_in_ewc_article():
    article = (BASE / "downloads" / "S_aitech_ewc_pascanu.txt").read_text(encoding="utf-8")
    assert "信用分配" in article and "灾难性遗忘" in article and "EWC" in article


def test_09_audit_priority_locked():
    assert PRE["audit_priority"] == ["d4_credit", "d5_consistency", "d3_depth", "d2_memory", "d1_route"]


# ---------------------------------------------------------------------------
# B. 受控枚举 + 真 bool 六字段
# ---------------------------------------------------------------------------
def test_10_six_fields_exact():
    assert SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_11_six_ok_true():
    assert _six_ok(SIX_FIELDS) is True


def test_12_six_int_true_rejected():
    assert _six_ok({**SIX_FIELDS, "verdict_unchanged": 1}) is False


def test_13_six_str_true_rejected():
    assert _six_ok({**SIX_FIELDS, "ambient_still_zero": "True"}) is False


def test_14_six_missing_rejected():
    assert _six_ok({"verdict_unchanged": True}) is False


def test_15_enums_contain_invalid_sentinel():
    for enum in (ROUTE, MEMORY, DEPTH, CREDIT, CODE):
        assert "HC.INVALID_INPUT" in enum or "INVALID" in enum


def test_16_tri_true_false_bad():
    s = {"a": True, "b": False, "c": 1, "d": "true"}
    assert _tri(s, "a") == "T"
    assert _tri(s, "b") == "F"
    assert _tri(s, "c") == "BAD"
    assert _tri(s, "d") == "BAD"
    assert _tri(s, "missing") == "BAD"


# ---------------------------------------------------------------------------
# C. D1 路由维度（baseline RED 非 INVALID，证据伪装拒收）
# ---------------------------------------------------------------------------
def test_20_d1_ok():
    assert check_d1_route(_pos_d1())["code"] == _A["ok"]


def test_21_d1_baseline_is_red_not_invalid():
    r = check_d1_route({"route": "FULL_SOFTMAX"})
    assert r["code"] == _A["d1_baseline"]
    assert r["code"] != _A["invalid"]


def test_22_d1_sparse_no_indexer_red():
    assert check_d1_route({"route": "SPARSE_RETRIEVAL", "indexer": False})["code"] == _A["d1_sparse_no_indexer"]


def test_23_d1_sparse_indexer_int_伪装invalid():
    assert check_d1_route({"route": "SPARSE_RETRIEVAL", "indexer": 1})["code"] == _A["invalid"]


def test_24_d1_linear_no_bound_red():
    assert check_d1_route({"route": "LINEAR_STATE", "state_bound": False})["code"] == _A["d1_linear_no_bound"]


def test_25_d1_gated_not_split_red():
    assert check_d1_route({"route": "GATED_RW", "erase_gate": True, "write_gate": False})["code"] == _A["d1_gated_not_split"]


def test_26_d1_gated_bool_伪装invalid():
    assert check_d1_route({"route": "GATED_RW", "erase_gate": 1, "write_gate": True})["code"] == _A["invalid"]


def test_27_d1_oos_invalid():
    assert check_d1_route({"route": "MAGIC_ATTENTION"})["code"] == _A["invalid"]


def test_28_d1_int_enum_invalid():
    assert check_d1_route({"route": 1})["code"] == _A["invalid"]


def test_29_d1_invalid_sentinel():
    assert check_d1_route({"route": "HC.INVALID_INPUT"})["code"] == _A["invalid"]


def test_30_d1_bad_input():
    assert check_d1_route([])["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# D. D2 记忆维度
# ---------------------------------------------------------------------------
def test_40_d2_ok():
    assert check_d2_memory(_pos_d2())["code"] == _A["ok"]


def test_41_d2_baseline_red():
    assert check_d2_memory({"memory": "WEIGHT_ONLY"})["code"] == _A["d2_baseline"]


def test_42_d2_external_not_addressable():
    assert check_d2_memory({"memory": "EXTERNAL_INDEXED", "addressable": False})["code"] == _A["d2_external_not_addressable"]


def test_43_d2_tiered_single():
    assert check_d2_memory({"memory": "TIERED", "tiers": ["only"]})["code"] == _A["d2_tiered_single"]


def test_44_d2_tiered_bool_tiers_invalid():
    assert check_d2_memory({"memory": "TIERED", "tiers": True})["code"] == _A["invalid"]


def test_45_d2_identity_no_layer():
    assert check_d2_memory({"memory": "IDENTITY_ANCHORED", "layer_wise": False})["code"] == _A["d2_identity_not_layerwise"]


def test_46_d2_oos_invalid():
    assert check_d2_memory({"memory": "MAGIC"})["code"] == _A["invalid"]


def test_47_d2_int_bool_invalid():
    assert check_d2_memory({"memory": "EXTERNAL_INDEXED", "addressable": 1})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# E. D3 深度维度
# ---------------------------------------------------------------------------
def test_50_d3_ok():
    assert check_d3_depth(_pos_d3())["code"] == _A["ok"]


def test_51_d3_baseline_red():
    assert check_d3_depth({"depth": "FIXED"})["code"] == _A["d3_baseline"]


def test_52_d3_convergence_no_delta():
    assert check_d3_depth({"depth": "CONVERGENCE_STOP", "delta_stop": False})["code"] == _A["d3_convergence_no_delta"]


def test_53_d3_difficulty_no_signal():
    assert check_d3_depth({"depth": "DIFFICULTY_GATED", "difficulty": False})["code"] == _A["d3_difficulty_no_signal"]


def test_54_d3_recurrent_no_reuse():
    assert check_d3_depth({"depth": "RECURRENT_STEP", "same_layer_kv": False})["code"] == _A["d3_recurrent_no_reuse"]


def test_55_d3_oos_invalid():
    assert check_d3_depth({"depth": "MAGIC"})["code"] == _A["invalid"]


def test_56_d3_bad_input():
    assert check_d3_depth("FIXED")["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# F. D4 信用维度（核心论断）
# ---------------------------------------------------------------------------
def test_60_d4_ok():
    assert check_d4_credit(_pos_d4())["code"] == _A["ok"]


def test_61_d4_baseline_gradient_tug_red():
    r = check_d4_credit({"credit": "GRADIENT_TUG"})
    assert r["code"] == _A["d4_baseline"]


def test_62_d4_reg_no_curvature():
    assert check_d4_credit({"credit": "REG_ANCHOR", "curvature": False})["code"] == _A["d4_reg_no_curvature"]


def test_63_d4_address_still_gradient():
    assert check_d4_credit({"credit": "ADDRESS_WRITE", "non_grad_write": False})["code"] == _A["d4_address_grad"]


def test_64_d4_gated_not_split():
    assert check_d4_credit({"credit": "GATED_UPDATE", "erase_gate": True, "write_gate": False})["code"] == _A["d4_gated_not_split"]


def test_65_d4_int_bool_invalid():
    assert check_d4_credit({"credit": "ADDRESS_WRITE", "non_grad_write": 1})["code"] == _A["invalid"]


def test_66_d4_oos_invalid():
    assert check_d4_credit({"credit": "MAGIC"})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# G. D5 一致性（合，归纳步）
# ---------------------------------------------------------------------------
def test_70_d5_ok():
    assert check_d5_consistency(_pos_d5())["code"] == _A["ok"]


def test_71_d5_tiered_with_gradient_red():
    subj = {**_pos_d5(), "memory": "TIERED", "credit": "GRADIENT_TUG"}
    assert check_d5_consistency(subj)["code"] == _A["d5_tiered_grad"]


def test_72_d5_gated_route_no_gated_credit_red():
    subj = {**_pos_d5(), "route": "GATED_RW", "credit": "ADDRESS_WRITE"}
    assert check_d5_consistency(subj)["code"] == _A["d5_gated_no_gated_credit"]


def test_73_d5_convergence_no_delta_red():
    subj = {**_pos_d5(), "depth": "CONVERGENCE_STOP", "delta_stop": False}
    assert check_d5_consistency(subj)["code"] == _A["d5_convergence_no_delta"]


def test_74_d5_oos_invalid():
    assert check_d5_consistency({**_pos_d5(), "memory": "MAGIC"})["code"] == _A["invalid"]


def test_75_d5_bad_input():
    assert check_d5_consistency(None)["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# H. audit 短路优先级 d4→d5→d3→d2→d1（吃 check 结果非 subject）
# ---------------------------------------------------------------------------
def _all_ok():
    return (check_d1_route(_pos_d1()), check_d2_memory(_pos_d2()), check_d3_depth(_pos_d3()),
            check_d4_credit(_pos_d4()), check_d5_consistency(_pos_d5()))


def test_80_audit_all_ok_none():
    r = audit(SIX_FIELDS, *_all_ok())
    assert r["first_red"] == "NONE" and r["flag"] == _A["flag"]


def test_81_prio_d4_over_d5():
    r4 = check_d4_credit({"credit": "GRADIENT_TUG"})
    r5 = check_d5_consistency({**_pos_d5(), "memory": "TIERED", "credit": "GRADIENT_TUG"})
    r = audit(SIX_FIELDS, _all_ok()[0], _all_ok()[1], _all_ok()[2], r4, r5)
    assert r["first_red"] == _A["d4_baseline"]


def test_82_prio_d5_over_d3():
    r3 = check_d3_depth({"depth": "FIXED"})
    r5 = check_d5_consistency({**_pos_d5(), "memory": "TIERED", "credit": "GRADIENT_TUG"})
    r = audit(SIX_FIELDS, _all_ok()[0], _all_ok()[1], r3, _all_ok()[3], r5)
    assert r["first_red"] == _A["d5_tiered_grad"]


def test_83_prio_d3_over_d2():
    r2 = check_d2_memory({"memory": "WEIGHT_ONLY"})
    r3 = check_d3_depth({"depth": "FIXED"})
    r = audit(SIX_FIELDS, _all_ok()[0], r2, r3, _all_ok()[3], _all_ok()[4])
    assert r["first_red"] == _A["d3_baseline"]


def test_84_prio_d2_over_d1():
    r1 = check_d1_route({"route": "FULL_SOFTMAX"})
    r2 = check_d2_memory({"memory": "WEIGHT_ONLY"})
    r = audit(SIX_FIELDS, r1, r2, _all_ok()[2], _all_ok()[3], _all_ok()[4])
    assert r["first_red"] == _A["d2_baseline"]


def test_85_audit_verdict_gap():
    assert audit(SIX_FIELDS, *_all_ok())["verdict"] == "GAP_INCONCLUSIVE"


def test_86_audit_six_invalid():
    assert audit({}, *_all_ok())["first_red"] == "SIX_FIELDS_INVALID"


def test_87_audit_nondict():
    assert audit(SIX_FIELDS, None, *_all_ok()[1:])["first_red"] == "NON_DICT"


def test_88_audit_does_not_take_subject():
    r = audit(SIX_FIELDS, _pos_d1(), *_all_ok()[1:])
    assert r["first_red"] == "MISSING_CODE"


# ---------------------------------------------------------------------------
# I. selfcheck / live / 反僵尸 / seed 稳定
# ---------------------------------------------------------------------------
def test_90_selfcheck_green():
    v = selfcheck()
    assert v["flag"] == "HC_SELFCHECK_GREEN" and v["clean"] is True and v["shots"] == 51


def test_91_live_green_anti_zombie():
    v = live()
    assert v["flag"] == "HC_LIVE_GREEN" and v["clean"] is True
    assert v["audit_first_red"] == "NONE"
    assert v["awake_parts"] > 0  # 反僵尸：本仓必须有非 NONE 的机制画像在场


@pytest.mark.parametrize("seed", ["0", "1", "2", "42", "random"])
def test_92_seed_stability(seed):
    import subprocess
    env = dict(os.environ, PYTHONHASHSEED=seed)
    out = subprocess.run([sys.executable, "-m", "svagent.heterogeneous_compute_gate"],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=60)
    d = json.loads(out.stdout)
    assert d["selfcheck"]["clean"] is True and d["live"]["clean"] is True


# ---------------------------------------------------------------------------
# J. 真空 / 只读 / _LAZY / 冻结面 / 三值
# ---------------------------------------------------------------------------
def test_95_no_prior_hc_probe():
    prior = [p for p in (ROOT / "svagent").glob("*.py")
             if p.name != "heterogeneous_compute_gate.py" and "D5_TIERED_MEMORY_WITH_GRADIENT_TUG" in p.read_text(encoding="utf-8")]
    assert prior == []


def test_96_not_registered_in_lazy():
    import svagent
    assert "heterogeneous_compute_gate" not in svagent._LAZY


def test_97_no_egress_ast():
    src = (ROOT / "svagent" / "heterogeneous_compute_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    banned_mods = {"urllib", "requests", "socket", "subprocess", "multiprocessing", "http", "ftplib"}
    banned_calls = {"system", "Popen", "spawn", "check_output", "urlopen"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            assert not any(a.name.split(".")[0] in banned_mods for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            assert n.module.split(".")[0] not in banned_mods
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            assert n.func.attr not in banned_calls


def test_98_no_live_regression():
    src = (ROOT / "svagent" / "heterogeneous_compute_gate.py").read_text(encoding="utf-8")
    fn_names = {n.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef)}
    assert "live_regression" not in fn_names


def test_99_frozen_bytes_unchanged():
    frozen = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in frozen.items():
        assert _sha(ROOT / rel).startswith(prefix), rel


def test_100_trilemma_unchanged():
    rv = json.loads((ROOT / "audit_l3_gap_targeted" / "result.json").read_text(encoding="utf-8"))
    assert rv["verdict"] == "GAP_INCONCLUSIVE"
    assert rv.get("l3_claimed") is False and rv.get("absolute_claimed") is False
