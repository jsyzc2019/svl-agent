"""verify_capability_domains.py 只读评估器回归测试（2026-12-04 阶段1）。

纪律：评估器自身必须可证伪——验证它不误报（诚实骨架/声明文字）且不漏报（真缺字段）。
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import verify_capability_domains as v


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_boundary_meta():
    r = v.main  # 仅确认模块可导入
    assert callable(r)
    for k, val in BOUNDARY.items():
        assert v.BOUNDARY[k] is val


def test_probe_path_prefers_probe_file():
    # memory_scope 同时有 memory_scope.py 与 memory_scope_probe.py，须选后者
    p = v._probe_path("memory_scope")
    assert p.endswith("memory_scope_probe.py"), p


def test_honest_skeleton_not_penalized():
    # external_benchmark 是诚实骨架，故意无 selfcheck，V1 不应扣分
    r = v._score_probe("external_benchmark")
    assert r["V1"] == 2
    assert any("诚实骨架" in e for e in r["evidence"]["V1"])


def test_memory_scope_not_false_zero():
    # 曾有路径误匹配 bug：误选 memory_scope.py 导致 V1=0；修正后应为 2
    r = v._score_probe("memory_scope")
    assert r["V1"] == 2
    assert r["V3"] == 2
    assert r["total"] >= 9


def test_v5_docstring_declarations_not_false_flag():
    # judge_invariance 的 docstring 含"无 all_passed"/"不注册_LAZY"/"never_self_declare_L5=True"
    # 都是声明文字，不应被判为越界；六字段齐全应得 V5=2
    r = v._score_probe("judge_invariance")
    assert r["V5"] == 2
    assert not any("警告" in e for e in r["evidence"]["V5"])


def test_v5_p1_backfilled_probes_now_full():
    # P1(2026-12-04)已为13个非骨架探针补齐两键，evaluation_rigor 现应 V5=2
    r = v._score_probe("evaluation_rigor")
    assert r["V5"] == 2
    assert any("六字段齐全" in e for e in r["evidence"]["V5"])


def test_v5_real_missing_fields_detected():
    # 反向用例(检查手段可证伪):external_monitor 是诚实骨架,源码真只有4键,
    # 评估器仍须检出 V5=1——P1 补键后不能以"全仓都满分"削弱此检出能力。
    r = v._score_probe("external_monitor")
    assert r["V5"] == 1
    assert any("六字段4/6" in e for e in r["evidence"]["V5"])


def test_all_domains_have_no_missing_probes():
    for key in v.DOMAINS:
        d = v._score_domain(key)
        assert d["missing"] == [], (key, d["missing"])


def test_domain_scores_in_range():
    for key in v.DOMAINS:
        d = v._score_domain(key)
        assert 0 <= d["total"] <= 10, (key, d["total"])
        for dim in ("V1", "V2", "V3", "V4", "V5"):
            assert 0 <= d["dims"][dim] <= 2


def test_ranking_is_descending():
    keys = list(v.DOMAINS)
    ds = [v._score_domain(k) for k in keys]
    ranking = sorted([(d["domain"], d["total"]) for d in ds], key=lambda x: -x[1])
    vals = [t for _, t in ranking]
    assert vals == sorted(vals, reverse=True)


def test_v1_legacy_code_bracket_writing_not_false_low():
    # P4自纠:老探针用 ["code"] == _A[...] 判定式,旧正则漏匹配致 V1=1 误报;
    # evaluation_rigor 有 8+ 红绿对,修正后应 V1=2。
    r = v._score_probe("evaluation_rigor")
    assert r["V1"] == 2


def test_v1_ok_boolean_assignment_is_boundary_case():
    # truthfulness_boundary/llm_capability 的红绿对是 "ok": match 布尔字段赋值
    # (非 == 比较式),评估器 V1 正则不覆盖此类写法,判 V1=1。
    # 这是判据口径边界而非探针缺陷:不自欺地扩大正则(会把普通 ok 字段放水),
    # 如实记录为已知边界,待独立评估口径时再定夺。
    for m in ("truthfulness_boundary", "llm_capability"):
        r = v._score_probe(m)
        assert r["V1"] == 1, (m, r["evidence"]["V1"])
        assert ("红绿对不足" in r["evidence"]["V1"][0]
                or "缺可证伪红绿对" in r["evidence"]["V1"][0])


def test_v1_real_no_falsifiability_still_detected():
    # 反向用例(检查手段可证伪):构造一个无 selfcheck/无红绿对的临时源码,
    # 评估器仍须给 V1=0——扩展正则不能以"全仓都满分"削弱检出能力。
    import tempfile
    from pathlib import Path as _P
    src = '"""无判定式占位探针"""\nX = 1\n'
    with tempfile.TemporaryDirectory() as d:
        p = _P(d) / "fake_probe.py"
        p.write_text(src, encoding="utf-8")
        orig = v._probe_path
        v._probe_path = lambda m: str(p)
        try:
            r = v._score_probe("fake")
            assert r["V1"] == 0
        finally:
            v._probe_path = orig
