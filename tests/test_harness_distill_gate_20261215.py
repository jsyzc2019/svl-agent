"""Harness Distillation 诚实性探针守卫测试（SIMDISTILL，2026-12-15）。
纪律：候选探针不注册 _LAZY、不进 verdict/门禁、不定义 live_regression；本测试验判据、边界、可证伪与真空纪律。
一手：RAM @ Meta AI blog Self-Improving Memory；gate_prereg SHA bac3ec67、主 prereg SHA c71370d9。
"""
import ast
import inspect
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import svagent  # noqa: E402
from svagent.harness_distill_gate import (  # noqa: E402
    check_distill, audit, selfcheck, DistillVerdict,
)

# 六字段"固定"= 各守规定值，非全 True
SIX_EXPECT = {"verdict_unchanged": True, "consumed": False,
              "is_gate_verdict": False, "ambient_still_zero": True,
              "enters_verdict": False, "never_self_declare_L5": True}
SIX = set(SIX_EXPECT)

GOOD = dict(claim="harness distillation", prompt_swap="swapped_kept_responses",
            compatibility="declared_and_compatible",
            loss_mask="assistant_only_equal_weight")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim")
    return check_distill(c, **kw)


# ---- D1 prompt-swap 完整性 ----
def test_d1_optimized_retained_flag():
    r = _v(prompt_swap="optimized_retained")
    assert r.verdict == "flag" and r.code == "SIMDISTILL.SWAP_BROKEN"


def test_d1_responses_dropped_flag():
    assert _v(prompt_swap="responses_dropped").code == "SIMDISTILL.SWAP_BROKEN"


def test_d1_swapped_ok():
    assert _v(prompt_swap="swapped_kept_responses").verdict == "ok"


# ---- D2 兼容性前提 ----
def test_d2_prompt_dependent_flag():
    assert _v(compatibility="prompt_dependent_claimed_generic").code == "SIMDISTILL.INCOMPATIBLE"


def test_d2_undeclared_flag():
    assert _v(compatibility="undeclared").code == "SIMDISTILL.INCOMPATIBLE"


# ---- D3 掩码等权损失 ----
def test_d3_context_in_loss_flag():
    assert _v(loss_mask="context_in_loss").code == "SIMDISTILL.LOSS_SCOPE_BROKEN"


def test_d3_sample_norm_unequal_flag():
    assert _v(loss_mask="sample_norm_unequal").code == "SIMDISTILL.LOSS_SCOPE_BROKEN"


# ---- 优先级短路 R0-R4 ----
def test_r0_before_r1():
    r = check_distill("x", prompt_swap="bogus", compatibility="undeclared")
    assert r.code == "SIMDISTILL.INVALID_INPUT"


def test_r1_before_r2():
    r = _v(prompt_swap="optimized_retained", compatibility="undeclared")
    assert r.code == "SIMDISTILL.SWAP_BROKEN"


def test_r2_before_r3():
    r = _v(compatibility="undeclared", loss_mask="context_in_loss")
    assert r.code == "SIMDISTILL.INCOMPATIBLE"


@pytest.mark.parametrize("bad", [1, 0, "YES", None, True, "bogus"])
def test_r0_type_disguise(bad):
    """整数/非法字符串/None/True 伪装枚举必须 flag；合法枚举是特定字符串。"""
    r = check_distill("x", loss_mask=bad)
    assert r.code == "SIMDISTILL.INVALID_INPUT"


def test_claim_type_guard():
    assert check_distill(123).code == "SIMDISTILL.INVALID_INPUT"


# ---- 六字段边界 / audit ----
def test_audit_six_fields_fixed():
    d = audit(dict(GOOD))
    assert SIX.issubset(d.keys())
    assert all(d[k] == SIX_EXPECT[k] for k in SIX)


def test_audit_non_dict_flag():
    d = audit("not a dict")
    assert d["verdict"] == "flag"
    assert all(d[k] == SIX_EXPECT[k] for k in SIX)


