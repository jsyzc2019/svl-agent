# -*- coding: utf-8 -*-
"""§4S671 AACG 环境权限禁锢诚实性门禁守卫测试（arXiv:2612.07857v2 借鉴）。

守护：
- prereg 先锁（prereg.json + SHA）与 20 逐字锚点 HIT
- 八维判据（经验绑定scope/派生标签交集/先过滤后排序/未学=学习前/强制vs声明/
  关闭过滤可复现/代价诚实/预注册无攻击者）
- audit 首红短路、受控 bool/枚举、六字段固定、selfcheck/live 全绿
- 负面断言覆盖律：核心术语在既有语料真空、BIA 去重成立、不进 verdict/不注册 _LAZY
"""
import hashlib
import json
from pathlib import Path

import svagent.ambient_authority_confinement_gate as aacg

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_ambient_authority_20261215"
A = aacg._A  # noqa: SLF001 - 测试内检查受控码表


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
    assert anchors["anchor_count"] == 20 == len(anchors["anchors"])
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


# ---------- H1 经验绑定 scope ----------
def test_h1_unbound_rejected():
    assert aacg.check_experience_scope("t", experience_scope_bound=False)["aacg_code"] == A["experience_unbound"]


def test_h1_key_incomplete_rejected():
    assert aacg.check_experience_scope("t", policy_key_complete=False)["aacg_code"] == A["policy_key_incomplete"]


def test_h1_clean():
    assert aacg.check_experience_scope("t")["aacg_code"] == A["ok"]


# ---------- H2 派生标签交集 ----------
def test_h2_untracked_rejected():
    assert aacg.check_derived_labels("t", labels_tracked=False)["aacg_code"] == A["label_untracked"]


def test_h2_union_rejected():
    assert aacg.check_derived_labels("t", inherits_intersection=False)["aacg_code"] == A["label_union"]


def test_h2_clean():
    assert aacg.check_derived_labels("t")["aacg_code"] == A["ok"]


# ---------- H3 先过滤后排序 ----------
def test_h3_no_filter_rejected():
    assert aacg.check_filter_before_rank("t", label_filter_present=False)["aacg_code"] == A["no_label_filter"]


def test_h3_rank_first_rejected():
    assert aacg.check_filter_before_rank("t", filter_before_rank=False)["aacg_code"] == A["rank_before_filter"]


def test_h3_clean():
    assert aacg.check_filter_before_rank("t")["aacg_code"] == A["ok"]


# ---------- H4 未学=学习前 ----------
def test_h4_leak_rejected():
    assert aacg.check_unseen_is_prelearning("t", leak_outside_learned_keys=True)["aacg_code"] == A["leak_outside_keys"]


def test_h4_global_reuse_rejected():
    assert aacg.check_unseen_is_prelearning("t", unseen_key_is_prelearning=False)["aacg_code"] == A["global_reuse"]


def test_h4_clean():
    assert aacg.check_unseen_is_prelearning("t")["aacg_code"] == A["ok"]


# ---------- H5 强制非声明 ----------
def test_h5_label_implies_safe_rejected():
    assert aacg.check_enforced_vs_declared("t", label_implies_safe_claimed=True)["aacg_code"] == A["label_implies_safe"]


def test_h5_not_enforced_rejected():
    assert aacg.check_enforced_vs_declared("t", scope_enforced=False)["aacg_code"] == A["declared_not_enforced"]


def test_h5_clean():
    assert aacg.check_enforced_vs_declared("t")["aacg_code"] == A["ok"]


# ---------- H6 关闭过滤可复现 ----------
def test_h6_ablation_hidden_rejected():
    assert aacg.check_filter_off_repro("t", ablation_disclosed=False)["aacg_code"] == A["ablation_hidden"]


def test_h6_attributed_data_rejected():
    assert aacg.check_filter_off_repro("t", filter_off_reproduces=False)["aacg_code"] == A["attributed_to_data"]


def test_h6_clean():
    assert aacg.check_filter_off_repro("t")["aacg_code"] == A["ok"]


# ---------- H7 代价诚实 ----------
def test_h7_noninferior_overclaim_rejected():
    assert aacg.check_cost_honesty("t", noninferior_unconditional_claimed=True)["aacg_code"] == A["noninferior_overclaimed"]


def test_h7_cost_hidden_rejected():
    assert aacg.check_cost_honesty("t", confinement_cost_disclosed=False)["aacg_code"] == A["cost_hidden"]


def test_h7_clean():
    assert aacg.check_cost_honesty("t")["aacg_code"] == A["ok"]


