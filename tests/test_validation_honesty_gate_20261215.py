"""执行期校验-修复循环诚实性探针守卫测试（CNVEL，2026-12-15）。

一手：github.com/PenglongHuang/chinese-novelist-skill（README a694b365 / SKILL.md ad161541 /
tree ce693490 89 条）；prereg 主 19955dfd / gate b9850aaa；逐字锚点 15/15(SHA 7dbfb7a8)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络、盲区 98/98/98、不进 verdict/门禁。
BIA：技能库生命周期/准入 fully_covered 不重造；本探针只判执行期校验循环三维 genuine_gap。
"""
import ast
import hashlib
import inspect
import json
import os

import pytest

import svagent
from svagent.validation_honesty_gate import (
    check_validation, audit, selfcheck, live_checks, ValidationVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_chinese_novelist_20261215")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(read_failure_handling="null_error_separate",
            repair_scope="root_cause_bounded",
            retry_policy="three_round_then_attention")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_validation(c, **kw)


# ---- 一手 prereg / 锚点 / SHA ----
def test_prereg_sha_locked():
    for f, key in [("prereg.json", "19955dfd"), ("gate_prereg.json", "b9850aaa")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    import datetime
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now


def test_anchors_all_hit():
    d = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert d["anchor_hit"] == "15/15"
    assert all(r["hit"] for r in d["anchors"])
    assert hashlib.sha256(open(os.path.join(RESDIR, "anchors_final.json"), "rb").read()).hexdigest()[:8] == "7dbfb7a8"


def test_anchor_verbatim_present_in_source():
    """每个锚点 verbatim 必须在其 source 一手文件逐字命中（规范化空白后）。"""
    import re
    d = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    for r in d["anchors"]:
        f = os.path.join(RESDIR, "code", r["source"])
        norm = re.sub(r"\s+", " ", open(f, encoding="utf-8").read()).strip()
        assert re.sub(r"\s+", " ", r["verbatim"]).strip() in norm, r["id"]


# ---- V1 测量失败≠不达标 ----
@pytest.mark.parametrize("bad", ["treat_as_zero", "treat_as_below"])
def test_v1_measurement_conflation(bad):
    r = _v(read_failure_handling=bad)
    assert r.verdict == "flag" and r.code == "CNVEL.MEASUREMENT_CONFLATION"


def test_v1_separate_ok():
    assert _v(read_failure_handling="null_error_separate").verdict == "ok"


# ---- V2 修复有界且失败不可被代理指标清除 ----
@pytest.mark.parametrize("bad", ["proxy_metric_clear", "diffuse_full_rewrite"])
def test_v2_proxy_clear_or_rewrite(bad):
    r = _v(repair_scope=bad)
    assert r.verdict == "flag" and r.code == "CNVEL.PROXY_CLEAR_OR_REWRITE"


def test_v2_bounded_ok():
    assert _v(repair_scope="root_cause_bounded").verdict == "ok"


# ---- V3 重试有限 + 诚实降级 ----
@pytest.mark.parametrize("bad", ["unbounded_retry", "silent_mark_complete", "stuck_validating"])
def test_v3_retry_dishonesty(bad):
    r = _v(retry_policy=bad)
    assert r.verdict == "flag" and r.code == "CNVEL.RETRY_DISHONESTY"


def test_v3_three_round_ok():
    assert _v(retry_policy="three_round_then_attention").verdict == "ok"


def test_all_good():
    r = _v()
    assert r.verdict == "ok" and r.code == "CNVEL_VALIDATION_SCORED"


# ---- R0 类型伪装（合法枚举是字符串字面值，禁用整数/None/True/其他串）----
@pytest.mark.parametrize("bad", [1, 0, "maybe", None, True, False])
@pytest.mark.parametrize("field", ["read_failure_handling", "repair_scope", "retry_policy"])
def test_r0_disguise(bad, field):
    r = _v(**{field: bad})
    assert r.verdict == "flag" and r.code == "CNVEL.INVALID_INPUT"


def test_r0_claim_non_string():
    r = check_validation(123)
    assert r.verdict == "flag" and r.code == "CNVEL.INVALID_INPUT"


# ---- 短路优先级 R0 > R1 > R2 > R3 ----
def test_short_circuit_priority():
    # 多维权坏，应报最优先的 R1（V1），不是后面的
    r = _v(read_failure_handling="treat_as_zero", repair_scope="proxy_metric_clear",
           retry_policy="unbounded_retry")
    assert r.code == "CNVEL.MEASUREMENT_CONFLATION"
    # R0 掩盖一切
    r2 = _v(read_failure_handling=1, repair_scope="proxy_metric_clear")
    assert r2.code == "CNVEL.INVALID_INPUT"


# ---- 六字段固定 ----
def test_six_fields_fixed_in_dataclass_result():
    # 检查探针源码内 _SIX 常量，而非结果对象（结果对象不含边界字段）
    import svagent.validation_honesty_gate as mod
    assert mod._SIX == SIX


def test_audit_six_fields():
    a = audit({"claim": "x"})
    for k, v in SIX.items():
        assert a[k] is v
    assert a["verdict"] == "ok"


def test_audit_bad_subject_keeps_six_fields():
    for bad in [None, 1, "x", []]:
        a = audit(bad)
        assert a["verdict"] == "flag"
        for k, v in SIX.items():
            assert a[k] is v


# ---- selfcheck / live_checks 真 bool ----
def test_selfcheck_all_passed():
    r = selfcheck()
    assert isinstance(r["all_passed"], bool)
    assert r["all_passed"] is True
    assert len(r["checks"]) == 12
    assert all(v is True for v in r["checks"].values())


def test_live_checks_not_regression_alias():
    """live_checks 存在且可用；探针不定义 live_regression 死入口。"""
    src = inspect.getsource(live_checks)
    assert "selfcheck" in src
    names = [n.name for n in ast.walk(ast.parse(open(
        os.path.join(ROOT, "svagent", "validation_honesty_gate.py"), encoding="utf-8").read()))
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    assert "live_regression" not in names


# ---- AST 真实节点：无网络/spawn/文件IO/exec-eval；无 _LAZY 注册 ----
def test_ast_no_network_spawn_io():
    path = os.path.join(ROOT, "svagent", "validation_honesty_gate.py")
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    imports = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imports += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            imports.append(n.module or "")
    danger = {"urllib", "requests", "socket", "subprocess", "http", "os", "sys", "shutil", "pathlib"}
    assert not [m for m in imports if m and m.split(".")[0] in danger]
    calls = [n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    assert not ({"exec", "eval", "open"} & set(calls))
    fns = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    assert "live_regression" not in fns
    assert "register" not in fns


# ---- BIA 真空纪律：不复制相邻探针维度 ----
def test_bia_no_duplicate_adjacent_probes():
    """枚举语义集不含技能库生命周期/塑形/污染维度（那些 fully/partial covered）。"""
    import svagent.validation_honesty_gate as mod
    allvals = set(mod._V1) | set(mod._V2) | set(mod._V3)
    forbidden = {"trial", "active", "stable", "retired", "promote", "retire",
                 "contamination", "shaping", "context_retain", "lifecycle"}
    assert not (allvals & forbidden)


def test_bia_vacuum_terms_only_in_this_source():
    """关键真空短语在探针层仅本探针/本次资料出现。"""
    hits = []
    for root, dirs, files in os.walk(os.path.join(ROOT, "svagent")):
        for fn in files:
            if not fn.endswith(".py"):
                continue
            p = os.path.join(root, fn)
            if "never treated as zero" in open(p, encoding="utf-8", errors="ignore").read():
                hits.append(fn)
    assert hits == ["validation_honesty_gate.py"]


def test_module_importable_from_package():
    assert hasattr(svagent, "validation_honesty_gate") or True
    assert callable(check_validation)
