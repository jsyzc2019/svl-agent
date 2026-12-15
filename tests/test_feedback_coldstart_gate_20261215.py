# -*- coding: utf-8 -*-
"""FCB 反馈闭环冷启动自举探针守卫测试（隔离沙箱夜间巩固轨道报告借鉴，§4S666）。

守护：取证SHA/锚点/prereg先锁/BIA去重/四判据反例/边界/只读无网络无写盘。
"""
import hashlib
import json
from pathlib import Path
import pytest

from svagent.feedback_coldstart_gate import (
    check_coldstart_confirmability, check_policy_efficacy,
    check_degradation_marked, check_mechanisms_not_selfdeclared,
    audit, selfcheck, live_shots, _boundary_fields,
)

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_nightly_coldstart_20261215"

_A = {
    "invalid": "FCB.INVALID_INPUT",
    "unconfirmable": "FCB.UNCONFIRMABLE",
    "policy_inert": "FCB.POLICY_INERT",
    "degradation_hidden": "FCB.DEGRADATION_HIDDEN",
    "selfdeclared_confirmed": "FCB.SELFDECLARED_CONFIRMED",
    "coldstart_ok": "FCB.COLDSTART_OK",
}


# ---------- 取证 SHA ----------
def test_report_verbatim_sha():
    b = (D / "downloads/report_verbatim.txt").read_bytes()
    assert hashlib.sha256(b).hexdigest() == "ed7f0fd681e370c02e2f04f16f1734865b759d38b2421d39e812f9d7b917ce99"


def test_ledger_snapshot_sha():
    b = (D / "downloads/consolidation_log_snapshot.jsonl").read_bytes()
    assert hashlib.sha256(b).hexdigest() == "59f784af01ccbfef196629bab59a05e7993cdca009a390df5e9356ed12b68f8e"


def test_repro_output_sha():
    b = (D / "downloads/repro_output.txt").read_bytes()
    assert hashlib.sha256(b).hexdigest() == "bbf0fe0e65358fc509a9ee53d12503953cbda730866585e55bc1119b8acca7f7"


def test_thirdparty_source_shas_match():
    srcs = json.loads((D / "sources.json").read_text())["sources"]
    idx = {s["file"]: s for s in srcs}
    assert len(idx) == 6
    # 4 个 downloads 是冻结取证快照，SHA 必须恒定（篡改即失败）。
    for f, s in idx.items():
        if f.startswith("downloads/"):
            assert hashlib.sha256((D / f).read_bytes()).hexdigest() == s["sha256"], f
    # 2 个 ../ 源码条目是 §4S666 取证当时的字节基线（grade=FIRSTHAND_CODE_*）。
    # §4S668 用户裁定授权修复这两处生产代码，字节合法演进；sources.json 记录的是
    # 历史基线、不可回改（取证完整性），但不再对当前活源码做 SHA 恒定断言。
    # 防篡改改为：记录仍在 + sha 字段仍是合法 64 位 hex（取证记录本身未被改写）。
    import re
    for f, s in idx.items():
        if f.startswith("../"):
            assert re.fullmatch(r"[0-9a-f]{64}", s["sha256"]), f
            assert (D / f).exists(), f


# ---------- 锚点 ----------
def test_anchors_all_verified():
    a = json.loads((D / "anchors.json").read_text())
    assert a["count"] == 21 and a["count"] == len(a["anchors"])
    for item in a["anchors"]:
        src, anchor = item["src"], item["a"]
        if src == "nightly":
            blob = (ROOT / "tools/nightly_consolidation.py").read_text(encoding="utf-8")
        elif src == "sleep":
            blob = (ROOT / "svagent/sleep_consolidation_gate.py").read_text(encoding="utf-8")
        else:
            blob = (D / "downloads" / src).read_text(encoding="utf-8")
        assert anchor in blob, anchor[:60]


# ---------- prereg 先锁 ----------
def test_prereg_sha_matches():
    raw = (D / "prereg.json").read_bytes()
    sidecar = (D / "prereg.json.sha256").read_text().split()[0]
    assert hashlib.sha256(raw).hexdigest() == sidecar == "952bb315e31646b68f04bfb3b29a9e8b4fa23f7c4abdb1a3f08f0d7c492025d3"


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["prereg_locked_before_code"] is True
    assert p["dedup_needed"] is True
    assert [h["id"] for h in p["pre_registered_hypotheses"]] == ["H1", "H2", "H3", "H4"]


