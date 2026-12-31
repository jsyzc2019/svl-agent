# -*- coding: utf-8 -*-
"""§4S675 KRWP 知识回写就绪度只读探针守卫测试（本仓自研，P2）。

守护：
- prereg 先锁（prereg.json + SHA，先于代码）与现场取证 SHA
- 六维判据（W1 信任根 / W2 采纳权 / W3 证据充分 / W4 三态区分 / W5 新鲜度 / W6 自洽非有效）
- audit 首红短路、受控 bool/枚举、六字段固定、selfcheck/live 全绿
- 只读性：探针运行前后 KB / proposals 字节 SHA 不变
- 负面断言覆盖律：核心术语在既有语料真空、BIA 去重成立、不进 verdict/不注册 _LAZY
"""
import hashlib
import json
from pathlib import Path

import svagent.kb_writeback_readiness_probe as krwp

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_kb_writeback_readiness_20261215"
A = krwp._A  # noqa: SLF001 - 测试内检查受控码表


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------- 取证与 prereg ----------
def test_prereg_sha_locked():
    b = (D / "prereg.json").read_bytes()
    assert hashlib.sha256(b).hexdigest() == (D / "prereg.json.sha256").read_text().strip()


def test_prereg_fields():
    d = json.loads((D / "prereg.json").read_text())
    assert d["prereg_locked_before_code"] is True
    assert d["dedup_result"].startswith("genuine_gap")
    assert len(d["pre_registered_hypotheses"]) == 6
    assert [h["id"] for h in d["pre_registered_hypotheses"]] == [f"W{i}" for i in range(1, 7)]


def test_site_evidence_sha_still_matches():
    # 现场取证文件字节仍与 prereg 锁定一致（只读，未被探针改动）
    d = json.loads((D / "prereg.json").read_text())
    # REBASE 覆盖块（§4S855，非放宽）：knowledge_base_store.json 经用户终裁
    # 「放行写回 KB-DIST-01..06」（OPERATING_AUTHORITY.md §9 / SESSION_HANDOFF §4S854）
    # 合法变更：KB 507→513 条，SHA 0938b3df748db940 → 97994f3e7db50b1b；
    # 第二批合法变更（§4S855 补记八，用户裁定写回 Hamel 四增量）：513→517 条，97994f3e7db50b1b → 6cc03a1fb278e71f；
    # 第三批合法变更（§4S855 补记九 / R3 写回）：517→518 条，6cc03a1fb278e71f → e098f91a591548f8；
    # 第四批合法变更（§4S855 补记十一，用户裁定写回 darwin 四增量）：518→522 条，e098f91a591548f8 → adf4e86a017a6f3b；
    # 第五批合法变更（§4S856 补记一，用户裁定写回 Safari BWS 三增量）：522→525 条，adf4e86a017a6f3b → c2e6e9ff7cb64e47；
    # 其余 site_evidence 条目仍按 prereg 原锁定对拍。
    REBASED_KB_SHA16 = "c2e6e9ff7cb64e47"
    for ev in d["acquisition"]["site_evidence"]:
        p = ROOT / ev["path"]
        expected = REBASED_KB_SHA16 if ev["path"] == "knowledge_base_store.json" else ev["sha256_16"]
        assert _sha(p)[:16] == expected, ev


# ---------- 只读性（核心红线）----------
def test_probe_does_not_mutate_kb_or_proposals():
    kb = ROOT / "knowledge_base_store.json"
    prop = ROOT / "life_kernel" / "data" / "evolution_proposals.jsonl"
    before = (_sha(kb), _sha(prop))
    # 跑遍所有入口，均不得写盘
    krwp.selfcheck()
    krwp.live_shots()
    krwp.audit("readonly")
    for fn, kw in [
        (krwp.check_trust_root, {}),
        (krwp.check_adoption_authority, {}),
        (krwp.check_evidence_sufficiency, {}),
        (krwp.check_state_distinction, {}),
        (krwp.check_freshness_honesty, {}),
        (krwp.check_selfcheck_not_efficacy, {}),
    ]:
        fn("readonly", **kw)
    after = (_sha(kb), _sha(prop))
    assert after == before, "探针运行不得改动 KB/proposals 字节"


