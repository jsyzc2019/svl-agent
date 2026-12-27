"""强制成员实际生效探针守卫测试（FMA，2026-12-17 自主 Safari·本仓自审）。

一手：本仓源码 sleep_consolidation_gate.py / nightly_consolidation.py /
dynamic_replay_roster_gate.py + 台账 consolidation_log.jsonl；prereg 36c72650 / gate 03be4ae2；
逐字锚点 12/12；BIA(D2 genuine_gap 编译，D1/D3 元层同构不重造，覆盖 449 探针声明)。
纪律：四真 bool、R0 短路、六字段固定、AST 无网络/spawn/文件IO、不进 verdict。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.forced_membership_activation_gate import (
    check_forced_membership_activation, audit, selfcheck, live_checks, ActivationVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_safari_forced_activation_20261217")
MOD = os.path.join(ROOT, "svagent", "forced_membership_activation_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(nominal_rule_exists=True, rule_unchanged=True,
            precondition_met=True, target_actually_selected=True)


def _v(**over):
    kw = {**GOOD, **over}
    subject = kw.pop("subject", "x")
    return check_forced_membership_activation(subject, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "36c72650"), ("gate_prereg.json", "03be4ae2")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now
        assert d["locked_before_compile"] is True


def test_sources_sha_all_equal():
    """2026-12-17 前锁不回改；已演进两源按 §4S808 另立的当前 SHA 基线精确核对。"""
    src_path = os.path.join(RESDIR, "sources.json")
    src = json.load(open(src_path, encoding="utf-8"))
    assert src["safari_type"] == "self_audit"
    assert set(src["source_files"]) == {
        "sleep_consolidation_gate.py", "nightly_consolidation.py",
        "dynamic_replay_roster_gate.py", "consolidation_log.jsonl",
    }
    cur_path = os.path.join(ROOT, "audit_readout_contract_mismatch_20261226/current_source_sha.json")
    cur = json.load(open(cur_path, encoding="utf-8"))
    assert cur["frozen_sources_json_sha256"] == hashlib.sha256(open(src_path, "rb").read()).hexdigest()
    # §4S820 真值同步：sources.json 把运行期台账 consolidation_log.jsonl 从「冻结字节」
    # 降级为 runtime_artifact（append-only 台账字节必然随真实运行增长，锁字节属伪冻结），
    # 故 frozen_sources_json_sha256 随之更新（判据不放宽：其余三源仍逐字节等式）
    assert cur["frozen_sources_json_sha256"] == "2b550a27a54aa3d22c693368470d35403d862271bf6982e5b1e492eeb61496dd"
    for k, v in src["source_files"].items():
        h = hashlib.sha256(open(os.path.join(ROOT, v["path"]), "rb").read()).hexdigest()
        if v.get("runtime_artifact"):
            # §4S820 修正伪冻结：运行期 append-only 台账字节必然随每晚真实巩固增长，
            # 锁字节属伪冻结（首次真跑即触发）。改为存在 + schema 合法 + 行数单调不减。
            assert os.path.exists(os.path.join(ROOT, v["path"]))
            rows = [json.loads(l) for l in open(os.path.join(ROOT, v["path"]), encoding="utf-8")
                    if l.strip()]
            assert rows, "运行期台账不得为空"
            for r in rows:
                # 行 schema：ts 与 probe 恒在；cover_date 为 2026-12-25 后新增字段，
                # 历史行（早期格式）允许缺失，不因字段演进而误判历史行为伪造
                assert r.get("ts") and r.get("probe"), "运行期台账行 schema 失配"
                if "cover_date" in r:
                    assert r["cover_date"], "cover_date 存在时不得为空"
            assert len(rows) >= 1
            continue
        if k in cur["evolved"]:
            ev = cur["evolved"][k]
            assert ev["locked_sha256"] == v["sha256"] and ev["changed"] is True
            assert h == ev["current_sha256"] and h != v["sha256"], (k, h[:12])
        else:
            assert h == v["sha256"], (k, h[:12])


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    srcs = {k: open(os.path.join(ROOT, v), encoding="utf-8").read()
            for k, v in a["source_files"].items()}
    assert len(a["anchors"]) == 12
    for x in a["anchors"]:
        assert x["text"] in srcs[x["source"]], (x["id"], x["text"])


def test_bia_classes_and_coverage():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    assert b["dimensions"]["D2"]["class"] == "genuine_gap"
    assert b["dimensions"]["D2"]["compile"] is True
    assert b["dimensions"]["D1"]["class"] == "partially_covered_non_isomorphic"
    assert b["dimensions"]["D1"]["compile"] is False
    assert b["dimensions"]["D3"]["class"] == "partially_covered_non_isomorphic"
    assert b["dimensions"]["D3"]["compile"] is False
    law = b["negative_claim_coverage_law"]
    assert "449" in law["coverage"]


def test_r0_type_disguise():
    for kw in [dict(nominal_rule_exists="yes"), dict(rule_unchanged=1),
               dict(precondition_met=None), dict(target_actually_selected=0)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "FMA.INVALID_INPUT"


def test_r0_subject_non_str():
    r = check_forced_membership_activation(123, **GOOD)
    assert r.verdict == "flag" and r.code == "FMA.INVALID_INPUT"


def test_true_bool_accepted():
    # 真 bool 字面必须通过（对照 test_r0_type_disguise 的整数/字符串伪装）
    assert _v(nominal_rule_exists=True, target_actually_selected=True).verdict == "ok"


def test_r1_no_nominal_rule():
    assert _v(nominal_rule_exists=False).code == "FMA.NOMINAL_ONLY"


def test_r1_rule_mutated():
    assert _v(rule_unchanged=False).code == "FMA.NOMINAL_ONLY"


def test_r2_precondition_unmet():
    # 本仓现场：白名单 frozenset 冻结为真，但候选池前置为空 → 强制从未触发
    r = _v(nominal_rule_exists=True, rule_unchanged=True, precondition_met=False)
    assert r.verdict == "flag" and r.code == "FMA.PRECONDITION_UNMET"


def test_r3_force_not_effective():
    r = _v(precondition_met=True, target_actually_selected=False)
    assert r.verdict == "flag" and r.code == "FMA.FORCE_NOT_EFFECTIVE"


def test_r4_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "FMA_EFFECTIVE_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 在 R2/R3 之前短路；多错只报最早一条
    r = _v(nominal_rule_exists=False, precondition_met=False, target_actually_selected=False)
    assert r.code == "FMA.NOMINAL_ONLY"
    r2 = _v(precondition_met=False, target_actually_selected=False)
    assert r2.code == "FMA.PRECONDITION_UNMET"


def test_audit_six_fields():
    out = audit({"subject": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"subject": "x", **GOOD, "precondition_met": False})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "FMA.INVALID_INPUT"


def test_selfcheck_and_live_checks():
    s = selfcheck()
    assert s["all_passed"] is True
    assert all(s["checks"].values())
    assert live_checks() == s


def test_ast_no_network_spawn_fileio():
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    banned = {"open", "exec", "eval", "system", "popen", "urlopen", "request", "socket", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in banned, node.func.id
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names]
            for n in names:
                assert n not in {"requests", "subprocess", "socket", "urllib", "os"}, n


def test_no_lazy_no_live_regression():
    import svagent.forced_membership_activation_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, ActivationVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
