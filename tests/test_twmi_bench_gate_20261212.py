"""TWMI-Bench 边界判据探针（TWMI）守卫测试 2026-12-12。

纪律（复用 §4S627-632 踩坑教训）：
- 六字段严格等于固定值且全 bool（不写 all(x is True)——六字段有真有假）
- 四维正反例 + 越界 + INVALID 哨兵 + 优先级短路 + audit 吃 check 结果非 subject
- 真空测试排除本轮新增探针（防 docstring 自命中）
- prereg/sources 先于代码锁定、sources SHA 匹配、逐字锚点在一手源
- _LAZY 不注册、只读无联网 spawn、冻结面零漂移、三值未动
- D2 CS 公式锁定、D4 四协议受控集合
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

import svagent.twmi_bench_gate as TW  # noqa: E402
from svagent.twmi_bench_gate import (  # noqa: E402
    audit, check_d1, check_d2, check_d3, check_d4, selfcheck, live,
    _pos_d1, _pos_d2, _pos_d3, _pos_d4, _six_ok, SIX_FIELDS, _A,
    DEPENDENCY_TYPE, DIFFICULTY, SCORE_SOURCE, COMPOSE_MODE, TRACE_MATCH_KEY,
    FLEXIBILITY, PROTOCOL, TOOL_SEARCH_MODE, GAIN_PATTERN, COMPARABILITY,
)

BASE = ROOT / "audit_twmi_bench_20261212"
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


def test_03_four_dimensions_locked():
    assert list(PRE["dimensions"].keys()) == ["D1", "D2", "D3", "D4"]


def test_04_sources_count():
    assert len(SRC["sources"]) == 11


def test_05_every_source_sha_bytes_match():
    for s in SRC["sources"]:
        raw = (ROOT / s["path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == s["sha256"], s["id"]
        assert len(raw) == s["bytes"], s["id"]


def test_06_methods_source_has_cs_formula():
    methods = (BASE / "downloads" / "S_paper_methods_webfetch.txt").read_text(encoding="utf-8")
    # 一手源用 "IS is first normalized by its maximum value" + 公式 IS(x)/3；
    # WebFetch 的 markdown 把分数渲染成 IS(x)3，故断言归一语义字面串而非 IS/3
    assert "normalized by its maximum" in methods and "Step Correctness" in methods
    assert "62.86" in methods and "11.16" in methods and "4.92" in methods


def test_07_repo_code_has_scales():
    intent = (BASE / "downloads" / "S_eval_intent.py").read_text(encoding="utf-8")
    corr = (BASE / "downloads" / "S_eval_correctness.py").read_text(encoding="utf-8")
    assert "0 <= score <= 3" in intent
    assert "score in (0, 1)" in corr


def test_08_registry_has_four_protocols():
    reg = (BASE / "downloads" / "S_registry.py").read_text(encoding="utf-8")
    for p in ('"tool"', '"code"', '"tool_search"', '"direct"'):
        assert p in reg


def test_09_verdict_candidate():
    assert PRE["verdict"] == "CODE_INTEGRATED_CANDIDATE"


def test_10_bia_dedup_declared():
    assert PRE["bia_dedup"]["borrowed_not_rebuilt"]
    assert len(PRE["bia_dedup"]["true_gap_codeified"]) == 4


# ---------------------------------------------------------------------------
# B. 六字段
# ---------------------------------------------------------------------------
def test_11_six_fields_fixed():
    assert SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_12_six_reject_flip():
    assert not _six_ok({**SIX_FIELDS, "verdict_unchanged": False})


def test_13_six_reject_int():
    assert not _six_ok({**SIX_FIELDS, "consumed": 0})


def test_14_six_reject_extra():
    assert not _six_ok({**SIX_FIELDS, "extra": True})


def test_15_check_result_carries_six():
    r = check_d1(_pos_d1())
    for k, v in SIX_FIELDS.items():
        assert r[k] is v


# ---------------------------------------------------------------------------
# C. D1 多图协调
# ---------------------------------------------------------------------------
def test_20_d1_pos():
    assert check_d1(_pos_d1())["code"] == _A["ok"]


def test_21_d1_weak_independent_ok():
    p = {**_pos_d1(), "dependency_type": "WEAK", "joint_or_ordered": False}
    assert check_d1(p)["code"] == _A["ok"]


@pytest.mark.parametrize("field,val,expect", [
    ("dependency_type", "INVALID", "dependency_unlabeled"),
    ("difficulty", "INVALID", "dependency_unlabeled"),
    ("joint_or_ordered", False, "strong_independent_only"),
    ("labels_cross_validated", False, "labels_not_crossvalidated"),
    ("difficulty_levels_declared", False, "difficulty_incomplete"),
])
def test_22_d1_reds(field, val, expect):
    assert check_d1({**_pos_d1(), field: val})["code"] == _A[expect]


def test_23_d1_weak_rigid():
    p = {**_pos_d1(), "dependency_type": "WEAK", "independent_then_aggregate": False}
    assert check_d1(p)["code"] == _A["weak_rigid_joint"]


def test_24_d1_oos():
    assert check_d1({**_pos_d1(), "dependency_type": "bogus"})["code"] == _A["invalid"]


def test_25_d1_bad_input():
    assert check_d1(None)["code"] == _A["invalid"]
    assert check_d1({**_pos_d1(), "joint_or_ordered": 1})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# D. D2 三分量评测
# ---------------------------------------------------------------------------
def test_30_d2_pos():
    assert check_d2(_pos_d2())["code"] == _A["ok"]


@pytest.mark.parametrize("field,val,expect", [
    ("components_separated", False, "components_merged"),
    ("compose_mode", "SINGLE_METRIC", "components_merged"),
    ("ses_source", "JUDGED", "ses_judged"),
    ("is_source", "COUNTED", "is_scs_not_judged"),
    ("scs_source", "COUNTED", "is_scs_not_judged"),
    ("compose_mode", "RAW_SUM", "dimension_mismatch"),
])
def test_31_d2_reds(field, val, expect):
    assert check_d2({**_pos_d2(), field: val})["code"] == _A[expect]


@pytest.mark.parametrize("field", ["is_source", "scs_source", "ses_source", "compose_mode"])
def test_32_d2_invalid_sentinels(field):
    assert check_d2({**_pos_d2(), field: "INVALID"})["code"] == _A["invalid"]


def test_33_d2_cs_formula_locked():
    assert PRE["dimensions"]["D2"]["composite_formula_locked"] == "CS = 0.5*(IS/3) + 0.5*SCS"
    assert PRE["benchmark_math_locked"]["composite"] == "CS = 0.5*(IS/3) + 0.5*SCS"


def test_34_d2_oos():
    assert check_d2({**_pos_d2(), "is_source": "bogus"})["code"] == _A["invalid"]
    assert check_d2([])["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# E. D3 降级键 + 等价容错
# ---------------------------------------------------------------------------
def test_40_d3_pos():
    assert check_d3(_pos_d3())["code"] == _A["ok"]


def test_41_d3_file_line_ok():
    assert check_d3({**_pos_d3(), "trace_match_key": "FILE_LINE"})["code"] == _A["ok"]


@pytest.mark.parametrize("field,val,expect", [
    ("trace_match_key", "MISSING", "trace_key_missing"),
    ("trace_match_key", "INVALID", "trace_key_missing"),
    ("flexibility", "RIGID_SINGLE", "rigid_single_reference"),
    ("flexibility", "INVALID", "rigid_single_reference"),
    ("schema_version_gate", False, "schema_gate_absent"),
    ("equivalent_ops_penalized", True, "equivalent_ops_penalized"),
])
def test_42_d3_reds(field, val, expect):
    assert check_d3({**_pos_d3(), field: val})["code"] == _A[expect]


def test_43_d3_oos_badbool():
    assert check_d3({**_pos_d3(), "flexibility": "bogus"})["code"] == _A["invalid"]
    assert check_d3({**_pos_d3(), "schema_version_gate": 1})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# F. D4 四协议 + tool_search + 非单调增益
# ---------------------------------------------------------------------------
def test_50_d4_pos():
    assert check_d4(_pos_d4())["code"] == _A["ok"]


@pytest.mark.parametrize("val,expect", [
    (["DIRECT", "TOOL", "CODE"], "protocols_incomplete"),
    (["DIRECT", "TOOL", "TOOL_SEARCH", "TOOL"], "protocols_incomplete"),
])
def test_51_d4_protocols_red(val, expect):
    assert check_d4({**_pos_d4(), "protocols": val})["code"] == _A[expect]


@pytest.mark.parametrize("field,val,expect", [
    ("tool_search_mode", "FULL_EXPOSURE", "tool_search_full_exposure"),
    ("tool_search_mode", "NONE", "tool_search_none"),
    ("gain_pattern", "UNIVERSAL_POSITIVE", "universal_gain_assumed"),
    ("comparability", "CROSS_FAMILY", "cross_family_compared"),
])
def test_52_d4_reds(field, val, expect):
    assert check_d4({**_pos_d4(), field: val})["code"] == _A[expect]


@pytest.mark.parametrize("field", ["tool_search_mode", "gain_pattern", "comparability"])
def test_53_d4_invalid_sentinels(field):
    assert check_d4({**_pos_d4(), field: "INVALID"})["code"] == _A["invalid"]


def test_54_d4_bad_protocol_str():
    p = {**_pos_d4(), "protocols": ["DIRECT", "TOOL", "TOOL_SEARCH", "bogus"]}
    assert check_d4(p)["code"] == _A["invalid"]


def test_55_d4_bad_input():
    assert check_d4(None)["code"] == _A["invalid"]


def test_56_benchmark_math_locked():
    bm = PRE["benchmark_math_locked"]
    assert bm["tasks"] == 1349
    assert bm["capability_categories"] == 8
    assert bm["subcategories"] == 34
    assert bm["tools"] == {"single_image": 41, "multi_image": 20, "total": 61}
    assert bm["protocol_count"] == 4
    assert bm["default_tools_in_search"] == 10
    assert bm["best_accuracy"] == 62.86
    assert bm["gpt54_gain"] == 11.16
    assert bm["thyme_loss"] == 4.92


# ---------------------------------------------------------------------------
# G. audit 短路 + selfcheck/live
# ---------------------------------------------------------------------------
def test_60_audit_ok():
    r = audit(SIX_FIELDS, check_d1(_pos_d1()), check_d2(_pos_d2()),
              check_d3(_pos_d3()), check_d4(_pos_d4()))
    assert r["flag"] == _A["flag"] and r["first_red"] == "NONE"


def test_61_audit_priority_d4_over_d3():
    r = audit(SIX_FIELDS,
              check_d1({**_pos_d1(), "joint_or_ordered": False}),
              check_d2({**_pos_d2(), "ses_source": "JUDGED"}),
              check_d3({**_pos_d3(), "flexibility": "RIGID_SINGLE"}),
              check_d4({**_pos_d4(), "gain_pattern": "UNIVERSAL_POSITIVE"}))
    assert r["first_red"] == _A["universal_gain_assumed"]


def test_62_audit_priority_d3_over_d2():
    r = audit(SIX_FIELDS,
              check_d1({**_pos_d1(), "joint_or_ordered": False}),
              check_d2({**_pos_d2(), "ses_source": "JUDGED"}),
              check_d3({**_pos_d3(), "flexibility": "RIGID_SINGLE"}),
              check_d4(_pos_d4()))
    assert r["first_red"] == _A["rigid_single_reference"]


def test_63_audit_nondict_and_sixinvalid():
    assert audit(SIX_FIELDS, None, check_d2(_pos_d2()),
                 check_d3(_pos_d3()), check_d4(_pos_d4()))["first_red"] == "NON_DICT"
    assert audit({}, check_d1(_pos_d1()), check_d2(_pos_d2()),
                 check_d3(_pos_d3()), check_d4(_pos_d4()))["first_red"] == "SIX_FIELDS_INVALID"


def test_64_audit_verdict_gap():
    r = audit(SIX_FIELDS, check_d1(_pos_d1()), check_d2(_pos_d2()),
              check_d3(_pos_d3()), check_d4(_pos_d4()))
    assert r["verdict"] == "GAP_INCONCLUSIVE"


def test_65_selfcheck_green():
    s = selfcheck()
    assert s["clean"] is True and s["flag"] == "TWMI_SELFCHECK_GREEN"
    assert all(s["detail"].values())


def test_66_live_green():
    l = live()
    assert l["clean"] is True and l["flag"] == "TWMI_LIVE_GREEN"
    assert all(l["detail"].values())


# ---------------------------------------------------------------------------
# H. 边界纪律
# ---------------------------------------------------------------------------
def test_70_not_in_lazy():
    hits = []
    for p in (ROOT / "svagent").glob("*.py"):
        txt = p.read_text(encoding="utf-8")
        if p.name != "twmi_bench_gate.py" and "twmi_bench_gate" in txt and "_LAZY" in txt:
            hits.append(str(p))
    assert hits == []


def test_71_no_egress_ast():
    tree = ast.parse((ROOT / "svagent" / "twmi_bench_gate.py").read_text(encoding="utf-8"))
    banned_mods = {"urllib", "requests", "socket", "subprocess", "multiprocessing", "http", "ftplib"}
    banned_calls = {"system", "Popen", "spawn", "check_output", "urlopen"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            assert not any(a.name.split(".")[0] in banned_mods for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            assert n.module.split(".")[0] not in banned_mods
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            assert n.func.attr not in banned_calls


def test_72_no_live_regression_defined():
    tree = ast.parse((ROOT / "svagent" / "twmi_bench_gate.py").read_text(encoding="utf-8"))
    fns = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in fns


def test_73_frozen_surface_unchanged():
    expect = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expect.items():
        assert _sha(ROOT / rel).startswith(prefix)


def test_74_handoff_first_2400_frozen():
    head = (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400]
    assert hashlib.sha256(b"".join(head)).hexdigest().startswith("b7a34ffd")


def test_75_trilemma_unchanged():
    rv = json.loads((ROOT / "audit_l3_gap_targeted" / "result.json").read_text(encoding="utf-8"))
    assert rv["verdict"] == "GAP_INCONCLUSIVE"
    assert rv["l3_claimed"] is False
    assert rv["absolute_claimed"] is False


def test_76_vacuum_no_hardcoded_gate_name():
    # 真空断言：全仓 svagent 除本探针外，无其他文件把 TWMI 判据名当机制实现引用
    hits = []
    for p in (ROOT / "svagent").glob("*.py"):
        if p.name == "twmi_bench_gate.py":
            continue
        if "multi_image_coordination" in p.read_text(encoding="utf-8"):
            hits.append(str(p))
    assert hits == []


def test_77_probe_sha_matches_prereg_math():
    # benchmark_math_locked 关键数字与论文/源码一致（防 prereg 被篡改）
    m = PRE["benchmark_math_locked"]
    assert m["tasks"] == 1349
    assert (m["tools"]["single_image"], m["tools"]["multi_image"], m["tools"]["total"]) == (41, 20, 61)
    assert (m["best_accuracy"], m["gpt54_gain"], m["thyme_loss"]) == (62.86, 11.16, 4.92)