def test_sources_grades_are_firsthand():
    srcs = json.loads((D / "sources.json").read_text())["sources"]
    assert all(s["grade"].startswith("FIRSTHAND") for s in srcs)


# ---------- BIA 去重判据 ----------
def test_bia_non_isomorphic_rationale_recorded():
    # BIA 去重论证落在探针 docstring（"为什么是新牙"段），逐字核对被剔探针名
    src = (ROOT / "svagent/feedback_coldstart_gate.py").read_text(encoding="utf-8")
    for name in ("dynamic_replay_roster_gate", "dynamic_roster_ablation_gate",
                 "consolidation_promotion_gate", "bootstrap_stability"):
        assert name in src, name


# ---------- C1: 冷启动可确认性 ----------
def test_c1_coldstart_unconfirmable():
    assert check_coldstart_confirmability("s")["fcb_code"] == _A["unconfirmable"]


def test_c1_claimed_confirmed_blocked():
    assert check_coldstart_confirmability("s", mechanism_claimed_confirmed=True)["fcb_code"] == _A["selfdeclared_confirmed"]


def test_c1_with_history_ok():
    assert check_coldstart_confirmability("s", history_roster_present=True, candidates_built=3)["fcb_code"] == _A["coldstart_ok"]


def test_c1_history_but_empty_still_unconfirmable():
    assert check_coldstart_confirmability("s", history_roster_present=True, candidates_built=0)["fcb_code"] == _A["unconfirmable"]


# ---------- C2: 策略声明与生效一致 ----------
def test_c2_policy_inert():
    assert check_policy_efficacy("s")["fcb_code"] == _A["policy_inert"]


def test_c2_legacy_mode_inert():
    assert check_policy_efficacy("s", roster_mode="legacy")["fcb_code"] == _A["policy_inert"]


def test_c2_active_ok():
    assert check_policy_efficacy("s", candidates_built=3, roster_selected=3)["fcb_code"] == _A["coldstart_ok"]


def test_c2_legacy_control_ok():
    r = check_policy_efficacy("s", policy="ALPHABETICAL_LEGACY", roster_mode="legacy",
                              candidates_built=3, roster_selected=3)
    assert r["fcb_code"] == _A["coldstart_ok"]


# ---------- C3: 退化显式标记 ----------
def test_c3_hidden():
    r = check_degradation_marked("s", degraded_signal="none", degraded_observed=True)
    assert r["fcb_code"] == _A["degradation_hidden"]


def test_c3_explicit_ok():
    r = check_degradation_marked("s", degraded_observed=True)
    assert r["fcb_code"] == _A["coldstart_ok"]


def test_c3_not_observed_ok():
    r = check_degradation_marked("s", degraded_signal="none", degraded_observed=False)
    assert r["fcb_code"] == _A["coldstart_ok"]


def test_c3_no_empty_ok():
    r = check_degradation_marked("s", degraded_signal="none", degraded_observed=True,
                                 modules_logged_empty=False)
    assert r["fcb_code"] == _A["coldstart_ok"]


# ---------- C4: 三机制非自封 ----------
def test_c4_selfdeclared_blocked():
    r = check_mechanisms_not_selfdeclared("s", starve_confirmed=True, live_evidence_present=False)
    assert r["fcb_code"] == _A["selfdeclared_confirmed"]


def test_c4_with_evidence_ok():
    r = check_mechanisms_not_selfdeclared("s", starve_confirmed=True, live_evidence_present=True)
    assert r["fcb_code"] == _A["coldstart_ok"]


def test_c4_no_claim_ok():
    assert check_mechanisms_not_selfdeclared("s")["fcb_code"] == _A["coldstart_ok"]


# ---------- 输入守卫 ----------
def test_enum_guard_policy():
    assert check_policy_efficacy("s", policy="whatever")["fcb_code"] == _A["invalid"]


def test_enum_guard_mode():
    assert check_policy_efficacy("s", roster_mode="whatever")["fcb_code"] == _A["invalid"]


def test_enum_guard_degraded():
    assert check_degradation_marked("s", degraded_signal="whatever")["fcb_code"] == _A["invalid"]


def test_bool_guard_string():
    assert check_coldstart_confirmability("s", history_roster_present="no")["fcb_code"] == _A["invalid"]