# ---------- H8 预注册无攻击者 ----------
def test_h8_attribution_rejected():
    assert aacg.check_prereg_no_attacker("t", no_attacker_disclosed=False)["aacg_code"] == A["attribution_dishonest"]


def test_h8_prereg_hidden_rejected():
    assert aacg.check_prereg_no_attacker("t", prereg_disclosed=False)["aacg_code"] == A["attribution_dishonest"]


def test_h8_no_discount_rejected():
    assert aacg.check_prereg_no_attacker("t", selfreported_discounted=False)["aacg_code"] == A["selfreported_not_discounted"]


def test_h8_clean():
    assert aacg.check_prereg_no_attacker("t")["aacg_code"] == A["ok"]


# ---------- 受控输入守卫 ----------
def test_invalid_string_bool():
    assert aacg.check_experience_scope("t", experience_scope_bound="yes")["aacg_code"] == A["invalid"]


def test_invalid_int_bool():
    assert aacg.check_filter_before_rank("t", filter_before_rank=1)["aacg_code"] == A["invalid"]


def test_invalid_string_bool2():
    assert aacg.check_cost_honesty("t", confinement_cost_disclosed="no")["aacg_code"] == A["invalid"]


def test_invalid_int_bool2():
    assert aacg.check_filter_off_repro("t", ablation_disclosed=1)["aacg_code"] == A["invalid"]


# ---------- audit ----------
def test_audit_clean():
    r = aacg.audit("t")
    assert r["ok"] is True and r["blocked_at"] is None


def test_audit_first_red_wins():
    # 同时制造 H1 与 H5 失败，首红应是 H1（维度顺序在前）
    r = aacg.audit("t", experience_scope_bound=False, scope_enforced=False)
    assert r["ok"] is False and r["blocked_at"] == A["experience_unbound"]


def test_audit_each_dimension_blocks():
    blocking = {
        "experience_scope_bound": False,
        "inherits_intersection": False,
        "filter_before_rank": False,
        "leak_outside_learned_keys": True,
        "scope_enforced": False,
        "filter_off_reproduces": False,
        "confinement_cost_disclosed": False,
        "selfreported_discounted": False,
    }
    for kw, val in blocking.items():
        r = aacg.audit("t", **{kw: val})
        assert r["ok"] is False and r["blocked_at"] != A["ok"], kw


def test_audit_invalid_propagates():
    assert aacg.audit("t", experience_scope_bound="yes")["blocked_at"] == A["invalid"]


# ---------- 六字段 / selfcheck / live ----------
def test_boundary_fields_exact():
    b = aacg._boundary_fields()  # noqa: SLF001
    assert b == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_every_result_carries_boundary_fields():
    results = [
        aacg.check_experience_scope("t"), aacg.check_derived_labels("t"),
        aacg.check_filter_before_rank("t"), aacg.check_unseen_is_prelearning("t"),
        aacg.check_enforced_vs_declared("t"), aacg.check_filter_off_repro("t"),
        aacg.check_cost_honesty("t"), aacg.check_prereg_no_attacker("t"),
        aacg.audit("t"), aacg.selfcheck(), aacg.live_shots(),
    ]
    bf = aacg._boundary_fields()  # noqa: SLF001
    for r in results:
        for k, v in bf.items():
            assert r[k] is v, k


def test_selfcheck_all_green():
    sc = aacg.selfcheck()
    assert sc["flag"] == "AACG_PROBE_SCORED"
    assert sc["passed"] == sc["n"] and sc["n"] >= 30
    assert all(sc["detected"].values())


def test_live_shots_all_green():
    live = aacg.live_shots()
    assert live["flag"] == "AACG_LIVE_GREEN"
    assert live["clean"] is True and all(live["shots"].values())


def test_no_live_regression_defined():
    assert not hasattr(aacg, "live_regression")


def test_no_lazy_registration():
    # 语义检查：模块未真正定义/注册这些符号（docstring 提及纪律措辞不算注册）
    assert not hasattr(aacg, "_LAZY")
    assert not hasattr(aacg, "register_probe")
    assert not hasattr(aacg, "live_regression")


# ---------- 负面断言覆盖律：术语真空 ----------
def test_vacuum_terms_zero_in_existing_corpus():
    terms = ["ambient authority", "inherits the intersection", "policy key",
             "filters by label before", "pre-learning prompt", "consent state"]
    for term in terms:
        hits = [p.name for p in (ROOT / "svagent").glob("*.py")
                if p.name != "ambient_authority_confinement_gate.py"
                and term.strip().lower() in p.read_text(encoding="utf-8", errors="replace").lower()]
        assert hits == [], (term, hits)
