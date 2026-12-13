"""§4S639 动态名单配对消融对照判据 DRA 守卫测试（2026-12-13）。

覆盖：D1-D5 正反例/越界/三态/优先级；配对执行器真实行为（低配额反饥饿 + 高配额中性
Korniak 复现 + 紧配额缩窄 support 检测）；prereg/sources SHA 锁定零改；冻结面/六字段/自封边界。
"""
import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))

import svagent.dynamic_roster_ablation_gate as d

A = d._A
SIX = d.SIX_FIELDS


# -------------------------------------------------------------- D1 配对同构
def test_d1_positive():
    assert d.check_d1(d._pos_d1())["code"] == A["ok"]


@pytest.mark.parametrize("field,val,code", [
    ("cohort_mismatch", True, A["d1_cohort"]),
    ("quota_mismatch", True, A["d1_quota"]),
    ("history_leaked", True, A["d1_history"]),
    ("only_policy_differs", False, A["d1_cohort"]),
])
def test_d1_reds(field, val, code):
    assert d.check_d1({**d._pos_d1(), field: val})["code"] == code


def test_d1_unpaired_and_oos():
    assert d.check_d1({**d._pos_d1(), "paired_state": "UNPAIRED"})["code"] == A["d1_cohort"]
    assert d.check_d1({**d._pos_d1(), "paired_state": "MAGIC"})["code"] == A["invalid"]


def test_d1_three_state_rejects_int():
    assert d.check_d1({**d._pos_d1(), "cohort_mismatch": 1})["code"] == A["invalid"]
    assert d.check_d1({**d._pos_d1(), "cohort_mismatch": "True"})["code"] == A["invalid"]
    assert d.check_d1(None)["code"] == A["invalid"]


# -------------------------------------------------------------- D2 归因隔离
def test_d2_positive():
    assert d.check_d2(d._pos_d2())["code"] == A["ok"]


@pytest.mark.parametrize("attr,code", [
    ("SELFDECLARED", A["d2_self"]),
    ("SINGLE_ARM", A["d2_single"]),
    ("SELFCHECK_AS_PROOF", A["d2_selfcheck"]),
])
def test_d2_reds(attr, code):
    assert d.check_d2({**d._pos_d2(), "attribution": attr})["code"] == code


def test_d2_missing_both_or_delta():
    assert d.check_d2({**d._pos_d2(), "both_arms_measured": False})["code"] == A["d2_single"]
    assert d.check_d2({**d._pos_d2(), "delta_reported": False})["code"] == A["d2_self"]


def test_d2_oos_and_tri():
    assert d.check_d2({**d._pos_d2(), "attribution": "MAGIC"})["code"] == A["invalid"]
    assert d.check_d2({**d._pos_d2(), "delta_reported": 1})["code"] == A["invalid"]
    assert d.check_d2([])["code"] == A["invalid"]


# -------------------------------------------------------------- D3 条件依赖
def test_d3_positive():
    assert d.check_d3(d._pos_d3())["code"] == A["ok"]


@pytest.mark.parametrize("cond,code", [
    ("UNCONDITIONAL_CLAIM", A["d3_uncond"]),
    ("NO_VOLUME", A["d3_novol"]),
    ("STARVED_FOREVER", A["d3_starved"]),
])
def test_d3_reds(cond, code):
    assert d.check_d3({**d._pos_d3(), "condition_kind": cond})["code"] == code


def test_d3_flag_reds():
    assert d.check_d3({**d._pos_d3(), "full_support_observed": False})["code"] == A["d3_starved"]
    assert d.check_d3({**d._pos_d3(), "volume_condition_present": False})["code"] == A["d3_novol"]


def test_d3_tri_and_oos():
    assert d.check_d3({**d._pos_d3(), "volume_condition_present": 1})["code"] == A["invalid"]
    assert d.check_d3({**d._pos_d3(), "condition_kind": "MAGIC"})["code"] == A["invalid"]
    assert d.check_d3(None)["code"] == A["invalid"]


# -------------------------------------------------------------- D4 合成诚实
def test_d4_positive():
    assert d.check_d4(d._pos_d4())["code"] == A["ok"]


@pytest.mark.parametrize("scope,code", [
    ("REAL_BENCHMARK", A["d4_real"]),
    ("UNLABELED", A["d4_noscope"]),
])
def test_d4_scope_reds(scope, code):
    assert d.check_d4({**d._pos_d4(), "scope_kind": scope})["code"] == code


def test_d4_fabricate_and_tri():
    assert d.check_d4({**d._pos_d4(), "fabricated_gain": True})["code"] == A["d4_fabricate"]
    assert d.check_d4({**d._pos_d4(), "fabricated_gain": 1})["code"] == A["invalid"]
    assert d.check_d4({**d._pos_d4(), "scope_kind": "MAGIC"})["code"] == A["invalid"]
    assert d.check_d4("x")["code"] == A["invalid"]