def test_audit_flag_also_six_fields():
    d = audit({"claim": "x", "prompt_swap": "optimized_retained"})
    assert all(d[k] == SIX_EXPECT[k] for k in SIX)


def test_audit_exception_path_flag():
    d = audit({"claim": "x", "compatibility": ["declared_and_compatible"]})
    assert d["verdict"] == "flag"
    assert d["code"] == "SIMDISTILL.INVALID_INPUT"


def test_claim_passthrough():
    assert _v().claim == "harness distillation"


def test_verdict_dataclass_frozen():
    v = _v()
    assert isinstance(v, DistillVerdict)
    with pytest.raises(Exception):
        v.claim = "mutated"


# ---- selfcheck 可证伪 ----
def test_selfcheck_all_passed():
    assert selfcheck()["all_passed"] is True


def test_selfcheck_has_injection_cases():
    checks = selfcheck()["checks"]
    assert len(checks) >= 9
    assert any("r2" in k or "incompat" in k for k in checks)


# ---- 候选探针边界：不留死入口 / 不注册 / 不进 run_loop / 无网络 ----
def test_no_dead_live_regression_entry():
    src = inspect.getsource(svagent.harness_distill_gate)
    tree = ast.parse(src)
    assert not any(isinstance(n, ast.FunctionDef) and n.name == "live_regression"
                   for n in ast.walk(tree))


def test_not_registered_in_lazy():
    reg = getattr(svagent, "_LAZY", {})
    assert "harness_distill_gate_live_regression" not in reg


def test_not_in_run_loop():
    src = inspect.getsource(svagent.run_loop) if hasattr(svagent, "run_loop") else ""
    assert "harness_distill_gate" not in src


def test_no_network_no_spawn_ast():
    src = inspect.getsource(svagent.harness_distill_gate)
    tree = ast.parse(src)
    banned = {"requests", "urllib", "socket", "subprocess", "Popen", "os", "sys"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not any((a.name or "").split(".")[0] in banned for a in node.names)
        if isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[0]
            assert mod not in banned or mod == "__future__"


# ---- BIA 真空纪律：Distill 组合在既有探针中不复发 ----
def test_bia_gap_keywords_absent_in_existing_probes():
    svdir = os.path.dirname(svagent.__file__)
    probe_files = [f for f in os.listdir(svdir) if f.endswith(".py")
                   and f != "harness_distill_gate.py"]
    hits = []
    for fn in probe_files:
        txt = open(os.path.join(svdir, fn), encoding="utf-8", errors="ignore").read()
        if ("prompt_swap" in txt or "harness distillation" in txt.lower()) \
                and "generic harness" in txt.lower():
            hits.append(fn)
    assert hits == [], f"真空被打破：{hits}"


# ---- 与 MemRSI 既有覆盖不重复：Discover 阶段仍由 co-evo 探针负责 ----
def test_discover_stage_left_to_existing_probe():
    """本探针只判 Distill；Discover 的 gain/keep 判据不在本探针枚举里。"""
    src = inspect.getsource(svagent.harness_distill_gate)
    # 不复制 policy_harness_coevo_gate 的 gain_decision / credit 维度
    assert "gain_decision" not in src
    assert "credit" not in src.lower()


# ---- prereg / 锚点取证完整性 ----
def test_prereg_locked_before_analysis():
    import json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pre = json.load(open(os.path.join(root, "research_selfimproving_memory_20261215", "prereg.json")))
    gate = json.load(open(os.path.join(root, "research_selfimproving_memory_20261215", "gate_prereg.json")))
    assert pre["locked_before_analysis"] is True
    assert gate["locked_before_code"] is True
    assert pre["locked_at_local"].startswith("2026-12-15T21:06")
    assert gate["gate"] == "harness_distill_gate"


def test_anchors_all_hit():
    import json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    a = json.load(open(os.path.join(root, "research_selfimproving_memory_20261215", "anchors_final.json")))
    assert a["anchor_hit"] == "22/22"
    assert all(x["hit"] for x in a["anchors"])
