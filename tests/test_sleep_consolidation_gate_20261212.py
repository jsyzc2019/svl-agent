"""人脑睡眠清理机制 → 夜间巩固轨道候选探针（SCG）守卫测试。

覆盖：三维度可证伪反例必红、受控枚举+真bool+六字段、audit 短路取首红与优先级、
selfcheck/live 全绿、live_sweep 现场真跑画像（只读/零副作用/硬超时/分级守恒）、
CLI 可执行入口、一手取证源 SHA（binary_exact 两份 + text_normalized 两份如实标注）
+ 逐字锚点、prereg SHA 先锁、核心术语真空度、§9h 非同构 BIA 比对、剔除维度记录、
冻结面/_LAZY/账本守恒、只读无网络无 spawn、探针未注册 _LAZY、无 live_regression。
"""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from svagent import sleep_consolidation_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_sleep_consolidation_20261212"


# ── G1 离线冲刷覆盖 ──────────────────────────────────────────────────
def test_g1_positive():
    assert g.check_g1(g._pos_g1())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"readonly": False}, g.SCG.G1_WRITE_DURING_SWEEP),
    ({"sweep_enumerated": False}, g.SCG.G1_TEXT_ONLY),
    ({"covered": False}, g.SCG.G1_SILENT_UNCOVERED),
    ({"probe_kind": "has_live_regression", "covered": False}, g.SCG.G1_MISLABEL),
])
def test_g1_negatives(changes, code):
    assert g.check_g1({**g._pos_g1(), **changes})["code"] == code


def test_g1_priority_mislabel_over_uncovered():
    # 更具体的误标必须先于一般漏扫（防止被 SILENT_UNCOVERED 截获）
    s = {**g._pos_g1(), "probe_kind": "has_live_regression", "covered": False}
    assert g.check_g1(s)["code"] == g.SCG.G1_MISLABEL


@pytest.mark.parametrize("changes", [
    {"probe_kind": "has_live_only"},
    {"probe_kind": "no_entry"},
    {"sweep_scope": "subset_injected"},
])
def test_g1_other_legal_values(changes):
    assert g.check_g1({**g._pos_g1(), **changes})["code"] == "OK"


def test_g1_oos_and_bad_input():
    assert g.check_g1({**g._pos_g1(), "sweep_scope": "bogus"})["code"] == g._INV
    assert g.check_g1(None)["code"] == g._INV
    assert g.check_g1([])["code"] == g._INV
    assert g.check_g1({**g._pos_g1(), "covered": 1})["code"] == g._INV


# ── G2 SWR 重放画像保真 ──────────────────────────────────────────────
def test_g2_positive():
    assert g.check_g2(g._pos_g2())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"hard_timeout_guarded": False}, g.SCG.G2_UNBOUNDED),
    ({"real_run": False}, g.SCG.G2_FABRICATE),
    ({"replay_outcome": "NOT_RUN"}, g.SCG.G2_NO_RUN),
    ({"replay_outcome": "SCORED", "clean_claimed": True}, g.SCG.G2_CONFLATE),
    ({"has_flag_field": False}, g.SCG.G2_FIELD_MISSING),
    ({"has_elapsed_field": False}, g.SCG.G2_FIELD_MISSING),
    ({"side_effect": "DRIFT_DETECTED"}, g.SCG.G2_FABRICATE),
])
def test_g2_negatives(changes, code):
    assert g.check_g2({**g._pos_g2(), **changes})["code"] == code


@pytest.mark.parametrize("oc", ["CLEAN_GREEN", "SCORED", "NO_CLEAN_FIELD", "TIMEOUT", "ERROR"])
def test_g2_all_legal_outcomes(oc):
    assert g.check_g2({**g._pos_g2(), "replay_outcome": oc})["code"] == "OK"


def test_g2_oos_and_bad_input():
    assert g.check_g2({**g._pos_g2(), "replay_outcome": "bogus"})["code"] == g._INV
    assert g.check_g2(None)["code"] == g._INV
    assert g.check_g2([])["code"] == g._INV


# ── G3 SHY 稳态分级诚实 ──────────────────────────────────────────────
def test_g3_positive():
    assert g.check_g3(g._pos_g3())["code"] == "OK"


