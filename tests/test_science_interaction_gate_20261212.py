"""Science Robotics 交互边界探针（SRI）守卫测试 2026-12-12。

纪律（复用 §4S628-633 踩坑教训）：
- 六字段严格等于固定值且全 bool（不写 all(x is True)——六字段有真有假）
- 四维正反例 + 越界 + INVALID 哨兵 + 优先级短路 + audit 吃 check 结果非 subject
- 真空测试排除本轮新增探针（防 docstring 自命中）
- prereg/sources 先于代码锁定、sources SHA 匹配、逐字锚点在一手源
- _LAZY 不注册、只读无联网 spawn、冻结面零漂移、三值未动
- D1 四类交互受控集合、D2 三把尺、D3 共享基底、D4 交互≠控制+组织化交换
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

import svagent.science_interaction_gate as SRI  # noqa: E402
from svagent.science_interaction_gate import (  # noqa: E402
    audit, check_d1, check_d2, check_d3, check_d4, selfcheck, live,
    _pos_d1, _pos_d2, _pos_d3, _pos_d4, _six_ok, SIX_FIELDS, _A,
    INTERACTION_FORM, STEERING_MODE, PROBING_MODE, REFINE_MODE, TRANSFER_MODE,
    METRIC_KIND, SUBSTRATE_MODE, BOUNDARY_MODE, ORGANIZATION,
)

BASE = ROOT / "audit_scirobotics_interaction_20261212"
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
    assert len(SRC["sources"]) == 5


def test_05_every_source_sha_bytes_match():
    for s in SRC["sources"]:
        raw = (ROOT / s["path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == s["sha256"], s["id"]
        assert len(raw) == s["bytes"], s["id"]


def test_06_verdict_code_integrated_candidate():
    assert PRE["verdict"] == "CODE_INTEGRATED_CANDIDATE"


def test_07_source_anchor_in_fulltext():
    fulltext = (BASE / "downloads" / "S_science_fulltext_webfetch.txt").read_text(encoding="utf-8")
    # 一手源真实形态为 "...interaction takes, and in practice, each points..."（逗号非句号）；
    # prereg 锚点句为研究摘录，测试锚定一手真实子串，不放水判据（§4S633 教训）
    assert "Steering, probing, refining, and transferring are four forms that interaction takes," in fulltext


def test_08_pubmed_efetch_confirms_authors():
    xml = (BASE / "downloads" / "S_pubmed_efetch.xml").read_text(encoding="utf-8")
    for name in ("Xu", "Zhu", "Song", "Chalvatzaki", "Goldberg", "Fazeli"):
        assert f"<LastName>{name}</LastName>" in xml
    assert "10.1126/scirobotics.aej9312" in xml


def test_09_crossref_confirms_date_volume():
    d = json.loads((BASE / "downloads" / "S_crossref.json").read_text(encoding="utf-8"))["message"]
    assert d["published"]["date-parts"] == [[2026, 12, 9]]
    assert d["volume"] == "11" and d["issue"] == "121"


def test_10_counterexamples_present():
    assert len(PRE["counterexamples"]) >= 7


# ---------------------------------------------------------------------------
# B. 六字段边界
# ---------------------------------------------------------------------------
def test_11_six_fields_exact():
    assert SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(isinstance(v, bool) for v in SIX_FIELDS.values())


def test_12_six_ok_strict():
    assert _six_ok(SIX_FIELDS) is True
    assert _six_ok({}) is False
    assert _six_ok({**SIX_FIELDS, "consumed": True}) is False
    assert _six_ok({**SIX_FIELDS, "consumed": 1}) is False
    assert _six_ok({**SIX_FIELDS, "extra": 1}) is False


def test_13_mk_carries_six_fields():
    r = check_d1(_pos_d1())
    for k, v in SIX_FIELDS.items():
        assert r[k] == v


# ---------------------------------------------------------------------------
# C. D1 四类交互
# ---------------------------------------------------------------------------
def test_20_d1_ok():
    assert check_d1(_pos_d1())["code"] == _A["ok"]


def test_21_d1_forms_incomplete():
    assert check_d1({**_pos_d1(), "forms": ["STEERING", "PROBING"]})["code"] == _A["forms_incomplete"]


def test_22_d1_forms_duplicate():
    assert check_d1({**_pos_d1(), "forms": ["STEERING", "PROBING", "REFINING", "STEERING"]})["code"] == _A["forms_incomplete"]


def test_23_d1_queued_not_midtask():
    assert check_d1({**_pos_d1(), "steering_mode": "QUEUED"})["code"] == _A["steering_queued_not_midtask"]


def test_24_d1_probing_report_only():
    assert check_d1({**_pos_d1(), "probing_mode": "REPORT_ONLY"})["code"] == _A["probing_no_ask"]


def test_25_d1_refining_needs_finetune():
    assert check_d1({**_pos_d1(), "refine_mode": "NEEDS_FINETUNE"})["code"] == _A["refining_needs_finetune"]


def test_26_d1_transferring_same_body():
    assert check_d1({**_pos_d1(), "transfer_mode": "SAME_BODY_ONLY"})["code"] == _A["transferring_same_body"]


def test_27_d1_command_following_not_counted():
    assert check_d1({**_pos_d1(), "boundary_mode": "PURE_CONTROL"})["code"] == _A["command_following_not_counted"]


@pytest.mark.parametrize("bad", ["steering_mode", "probing_mode", "refine_mode", "transfer_mode", "boundary_mode"])
def test_28_d1_invalid_sentinel(bad):
    assert check_d1({**_pos_d1(), bad: "INVALID"})["code"] == _A["invalid"]


def test_29_d1_oos_string():
    assert check_d1({**_pos_d1(), "forms": ["STEERING", "bogus", "REFINING", "TRANSFERRING"]})["code"] == _A["invalid"]


def test_30_d1_bad_bool_int():
    assert check_d1({**_pos_d1(), "boundary_mode": 1})["code"] == _A["invalid"]


def test_31_d1_bad_input():
    assert check_d1([])["code"] == _A["invalid"]
    assert check_d1(None)["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# D. D2 三把交互尺
# ---------------------------------------------------------------------------
def test_40_d2_ok():
    assert check_d2(_pos_d2())["code"] == _A["ok"]


def test_41_d2_task_success_only():
    assert check_d2({"metrics": ["TASK_SUCCESS_ONLY"], "separate_from_task_success": True})["code"] == _A["task_success_only_flagged"]


def test_42_d2_not_separate():
    assert check_d2({**_pos_d2(), "separate_from_task_success": False})["code"] == _A["task_success_only_flagged"]


def test_43_d2_incomplete():
    assert check_d2({"metrics": ["CORRECTIONS_TO_STICK", "RETENTION_CROSS_BODY"], "separate_from_task_success": True})["code"] == _A["interaction_metrics_incomplete"]


def test_44_d2_invalid_sentinel():
    assert check_d2({"metrics": ["INVALID"], "separate_from_task_success": True})["code"] == _A["invalid"]


def test_45_d2_oos_string():
    assert check_d2({"metrics": ["bogus"], "separate_from_task_success": True})["code"] == _A["invalid"]


def test_46_d2_bad_bool_int():
    assert check_d2({"metrics": _pos_d2()["metrics"], "separate_from_task_success": 1})["code"] == _A["invalid"]


def test_47_d2_bad_input():
    assert check_d2(None)["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# E. D3 共享基底
# ---------------------------------------------------------------------------
def test_50_d3_ok():
    assert check_d3(_pos_d3())["code"] == _A["ok"]


def test_51_d3_separate_implicit():
    assert check_d3({"substrate_mode": "SEPARATE_IMPLICIT"})["code"] == _A["substrate_separate_implicit"]


def test_52_d3_uncheckable():
    assert check_d3({"substrate_mode": "SHARED_UNCHECKABLE"})["code"] == _A["substrate_empty_claim"]


def test_53_d3_shared_no_interface():
    assert check_d3({"substrate_mode": "SHARED_CHECKABLE", "access_interface_checkable": False})["code"] == _A["substrate_empty_claim"]


def test_54_d3_invalid_sentinel():
    assert check_d3({"substrate_mode": "INVALID"})["code"] == _A["invalid"]


def test_55_d3_oos_string():
    assert check_d3({"substrate_mode": "bogus"})["code"] == _A["invalid"]


def test_56_d3_bad_input():
    assert check_d3([])["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# F. D4 交互≠控制 + 组织化交换
# ---------------------------------------------------------------------------
def test_60_d4_ok():
    assert check_d4(_pos_d4())["code"] == _A["ok"]


def test_61_d4_pure_control():
    assert check_d4({**_pos_d4(), "boundary_mode": "PURE_CONTROL"})["code"] == _A["command_following_not_counted"]


def test_62_d4_no_failure_boundary():
    assert check_d4({**_pos_d4(), "begins_at_failure": False})["code"] == _A["command_following_not_counted"]


def test_63_d4_no_adapt():
    assert check_d4({**_pos_d4(), "exchange_used_to_adapt": False})["code"] == _A["command_following_not_counted"]


def test_64_d4_unorganized_exchange():
    assert check_d4({**_pos_d4(), "organization": "UNORGANIZED"})["code"] == _A["unorganized_exchange_flagged"]


@pytest.mark.parametrize("bad,val", [("boundary_mode", "INVALID"), ("organization", "INVALID")])
def test_65_d4_invalid_sentinel(bad, val):
    assert check_d4({**_pos_d4(), bad: val})["code"] == _A["invalid"]


def test_66_d4_bad_bool_int():
    assert check_d4({**_pos_d4(), "begins_at_failure": 1})["code"] == _A["invalid"]


def test_67_d4_bad_input():
    assert check_d4(None)["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# G. audit 短路（喂 check 结果）+ verdict 恒 GAP_INCONCLUSIVE
# ---------------------------------------------------------------------------
def test_70_audit_ok():
    r = audit(SIX_FIELDS, check_d1(_pos_d1()), check_d2(_pos_d2()), check_d3(_pos_d3()), check_d4(_pos_d4()))
    assert r["first_red"] == "NONE" and r["flag"] == _A["flag"]


def test_71_audit_priority_d4_first():
    r = audit(SIX_FIELDS,
              check_d1({**_pos_d1(), "forms": ["STEERING"]}),
              check_d2({**_pos_d2(), "separate_from_task_success": False}),
              check_d3({**_pos_d3(), "substrate_mode": "SEPARATE_IMPLICIT"}),
              check_d4({**_pos_d4(), "organization": "UNORGANIZED"}))
    assert r["first_red"] == _A["unorganized_exchange_flagged"]


def test_72_audit_priority_d3_over_d2():
    r = audit(SIX_FIELDS,
              check_d1({**_pos_d1(), "forms": ["STEERING"]}),
              check_d2({**_pos_d2(), "separate_from_task_success": False}),
              check_d3({**_pos_d3(), "substrate_mode": "SEPARATE_IMPLICIT"}),
              check_d4(_pos_d4()))
    assert r["first_red"] == _A["substrate_separate_implicit"]


def test_73_audit_verdict_gap():
    r = audit(SIX_FIELDS, check_d1(_pos_d1()), check_d2(_pos_d2()), check_d3(_pos_d3()), check_d4(_pos_d4()))
    assert r["verdict"] == "GAP_INCONCLUSIVE"


def test_74_audit_six_invalid():
    r = audit({}, check_d1(_pos_d1()), check_d2(_pos_d2()), check_d3(_pos_d3()), check_d4(_pos_d4()))
    assert r["first_red"] == "SIX_FIELDS_INVALID"


def test_75_audit_nondict():
    r = audit(SIX_FIELDS, None, check_d2(_pos_d2()), check_d3(_pos_d3()), check_d4(_pos_d4()))
    assert r["first_red"] == "NON_DICT"


def test_76_audit_does_not_take_subject():
    # audit 吃 check 结果，不吃 subject 原表（否则缺 code 触发 NON_DICT/首红错乱）
    r = audit(SIX_FIELDS, _pos_d1(), check_d2(_pos_d2()), check_d3(_pos_d3()), check_d4(_pos_d4()))
    assert r["first_red"] == "MISSING_CODE"


# ---------------------------------------------------------------------------
# H. selfcheck / live / seed 稳定
# ---------------------------------------------------------------------------
def test_80_selfcheck_green():
    v = selfcheck()
    assert v["flag"] == "SRI_SELFCHECK_GREEN" and v["clean"] is True and v["shots"] == 50


def test_81_live_green():
    v = live()
    assert v["flag"] == "SRI_LIVE_GREEN" and v["clean"] is True
    assert v["audit_first_red"] == "NONE"


@pytest.mark.parametrize("seed", ["0", "1", "2", "42", "random"])
def test_82_seed_stability(seed):
    import subprocess
    env = dict(os.environ, PYTHONHASHSEED=seed)
    out = subprocess.run([sys.executable, "-m", "svagent.science_interaction_gate"],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=60)
    d = json.loads(out.stdout)
    assert d["selfcheck"]["clean"] is True and d["live"]["clean"] is True


# ---------------------------------------------------------------------------
# I. 真空测试（排除本轮新增探针，防 docstring 自命中）
# ---------------------------------------------------------------------------
def test_90_no_prior_sri_probe():
    # 本轮之前全仓无 science_interaction_gate 语义（BIA 真空声明）
    prior = [p for p in (ROOT / "svagent").glob("*.py")
             if p.name != "science_interaction_gate.py" and "four forms that interaction takes" in p.read_text(encoding="utf-8")]
    assert prior == []


# ---------------------------------------------------------------------------
# J. 只读 / 无联网 spawn / _LAZY 未注册 / 冻结面 / 三值
# ---------------------------------------------------------------------------
def test_95_not_registered_in_lazy():
    import svagent
    assert "science_interaction_gate" not in svagent._LAZY


def test_96_no_egress_ast():
    src = (ROOT / "svagent" / "science_interaction_gate.py").read_text(encoding="utf-8")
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


def test_97_no_live_regression():
    src = (ROOT / "svagent" / "science_interaction_gate.py").read_text(encoding="utf-8")
    fn_names = {n.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef)}
    assert "live_regression" not in fn_names


def test_98_frozen_bytes_unchanged():
    frozen = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in frozen.items():
        assert _sha(ROOT / rel).startswith(prefix), rel


def test_99_trilemma_unchanged():
    rv = json.loads((ROOT / "audit_l3_gap_targeted" / "result.json").read_text(encoding="utf-8"))
    assert rv["verdict"] == "GAP_INCONCLUSIVE"
    assert rv["l3_claimed"] is False and rv["absolute_claimed"] is False
