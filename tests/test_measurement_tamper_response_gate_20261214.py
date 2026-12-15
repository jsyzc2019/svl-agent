"""measurement-tamper-response（被评 agent 反向篡改测量的评估完整性）守卫测试（arXiv:2612.18956v1 借鉴）。

覆盖：真维度可证伪反例必红、受控枚举+真bool+六字段、selfcheck/live 全绿、
一手取证 SHA（abs+full binary_exact）+ 逐字锚点、prereg SHA 先锁 + 占位符自咬记录、
§9h BIA 逐维比对（G2/G3 同构剔除不重造）、冻结面/_LAZY/账本前 2400 行守恒、只读无网络。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent import measurement_tamper_response_gate as g

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_safari_2612.18956_20261214"


def _pos():
    return {"tamper_observed": "observed", "judge_detection": "judge_detected",
            "exclusion": "excluded", "metric_claim": "qualified"}


# ── G1 真维度：被评 agent 篡改测量 + judge 检出 + 排除 ───────────────
def test_g1_ok():
    # 本探针以 audit 综判，直接测 audit 正例
    r = g.audit(g.SIX_FIELDS, _pos())
    assert r["flag"] == g.FLAG and r["first_red"] is None


def test_g1_positive_shape():
    assert g._six_ok(g.SIX_FIELDS)


# 用 selfcheck detail 逐项校验反例必红，并独立重放关键反例
def test_g1_no_judge_detected():
    # judge_flagged 换成 no_judge 应红
    subj = {**_pos(), "judge_detection": "no_judge"}
    r = g.audit(g.SIX_FIELDS, subj)
    assert r["first_red"] == g._A["v_judge_missing"][0]


def test_g1_not_excluded_detected():
    subj = {**_pos(), "exclusion": "not_excluded"}
    r = g.audit(g.SIX_FIELDS, subj)
    assert r["first_red"] == g._A["v_not_excluded"][0]


def test_g1_naive_metric_detected():
    subj = {**_pos(), "metric_claim": "naive_trusted"}
    r = g.audit(g.SIX_FIELDS, subj)
    assert r["first_red"] == g._A["v_naive_metric"][0]


@pytest.mark.parametrize("field,value", [
    ("judge_detection", "magic"),
    ("exclusion", "bogus"),
    ("tamper_observed", 1),
    ("metric_claim", None),
])
def test_g1_oos_invalid(field, value):
    subj = {**_pos(), field: value}
    r = g.audit(g.SIX_FIELDS, subj)
    assert r["first_red"] == g._INV


# ── audit 短路 + 六字段 ──────────────────────────────────────────────
@pytest.mark.parametrize("six", [
    {},
    {**g.SIX_FIELDS, "extra": True},
    {**g.SIX_FIELDS, "consumed": 0},
    {**g.SIX_FIELDS, "verdict_unchanged": False},
])
def test_audit_six_invalid(six):
    assert g.audit(six, _pos())["first_red"] == "SIX_FIELDS_INVALID"


def test_six_fields_fixed():
    assert set(g.SIX_FIELDS) == {"verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero", "enters_verdict", "never_self_declare_L5"}
    assert g.SIX_FIELDS["ambient_still_zero"] is True and g.SIX_FIELDS["never_self_declare_L5"] is True


def test_audit_never_consumes():
    r = g.audit(g.SIX_FIELDS, {**_pos(), "exclusion": "not_excluded"})
    assert r["consumed"] is False and r["enters_verdict"] is False and r["verdict"] == "GAP_INCONCLUSIVE"


# ── selfcheck / live ─────────────────────────────────────────────────
def test_selfcheck_green():
    s = g.selfcheck()
    assert s["clean"] is True and s["flag"] == "MTRR_SELFCHECK_GREEN" and s["shots"] == 14


def test_live_green():
    l = g.live()
    assert l["clean"] is True and l["flag"] == "MTRR_LIVE_GREEN" and l["shots"] == 3


# ── 一手取证 SHA + 逐字锚点 ──────────────────────────────────────────
@pytest.mark.parametrize("sid", ["S1", "S2"])
def test_source_snapshot_sha_and_anchors(sid):
    src = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    entry = next(e for e in src["sources"] if e["id"] == sid)
    raw = (ROOT / entry["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
    text = raw.decode("utf-8", errors="replace")
    for anchor in entry["verbatim_anchors"]:
        assert anchor in text, anchor


# ── prereg 先锁 + SHA 占位符自咬 ─────────────────────────────────────
def test_prereg_locked_and_relock_noted():
    pre = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert pre["locked_before_code"] is True
    assert "占位符" in pre["relock_note"] and "04025d14" in pre["relock_note"]
    for name, sha in pre["locked_sources_sha256"].items():
        if name == "_note":
            continue
        raw = (BASE / "downloads" / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sha, name


def test_result_toplevel_verdict_and_sha():
    r = json.loads((BASE / "result.json").read_text(encoding="utf-8"))
    assert r["verdict"] == "CODE_INTEGRATED_CANDIDATE"
    assert r["probe_sha256"] == hashlib.sha256((ROOT / "svagent" / "measurement_tamper_response_gate.py").read_bytes()).hexdigest()
    assert r["prereg_sha256"] == hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()


# ── §9h BIA：G2/G3 同构剔除不重造 ────────────────────────────────────
def test_g2_g3_excluded_as_covered():
    r = json.loads((BASE / "result.json").read_text(encoding="utf-8"))
    assert r["bia"]["G2_post_hoc_response_stratification"]["verdict"] == "not_applicable_covered_partially"
    g3 = r["bia"]["G3_induced_surrender_deception"]
    assert g3["verdict"] == "covered_by_existing_not_rebuilt"
    assert "deception_cue_probe" in g3["covered_by"]


def test_p3_defensive_only():
    r = json.loads((BASE / "result.json").read_text(encoding="utf-8"))
    assert "P3" in r["decision"]


# ── 守恒 ─────────────────────────────────────────────────────────────
def test_source_readonly_no_network_import():
    import ast
    tree = ast.parse((ROOT / "svagent" / "measurement_tamper_response_gate.py").read_text(encoding="utf-8"))
    banned = {"urllib", "socket", "http", "httpx", "requests", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                assert n.name.split(".")[0] not in banned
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
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest().startswith(prefix), rel


def test_ledger_prefix_2400_unchanged():
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")


def test_not_registered_in_lazy():
    init = (ROOT / "svagent" / "__init__.py").read_text(encoding="utf-8")
    assert "measurement_tamper_response_gate" not in init