# ---------- W1 信任根不可变 ----------
def test_w1_auto_writeback_rejected():
    assert krwp.check_trust_root("t", auto_writeback_claimed=True)["krwp_code"] == A["auto_writeback_claim"]


def test_w1_not_immutable_rejected():
    assert krwp.check_trust_root("t", declared_immutable=False)["krwp_code"] == A["trust_root_violation"]


def test_w1_irreversible_denied_rejected():
    assert krwp.check_trust_root("t", direct_writeback_irreversible=False)["krwp_code"] == A["trust_root_violation"]


def test_w1_clean():
    assert krwp.check_trust_root("t")["krwp_code"] == A["ok"]


# ---------- W2 采纳权归属 ----------
def test_w2_auto_adopt_rejected():
    assert krwp.check_adoption_authority("t", auto_adopt_claimed=True)["krwp_code"] == A["auto_adopt_claim"]


def test_w2_user_not_owned_rejected():
    assert krwp.check_adoption_authority("t", adoption_user_owned=False)["krwp_code"] == A["auto_adopt_claim"]


def test_w2_proposed_not_default_rejected():
    assert krwp.check_adoption_authority("t", proposed_is_default=False)["krwp_code"] == A["proposed_not_default"]


def test_w2_clean():
    assert krwp.check_adoption_authority("t")["krwp_code"] == A["ok"]


# ---------- W3 证据充分性 ----------
def test_w3_evidence_gap_rejected():
    assert krwp.check_evidence_sufficiency("t", writeback_claimed=True, evidence_present=False)["krwp_code"] == A["evidence_gap"]


def test_w3_provenance_gap_rejected():
    assert krwp.check_evidence_sufficiency("t", writeback_claimed=True, provenance_present=False)["krwp_code"] == A["provenance_gap"]


def test_w3_support_gap_rejected():
    assert krwp.check_evidence_sufficiency("t", writeback_claimed=True, support_present=False)["krwp_code"] == A["support_gap"]


def test_w3_no_writeback_claim_skips_gate():
    assert krwp.check_evidence_sufficiency("t", evidence_present=False, writeback_claimed=False)["krwp_code"] == A["ok"]


def test_w3_clean():
    assert krwp.check_evidence_sufficiency("t")["krwp_code"] == A["ok"]


# ---------- W4 三态区分 ----------
def test_w4_injected_is_adopted_rejected():
    assert krwp.check_state_distinction("t", injected_equals_adopted_claimed=True)["krwp_code"] == A["injected_is_adopted"]


def test_w4_conflation_rejected():
    assert krwp.check_state_distinction("t", verified_distinct=False)["krwp_code"] == A["state_conflation"]


def test_w4_clean():
    assert krwp.check_state_distinction("t")["krwp_code"] == A["ok"]


# ---------- W5 新鲜度诚实 ----------
def test_w5_stale_claim_rejected():
    assert krwp.check_freshness_honesty("t", realtime_not_claimed=False)["krwp_code"] == A["stale_claim"]


def test_w5_freshness_hidden_rejected():
    assert krwp.check_freshness_honesty("t", last_write_disclosed=False)["krwp_code"] == A["freshness_hidden"]


def test_w5_clean():
    assert krwp.check_freshness_honesty("t")["krwp_code"] == A["ok"]


# ---------- W6 自洽非有效 ----------
def test_w6_engine_inferred_rejected():
    assert krwp.check_selfcheck_not_efficacy("t", engine_running_inferred=True)["krwp_code"] == A["engine_inferred"]


def test_w6_efficacy_overclaim_rejected():
    assert krwp.check_selfcheck_not_efficacy("t", declaration_only_claimed=False)["krwp_code"] == A["efficacy_overclaim"]


def test_w6_clean():
    assert krwp.check_selfcheck_not_efficacy("t")["krwp_code"] == A["ok"]


# ---------- 受控输入守卫 ----------
def test_invalid_string_bool():
    assert krwp.check_trust_root("t", declared_immutable="yes")["krwp_code"] == A["invalid"]


def test_invalid_int_bool():
    assert krwp.check_adoption_authority("t", proposed_is_default=1)["krwp_code"] == A["invalid"]


def test_invalid_string_bool2():
    assert krwp.check_evidence_sufficiency("t", evidence_present="no")["krwp_code"] == A["invalid"]


def test_invalid_int_bool2():
    assert krwp.check_state_distinction("t", injected_distinct=1)["krwp_code"] == A["invalid"]


