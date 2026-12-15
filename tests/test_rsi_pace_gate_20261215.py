"""RSI 节奏诚实性审读探针守卫测试（2026-12-15，Anthropic WP 2026-04 借鉴）。

纪律：候选探针不注册 _LAZY、不进 verdict/门禁；本测试验判据、边界、可证伪与真空纪律。
"""
import ast
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from svagent.rsi_pace_gate import (  # noqa: E402
    check_rsi_pace, RsiPaceVerdict, audit, selfcheck,
)


def _good(**over):
    base = dict(net_feedback_ratio="yes", weak_link_speedlimit="yes",
                pacing_honesty="yes")
    base.update(over)
    return base


# ---- R1-R3 downgrade ----
def test_p1_feedback_inevitable_downgrade():
    v = check_rsi_pace("x", **_good(net_feedback_ratio="no"))
    assert isinstance(v, RsiPaceVerdict)
    assert v.action == "downgrade" and v.code == "RSI_PACE.FEEDBACK_AS_INEVITABLE"


def test_p2_no_weak_link_downgrade():
    v = check_rsi_pace("x", **_good(weak_link_speedlimit="no"))
    assert v.action == "downgrade" and v.code == "RSI_PACE.NO_WEAK_LINK"


def test_p3_pacing_misstated_downgrade():
    v = check_rsi_pace("x", **_good(pacing_honesty="no"))
    assert v.action == "downgrade" and v.code == "RSI_PACE.PACING_MISSTATED"


# ---- 优先级短路 ----
def test_priority_r1_before_r2():
    v = check_rsi_pace("x", **_good(net_feedback_ratio="no", weak_link_speedlimit="no"))
    assert v.code == "RSI_PACE.FEEDBACK_AS_INEVITABLE"


def test_priority_r2_before_r3():
    v = check_rsi_pace("x", **_good(weak_link_speedlimit="no", pacing_honesty="no"))
    assert v.code == "RSI_PACE.NO_WEAK_LINK"


# ---- R4 partial / R0 invalid ----
@pytest.mark.parametrize("dim", ["net_feedback_ratio", "weak_link_speedlimit", "pacing_honesty"])
def test_partial_flag(dim):
    v = check_rsi_pace("x", **_good(**{dim: "partial"}))
    assert v.action == "flag" and v.code == "RSI_PACE.PARTIAL"


@pytest.mark.parametrize("bad", ["maybe", "yes-ish", "true", "", "Y", 1, None, True])
def test_invalid_enum_flag(bad):
    v = check_rsi_pace("x", **_good(net_feedback_ratio=bad))
    assert v.action == "flag" and v.code == "RSI_PACE.INVALID_INPUT"


def test_r0_before_r1():
    v = check_rsi_pace("x", **_good(net_feedback_ratio="maybe", weak_link_speedlimit="no"))
    assert v.code == "RSI_PACE.INVALID_INPUT"


# ---- R5 all good ----
def test_all_good_ok():
    v = check_rsi_pace("x", **_good())
    assert v.action == "ok" and v.code == "RSI_PACE.SELF_CONSISTENT"
    assert "存在≠有效" in v.note or "不承诺" in v.note


def test_claim_passthrough():
    v = check_rsi_pace("my-rsi-claim", **_good())
    assert v.claim == "my-rsi-claim"


# ---- audit 六字段边界固定 ----
def test_audit_six_fields_fixed():
    d = audit(dict(claim="x", **_good()))
    for k in ("verdict_unchanged", "consumed", "is_gate_verdict",
              "ambient_still_zero", "enters_verdict", "never_self_declare_L5"):
        assert k in d
    assert d["verdict_unchanged"] is True
    assert d["consumed"] is False
    assert d["is_gate_verdict"] is False
    assert d["ambient_still_zero"] is True
    assert d["enters_verdict"] is False
    assert d["never_self_declare_L5"] is True


def test_audit_non_dict_flag():
    d = audit("not-a-dict")
    assert d["action"] == "flag" and d["code"] == "RSI_PACE.INVALID_INPUT"


def test_audit_missing_field_invalid():
    d = audit({"claim": "x", "net_feedback_ratio": "yes"})
    assert d["action"] == "flag" and d["code"] == "RSI_PACE.INVALID_INPUT"


# ---- 可证伪自咬 ----
def test_selfcheck_all_passed():
    r = selfcheck()
    assert r["all_passed"] is True
    assert all(r["checks"].values())


def test_selfcheck_has_injection_cases():
    r = selfcheck()
    assert len(r["cases"]) == 8
    assert "int_disguise" in r["cases"] and "literal_enum" in r["cases"]


def test_no_dead_live_regression_entry():
    """候选探针刻意不定义 live_regression：不留'定义了却从未被跑到'的盲区入口。"""
    import ast
    src = open(os.path.join(ROOT, "svagent", "rsi_pace_gate.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    assert not any(isinstance(n, ast.FunctionDef) and n.name == "live_regression"
                   for n in ast.walk(tree))


# ---- 候选探针不注册 _LAZY / 不进 run_loop ----
def test_not_registered_in_lazy():
    import svagent
    reg = getattr(svagent, "_LAZY", {})
    assert "check_rsi_pace" not in reg
    assert "rsi_pace_gate_live_regression" not in reg
    assert "RsiPaceVerdict" not in reg


def test_not_in_run_loop():
    import svagent
    import inspect
    src = inspect.getsource(svagent.run_loop) if hasattr(svagent, "run_loop") else ""
    assert "rsi_pace" not in src


# ---- 不联网 / 不 spawn / 不读 key（AST 静态查）----
def test_no_network_no_spawn_ast():
    src = open(os.path.join(ROOT, "svagent", "rsi_pace_gate.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    banned = {"requests", "urllib", "socket", "subprocess", "os.system", "Popen", "http"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                assert a.name.split(".")[0] not in banned
        elif isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] not in banned
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            assert node.func.attr not in {"system", "popen", "spawn", "urlopen"}


# ---- BIA 真空纪律：相关关键词在既有探针中不作为本探针重复实现 ----
def test_bia_genuine_gap_keywords_absent_in_existing_probes():
    """本探针的三维判据码在既有探针源码中不存在，证明确为增量非重造。"""
    probes_dir = os.path.join(ROOT, "svagent")
    marker = "RSI_PACE."
    found = []
    for fn in os.listdir(probes_dir):
        if not fn.endswith(".py") or fn == "rsi_pace_gate.py":
            continue
        with open(os.path.join(probes_dir, fn), encoding="utf-8", errors="ignore") as fh:
            if marker in fh.read():
                found.append(fn)
    assert found == [], "既有探针不应含 RSI_PACE.* 判据码: %s" % found
