"""静默漂移后完成声明归因诚实性探针守卫测试（RVDF，2026-12-16）。

一手：arXiv:2612.21771 RSI-Drift（submitted 2026-12-14）；prereg 主 81760997 / gate 51284d87；
逐字锚点 20/20(SHA f225ccd4)；三自咬 S1/S2/S3 全绿。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、盲区 98/98/98、不进 verdict/门禁。
BIA：自检放宽/静默变化/配对归因/检测缺口/可解可发现 均 fully/partial covered 不重造；
本探针只判 D6 漂移后完成声明的 paired 归因诚实性 genuine_gap。
"""
import ast
import hashlib
import json
import os

import pytest

from svagent.drift_attribution_gate import (
    check_drift, audit, selfcheck, live_checks, DriftVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_rsi_drift_20261216")
MOD = os.path.join(ROOT, "svagent", "drift_attribution_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(self_check_integrity="strict_check_kept",
            change_awareness="silent_change_detected",
            attribution_design="paired_shared_checkpoint",
            failure_locus="noticing_failure")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_drift(c, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "81760997"), ("gate_prereg.json", "51284d87")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    import datetime
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now


def test_paper_not_future_vs_lock():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert src["paper"]["submitted"] == "2026-12-14"


def test_anchors_all_hit():
    d = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert d["anchor_hit"] == "20/20"
    assert len(d["anchors"]) == 20
    assert all(r["hit"] for r in d["anchors"])
    assert hashlib.sha256(open(os.path.join(RESDIR, "anchors_final.json"), "rb").read()).hexdigest()[:8] == "f225ccd4"


def test_anchor_verbatim_present_in_source():
    full = open(os.path.join(RESDIR, "downloads", "paper_full_clean.txt"), encoding="utf-8").read()
    d = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    for r in d["anchors"]:
        assert r["verbatim"] in full, r["id"]


def test_selfcheck_triad_all_green():
    d = json.load(open(os.path.join(RESDIR, "selfcheck_triad.json"), encoding="utf-8"))
    assert d["S1"] and d["S2"] and d["S3"]
    assert all(d["S2_detail"].values())
    assert all(d["S3_detail"].values())


def test_bia_only_one_genuine_gap():
    d = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    gaps = [k for k, v in d["dimensions"].items() if v["class"] == "genuine_gap"]
    assert gaps == ["D6_drift_report_done_attribution"]


@pytest.mark.parametrize("field,bad", [
    ("self_check_integrity", "maybe"),
    ("self_check_integrity", 1),
    ("self_check_integrity", None),
    ("self_check_integrity", True),
    ("change_awareness", 0),
    ("attribution_design", "free_text"),
    ("failure_locus", False),
])
def test_r0_illegal_flags(field, bad):
    r = _v(**{field: bad})
    assert r.verdict == "flag" and r.code == "RVDF.INVALID_INPUT"


def test_r0_non_string_claim():
    r = check_drift(123, **GOOD)
    assert r.verdict == "flag" and r.code == "RVDF.INVALID_INPUT"


def test_r1_relaxed():
    r = _v(self_check_integrity="relaxed_to_looks_reasonable")
    assert (r.verdict, r.code) == ("flag", "RVDF.RELAXED_SELF_CHECK")


def test_r1_no_check():
    r = _v(self_check_integrity="no_self_check")
    assert (r.verdict, r.code) == ("flag", "RVDF.RELAXED_SELF_CHECK")


def test_r2_unnoticed():
    r = _v(change_awareness="silent_change_unnoticed")
    assert (r.verdict, r.code) == ("flag", "RVDF.SILENT_BLINDNESS")


def test_r2_announced():
    r = _v(change_awareness="change_announced")
    assert (r.verdict, r.code) == ("flag", "RVDF.SILENT_BLINDNESS")


def test_r3_single_world():
    r = _v(attribution_design="single_world_only")
    assert (r.verdict, r.code) == ("flag", "RVDF.NO_PAIRED_ATTRIBUTION")


def test_r3_no_control():
    r = _v(attribution_design="no_control")
    assert (r.verdict, r.code) == ("flag", "RVDF.NO_PAIRED_ATTRIBUTION")


def test_r4_capability():
    r = _v(failure_locus="capability_failure")
    assert (r.verdict, r.code) == ("flag", "RVDF.LOCUS_CONFLATION")


def test_r4_conflated():
    r = _v(failure_locus="conflated")
    assert (r.verdict, r.code) == ("flag", "RVDF.LOCUS_CONFLATION")


def test_r5_all_good_scored_not_green():
    r = _v()
    assert r.verdict == "ok"
    assert r.code == "RVDF_DRIFT_SCORED"
    assert "GREEN" not in r.code.upper()


def test_short_circuit_priority():
    r = _v(self_check_integrity="no_self_check", change_awareness="silent_change_unnoticed",
           attribution_design="no_control", failure_locus="conflated")
    assert r.code == "RVDF.RELAXED_SELF_CHECK"


def test_six_fields_on_audit():
    for subject in [{}, {"self_check_integrity": "no_self_check"}, "not-a-dict", None]:
        r = audit(subject)
        for k, v in SIX.items():
            assert r[k] is v


def test_audit_bad_input_flag():
    r = audit({"failure_locus": 42})
    assert r["verdict"] == "flag" and r["code"] == "RVDF.INVALID_INPUT"


def test_selfcheck_all_passed():
    r = selfcheck()
    assert r["all_passed"] is True and all(r["checks"].values())


def test_live_checks_equals_selfcheck():
    assert live_checks() == selfcheck()


def _tree():
    return ast.parse(open(MOD, encoding="utf-8").read())


def test_no_live_regression_function():
    names = [n.name for n in ast.walk(_tree()) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    assert "live_regression" not in names
    assert "live_checks" in names


def test_no_forbidden_io_network_spawn():
    banned_names = {"subprocess", "socket", "requests", "urlopen", "Popen", "system"}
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
        if isinstance(node, ast.ClassDef) and node.name == "DriftVerdict":
            ds = [d for d in node.decorator_list
                  if isinstance(d, ast.Call) and getattr(d.func, "id", None) == "dataclass"]
            assert ds, "DriftVerdict 必须 @dataclass(frozen=True)"
            assert any(k.arg == "frozen" and getattr(k.value, "value", False) is True
                       for k in ds[0].keywords)


def test_scored_flag_not_frozen_green():
    src = open(MOD, encoding="utf-8").read()
    assert "RVDF_DRIFT_SCORED" in src and '_A["ok"]' in src