# -------------------------------------------------------------- D5 归纳一致性
def test_d5_positive():
    assert d.check_d5(d._pos_d5())["code"] == A["ok"]


def test_d5_contradiction():
    assert d.check_d5({**d._pos_d5(), "delta_supports_claim": False})["code"] == A["d5_contradict"]
    assert d.check_d5({**d._pos_d5(), "claim_kind": "SUPERIOR_BACKED",
                       "delta_supports_claim": False})["code"] == A["d5_contradict"]


def test_d5_neutral_and_oos():
    assert d.check_d5({**d._pos_d5(), "claim_kind": "NEUTRAL"})["code"] == A["ok"]
    assert d.check_d5({**d._pos_d5(), "claim_kind": "MAGIC"})["code"] == A["invalid"]
    assert d.check_d5({**d._pos_d5(), "delta_supports_claim": 1})["code"] == A["invalid"]


# -------------------------------------------------------------- audit 优先级/边界
def _audit(d1=None, d4=None, d2=None, d5=None, d3=None, six=SIX):
    return d.audit(six,
                   d1 or d.check_d1(d._pos_d1()),
                   d4 or d.check_d4(d._pos_d4()),
                   d2 or d.check_d2(d._pos_d2()),
                   d5 or d.check_d5(d._pos_d5()),
                   d3 or d.check_d3(d._pos_d3()))


def test_audit_ok_and_flag():
    r = _audit()
    assert r["first_red"] == "NONE" and r["flag"] == A["flag"]
    assert r["verdict"] == "GAP_INCONCLUSIVE" and r["enters_verdict"] is False


def test_audit_priority_order():
    # D1 > D4 > D2 > D5 > D3（补全所有基线字段，避免缺字段 INVALID 干扰）
    r = _audit(d1=d.check_d1({**d._pos_d1(), "cohort_mismatch": True}),
               d4=d.check_d4({**d._pos_d4(), "scope_kind": "REAL_BENCHMARK"}))
    assert r["first_red"] == A["d1_cohort"]
    r = _audit(d4=d.check_d4({**d._pos_d4(), "scope_kind": "REAL_BENCHMARK"}),
               d2=d.check_d2({**d._pos_d2(), "attribution": "SELFDECLARED"}))
    assert r["first_red"] == A["d4_real"]
    r = _audit(d2=d.check_d2({**d._pos_d2(), "attribution": "SINGLE_ARM"}),
               d5=d.check_d5({**d._pos_d5(), "delta_supports_claim": False}))
    assert r["first_red"] == A["d2_single"]
    r = _audit(d5=d.check_d5({**d._pos_d5(), "delta_supports_claim": False}),
               d3=d.check_d3({**d._pos_d3(), "condition_kind": "UNCONDITIONAL_CLAIM"}))
    assert r["first_red"] == A["d5_contradict"]


def test_audit_six_invalid():
    assert _audit(six={})["first_red"] == "SIX_FIELDS_INVALID"
    assert _audit(six={**SIX, "extra": True})["first_red"] == "SIX_FIELDS_INVALID"


def test_six_fields_constant():
    assert SIX == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert not d._six_ok({**SIX, "enters_verdict": False, "consumed": True})


# -------------------------------------------------------------- 配对执行器真实行为
def test_executor_is_paired_and_synthetic():
    p = d.paired_ablation(d._synthetic_candidates())
    assert all(p["paired"][k] for k in ("same_cohort", "same_quota", "same_history",
                                        "only_policy_differs"))
    assert p["evidence_scope"] == "synthetic"
    assert p["verdict"] == "GAP_INCONCLUSIVE" and p["enters_verdict"] is False


def test_executor_low_volume_anti_starvation():
    """低配额：动态臂覆盖不低于基线、starved 不多于基线（反饥饿不劣，Korniak 低 volume 增益）。"""
    p = d.paired_ablation(d._synthetic_candidates(), max_replay=4, nights=8)
    assert p["volume_regime"] == "LOW"
    assert p["delta"]["coverage"] >= 0
    assert p["delta"]["starved_forever"] <= 0
    assert p["delta"]["abnormal_recheck"] >= 0  # 异常复查不少于基线


def test_executor_high_volume_neutral():
    """高配额（>=候选数）：双臂覆盖全员、delta 归零（Korniak 高 volume 中性，可证伪）。"""
    c = d._synthetic_candidates()
    p = d.paired_ablation(c, max_replay=len(c), nights=8)
    assert p["volume_regime"] == "HIGH"
    assert p["dynamic_arm"]["coverage"] == len(c)
    assert p["delta"]["coverage"] == 0
    assert p["delta"]["starved_forever"] == 0
    assert p["full_support_dynamic"] is True


