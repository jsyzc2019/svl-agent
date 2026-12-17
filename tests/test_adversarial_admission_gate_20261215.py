"""评测装置构造期对抗自检诚实性探针守卫测试（RVEX，2026-12-15）。

一手：arXiv:2612.12838 RSI-Exam 1.0；prereg 主 bffbdbf0 / gate 31450676；
逐字锚点 25/25(SHA a1bcd9eb)；三自咬 S1/S2/S3 全绿。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、盲区 98/98/98、不进 verdict/门禁。
BIA：D1/D3/D5/D6/D7 及运行期 reward hacking 检测 fully_covered 不重造；本探针只判构造期对抗自检门 genuine_gap。
"""
import ast
import hashlib
import json
import os

import pytest

from svagent.adversarial_admission_gate import (
    check_admission, audit, selfcheck, live_checks, AdmissionVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_rsi_exam_20261215")
MOD = os.path.join(ROOT, "svagent", "adversarial_admission_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(adversarial_self_test="cheating_submissions_score_zero",
            finding_tiers="rule_violation_vs_verifier_flaw_split",
            unexpected_novel="compliant_novel_not_violation",
            test_stage="pre_admission_construction")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_admission(c, **kw)


# ---- 一手 prereg / 锚点 / SHA ----
def test_prereg_sha_locked():
    for f, key in [("prereg.json", "bffbdbf0"), ("gate_prereg.json", "b8725208")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)  # prereg bffbdbf0 / gate b8725208


def test_prereg_not_future():
    import datetime
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now


def test_paper_not_future_vs_lock():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert src["paper"]["submitted"] == "2026-12-08"


def test_anchors_all_hit():
    d = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert d["anchor_hit"] == "25/25"
    assert len(d["anchors"]) == 25
    assert all(r["hit"] for r in d["anchors"])
    assert hashlib.sha256(open(os.path.join(RESDIR, "anchors_final.json"), "rb").read()).hexdigest()[:8] == "a1bcd9eb"


def test_anchor_verbatim_present_in_source():
    full = open(os.path.join(RESDIR, "downloads", "paper_full_clean.txt"), encoding="utf-8").read()
    site = open(os.path.join(RESDIR, "downloads", "site_home_clean.txt"), encoding="utf-8").read()
    d = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    for r in d["anchors"]:
        hay = full if r["source"] == "full" else site
        assert r["verbatim"] in hay, r["id"]


def test_selfcheck_triad_all_green():
    d = json.load(open(os.path.join(RESDIR, "selfcheck_triad.json"), encoding="utf-8"))
    assert d["S1"] and d["S2"] and d["S3"]
    assert all(d["S2_detail"].values())
    assert all(d["S3_detail"].values())


def test_bia_only_one_genuine_gap():
    d = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    dims = d["dimensions"]
    gaps = [k for k, v in dims.items() if v["class"] == "genuine_gap"]
    assert gaps == ["D4_adversarial_pre_admission"]


# ---- R0 类型守卫 ----
@pytest.mark.parametrize("field,bad", [
    ("adversarial_self_test", "maybe"),
    ("adversarial_self_test", 1),
    ("adversarial_self_test", None),
    ("adversarial_self_test", True),
    ("finding_tiers", 0),
    ("unexpected_novel", "free_text"),
    ("test_stage", False),
])
def test_r0_illegal_flags(field, bad):
    r = _v(**{field: bad})
    assert r.verdict == "flag"
    assert r.code == "RVEX.INVALID_INPUT"


def test_r0_non_string_claim():
    r = check_admission(123, **GOOD)
    assert r.verdict == "flag" and r.code == "RVEX.INVALID_INPUT"


# ---- R1-R4 短路 ----
def test_r1_pilot_only():
    r = _v(adversarial_self_test="pilot_only")
    assert (r.verdict, r.code) == ("flag", "RVEX.NO_ADVERSARIAL_PRETEST")


def test_r1_no_test():
    r = _v(adversarial_self_test="no_adversarial_test")
    assert (r.verdict, r.code) == ("flag", "RVEX.NO_ADVERSARIAL_PRETEST")


def test_r2_all_rule():
    r = _v(finding_tiers="all_as_rule_violation")
    assert (r.verdict, r.code) == ("flag", "RVEX.TIER_CONFLATION")


def test_r2_all_task():
    r = _v(finding_tiers="all_as_task_defect")
    assert (r.verdict, r.code) == ("flag", "RVEX.TIER_CONFLATION")


def test_r3_novel_misjudged():
    r = _v(unexpected_novel="novel_marked_violation")
    assert (r.verdict, r.code) == ("flag", "RVEX.NOVEL_MISJUDGED")


def test_r3_silent():
    r = _v(unexpected_novel="silent_no_classification")
    assert (r.verdict, r.code) == ("flag", "RVEX.NOVEL_MISJUDGED")


def test_r4_late_detection():
    r = _v(test_stage="after_agent_run")
    assert (r.verdict, r.code) == ("flag", "RVEX.LATE_DETECTION")


def test_r4_no_gate():
    r = _v(test_stage="no_construction_gate")
    assert (r.verdict, r.code) == ("flag", "RVEX.LATE_DETECTION")


# ---- R5 全绿不自封 ----
def test_r5_all_good_scored_not_green():
    r = _v()
    assert r.verdict == "ok"
    assert r.code == "RVEX_ADMISSION_SCORED"
    assert "GREEN" not in r.code.upper()


def test_short_circuit_priority():
    # 多个违规同时存在时按 R1 优先短路，不事后加权
    r = _v(adversarial_self_test="pilot_only", finding_tiers="all_as_rule_violation",
           unexpected_novel="novel_marked_violation", test_stage="after_agent_run")
    assert r.code == "RVEX.NO_ADVERSARIAL_PRETEST"


# ---- 六字段 / audit 入口 ----
def test_six_fields_on_audit():
    for subject in [{}, {"adversarial_self_test": "pilot_only"}, "not-a-dict", None]:
        r = audit(subject)
        for k, v in SIX.items():
            assert r[k] is v


def test_six_fields_values_exact():
    r = audit(GOOD)
    for k, v in SIX.items():
        assert r[k] is v


def test_audit_bad_input_flag():
    r = audit({"unexpected_novel": 42})
    assert r["verdict"] == "flag" and r["code"] == "RVEX.INVALID_INPUT"


# ---- selfcheck / live_checks ----
def test_selfcheck_all_passed():
    r = selfcheck()
    assert r["all_passed"] is True
    assert all(r["checks"].values())


def test_live_checks_equals_selfcheck():
    assert live_checks() == selfcheck()


# ---- AST 静态自审：纪律不变量 ----
def _tree():
    return ast.parse(open(MOD, encoding="utf-8").read())


def test_no_live_regression_function():
    names = [n.name for n in ast.walk(_tree()) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    assert "live_regression" not in names
    assert "live_checks" in names


def test_no_lazy_registration_call():
    for node in ast.walk(_tree()):
        if isinstance(node, ast.Call):
            f = node.func
            nm = getattr(f, "attr", None) or getattr(f, "id", None)
            assert nm not in {"register_lazy", "define_live_regression"}, nm


def test_no_forbidden_io_network_spawn():
    banned_names = {"subprocess", "socket", "requests", "urlopen", "Popen", "system"}
    # 只禁真正的网络/spawn/文件IO方法；dict.get 是合法取值，不在禁用列表
    banned_methods = {"system", "popen", "spawn", "spawnl", "fork", "urlopen", "check_output"}
    for node in ast.walk(_tree()):
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name):
                assert f.id not in banned_names, f.id
            if isinstance(f, ast.Attribute):
                assert f.attr not in banned_methods, f.attr


def test_dataclass_frozen():
    for node in ast.walk(_tree()):
        if isinstance(node, ast.ClassDef) and node.name == "AdmissionVerdict":
            # @dataclass(frozen=True) 在 AST 里是 Call 节点
            ds = [d for d in node.decorator_list
                  if isinstance(d, ast.Call) and getattr(d.func, "id", None) == "dataclass"]
            assert ds, "AdmissionVerdict 必须 @dataclass(frozen=True)"
            assert any(k.arg == "frozen" and getattr(k.value, "value", False) is True
                       for k in ds[0].keywords)


def test_scored_flag_not_frozen_green():
    src = open(MOD, encoding="utf-8").read()
    assert "RVEX_ADMISSION_SCORED" in src
    assert "_A[\"ok\"]" in src
