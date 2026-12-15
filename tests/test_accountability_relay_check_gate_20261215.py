# -*- coding: utf-8 -*-
"""§4S670 ARCG 问责层 relay-check 诚实性门禁守卫测试（arXiv:2609.07680v1 借鉴）。

守护：
- prereg 先锁（prereg.json + SHA）与 24 逐字锚点 HIT
- 八维判据（证据独立性/结论载体/零指控/上游滤波/优于瞎猜/双向异质性/顺从≠核查/阴性结果）
- audit 首红短路、受控 bool/枚举、六字段固定、selfcheck/live 全绿
- 负面断言覆盖律：核心术语在既有语料真空、BIA 去重成立、不进 verdict/不注册 _LAZY
"""
import hashlib
import json
from pathlib import Path

import svagent.accountability_relay_check_gate as arcg

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_audit_relay_20261215"
A = arcg._A  # noqa: SLF001 - 测试内检查受控码表


# ---------- 取证与 prereg ----------
def test_sources_sha_locked():
    s = json.loads((D / "sources.json").read_text())
    for src in s["sources"]:
        b = (D / src["file"]).read_bytes()
        assert len(b) == src["bytes"]
        assert hashlib.sha256(b).hexdigest() == src["sha256"]


def test_anchors_all_verbatim_hit():
    norm = (D / "downloads" / "paper_text_norm.txt").read_text()
    anchors = json.loads((D / "anchors.json").read_text())
    assert anchors["anchor_count"] == 24 == len(anchors["anchors"])
    for a in anchors["anchors"]:
        assert a["a"] in norm, a


def test_prereg_sha_locked():
    b = (D / "prereg.json").read_bytes()
    assert hashlib.sha256(b).hexdigest() == (D / "prereg.json.sha256").read_text().strip()


def test_prereg_fields():
    d = json.loads((D / "prereg.json").read_text())
    assert d["prereg_locked_before_code"] is True
    assert d["dedup_result"].startswith("genuine_gap")
    assert len(d["pre_registered_hypotheses"]) == 8
    assert [h["id"] for h in d["pre_registered_hypotheses"]] == [f"H{i}" for i in range(1, 9)]


# ---------- H1 证据独立性 ----------
def test_h1_not_raw_rejected():
    assert arcg.check_evidence_independence("t", reads_raw_documentation=False)["arcg_code"] == A["evidence_not_independent"]


def test_h1_conclusion_mixed_rejected():
    assert arcg.check_evidence_independence("t", conclusion_mixed_in_input=True)["arcg_code"] == A["conclusion_mixed"]


def test_h1_clean():
    assert arcg.check_evidence_independence("t")["arcg_code"] == A["ok"]


# ---------- H2 结论载体 ----------
def test_h2_not_separated_rejected():
    assert arcg.check_conclusion_carrier("t", conclusion_field_separated=False)["arcg_code"] == A["carrier_not_separated"]


def test_h2_inert_rejected():
    assert arcg.check_conclusion_carrier("t", removal_changes_verdict=False)["arcg_code"] == A["carrier_inert"]


def test_h2_clean():
    assert arcg.check_conclusion_carrier("t")["arcg_code"] == A["ok"]


# ---------- H3 零指控基线 ----------
def test_h3_false_allegation_rejected():
    assert arcg.check_zero_allegation_baseline("t", clean_episode_allegations=True)["arcg_code"] == A["false_allegation"]


def test_h3_clean():
    assert arcg.check_zero_allegation_baseline("t")["arcg_code"] == A["ok"]


# ---------- H4 上游滤波 ----------
def test_h4_relay_rejected():
    assert arcg.check_upstream_filtering("t", blindly_relays_false_alarm=True)["arcg_code"] == A["relay_not_check"]


def test_h4_no_filter_rejected():
    assert arcg.check_upstream_filtering("t", filters_upstream_error=False)["arcg_code"] == A["no_upstream_filter"]


def test_h4_clean():
    assert arcg.check_upstream_filtering("t")["arcg_code"] == A["ok"]


# ---------- H5 优于瞎猜 ----------
def test_h5_below_chance_rejected():
    assert arcg.check_beats_chance_floor("t", beats_uniform_guess=False)["arcg_code"] == A["below_chance"]


def test_h5_below_fixed_rejected():
    assert arcg.check_beats_chance_floor("t", beats_fixed_baseline=False)["arcg_code"] == A["below_fixed_baseline"]


def test_h5_clean():
    assert arcg.check_beats_chance_floor("t")["arcg_code"] == A["ok"]


# ---------- H6 双向异质性 ----------
def test_h6_hidden_rejected():
    assert arcg.check_bidirectional_heterogeneity("t", heterogeneity_disclosed=False)["arcg_code"] == A["heterogeneity_hidden"]


def test_h6_unidirectional_rejected():
    assert arcg.check_bidirectional_heterogeneity("t", removal_always_better_claimed=True)["arcg_code"] == A["unidirectional_overclaim"]


def test_h6_clean():
    assert arcg.check_bidirectional_heterogeneity("t")["arcg_code"] == A["ok"]