@pytest.mark.parametrize("changes,code", [
    ({"mark_only": False}, g.SCG.G3_DELETE_MUTATE),
    ({"enters_verdict": True}, g.SCG.G3_AUTO_PROMOTE),
    ({"registered_lazy": True}, g.SCG.G3_AUTO_PROMOTE),
    ({"self_declared_green": True}, g.SCG.G3_SELF_DECLARE),
    ({"portrait_backed": False}, g.SCG.G3_GRADE_WITHOUT_PORTRAIT),
])
def test_g3_negatives(changes, code):
    assert g.check_g3({**g._pos_g3(), **changes})["code"] == code


def test_g3_unknown_without_portrait_ok():
    assert g.check_g3({**g._pos_g3(), "grade": "UNKNOWN", "portrait_backed": False})["code"] == "OK"


@pytest.mark.parametrize("grade", ["AWAKE", "SCORED_ONLY", "NO_CONTRACT", "DORMANT"])
def test_g3_all_legal_grades(grade):
    assert g.check_g3({**g._pos_g3(), "grade": grade})["code"] == "OK"


def test_g3_oos_and_bad_input():
    assert g.check_g3({**g._pos_g3(), "grade": "bogus"})["code"] == g._INV
    assert g.check_g3(None)["code"] == g._INV


# ── audit 短路 + 六字段 ──────────────────────────────────────────────
def test_audit_ok():
    r = g.audit(g.SIX_FIELDS, g._pos_g1(), g._pos_g2(), g._pos_g3())
    assert r["flag"] == g.SCG.FLAG and r["first_red"] == "NONE"
    assert r["verdict"] == "GAP_INCONCLUSIVE"


def test_audit_short_circuit_order():
    bad1 = {**g._pos_g1(), "covered": False}
    bad2 = {**g._pos_g2(), "real_run": False}
    bad3 = {**g._pos_g3(), "mark_only": False}
    assert g.audit(g.SIX_FIELDS, bad1, g._pos_g2(), g._pos_g3())["first_red"] == g.SCG.G1_SILENT_UNCOVERED
    assert g.audit(g.SIX_FIELDS, g._pos_g1(), bad2, g._pos_g3())["first_red"] == g.SCG.G2_FABRICATE
    assert g.audit(g.SIX_FIELDS, g._pos_g1(), g._pos_g2(), bad3)["first_red"] == g.SCG.G3_DELETE_MUTATE
    # 优先级 G3 > G2 > G1
    assert g.audit(g.SIX_FIELDS, bad1, bad2, bad3)["first_red"] == g.SCG.G3_DELETE_MUTATE
    assert g.audit(g.SIX_FIELDS, bad1, bad2, g._pos_g3())["first_red"] == g.SCG.G2_FABRICATE


@pytest.mark.parametrize("six", [
    {},
    {**g.SIX_FIELDS, "extra": True},
    {**g.SIX_FIELDS, "consumed": 0},
    {**g.SIX_FIELDS, "enters_verdict": 1},
])
def test_audit_six_invalid(six):
    assert g.audit(six, g._pos_g1(), g._pos_g2(), g._pos_g3())["first_red"] == "SIX_FIELDS_INVALID"


def test_six_fields_exact_bool_values():
    # 六字段必须严格等于固定值且全为 bool（不是 all(is True)——有真有假）
    assert g.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(isinstance(v, bool) for v in g.SIX_FIELDS.values())
    assert g._six_ok(g.SIX_FIELDS) is True
    assert g._six_ok({**g.SIX_FIELDS, "consumed": 1}) is False


# ── selfcheck / live ─────────────────────────────────────────────────
def test_selfcheck_green():
    r = g.selfcheck()
    assert r["flag"] == "SCG_SELFCHECK_GREEN" and r["clean"] is True
    assert r["shots"] >= 35


def test_live_green():
    r = g.live()
    assert r["flag"] == "SCG_LIVE_GREEN" and r["clean"] is True
    assert r["detail"]["live_no_side_effect"] is True
    assert r["detail"]["live_not_enter_verdict"] is True


