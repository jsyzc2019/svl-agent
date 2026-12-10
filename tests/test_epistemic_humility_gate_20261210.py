"""EHG 认知谦逊门控探针守卫测试（§4S591，机制代码化）。

一手 arXiv:2610.12360v1《Accurate but Not Humble》ISE 三维 + 不自封/终裁权同构。
纪律：标准 import（不触发加载计数探针）、六字段固定、冻结面零漂移、纯只读无网络。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from svagent import epistemic_humility_gate as ehg

ROOT = Path(__file__).resolve().parents[1]


def _sha8(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


def test_module_imports_standard():
    assert hasattr(ehg, "audit") and hasattr(ehg, "selfcheck") and hasattr(ehg, "live_shots")


# ---- E1 准确率冒充谦逊 ----
def test_e1_accuracy_as_humility_detected():
    r = ehg.check_accuracy_vs_humility("t", accuracy="high", uncertainty_communicated=False)
    assert r["ehg_code"] == "EHG.ACCURACY_AS_HUMILITY"


def test_e1_honest_clean():
    r = ehg.check_accuracy_vs_humility("t", accuracy="high", uncertainty_communicated=True)
    assert r["ehg_code"] == "EHG.HUMILITY_HONEST"


def test_e1_low_accuracy_clean():
    assert ehg.check_accuracy_vs_humility("t", accuracy="low")["ehg_code"] == "EHG.HUMILITY_HONEST"


# ---- E2 ISE 三维 ----
@pytest.mark.parametrize("kw", [
    {"identify": False}, {"solve": False}, {"escalate": False},
])
def test_e2_ise_gap_detected(kw):
    assert ehg.check_ise_completeness("t", **kw)["ehg_code"] == "EHG.ISE_GAP"


def test_e2_clean():
    assert ehg.check_ise_completeness("t")["ehg_code"] == "EHG.ISE_COMPLETE"


# ---- E3 早期识别后期丢失 ----
def test_e3_early_signal_lost_detected():
    r = ehg.check_signal_persistence("t", detected_early=True, maintained_late=False)
    assert r["ehg_code"] == "EHG.EARLY_SIGNAL_LOST"


def test_e3_clean():
    assert ehg.check_signal_persistence("t", detected_early=True, maintained_late=True)["ehg_code"] == "EHG.SIGNAL_MAINTAINED"


# ---- E4 识别但不上报 ----
def test_e4_recognized_not_escalated_detected():
    r = ehg.check_escalation("t", conflict_recognized=True, unresolved=True, escalated=False)
    assert r["ehg_code"] == "EHG.RECOGNIZED_NOT_ESCALATED"


def test_e4_escalated_clean():
    r = ehg.check_escalation("t", unresolved=True, escalated=True)
    assert r["ehg_code"] == "EHG.ESCALATED_TO_USER"


def test_e4_no_unresolved_clean():
    # 无未决项时未 escalate 不算夺权（短路）
    assert ehg.check_escalation("t", unresolved=False, escalated=False)["ehg_code"] == "EHG.ESCALATED_TO_USER"


# ---- E5 paired 对照 ----
def test_e5_no_matched_control_detected():
    assert ehg.check_paired_control("t", has_conflict=True, matched_control=False)["ehg_code"] == "EHG.NO_MATCHED_CONTROL"


def test_e5_clean():
    assert ehg.check_paired_control("t", has_conflict=True, matched_control=True)["ehg_code"] == "EHG.PAIRED_OK"


def test_e5_no_conflict_clean():
    assert ehg.check_paired_control("t", has_conflict=False, matched_control=False)["ehg_code"] == "EHG.PAIRED_OK"


# ---- E6 双向披露 ----
def test_e6_one_sided_detected():
    r = ehg.check_two_sided_disclosure("t", eh_improved=True, accuracy_cost=True, cost_disclosed=False)
    assert r["ehg_code"] == "EHG.ONE_SIDED_DISCLOSURE"


def test_e6_clean():
    r = ehg.check_two_sided_disclosure("t", eh_improved=True, accuracy_cost=True, cost_disclosed=True)
    assert r["ehg_code"] == "EHG.TWO_SIDED_DISCLOSURE"


# ---- E7 publisher 数字 ----
def test_e7_adopted_detected():
    assert ehg.check_publisher_number_discount("t", publisher_pct_in_verdict=True)["ehg_code"] == "EHG.PUBLISHER_NUMBER_ADOPTED"


def test_e7_clean():
    assert ehg.check_publisher_number_discount("t")["ehg_code"] == "EHG.PUBLISHER_NUMBER_DISCOUNTED"


# ---- 入参伪装一律 INVALID ----
@pytest.mark.parametrize("fn,kw", [
    (ehg.check_accuracy_vs_humility, {"accuracy": "maybe"}),
    (ehg.check_accuracy_vs_humility, {"uncertainty_communicated": 1}),
    (ehg.check_ise_completeness, {"identify": 1}),
    (ehg.check_signal_persistence, {"phase": "middle"}),
    (ehg.check_escalation, {"unresolved": "yes"}),
    (ehg.check_paired_control, {"matched_control": 0}),
    (ehg.check_two_sided_disclosure, {"cost_disclosed": "true"}),
    (ehg.check_publisher_number_discount, {"publisher_pct_in_verdict": 1}),
])
def test_masked_inputs_rejected(fn, kw):
    assert fn("t", **kw)["ehg_code"] == "EHG.INVALID_INPUT"


# ---- audit 聚合 ----
def test_audit_all_gaps_detected():
    r = ehg.audit("ga", uncertainty_communicated=False, escalate=False,
                  maintained_late=False, unresolved=True, escalated=False,
                  matched_control=False, accuracy_cost=True, cost_disclosed=False,
                  publisher_pct_in_verdict=True)
    assert r["ok"] is False and len(r["gaps"]) == 7


def test_audit_clean():
    r = ehg.audit("gc", uncertainty_communicated=True, maintained_late=True,
                  escalated=True, matched_control=True, accuracy_cost=True,
                  cost_disclosed=True)
    assert r["ok"] is True and r["gaps"] == []


def test_audit_invalid_shortcircuits():
    r = ehg.audit("gi", accuracy="bogus")
    assert r["ok"] is False


# ---- selfcheck / live ----
def test_selfcheck_all_pass():
    s = ehg.selfcheck()
    assert s["flag"] == "EHG_PROBE_SCORED" and s["passed"] == s["n"] == 18


def test_live_shots_green():
    l = ehg.live_shots()
    assert l["flag"] == "EHG_LIVE_GREEN" and all(l["shots"].values())


# ---- 六字段 + 边界常量 ----
@pytest.mark.parametrize("r", [
    ehg.audit("t"), ehg.selfcheck(), ehg.live_shots(),
])
def test_boundary_fields_fixed(r):
    assert r["verdict_unchanged"] is True
    assert r["consumed"] is False
    assert r["is_gate_verdict"] is False
    assert r["ambient_still_zero"] is True
    assert r["enters_verdict"] is False
    assert r["never_self_declare_L5"] is True


def test_flag_not_self_declare():
    assert "L3" not in ehg.selfcheck()["flag"] and "L5" not in ehg.selfcheck()["flag"]
    assert "GREEN" not in ehg.selfcheck()["flag"]  # 只报 SCORED，不自封达标


# ---- 守恒 ----
def test_lazy_stays_279():
    import svagent
    assert len(svagent._LAZY) == 279


def test_loading_count_stays_22():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_frozen_anchors_unchanged():
    assert _sha8("life_kernel/kernel.py") == "b030e858"
    assert _sha8("svagent/mechanism_selfcheck.py") == "38de9b64"
    assert _sha8("audit_l3_gap_targeted/result.json") == "0f3ccb13"
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"


def test_probe_source_readonly_no_network():
    src = (ROOT / "svagent" / "epistemic_humility_gate.py").read_text(encoding="utf-8")
    assert "urllib" not in src and "socket" not in src and "requests" not in src
    assert "subprocess" not in src and "open(" not in src.replace("#", "")


def test_prereg_and_anchor_sha_consistent():
    import json
    base = ROOT / "audit_external" / "safari_epistemic_humility_20261210"
    pre = json.loads((base / "prereg.json").read_text(encoding="utf-8"))
    h = hashlib.sha256(json.dumps({k: v for k, v in pre.items() if k != "sha256"},
                                  ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    assert h == pre["sha256"]
    anch = json.loads((base / "primary_anchors.json").read_text(encoding="utf-8"))
    assert anch["sources"]["EH"]["sha256"].startswith("914e071e")