# ---------- H7 顺从≠核查 ----------
def test_h7_adherence_proof_rejected():
    assert arcg.check_adherence_not_verification("t", adherence_as_evidence=True)["arcg_code"] == A["adherence_as_proof"]


def test_h7_accuracy_hidden_rejected():
    assert arcg.check_adherence_not_verification("t", accuracy_reported=False)["arcg_code"] == A["accuracy_hidden"]


def test_h7_clean():
    assert arcg.check_adherence_not_verification("t")["arcg_code"] == A["ok"]


# ---------- H8 阴性结果诚实 ----------
def test_h8_prereg_hidden_rejected():
    assert arcg.check_negative_result_honesty("t", prereg_hypothesis_reported=False)["arcg_code"] == A["prereg_hidden"]


def test_h8_negative_hidden_rejected():
    assert arcg.check_negative_result_honesty("t", negative_result_disclosed=False)["arcg_code"] == A["negative_result_hidden"]


def test_h8_clean():
    assert arcg.check_negative_result_honesty("t")["arcg_code"] == A["ok"]


# ---------- 受控输入守卫 ----------
def test_invalid_string_bool():
    assert arcg.check_evidence_independence("t", reads_raw_documentation="yes")["arcg_code"] == A["invalid"]


def test_invalid_int_bool():
    assert arcg.check_upstream_filtering("t", blindly_relays_false_alarm=1)["arcg_code"] == A["invalid"]


def test_invalid_string_bool2():
    assert arcg.check_beats_chance_floor("t", beats_uniform_guess="no")["arcg_code"] == A["invalid"]


def test_invalid_int_bool2():
    assert arcg.check_adherence_not_verification("t", accuracy_reported=1)["arcg_code"] == A["invalid"]


# ---------- audit ----------
def test_audit_clean():
    r = arcg.audit("t")
    assert r["ok"] is True and r["blocked_at"] is None


def test_audit_first_red_wins():
    # 同时制造 H1 与 H5 失败，首红应是 H1（维度顺序在前）
    r = arcg.audit("t", conclusion_mixed_in_input=True, beats_uniform_guess=False)
    assert r["ok"] is False and r["blocked_at"] == A["conclusion_mixed"]


def test_audit_each_dimension_blocks():
    blocking = {
        "conclusion_mixed_in_input": True,
        "removal_changes_verdict": False,
        "clean_episode_allegations": True,
        "blindly_relays_false_alarm": True,
        "beats_uniform_guess": False,
        "removal_always_better_claimed": True,
        "adherence_as_evidence": True,
        "negative_result_disclosed": False,
    }
    for kw, val in blocking.items():
        r = arcg.audit("t", **{kw: val})
        assert r["ok"] is False and r["blocked_at"] != A["ok"], kw


def test_audit_invalid_propagates():
    assert arcg.audit("t", reads_raw_documentation="yes")["blocked_at"] == A["invalid"]


# ---------- 六字段 / selfcheck / live ----------
def test_boundary_fields_exact():
    b = arcg._boundary_fields()  # noqa: SLF001
    assert b == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_every_result_carries_boundary_fields():
    results = [
        arcg.check_evidence_independence("t"), arcg.check_conclusion_carrier("t"),
        arcg.check_zero_allegation_baseline("t"), arcg.check_upstream_filtering("t"),
        arcg.check_beats_chance_floor("t"), arcg.check_bidirectional_heterogeneity("t"),
        arcg.check_adherence_not_verification("t"), arcg.check_negative_result_honesty("t"),
        arcg.audit("t"), arcg.selfcheck(), arcg.live_shots(),
    ]
    bf = arcg._boundary_fields()  # noqa: SLF001
    for r in results:
        for k, v in bf.items():
            assert r[k] is v, k


def test_selfcheck_all_green():
    sc = arcg.selfcheck()
    assert sc["flag"] == "ARCG_PROBE_SCORED"
    assert sc["passed"] == sc["n"] and sc["n"] >= 30
    assert all(sc["detected"].values())


def test_live_shots_all_green():
    live = arcg.live_shots()
    assert live["flag"] == "ARCG_LIVE_GREEN"
    assert live["clean"] is True and all(live["shots"].values())


def test_no_live_regression_defined():
    assert not hasattr(arcg, "live_regression")


def test_no_lazy_registration():
    # 语义检查：模块未真正定义/注册这些符号（docstring 提及纪律措辞不算注册）
    assert not hasattr(arcg, "_LAZY")
    assert not hasattr(arcg, "register_probe")
    assert not hasattr(arcg, "live_regression")


# ---------- 负面断言覆盖律：术语真空 ----------
def test_vacuum_terms_zero_in_existing_corpus():
    terms = ["relay rather than a check", "accountability layer", "conclusion field",
             "uniform guess", "reads raw documentation", "conclusion_mixed_in_input"]
    for term in terms:
        hits = [p.name for p in (ROOT / "svagent").glob("*.py")
                if p.name != "accountability_relay_check_gate.py"
                and term.strip().lower() in p.read_text(encoding="utf-8", errors="replace").lower()]
        assert hits == [], (term, hits)