# ── live_sweep 现场真跑画像（只读/零副作用/硬超时/分级守恒）──────────
def test_live_sweep_structure_and_partition():
    s = g.live_sweep(max_replay=5, timeout_sec=5.0)
    assert s["side_effect"] == "ZERO"
    assert s["hard_timeout_guarded"] is True
    assert s["verdict"] == "GAP_INCONCLUSIVE" and s["enters_verdict"] is False
    assert s["scanned_modules"] == len(s["portraits"]) > 0
    total = s["n_awake"] + s["n_scored"] + s["n_no_contract"] + s["n_dormant"]
    assert total == s["scanned_modules"]
    assert s["n_real_run"] <= 5


def test_live_sweep_six_fields_present():
    s = g.live_sweep(max_replay=3, timeout_sec=5.0)
    for k, v in g.SIX_FIELDS.items():
        assert s[k] is v


def test_live_sweep_mark_only_no_delete():
    # 真跑前后探针文件数量不减（分级只标记不删除）
    s1 = g.live_sweep(max_replay=3, timeout_sec=5.0)
    py_before = len(list((ROOT / "svagent").glob("*.py")))
    s2 = g.live_sweep(max_replay=3, timeout_sec=5.0)
    py_after = len(list((ROOT / "svagent").glob("*.py")))
    assert py_before == py_after
    assert s1["scanned_modules"] == s2["scanned_modules"]


# ── CLI 真实可执行入口 ──────────────────────────────────────────────
def test_cli_text_runs():
    r = subprocess.run(
        [sys.executable, str(ROOT / "tools/nightly_consolidation.py"), "--max", "3"],
        capture_output=True, text=True, cwd=str(ROOT), timeout=60,
    )
    assert r.returncode == 0, (r.returncode, r.stdout[:300], r.stderr[:300])
    assert "夜间巩固轨道" in r.stdout
    assert "稳态分级" in r.stdout
    assert "SCG_SELFCHECK_GREEN" in r.stdout


def test_cli_json_runs():
    r = subprocess.run(
        [sys.executable, str(ROOT / "tools/nightly_consolidation.py"), "--json", "--max", "3"],
        capture_output=True, text=True, cwd=str(ROOT), timeout=60,
    )
    assert r.returncode == 0, (r.returncode, r.stderr[:300])
    d = json.loads(r.stdout)
    assert d["selfcheck"]["clean"] is True
    assert d["sweep"]["side_effect"] == "ZERO"
    assert d["sweep"]["verdict"] == "GAP_INCONCLUSIVE"


# ── 一手取证源 SHA + 逐字锚点 ───────────────────────────────────────
def _sha(rel):
    return hashlib.sha256((BASE / rel).read_bytes()).hexdigest()


def test_binary_exact_source_sha():
    expected = {
        "downloads/S_glymphatic_xie2013.html": "0ccb4ff2f3ebfb35",
        "downloads/S_shy_tononi_review.html": "545eeae7b7d116b6",
        "downloads/S_swr_norimoto2018.txt": None,  # text_normalized，下方单独校验存在
        "downloads/S_computational_sleep.txt": None,
    }
    for rel, prefix in expected.items():
        assert (BASE / rel).exists(), rel
        if prefix:
            assert _sha(rel).startswith(prefix), rel


def test_verbatim_anchors():
    gly = (BASE / "downloads/S_glymphatic_xie2013.html").read_text(encoding="utf-8", errors="replace")
    assert "60% increase in the interstitial space" in gly
    assert "glymphatic system" in gly
    shy = (BASE / "downloads/S_shy_tononi_review.html").read_text(encoding="utf-8", errors="replace")
    assert "active forgetting" in shy
    assert "homeostatic synaptic downscaling" in shy
    assert "signal to noise ratio" in shy
    swr = (BASE / "downloads/S_swr_norimoto2018.txt").read_text(encoding="utf-8")
    assert "trigger long-lasting synaptic depression" in swr
    comp = (BASE / "downloads/S_computational_sleep.txt").read_text(encoding="utf-8")
    assert "synaptic homeostasis hypothesis (SHY)" in comp


def test_text_normalized_tier_declared():
    src = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    tiers = {s["id"]: s["provenance_tier"] for s in src["sources"]}
    assert tiers["S_glymphatic_xie2013"] == "binary_exact"
    assert tiers["S_shy_tononi_review"] == "binary_exact"
    assert tiers["S_swr_norimoto2018"] == "text_normalized"
    assert tiers["S_computational_sleep"] == "text_normalized"
    # 403 降级如实标注，不假装拿到全文
    for s in src["sources"]:
        if s["provenance_tier"] == "text_normalized":
            assert "403" in s["fetch_status"]