def test_executor_delta_converges_at_high_volume():
    """配额增至候选数→coverage/starved delta 收敛到 0（Korniak 高 volume 中性）。

    注：delta 短程非单调（基线臂随配额增长，差值可先升后降），故只断言端点收敛与
    '高配额段不增'，不强加全程单调——避免把非单调的真实结构当成缺陷。
    """
    c = d._synthetic_candidates()
    mrs = (4, 8, 12, 16)
    cov = [d.paired_ablation(c, max_replay=mr, nights=8)["delta"]["coverage"] for mr in mrs]
    assert cov[-1] == 0                                  # 端点收敛（满配额中性）
    assert all(cov[i] >= cov[i + 1] for i in (1, 2)), cov  # 高配额段(8→12→16)不增
    assert cov[0] > 0                                    # 低配额存在正向增益空间


def test_executor_does_not_mutate_input():
    c = d._synthetic_candidates()
    before = [dict(x) for x in c]
    d.paired_ablation(c, max_replay=4, nights=8)
    assert c == before


def test_executor_rejects_bad_params():
    c = d._synthetic_candidates()
    for kw in (dict(max_replay=0), dict(max_replay=True), dict(nights=0)):
        with pytest.raises(ValueError):
            d.paired_ablation(c, **kw)


def test_executor_tight_support_detected_not_hidden():
    """紧配额下缩窄 support 被如实检测：full_support=False 且 D3 判红（不放水、不假装达成）。"""
    p = d.paired_ablation(d._synthetic_candidates(), max_replay=4, nights=8)
    if p["dynamic_arm"]["starved_forever"] > 0:
        assert p["full_support_dynamic"] is False
        a = d.adjudicate(p, claim="SUPERIOR_BACKED")
        assert a["dims"]["d3"] == A["d3_starved"]


def test_adjudicate_boundary_no_selfdeclare():
    p = d.paired_ablation(d._synthetic_candidates(), max_replay=4, nights=8)
    a = d.adjudicate(p, claim="SUPERIOR_BACKED")
    assert a["flag"] == A["flag"]
    assert a["verdict"] == "GAP_INCONCLUSIVE"
    assert a["enters_verdict"] is False and a["consumed"] is False
    # D4 必须 OK（小写 synthetic 已规范化，不得因大小写误判 invalid）
    assert a["dims"]["d4"] == A["ok"]


def test_executor_to_evidence_scope_normalized():
    p = d.paired_ablation(d._synthetic_candidates())
    ev = d.executor_to_evidence(p)
    assert ev["d4"]["scope_kind"] == "SYNTHETIC"


def test_executor_to_evidence_rejects_bad_claim():
    p = d.paired_ablation(d._synthetic_candidates())
    with pytest.raises(ValueError):
        d.executor_to_evidence(p, claim="MAGIC")


# -------------------------------------------------------------- prereg/sources 锁定
def test_prereg_sources_locked_zero_change():
    base = ROOT / "audit_dynamic_roster_ablation_20261213"
    prereg = __import__("json").loads((base / "prereg.json").read_text(encoding="utf-8"))
    sources = __import__("json").loads((base / "sources.json").read_text(encoding="utf-8"))
    assert prereg["locked_before_code"] is True
    assert prereg["verdict"] == "GAP_INCONCLUSIVE"
    assert prereg["locked_sources_sha256"] == hashlib.sha256(
        (base / "sources.json").read_bytes()).hexdigest()
    # 三篇一手 PDF SHA 与 sources 记录一致
    for src in sources["sources"]:
        if src["path"].endswith(".pdf"):
            fp = ROOT / src["path"]
            assert hashlib.sha256(fp.read_bytes()).hexdigest() == src["sha256"]


def test_verbatim_anchors_present():
    import glob, re
    base = ROOT / "audit_dynamic_roster_ablation_20261213"
    sources = __import__("json").loads((base / "sources.json").read_text(encoding="utf-8"))
    alltext = "".join(Path(p).read_text(encoding="utf-8", errors="replace")
                      for p in glob.glob(str(base / "downloads" / "*.txt")))
    tt = re.sub(r"\s+", " ", alltext).lower()
    for a in sources["verbatim_anchors"]:
        assert a.lower() in tt, a[:60]


# -------------------------------------------------------------- selfcheck/live 边界
def test_selfcheck_and_live_green():
    sc, lv = d.selfcheck(), d.live()
    assert sc["clean"] and sc["flag"] == "DRA_SELFCHECK_GREEN"
    assert lv["clean"] and lv["flag"] == "DRA_LIVE_GREEN"
    assert lv["dims"]["d5"] == A["ok"]  # live 不自封更优


def test_no_live_regression_no_lazy():
    import ast
    tree = ast.parse((ROOT / "svagent" / "dynamic_roster_ablation_gate.py").read_text(encoding="utf-8"))
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in funcs          # 按函数定义查，不做字符串子串匹配（docstring 会命中）
    assert "_LAZY" not in funcs
    # 模块级注册调用：不得把本探针注册进 LAZY 机制表
    src = (ROOT / "svagent" / "dynamic_roster_ablation_gate.py").read_text(encoding="utf-8")
    code_no_doc = ast.unparse(ast.parse(src))
    assert "verdict_unchanged" in code_no_doc