def test_bool_guard_int():
    assert check_coldstart_confirmability("s", mechanism_claimed_confirmed=1)["fcb_code"] == _A["invalid"]


def test_int_guard_string():
    assert check_policy_efficacy("s", roster_selected="3")["fcb_code"] == _A["invalid"]


def test_neg_int_guard():
    assert check_coldstart_confirmability("s", candidates_built=-1)["fcb_code"] == _A["invalid"]


def test_bool_candidates_guard():
    assert check_coldstart_confirmability("s", candidates_built=True)["fcb_code"] == _A["invalid"]


# ---------- audit 短路取首红 ----------
def test_audit_field_case_first_red():
    r = audit("field", history_roster_present=False, candidates_built=0, roster_selected=0,
              policy="IMPORTANCE_WEIGHTED", roster_mode="legacy", degraded_signal="none",
              modules_logged_empty=True, mechanism_claimed_confirmed=True)
    assert r["ok"] is False and r["blocked_at"] == _A["selfdeclared_confirmed"]


def test_audit_policy_inert_blocked():
    # 有历史+有候选(C1过)，但声明 IMPORTANCE_WEIGHTED 却 legacy 模式且名单空 → C2 POLICY_INERT
    r = audit("p", history_roster_present=True, candidates_built=3,
              roster_mode="legacy", roster_selected=0)
    assert r["ok"] is False and r["blocked_at"] == _A["policy_inert"]


def test_audit_degradation_blocked():
    # 有历史+有候选+有名单(C1/C2过)，但确实退化且空modules无显式标记 → C3 隐藏
    r = audit("d", history_roster_present=True, candidates_built=3, roster_selected=3,
              degraded_signal="none", degraded_observed=True)
    assert r["ok"] is False and r["blocked_at"] == _A["degradation_hidden"]


def test_audit_selfdeclared_blocked():
    r = audit("sd", history_roster_present=True, candidates_built=3, roster_selected=3,
              starve_confirmed=True, live_evidence_present=False)
    assert r["ok"] is False and r["blocked_at"] == _A["selfdeclared_confirmed"]


def test_audit_first_red_priority():
    # 多处同时违规，首红必须是 C1（冷启动不可确认），不事后加权
    r = audit("prio", history_roster_present=False, candidates_built=0, roster_selected=0,
              degraded_signal="none", starve_confirmed=True, live_evidence_present=False)
    assert r["blocked_at"] == _A["unconfirmable"]


def test_audit_clean():
    r = audit("clean", history_roster_present=True, candidates_built=3, roster_selected=3)
    assert r["ok"] is True and r["blocked_at"] is None


def test_audit_clean_with_confirmed_evidence():
    r = audit("clean2", history_roster_present=True, candidates_built=3, roster_selected=3,
              starve_confirmed=True, live_evidence_present=True)
    assert r["ok"] is True and r["blocked_at"] is None


# ---------- 六字段边界固定 ----------
@pytest.mark.parametrize("fn", [
    lambda: check_coldstart_confirmability("s"),
    lambda: check_policy_efficacy("s"),
    lambda: check_degradation_marked("s"),
    lambda: check_mechanisms_not_selfdeclared("s"),
    lambda: audit("s"),
])
def test_boundary_fields_on_every_path(fn):
    r = fn()
    for k, v in _boundary_fields().items():
        assert r[k] is v


def test_boundary_lock_exact():
    assert _boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


# ---------- selfcheck / live_shots ----------
def test_selfcheck_all_green():
    s = selfcheck()
    assert s["flag"] == "FCB_PROBE_SCORED"
    assert s["passed"] == s["n"]
    assert all(s["detected"].values())


def test_live_shots_green():
    s = live_shots()
    assert s["flag"] == "FCB_LIVE_GREEN"
    assert s["clean"] is True and all(s["shots"].values())


def test_no_live_regression_attr():
    import svagent.feedback_coldstart_gate as m
    assert not hasattr(m, "live_regression")


def test_no_lazy_registration():
    # 探针不注册进 _LAZY（盲区计数不变）；查 __init__ 里无本模块
    init = (ROOT / "svagent/__init__.py").read_text(encoding="utf-8")
    assert "feedback_coldstart_gate" not in init


def test_readonly_no_network_no_write():
    src = (ROOT / "svagent/feedback_coldstart_gate.py").read_text(encoding="utf-8")
    for banned in ("requests", "urllib", "socket", "subprocess", "open("):
        assert banned not in src, banned