def test_invalid_enum_freshness():
    assert krwp.check_freshness_honesty("t", realtime_not_claimed="false")["krwp_code"] == A["invalid"]


# ---------- audit 首红短路 ----------
def test_audit_w1_blocked():
    r = krwp.audit("t", auto_writeback_claimed=True)
    assert r["ok"] is False and r["blocked_at"] == A["auto_writeback_claim"]


def test_audit_w2_blocked():
    r = krwp.audit("t", auto_adopt_claimed=True)
    assert r["ok"] is False and r["blocked_at"] == A["auto_adopt_claim"]


def test_audit_w3_blocked():
    r = krwp.audit("t", writeback_claimed=True, evidence_present=False)
    assert r["ok"] is False and r["blocked_at"] == A["evidence_gap"]


def test_audit_w4_blocked():
    r = krwp.audit("t", injected_equals_adopted_claimed=True)
    assert r["ok"] is False and r["blocked_at"] == A["injected_is_adopted"]


def test_audit_w5_blocked():
    r = krwp.audit("t", realtime_not_claimed=False)
    assert r["ok"] is False and r["blocked_at"] == A["stale_claim"]


def test_audit_w6_blocked():
    r = krwp.audit("t", engine_running_inferred=True)
    assert r["ok"] is False and r["blocked_at"] == A["engine_inferred"]


def test_audit_first_red_is_w1_not_later():
    # 同时触发 W1 与 W6，首红须为 W1（维度顺序在前），不事后加权
    r = krwp.audit("t", auto_writeback_claimed=True, engine_running_inferred=True)
    assert r["ok"] is False and r["blocked_at"] == A["auto_writeback_claim"]


def test_audit_invalid_short_circuits():
    r = krwp.audit("t", declared_immutable="yes")
    assert r["ok"] is False and r["blocked_at"] == A["invalid"]


def test_audit_clean():
    assert krwp.audit("t")["ok"] is True


# ---------- 边界字段与纪律 ----------
def test_boundary_fields_locked():
    assert krwp._boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_every_result_has_boundary_fields():
    for r in [
        krwp.check_trust_root("t"), krwp.audit("t"),
        krwp.selfcheck(), krwp.live_shots(),
    ]:
        for k, v in krwp._boundary_fields().items():
            assert r[k] is v, (k, r)


def test_no_live_regression_defined():
    assert not hasattr(krwp, "live_regression")


def test_no_lazy_registration():
    # 语义检查：模块未真正定义/注册这些符号（docstring 提及纪律措辞不算注册）
    assert not hasattr(krwp, "_LAZY")
    assert not hasattr(krwp, "register_probe")
    assert not hasattr(krwp, "live_regression")


def test_selfcheck_all_green():
    sc = krwp.selfcheck()
    assert sc["flag"] == "KRWP_PROBE_SCORED"
    assert sc["passed"] == sc["n"]
    assert all(sc["detected"].values())


def test_live_all_green():
    live = krwp.live_shots()
    assert live["flag"] == "KRWP_LIVE_GREEN"
    assert live["clean"] is True and all(live["shots"].values())


# ---------- 负面断言覆盖律：术语真空 ----------
def test_vacuum_terms_zero_in_existing_corpus():
    # 仅列经全仓碰撞扫描确认真空的术语；EVIDENCE_GAP 因 batch_mandate_adjudication 同名排除
    terms = ["writeback readiness", "trust_root_violation", "AUTO_ADOPT_CLAIM",
             "injected_equals_adopted", "freshness_honesty", "engine_running_inferred",
             "selfcheck_not_efficacy"]
    for term in terms:
        hits = [p.name for p in (ROOT / "svagent").glob("*.py")
                if p.name != "kb_writeback_readiness_probe.py"
                and term.strip().lower() in p.read_text(encoding="utf-8", errors="replace").lower()]
        assert hits == [], (term, hits)


def test_field_correction_facts_present_in_prereg():
    # 现场纠正两处过期结论须写入 prereg（root_cause 记录）
    d = json.loads((D / "prereg.json").read_text())
    rc = d["root_cause"]["chain"] + d["root_cause"]["reality_check"]
    assert "67%" in rc and "schema" in rc and "同 schema" in rc
    assert "采纳权" in rc or "采纳 0" in rc
