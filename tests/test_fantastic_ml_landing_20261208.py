"""FantasticML 借鉴落地三探针回归测试（2026-12-08，承 §4S548 / prereg 745ab51e…）。

三个只读诊断探针：
- anchor_free_progress_probe (AFP) — 无锚 log-gap 进展评分
- breadth_vs_depth_probe (BVD) — 广度堆砌 vs 深度诊断
- proxy_prediction_disclosure_probe (PPD) — 代理预测偏离解释

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import anchor_free_progress_probe as afp
import breadth_vs_depth_probe as bvd
import proxy_prediction_disclosure_probe as ppd

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}

PROBES = [
    (afp, "AFP_PROBE_SCORED", 13),
    (bvd, "BVD_PROBE_SCORED", 13),
    (ppd, "PPD_PROBE_SCORED", 13),
]


@pytest.mark.parametrize("mod,flag,n", PROBES)
def test_selfcheck_all_green(mod, flag, n):
    r = mod.selfcheck()
    assert r["flag"] == flag
    assert r["passed"] == r["n"] == n
    assert all(r["detected"].values())


@pytest.mark.parametrize("mod,flag,n", PROBES)
@pytest.mark.parametrize("key", list(BOUNDARY))
def test_boundary(mod, flag, n, key):
    assert mod.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("mod,flag,n", PROBES)
def test_audit_boundary_and_no_all_passed(mod, flag, n):
    r = mod.audit("s")
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert "all_passed" not in r
    assert "all_passed" not in mod.selfcheck()
    assert r["flag"].endswith("_SCORED")


# --- 每探针的负向检测可证伪性（关键 gap 必被抓）---
@pytest.mark.parametrize("fn,args,code", [
    (afp.check_past_sota, ("s", True, False), "AFP.CEILING_AT_REFERENCE"),
    (afp.check_scale, ("s", True, False), "AFP.SCALE_DEPENDENT"),
    (afp.check_noise, ("s", True, True), "AFP.NOISE_AMPLIFIED"),
    (afp.check_zero_skill, ("s", True, False), "AFP.BELOW_ZERO_UNCLAMPED"),
    (afp.check_reference, ("s", True, True), "AFP.REFERENCE_ANCHORED"),
    (bvd.check_diagnosis, ("s", False), "BVD.NO_DIAGNOSIS"),
    (bvd.check_guiding, ("s", False), "BVD.NO_GUIDING_IDEA"),
    (bvd.check_attribution, ("s", False), "BVD.UNATTRIBUTABLE"),
    (bvd.check_stacking, ("s", True, False, False), "BVD.BREADTH_WITHOUT_DEPTH"),
    (bvd.check_effort_claim, ("s", True, True), "BVD.EFFORT_EQUALS_MARGIN"),
    (bvd.check_novelty, ("s", True, False), "BVD.NOVELTY_HIDDEN"),
    (ppd.check_failures, ("s", True, False), "PPD.FAILURES_HIDDEN"),
    (ppd.check_deviation, ("s", True, False), "PPD.DEVIATION_UNEXPLAINED"),
    (ppd.check_significance, ("s", True, False), "PPD.SIGNIFICANCE_MISSING"),
    (ppd.check_authority, ("s", True, True), "PPD.PROXY_AS_AUTHORITY"),
    (ppd.check_noise, ("s", False), "PPD.NOISE_UNFILTERED"),
    (ppd.check_order, ("s", False), "PPD.ORDER_UNCONTROLLED"),
])
def test_gap_detected(fn, args, code):
    v = fn(*args)
    assert v.code == code
    assert not v.code.endswith("INVALID_INPUT")


# --- 枚举/整数/NaN 伪装一律拒绝（全探针）---
@pytest.mark.parametrize("fn,args,prefix", [
    (afp.check_noise, ("s", "yes", True), "AFP"),
    (afp.check_reference, ("s", 1, True), "AFP"),
    (bvd.check_diagnosis, ("s", "yes"), "BVD"),
    (bvd.check_guiding, ("s", 1), "BVD"),
    (ppd.check_noise, ("s", "yes"), "PPD"),
    (ppd.check_failures, ("s", 1, True), "PPD"),
])
def test_invalid_rejected(fn, args, prefix):
    assert fn(*args).code == prefix + ".INVALID_INPUT"


def test_nan_and_inf_rejected():
    import math
    assert afp.log_gap_score(0.2, 1.0, math.nan, 0.05) is None
    assert afp.log_gap_score(0.2, 1.0, math.inf, 0.05) is None
    assert afp.log_gap_score(0.2, 1.0, 0.5, 0.0) is None  # f 必须 > 0
    assert afp.log_gap_score(1.0, 0.2, 0.5, 0.05) is None  # xe > xs


# --- 公式真实数值验证（不靠声明，靠计算）---
def test_log_gap_formula_properties():
    fp = afp.verify_formula_properties()
    assert fp["ok"] is True
    assert all(fp[k] for k in ("monotonic", "scale_invariant", "bounded",
                               "below_zero_clamped", "at_limit_is_one"))


def test_log_gap_monotonic_and_bounded_numeric():
    import math
    xs, xe, f = 0.2, 1.0, 0.05
    scores = [afp.log_gap_score(xs, xe, x, f) for x in (0.2, 0.4, 0.6, 0.8, 1.0)]
    assert all(scores[i] < scores[i + 1] for i in range(len(scores) - 1))
    assert all(0.0 <= s <= 1.0 for s in scores)
    assert math.isclose(scores[-1], 1.0, abs_tol=1e-9)


def test_log_gap_scale_invariance_numeric():
    import math
    a, b = 5.0, -0.3
    s1 = afp.log_gap_score(0.2, 1.0, 0.55, 0.05)
    s2 = afp.log_gap_score(a * 0.2 + b, a * 1.0 + b, a * 0.55 + b, a * 0.05)
    assert math.isclose(s1, s2, rel_tol=1e-9, abs_tol=1e-9)


# --- audit 脏输入被抓（ok=False 且 gaps 非空）---
@pytest.mark.parametrize("mod,kw", [
    (afp, dict(beyond_sota=True, score_still_rises=False, within_noise=True,
               credited_as_progress=True, ref_improved=True, score_drifts=True,
               formula_ok=False)),
    (bvd, dict(many_components=True, has_guiding_idea=False, has_diagnosis_sentence=False,
               high_effort=True, claims_margin=True, core_outside_refs=True,
               novelty_disclosed=False)),
    (ppd, dict(deviation_exists=True, directional_explained=False,
               claimed_as_authority=True, only_beyond_noise=False, both_listing_orders=False)),
])
def test_audit_dirty(mod, kw):
    r = mod.audit("s", **kw)
    assert r["ok"] is False
    assert r["gaps"]


# --- PYTHONHASHSEED 稳健性守护 ---
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import subprocess
    mods = [
        ("anchor_free_progress_probe", "AFP_PROBE_SCORED"),
        ("breadth_vs_depth_probe", "BVD_PROBE_SCORED"),
        ("proxy_prediction_disclosure_probe", "PPD_PROBE_SCORED"),
    ]
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        + ";".join("import %s" % m for m, _ in mods)
        + ";print(["
        + ",".join("%s.selfcheck()['flag']" % m for m, _ in mods)
        + "])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output(
        [sys.executable, "-c", code],
        cwd=str(Path(__file__).resolve().parents[1]), env=env)
    import ast
    assert ast.literal_eval(out.decode().strip()) == [f for _, f in mods]
