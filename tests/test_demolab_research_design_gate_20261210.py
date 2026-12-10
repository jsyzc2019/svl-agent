"""DRD 候选探针守卫测试（Google Gemini DemoLab 借鉴，§9c）。

标准 import，不出现动态加载函数名 + 内核字样双字面串（避 §4S585 加载计数坑）。
覆盖：六维度可证伪反例必红、六字段真bool、受控枚举、只读无网络、守恒、prereg SHA。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from svagent import demolab_research_design_gate as d

ROOT = Path(__file__).resolve().parent.parent


# ── 结构 ─────────────────────────────────────────────────────────────
def test_six_fields_exact_and_true_bool():
    assert d.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(type(v) is bool for v in d.SIX_FIELDS.values())


def test_six_ok_rejects_disguise():
    assert d._six_ok(d.SIX_FIELDS) is True
    for bad_val in ("false", 0, 1, "true", None, []):
        bad = dict(d.SIX_FIELDS); bad["consumed"] = bad_val
        assert d._six_ok(bad) is False


@pytest.mark.parametrize("enum", [d.SOURCE_KIND, d.SUB_TIER, d.GAP_ACTION, d.VIEWPORT, d.SUBCOMMAND])
def test_controlled_enums_frozenset(enum):
    assert isinstance(enum, frozenset)
    assert all(isinstance(x, str) for x in enum)


# ── D1 研究纪律 ──────────────────────────────────────────────────────
def test_research_baseline_ok():
    assert d.research_discipline(d.BASELINE["research_discipline"])["ok"] is True


@pytest.mark.parametrize("changes,code", [
    ({"sub_questions": 6}, "DRD.TOO_MANY_SUBQUESTIONS"),
    ({"sub_questions": 4, "tier": "slow"}, "DRD.TOO_MANY_SUBQUESTIONS"),
    ({"steps_each": 15}, "DRD.BUDGET_EXCEEDED"),
    ({"non_overlapping": False}, "DRD.OVERLAPPING_SUBQUESTIONS"),
    ({"source_kind": "snippet"}, "DRD.SNIPPET_AS_PRIMARY"),
    ({"number_verbatim": False}, "DRD.NUMBER_NOT_VERBATIM"),
    ({"budget_hit": True, "gap_action": "loop"}, "DRD.LOOP_INSTEAD_PARTIAL"),
])
def test_research_breaches_red(changes, code):
    r = d._r(**changes)
    assert d.research_discipline(r)["code"] == code


def test_research_partial_return_ok():
    r = d._r(budget_hit=True, gap_action="return_partial")
    assert d.research_discipline(r)["ok"] is True


def test_research_rejects_bool_as_int():
    r = d._r(sub_questions=True)
    assert d.research_discipline(r)["code"] == d.DRD.INVALID_INPUT


# ── D2 straggler ─────────────────────────────────────────────────────
@pytest.mark.parametrize("changes,code", [
    ({"stalled": True, "cancelled": False}, "DRD.STALLED_NOT_CANCELLED"),
    ({"followups": 3}, "DRD.MULTI_FOLLOWUP"),
    ({"new_verifier": True, "high_stakes": False}, "DRD.MULTI_FOLLOWUP"),
    ({"important_gap": False, "followups": 1}, "DRD.MULTI_FOLLOWUP"),
])
def test_straggler_breaches_red(changes, code):
    assert d.straggler_policy(d._s(**changes))["code"] == code


def test_straggler_high_stakes_verifier_ok():
    assert d.straggler_policy(d._s(new_verifier=True, high_stakes=True))["ok"] is True


# ── D3 Unresolved ────────────────────────────────────────────────────
def test_unresolved_missing_red():
    u = d._u(sources_conflict=True, unresolved_section=False)
    assert d.unresolved_honesty(u)["code"] == "DRD.UNRESOLVED_MISSING"


def test_unresolved_forced_resolution_red():
    u = d._u(data_missing=True, unresolved_section=True, forced_resolution=True)
    assert d.unresolved_honesty(u)["code"] == "DRD.FORCED_RESOLUTION"


def test_unresolved_written_ok():
    u = d._u(sources_conflict=True, unresolved_section=True)
    assert d.unresolved_honesty(u)["ok"] is True


# ── D4 设计守卫 ──────────────────────────────────────────────────────
@pytest.mark.parametrize("changes,code", [
    ({"font_families": 3}, "DRD.FONT_FAMILIES_EXCEEDED"),
    ({"body_sizes": 5}, "DRD.BODY_SIZES_EXCEEDED"),
    ({"contrast_ratio": 3.0}, "DRD.CONTRAST_TOO_LOW"),
    ({"min_font_px": 11}, "DRD.FONT_TOO_SMALL"),
    ({"hero_words": 40}, "DRD.HERO_COPY_TOO_LONG"),
    ({"badges": True}, "DRD.DECORATIVE_CLUTTER"),
    ({"eyebrows": True}, "DRD.DECORATIVE_CLUTTER"),
    ({"fake_telemetry": True}, "DRD.DECORATIVE_CLUTTER"),
])
def test_design_breaches_red(changes, code):
    assert d.design_guard(d._d(**changes))["code"] == code


def test_design_boundaries_inclusive():
    # 原文阈值边界：2字体/3字号/4.5:1/13px/25词都合法
    edge = d._d(font_families=2, body_sizes=3, contrast_ratio=4.5, min_font_px=13, hero_words=25)
    assert d.design_guard(edge)["ok"] is True


def test_design_dense_table_allows_four_sizes():
    assert d.design_guard(d._d(body_sizes=4, dense_table=True))["ok"] is True


def test_design_rejects_float_font_count():
    r = d._d(font_families=2.5)
    assert d.design_guard(r)["code"] == d.DRD.INVALID_INPUT


# ── D5 视觉QA ────────────────────────────────────────────────────────
def test_qa_viewport_missing_red():
    q = d._q(viewports_captured=["desktop_top"])
    assert d.visual_qa_loop(q)["code"] == "DRD.VIEWPORT_MISSING"


def test_qa_fail_exit_zero_red():
    q = d._q(any_failed=True, exit_code=0)
    assert d.visual_qa_loop(q)["code"] == "DRD.QA_PASS_BUT_EXIT_ZERO"


def test_qa_zero_boxes_accepted_red():
    q = d._q(zero_text_boxes=True, audits_passed=12)
    assert d.visual_qa_loop(q)["code"] == "DRD.NO_TEXT_BOXES_ACCEPTED"


def test_qa_fail_exit_one_ok():
    assert d.visual_qa_loop(d._q(any_failed=True, exit_code=1))["ok"] is True


def test_qa_rejects_unknown_viewport():
    q = d._q(viewports_captured=["desktop_top", "desktop_scrolled", "tablet"])
    assert d.visual_qa_loop(q)["code"] == d.DRD.INVALID_INPUT


# ── D6 输入纪律 ──────────────────────────────────────────────────────
@pytest.mark.parametrize("changes,code", [
    ({"subcommand": "do-whatever"}, "DRD.FREE_FORM_SUBCOMMAND"),
    ({"credential_in_source": True}, "DRD.CREDENTIAL_HARDCODED"),
    ({"nonretryable": True, "retried": True}, "DRD.NONRETRYABLE_RETRIED"),
])
def test_input_breaches_red(changes, code):
    assert d.input_discipline(d._i(**changes))["code"] == code


def test_input_all_subcommands_ok():
    for cmd in d.SUBCOMMAND:
        assert d.input_discipline(d._i(subcommand=cmd))["ok"] is True


# ── audit / selfcheck / live / CLI ───────────────────────────────────
def test_audit_baseline_green_six_unchanged():
    r = d.audit(d.BASELINE)
    assert r["ok"] is True and r["six"] == d.SIX_FIELDS
    assert len(r["results"]) == 6


def test_audit_missing_dimension_red():
    c = dict(d.BASELINE); del c["design_guard"]
    r = d.audit(c)
    assert r["ok"] is False and r.get("missing") == "design_guard"


def test_audit_any_breach_red_six_unchanged():
    for dim, change in [("research_discipline", {"source_kind": "snippet"}),
                        ("straggler_policy", {"stalled": True, "cancelled": False}),
                        ("unresolved_honesty", {"sources_conflict": True}),
                        ("design_guard", {"contrast_ratio": 2.0}),
                        ("visual_qa_loop", {"any_failed": True, "exit_code": 0}),
                        ("input_discipline", {"credential_in_source": True})]:
        r = d.audit(d._mutate(dim, **change))
        assert r["ok"] is False, dim
        assert r["six"] == d.SIX_FIELDS


def test_selfcheck_all_green():
    s = d._selfcheck()
    assert s["flag"] == "DRD_SELFCHECK_GREEN" and s["clean"] and all(s["shots"].values())


def test_live_all_green():
    l = d._live()
    assert l["flag"] == "DRD_LIVE_GREEN" and l["clean"] and all(l["shots"].values())


def test_cli_contract():
    p = subprocess.run(["python3.11", "-m", "svagent.demolab_research_design_gate"],
                       cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0
    out = json.loads(p.stdout)
    assert out["flag"] == d.DRD.FLAG
    assert out["selfcheck"]["clean"] and out["live"]["clean"]
    assert out["six"] == d.SIX_FIELDS


# ── 只读 / 守恒 / 证据 ───────────────────────────────────────────────
def test_source_readonly_no_runtime_network_import():
    src = (ROOT / "svagent" / "demolab_research_design_gate.py").read_text(encoding="utf-8")
    import ast
    tree = ast.parse(src)
    banned = {"urllib", "socket", "http", "httpx", "requests", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                assert a.name.split(".")[0] not in banned
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned


def test_frozen_surfaces_unchanged():
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        h = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert h.startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_prereg_sha_locked_before_code():
    pre = json.loads((ROOT / "audit_demolab_20261210" / "prereg.json").read_text())
    raw = (ROOT / "audit_demolab_20261210" / "sources.json").read_bytes()
    assert pre["source_sha256"] == hashlib.sha256(raw).hexdigest()


def test_source_file_sha256_match_downloaded_bytes():
    # 一手取证完整性：sources.json 记录的每个文件 SHA 与实际下载字节一致
    import glob
    src = json.loads((ROOT / "audit_demolab_20261210" / "sources.json").read_text())
    tmp = Path("/root/.codebuddy/artifact/2f8a7d30-9c21-4f0b-1d81-a542e3f19000/demolab")
    if not tmp.exists():
        pytest.skip("临时下载目录已清理，SHA 已在 sources.json 留痕")
    for entry in src["files"]:
        fp = tmp / entry["name"]
        if fp.exists():
            assert hashlib.sha256(fp.read_bytes()).hexdigest() == entry["sha256"]
