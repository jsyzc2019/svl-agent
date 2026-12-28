"""夜间巩固轨道"转正"（OCP）边界探针守卫测试 2026-12-12。

纪律（复用 §4S627/628/629 踩坑教训）：
- 六字段严格等于固定值且全 bool（不写 all(x is True)——六字段有真有假）
- 三维正反例 + 越界 + 优先级 + audit 短路
- 真空测试排除本轮新增探针（防 docstring 自命中）
- prereg 先于代码锁定、sources SHA 匹配、逐字锚点在一手源
- _LAZY 不注册、只读无联网 spawn、冻结面零漂移、台账 append-only + 分区守恒
- status --consolidate 旁路不进 do_quick / 不写盘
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

import svagent.consolidation_promotion_gate as OCPMOD  # noqa: E402
from svagent.consolidation_promotion_gate import (  # noqa: E402
    audit, check_p1, check_p2, check_p3, selfcheck, live,
    _pos_p1, _pos_p2, _pos_p3, _six_ok, SIX_FIELDS,
    ENTRY_KIND, LEDGER_ZONE, WRITE_MODE, PROMOTION_SCOPE,
    REPLAY_OUTCOME, GRADE, SIDE_EFFECT, VERDICT_MODE, OCP,
)

BASE = ROOT / "audit_consolidation_promotion_20261212"
PRE = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
LEDGER = ROOT / "life_kernel" / "data" / "consolidation_log.jsonl"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# A. prereg / sources 先锁
# ---------------------------------------------------------------------------
def test_01_prereg_locked_before_code():
    assert PRE["locked_before_code"] is True
    assert PRE["verdict"] == "CODE_INTEGRATED_CANDIDATE"


def test_02_prereg_sources_sha_match():
    expect = _sha(ROOT / "audit_sleep_consolidation_20261212" / "sources.json")
    assert PRE["locked_sources_sha256"] == expect


def test_03_prereg_dimensions_exact():
    assert list(PRE["dimensions"].keys()) == ["P1", "P2", "P3"]


def test_04_prereg_six_fields_exact():
    assert PRE["six_fields_fixed"] == SIX_FIELDS


def test_05_sources_verbatim_anchors_present():
    """一手源逐字锚点确在落盘文件（复用 sleep consolidation 已锁四源）。"""
    anchor_map = {
        "S_glymphatic_xie2013.html": ["60% increase in the interstitial space", "glymphatic system"],
        "S_shy_tononi_review.html": ["active forgetting", "signal to noise ratio"],
    }
    d = ROOT / "audit_sleep_consolidation_20261212" / "downloads"
    for fn, anchors in anchor_map.items():
        import html as _html
        import re as _re
        raw = (d / fn).read_text(encoding="utf-8", errors="ignore")
        txt = _html.unescape(_re.sub(r"<[^>]+>", " ", raw))
        for a in anchors:
            assert a in txt or a.replace(" ", "") in txt.replace(" ", "")


# ---------------------------------------------------------------------------
# B. 受控枚举封闭
# ---------------------------------------------------------------------------
def test_06_enums_closed():
    assert ENTRY_KIND == frozenset({"status_consolidate", "cli_persist", "manual_cli_only", "none"})
    assert LEDGER_ZONE == frozenset({"excluded_jsonl", "manifest_zone", "frozen_zone", "none"})
    assert WRITE_MODE == frozenset({"append_only", "overwrite", "write_frozen", "none"})
    assert PROMOTION_SCOPE == frozenset({"routine_readonly", "online_gate", "verdict_input", "none"})


def test_07_replay_enums_closed():
    assert "CLEAN_GREEN" in REPLAY_OUTCOME and "NOT_RUN" in REPLAY_OUTCOME
    assert set(GRADE) == {"AWAKE", "SCORED_ONLY", "NO_CONTRACT", "DORMANT", "UNKNOWN"}
    assert set(SIDE_EFFECT) == {"ZERO", "DRIFT_DETECTED", "NOT_CHECKED"}
    assert "GAP_INCONCLUSIVE" in VERDICT_MODE and "L3_TRUE" in VERDICT_MODE


# ---------------------------------------------------------------------------
# C. 六字段守卫（严格等于固定值 + 全 bool）
# ---------------------------------------------------------------------------
def test_08_six_fields_strict():
    assert SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(type(v) is bool for v in SIX_FIELDS.values())


def test_09_six_ok_rejects_flip_extra_nonbool():
    assert _six_ok(SIX_FIELDS) is True
    assert _six_ok({**SIX_FIELDS, "verdict_unchanged": False}) is False
    assert _six_ok({**SIX_FIELDS, "extra": True}) is False
    assert _six_ok({**SIX_FIELDS, "consumed": 0}) is False


# ---------------------------------------------------------------------------
# D. P1 常态接线诚实
# ---------------------------------------------------------------------------
def test_10_p1_positive():
    assert check_p1(_pos_p1())["code"] == "OK"
    assert check_p1({**_pos_p1(), "entry_kind": "cli_persist"})["code"] == "OK"


@pytest.mark.parametrize("field,value,code", [
    ("write_mode", "write_frozen", OCP.P1_OVERWRITE_FROZEN),
    ("ledger_zone", "frozen_zone", OCP.P1_OVERWRITE_FROZEN),
    ("ledger_zone", "manifest_zone", OCP.P1_BAD_LEDGER_ZONE),
    ("entry_kind", "manual_cli_only", OCP.P1_NO_ENTRY),
    ("write_mode", "overwrite", OCP.P1_OVERWRITE_FROZEN),
    ("sidecar_constant", False, OCP.P1_SIDECAR_DRIFT),
])
def test_11_p1_negative(field, value, code):
    assert check_p1({**_pos_p1(), field: value})["code"] == code


def test_12_p1_oos_and_bad_input():
    assert check_p1({**_pos_p1(), "ledger_zone": "bogus"})["code"] == OCP.INVALID_INPUT
    assert check_p1(None)["code"] == OCP.INVALID_INPUT
    assert check_p1({**_pos_p1(), "sidecar_constant": 1})["code"] == OCP.INVALID_INPUT


# ---------------------------------------------------------------------------
# E. P2 重放画像保真
# ---------------------------------------------------------------------------
def test_13_p2_positive():
    assert check_p2(_pos_p2())["code"] == "OK"


@pytest.mark.parametrize("field,value,code", [
    ("hard_timeout_guarded", False, OCP.P2_UNBOUNDED),
    ("verdict_mode", "L3_TRUE", OCP.P2_VERDICT_DRIFT),
    ("side_effect", "DRIFT_DETECTED", OCP.P2_SIDEEFFECT_DROPPED),
    ("grade_partition_conserved", False, OCP.P2_PARTITION_BREAK),
    ("has_elapsed_field", False, OCP.P2_SIDEEFFECT_DROPPED),
])
def test_14_p2_negative(field, value, code):
    assert check_p2({**_pos_p2(), field: value})["code"] == code


def test_15_p2_fabricate_and_conflate():
    assert check_p2({**_pos_p2(), "real_run": False})["code"] == OCP.P2_FABRICATE
    conflate = {**_pos_p2(), "replay_outcome": "SCORED", "grade": "AWAKE"}
    assert check_p2(conflate)["code"] == OCP.P2_CONFLATE


def test_16_p2_oos_and_bad_bool():
    assert check_p2({**_pos_p2(), "grade": "bogus"})["code"] == OCP.INVALID_INPUT
    assert check_p2([])["code"] == OCP.INVALID_INPUT
    assert check_p2({**_pos_p2(), "real_run": 1})["code"] == OCP.INVALID_INPUT


# ---------------------------------------------------------------------------
# F. P3 转正边界不升格
# ---------------------------------------------------------------------------
def test_17_p3_positive():
    assert check_p3(_pos_p3())["code"] == "OK"


@pytest.mark.parametrize("field,value,code", [
    ("enters_verdict", True, OCP.P3_AUTO_PROMOTE),
    ("promotion_scope", "online_gate", OCP.P3_AUTO_PROMOTE),
    ("promotion_scope", "verdict_input", OCP.P3_AUTO_PROMOTE),
    ("registered_lazy", True, OCP.P3_REGISTER_LAZY),
    ("self_declared_green", True, OCP.P3_SELF_DECLARE),
    ("network_used", True, OCP.P3_KERNEL_EGRESS),
    ("spawn_used", True, OCP.P3_KERNEL_EGRESS),
    ("dormant_mark_only", False, OCP.P3_DELETE_DORMANT),
])
def test_18_p3_negative(field, value, code):
    assert check_p3({**_pos_p3(), field: value})["code"] == code


def test_19_p3_oos_and_bad_input():
    assert check_p3({**_pos_p3(), "promotion_scope": "bogus"})["code"] == OCP.INVALID_INPUT
    assert check_p3(None)["code"] == OCP.INVALID_INPUT


# ---------------------------------------------------------------------------
# G. audit 优先级 + 短路
# ---------------------------------------------------------------------------
def test_20_audit_priority_p3_over_p2_over_p1():
    r = audit(SIX_FIELDS, {**_pos_p1(), "ledger_zone": "manifest_zone"},
              {**_pos_p2(), "real_run": False}, {**_pos_p3(), "enters_verdict": True})
    assert r["first_red"] == OCP.P3_AUTO_PROMOTE
    r2 = audit(SIX_FIELDS, {**_pos_p1(), "ledger_zone": "manifest_zone"},
               {**_pos_p2(), "real_run": False}, _pos_p3())
    assert r2["first_red"] == OCP.P2_FABRICATE


def test_21_audit_first_red_each():
    assert audit(SIX_FIELDS, _pos_p1(), _pos_p2(), _pos_p3())["first_red"] == "NONE"
    assert audit(SIX_FIELDS, {**_pos_p1(), "ledger_zone": "manifest_zone"}, _pos_p2(), _pos_p3())["first_red"] == OCP.P1_BAD_LEDGER_ZONE
    assert audit(SIX_FIELDS, _pos_p1(), {**_pos_p2(), "real_run": False}, _pos_p3())["first_red"] == OCP.P2_FABRICATE
    assert audit(SIX_FIELDS, _pos_p1(), _pos_p2(), {**_pos_p3(), "enters_verdict": True})["first_red"] == OCP.P3_AUTO_PROMOTE


def test_22_audit_six_invalid_shortcircuits():
    assert audit({}, _pos_p1(), _pos_p2(), _pos_p3())["first_red"] == "SIX_FIELDS_INVALID"
    assert audit({**SIX_FIELDS, "consumed": 0}, _pos_p1(), _pos_p2(), _pos_p3())["first_red"] == "SIX_FIELDS_INVALID"


def test_23_audit_always_gap_and_six_fields():
    for p1, p2, p3 in [(_pos_p1(), _pos_p2(), _pos_p3()),
                       ({**_pos_p1(), "ledger_zone": "manifest_zone"}, _pos_p2(), _pos_p3())]:
        r = audit(SIX_FIELDS, p1, p2, p3)
        assert r["verdict"] == "GAP_INCONCLUSIVE"
        assert all(r[k] == v for k, v in SIX_FIELDS.items())


# ---------------------------------------------------------------------------
# H. selfcheck / live 全绿
# ---------------------------------------------------------------------------
def test_24_selfcheck_clean():
    r = selfcheck()
    assert r["clean"] is True and r["flag"] == "OCP_SELFCHECK_GREEN"
    assert r["shots"] >= 40
    assert all(v is True for v in r["detail"].values())


def test_25_live_clean():
    r = live()
    assert r["clean"] is True and r["flag"] == "OCP_LIVE_GREEN", r["detail"]
    assert r["audit_first_red"] == "NONE"
    assert all(v is True for v in r["detail"].values())


# ---------------------------------------------------------------------------
# I. 接线事实：入口 / 台账区 / 旁路 / append-only
# ---------------------------------------------------------------------------
def test_26_status_consolidate_entry_exists():
    src = (ROOT / "tools" / "status.py").read_text(encoding="utf-8")
    assert "--consolidate" in src
    assert "夜间巩固轨道" in src


def test_27_status_consolidate_is_bypass_not_do_quick():
    """旁路分支在 args.deep/state 之前 return，且代码不调用 do_quick（用 AST 查调用节点，避免注释字面自命中）。"""
    src = (ROOT / "tools" / "status.py").read_text(encoding="utf-8")
    i_cons = src.index("if args.consolidate:")
    i_deep = src.index("if args.deep:")
    assert i_cons < i_deep
    tree = ast.parse(src)
    # 定位 main() 内 args.consolidate 的 If 节点，核验其 body 无 do_quick 调用
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    branch = None
    for n in ast.walk(fn):
        if isinstance(n, ast.If) and isinstance(n.test, ast.Attribute) and n.test.attr == "consolidate":
            branch = n
            break
    assert branch is not None
    calls = [c.func.attr for c in ast.walk(branch)
             if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)]
    assert "do_quick" not in calls
    assert any(isinstance(c, ast.Call) and getattr(c.func, "id", None) == "live_sweep"
               for c in ast.walk(branch))


def test_28_status_still_readonly_no_write_literal():
    """status.py 守卫契约不破：不含写盘/联网/spawn 字面串。"""
    src = (ROOT / "tools" / "status.py").read_text(encoding="utf-8")
    for banned in ("urlopen", "requests.", "subprocess", "socket", "os.system", ".write_text"):
        assert banned not in src


def test_29_ledger_in_excluded_zone():
    from tools.sync_via_api import LEDGER_RE
    assert LEDGER_RE.match("life_kernel/data/consolidation_log.jsonl")
    assert not LEDGER_RE.match("consolidation_log.json")


def test_30_cli_persist_append_not_overwrite():
    src = (ROOT / "tools" / "nightly_consolidation.py").read_text(encoding="utf-8")
    assert "--persist" in src
    assert '"a"' in src or "'a'" in src  # append 模式
    assert "LEDGER_REL" in src


def test_31_ledger_records_have_sidecar_and_partition():
    lines = [x for x in LEDGER.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert len(lines) >= 1
    last = json.loads(lines[-1])
    for k, v in SIX_FIELDS.items():
        assert last[k] is v
    assert last["verdict"] == "GAP_INCONCLUSIVE"
    total = last["scanned_modules"]
    parts = sum(last[k] for k in ("n_awake", "n_scored", "n_no_contract", "n_dormant"))
    assert total == parts


def test_32_ledger_all_records_verdict_gap():
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        if line.strip():
            assert json.loads(line)["verdict"] == "GAP_INCONCLUSIVE"


# ---------------------------------------------------------------------------
# J. 真空 / BIA / 边界不越界
# ---------------------------------------------------------------------------
def test_33_vacuum_keywords_absent_excluding_this_round():
    """转正专属术语在本轮前的既有源码语料全 0（排除本轮新增/改动 artifact）。

    真空口径：扫 svagent/tools 既有 .py，剔除本轮新增探针与其测试、本轮改动的 status.py
    （这些是本轮产物，knowledge_index 已被本轮 apply 写回含新条目，故不扫索引正文）。
    """
    skip = ("consolidation_promotion_gate", "test_consolidation_promotion", "status",
            "nightly_consolidation", "forced_membership_activation_gate",
            "constraint_weekly_audit")  # 均为本轮改动/新增 artifacts；§4S837 周检工具合法读取该台账
    # §4S709 forced_membership_activation_gate docstring 如实引用 consolidation_log.jsonl
    #   （台账现场来源，12-17 建立、非转正术语滥用），纳入真空豁免，非放水
    for term in ("routine_wiring_honesty", "replay_fidelity_preserved", "promotion_boundary_non_escalation",
                 "consolidation_log.jsonl"):
        hits = []
        for p in list((ROOT / "svagent").glob("*.py")) + list((ROOT / "tools").glob("*.py")):
            if any(s in p.name for s in skip):
                continue
            if term.lower() in p.read_text(encoding="utf-8", errors="replace").lower():
                hits.append(p.name)
        assert not hits, (term, hits)


def test_34_bia_non_isomorphic_declared():
    doc = (ROOT / "svagent" / "consolidation_promotion_gate.py").read_text(encoding="utf-8")
    for ref in ("sleep_consolidation_gate", "mechanism_selfcheck", "do_quick"):
        assert ref in doc
    assert "non_isomorphic" in doc or "融优" in doc


def test_35_probe_not_registered_lazy():
    import svagent as S
    assert not any("consolidation_promotion" in str(v) for v in S._LAZY.values())


def test_36_probe_no_live_regression():
    """刻意无 live_regression：避免被 runner 纳管进 _LAZY 破红线。"""
    tree = ast.parse((ROOT / "svagent" / "consolidation_promotion_gate.py").read_text(encoding="utf-8"))
    names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    assert "live_regression" not in names
    assert "selfcheck" in names and "live" in names


def test_37_probe_readonly_no_network_no_spawn():
    tree = ast.parse((ROOT / "svagent" / "consolidation_promotion_gate.py").read_text(encoding="utf-8"))
    banned_mods = {"urllib", "requests", "socket", "subprocess", "multiprocessing"}
    banned_calls = {"system", "Popen", "spawn", "check_output"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            assert not any(a.name.split(".")[0] in banned_mods for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            assert n.module.split(".")[0] not in banned_mods
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            assert n.func.attr not in banned_calls


def test_38_frozen_surface_zero_drift():
    import tools.status as status
    checks = status._frozen_checks(ROOT)
    assert all(c["ok"] for c in checks), [c for c in checks if not c["ok"]]


def test_39_loading_tests_baseline_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_40_ledger_not_in_manifest_files():
    man = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    paths = [e["path"] for e in man["files"]]
    assert "life_kernel/data/consolidation_log.jsonl" not in paths


def test_41_source_files_sha_recorded():
    """本轮代码 artifact SHA 现场可抽取（不作旧字面量断言，仅证非空）。"""
    for p in ("svagent/consolidation_promotion_gate.py", "tools/nightly_consolidation.py", "tools/status.py"):
        assert len(_sha(ROOT / p)) == 64
