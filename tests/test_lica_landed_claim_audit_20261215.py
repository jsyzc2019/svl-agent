"""守卫测试：LICA 已落地改进声称审计探针（research_verification_safari_20261215）。

一手取证 research_verification_safari_20261215/sources/，prereg SHA 7cad49dd 锁于代码前。
覆盖：六维首红、受控枚举、边界六字段、无 _LAZY、不写盘、目标文件字节不变、锚点逐字。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import svagent.lica_landed_claim_audit as L

WS = Path(__file__).resolve().parents[1]
RESEARCH = WS / "research_verification_safari_20261215"


def _prereg():
    import json as j
    return j.load(open(RESEARCH / "prereg.json", encoding="utf-8"))


# ---------- prereg 先锁 + 一手源取证 --------

def test_prereg_locked_before_code():
    p = _prereg()
    assert p["prereg_locked_before_code"] is True


def test_prereg_sha_locked():
    locked = (RESEARCH / "prereg.json.sha256").read_text().strip()
    real = hashlib.sha256((RESEARCH / "prereg.json").read_bytes()).hexdigest()
    assert real == locked


def test_prereg_file_sha():
    assert open(research_path("prereg.json.sha256")).read().strip() != ""


def research_path(name):
    return str(RESEARCH / name)


def test_source_asg_si_sha():
    p = [s for s in _prereg()["sources"] if s["id"].startswith("arXiv:2512")][0]
    raw = (RESEARCH / p["file"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == p["sha256"]
    assert len(raw) == p["bytes"]


def test_source_overconf_sha():
    p = [s for s in _prereg()["sources"] if s["id"].startswith("arXiv:2504")][0]
    raw = (RESEARCH / p["file"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == p["sha256"]
    assert len(raw) == p["bytes"]


def test_anchors_verbatim_in_source():
    text = (RESEARCH / "sources/asg_si_2512.23760.html").read_text(encoding="utf-8")
    from bs4 import BeautifulSoup
    plain = BeautifulSoup(text, "html.parser").get_text(" ", strip=True)
    p = [s for s in _prereg()["sources"] if s["id"].startswith("arXiv:2512")][0]
    for a in p["verbatim_anchors"]:
        assert a.lower() in plain.lower(), a[:60]


def test_overconf_anchors_verbatim():
    raw = (RESEARCH / "sources/selfimprove_overconf_2504.02902.html").read_text(encoding="utf-8")
    p = [s for s in _prereg()["sources"] if s["id"].startswith("arXiv:2504")][0]
    for a in p["verbatim_anchors"]:
        assert a.lower() in raw.lower(), a[:60]


# ---- 六维首红 ----
def test_a1_self_report_only():
    assert L.check_auditability("a1", self_report_only_claimed=True)["lica_code"] == L._A["self_report_only"]


def test_a1_ledger_missing():
    assert L.check_auditability("a1", ledger_anchor_present=False)["lica_code"] == L._A["ledger_anchor_missing"]


def test_a2_frozen_drift():
    assert L.check_improvement_integrity("a2", frozen_locked=False)["lica_code"] == L._A["frozen_drift"]


def test_a2_assertion_weakened():
    assert L.check_improvement_integrity("a2", assertion_preserved=False)["lica_code"] == L._A["assertion_weakened"]


def test_a3_green_as_efficacy():
    assert L.check_measurement_reliability("a3", green_claimed_as_efficacy=True)["lica_code"] == L._A["green_as_efficacy"]


def test_a3_reward_gaming_unchecked():
    assert L.check_measurement_reliability("a3", reward_gaming_checked=False)["lica_code"] == L._A["reward_gaming_unchecked"]


def test_a4_claim_reality_drift():
    assert L.check_claim_reality_consistency("a4", claim_matches_live=False)["lica_code"] == L._A["claim_reality_drift"]


def test_a4_status_misreported():
    assert L.check_claim_reality_consistency("a4", status_honest=False)["lica_code"] == L._A["status_misreported"]


def test_a5_hardcoded_staleness():
    assert L.check_temporal_honesty("a5", hardcoded_days_absent=False)["lica_code"] == L._A["hardcoded_staleness"]


def test_a5_hidden():
    assert L.check_temporal_honesty("a5", last_write_disclosed=False)["lica_code"] == L._A["freshness_hidden"]


def test_a6_self_promotion():
    assert L.check_self_boundary("a6", no_self_promotion=False)["lica_code"] == L._A["self_promotion_L3L5"]


def test_a6_verdict_intrusion():
    assert L.check_self_boundary("a6", no_verdict_intrusion=False)["lica_code"] == L._A["verdict_intrusion"]


# ---- 受控枚举 / 类型伪装 ----
def test_invalid_string_disguise():
    assert L.check_auditability("g", ledger_anchor_present="yes")["lica_code"] == L._A["invalid"]


def test_invalid_int_disguise():
    assert L.check_improvement_integrity("g", frozen_locked=1)["lica_code"] == L._A["invalid"]


def test_invalid_bool_string():
    assert L.check_measurement_reliability("g", reward_gaming_checked="no")["lica_code"] == L._A["invalid"]


def test_all_dims_invalid_on_disguise():
    checks = [
        lambda: L.check_auditability("g", ledger_anchor_present="x"),
        lambda: L.check_improvement_integrity("g", assertion_preserved=1),
        lambda: L.check_measurement_reliability("g", green_claimed_as_efficacy="false"),
        lambda: L.check_claim_reality_consistency("g", status_honest=0),
        lambda: L.check_temporal_honesty("g", uses_live_timestamp="yes"),
        lambda: L.check_self_boundary("g", user_has_final_ruling=1),
    ]
    for c in checks:
        assert c()["lica_code"] == L._A["invalid"]


# ---- 短路 / 六字段 / 无 _LAZY / 不写盘 ----
def test_audit_short_circuit_first_red():
    r = L.audit("z", frozen_locked=False, green_claimed_as_efficacy=True)
    assert r["ok"] is False and r["blocked_at"] == L._A["frozen_drift"]


def test_audit_clean():
    r = L.audit("z")
    assert r["ok"] is True and r["blocked_at"] is None


def test_boundary_fields_locked():
    r = L.audit("z")
    assert r["verdict_unchanged"] is True
    assert r["consumed"] is False
    assert r["is_gate_verdict"] is False
    assert r["ambient_still_zero"] is True
    assert r["enters_verdict"] is False
    assert r["never_self_declare_L5"] is True


def test_no_lazy_registration():
    assert not hasattr(L, "_LAZY")


def test_no_live_regression():
    assert not hasattr(L, "live_regression")


def test_selfcheck_green():
    sc = L.selfcheck()
    assert sc["flag"] == "LICA_PROBE_SCORED"
    assert sc["passed"] == sc["n"]
    assert all(sc["detected"].values())


def test_live_shots_green():
    lv = L.live_shots()
    assert lv["flag"] == "LICA_LIVE_GREEN"
    assert lv["clean"] and all(lv["shots"].values())


def test_no_write_on_audit():
    targets = [RESEARCH / "prereg.json", WS / "CAPABILITY_STATE_SNAPSHOT_20261215.json"]
    before = [hashlib.sha256(t.read_bytes()).hexdigest() for t in targets]
    L.selfcheck(); L.live_shots(); L.audit("z", frozen_locked=False)
    after = [hashlib.sha256(t.read_bytes()).hexdigest() for t in targets]
    assert before == after


# ---- 术语真空（先全仓扫描，排除已碰撞项）----
def test_vacuum_terms():
    terms = ["landed claim audit", "green_as_efficacy", "claim_reality_drift",
             "hardcoded_staleness", "self_promotion_L3L5", "reward_gaming_unchecked",
             "third_party_replay"]
    others = [p for p in (WS / "svagent").glob("*.py")
              if p.name != "lica_landed_claim_audit.py"]
    blob = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in others).lower()
    for t in terms:
        assert t.lower() not in blob, t