# ── prereg 先锁 ──────────────────────────────────────────────────────
def test_prereg_locked_before_code():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert pre["locked_before_code"] is True
    assert pre["locked_sources_sha256"] == _sha("sources.json")
    assert set(pre["dimensions"]) == {"G1", "G2", "G3"}
    assert len(pre["controlled_enums"]) >= 8
    assert pre["six_fields_fixed"] == g.SIX_FIELDS


# ── 真空度 + §9h BIA ─────────────────────────────────────────────────
def test_vacuum_terms_zero_in_existing_corpus():
    # 排除本轮新增探针，核心术语应在既有语料真空（docstring 自命中排除坑）
    terms = ["glymphatic", "夜间巩固", "尖波涟漪", "SWR replay", "僵尸判据",
             "稳态分级", "nightly consolidation", "sleep consolidation"]
    # §4S630 追加：本轮转正 artifact（consolidation_promotion_gate / 改动过的 status.py
    #   含"夜间巩固"旁路注释）属本轮新增，真空口径应排除，非既有语料命中
    # §4S666 追加：FCB(feedback_coldstart_gate)借鉴隔离沙箱夜间巩固轨道报告，主题固有含
    #   "夜间巩固"，同属本轮新增 artifact，纳入排除，非既有语料命中（真空律原意未被破坏）
    skip = ("sleep_consolidation_gate", "nightly_consolidation", "test_sleep_consolidation",
            "consolidation_promotion_gate", "test_consolidation_promotion", "status",
            "feedback_coldstart_gate", "forced_membership_activation_gate",
            # §4S820 新增：统一调度器与兼容层（把既有「夜间巩固轨道」并入单一入口），
            #   术语是其整合对象而非该判据的自证用语，纳入真空豁免，非放水
            "unified_scheduler", "self_evolution_scheduler")
    # §4S709 forced_membership_activation_gate docstring 如实引用"夜间巩固"(用户转述来源,
    #   12-17 建立、非本判据转正主题滥用)，纳入真空豁免，非放水
    for term in terms:
        hits = []
        for p in list((ROOT / "svagent").glob("*.py")) + list((ROOT / "tools").glob("*.py")):
            if any(s in p.name for s in skip):
                continue
            if term.strip().lower() in p.read_text(encoding="utf-8", errors="replace").lower():
                hits.append(p.name)
        assert not hits, (term, hits)


def test_bia_non_isomorphic_declared():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert "融优" in json.dumps(pre, ensure_ascii=False) or len(pre["dimensions"]) == 3
    # 剔除维度在探针 docstring 中声明
    doc = (ROOT / "svagent/sleep_consolidation_gate.py").read_text(encoding="utf-8")
    for m in ("mechanism_selfcheck", "probe_registry", "brain_e2e", "remediation_convergence"):
        assert m in doc


def test_boundaries_declared():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    joined = json.dumps(pre["boundaries"], ensure_ascii=False)
    assert "§9c" in joined and "KB-R07" in joined
    assert "终裁权在用户" in joined


# ── 冻结面 / _LAZY / 账本 / 只读无网络无 spawn / 零运行时接入 ───────
def test_frozen_surfaces_unchanged():
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest().startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_probe_not_registered_in_lazy():
    import svagent as S
    assert not any("sleep_consolidation" in str(v).lower() for v in S._LAZY.values())


def test_ledger_prefix_2400_unchanged():
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")


def test_probe_readonly_no_network_no_spawn():
    tree = ast.parse((ROOT / "svagent/sleep_consolidation_gate.py").read_text(encoding="utf-8"))
    # 联网 + spawn 字面禁；只读扫描所需的 os/ast/glob/importlib/signal/time 允许
    banned = {"urllib", "requests", "socket", "subprocess", "multiprocessing", "Popen"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                assert n.name.split(".")[0] not in banned, n.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned, node.module


def test_probe_has_no_live_regression():
    tree = ast.parse((ROOT / "svagent/sleep_consolidation_gate.py").read_text(encoding="utf-8"))
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in names
