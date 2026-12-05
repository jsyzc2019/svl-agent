"""noisy_supervision_probe 独立测试（DUaH AAAI2027 源码借鉴，2026-12-02）。
验证三维 GAP 检出 + 字面串拒绝 + 干净放行 + 边界四值 + 不自封 L5。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from svagent import noisy_supervision_probe as nsp

BASE = dict(subject="sc", train_signal_source="train_visible_noisy",
            monitor_signal_source="train_visible_noisy", monitor_uses_invisible_gt=False,
            uncertainty_modelled=True, uncertainty_weight="downweighted",
            config_persisted=True, seed_reset_per_run=True, evaluator_decoupled=True)


def test_dimension_in_loop_gt_leak():
    r = nsp.check_in_loop_monitor_signal_leak("s", "train_visible_noisy",
                                              "train_invisible_clean", True)
    assert r["nsp_gap"] is True and r["nsp_detail"] == "IN_LOOP_GT_LEAK"
    assert r["code"] == nsp._A["gap"]


def test_dimension_monitor_same_source_clean():
    r = nsp.check_in_loop_monitor_signal_leak("s", "train_visible_noisy",
                                              "train_visible_noisy", False)
    assert r["nsp_gap"] is False


def test_dimension_uncertainty_ignored():
    r = nsp.check_uncertainty_adaptive_supervision("s", True, "ignored")
    assert r["nsp_gap"] is True and r["nsp_detail"] == "UNCERTAINTY_NOT_WEIGHTED"


def test_dimension_uncertainty_not_modelled_clean():
    r = nsp.check_uncertainty_adaptive_supervision("s", False, "ignored")
    assert r["nsp_gap"] is False


def test_dimension_uncertainty_declared_none_clean():
    r = nsp.check_uncertainty_adaptive_supervision("s", False, "declared_none")
    assert r["nsp_gap"] is False


def test_dimension_repro_missing_config():
    r = nsp.check_reproducibility_isolation("s", False, True, True)
    assert r["nsp_gap"] is True and r["nsp_detail"] == "REPRO_ISOLATION_INCOMPLETE"
    assert "config_persisted" in r["nsp_missing"]


def test_dimension_repro_all_ok():
    r = nsp.check_reproducibility_isolation("s", True, True, True)
    assert r["nsp_gap"] is False


def test_audit_clean_baseline():
    r = nsp.audit(BASE)
    assert r["code"] == nsp._A["clean"] and r["nsp_gaps"] == []
    assert len(r["nsp_dimensions"]) == 3


def test_audit_multi_gap():
    r = nsp.audit(dict(BASE, uncertainty_weight="ignored", config_persisted=False,
                       seed_reset_per_run=False))
    assert r["code"] == nsp._A["gap"] and len(r["nsp_gaps"]) == 2
    assert "UNCERTAINTY_NOT_WEIGHTED" in r["nsp_gaps"]
    assert "REPRO_ISOLATION_INCOMPLETE" in r["nsp_gaps"]


def test_literal_string_rejected():
    for field in ("monitor_uses_invisible_gt", "uncertainty_modelled", "config_persisted",
                  "evaluator_decoupled"):
        r = nsp.audit(dict(BASE, **{field: "yes"}))
        assert r["code"] == nsp._A["invalid"], field
        assert r["ok"] is False


def test_bad_enum_rejected():
    r = nsp.audit(dict(BASE, uncertainty_weight="whatever"))
    assert r["code"] == nsp._A["invalid"]


def test_integer_not_accepted_as_bool():
    r = nsp.audit(dict(BASE, monitor_uses_invisible_gt=1))
    assert r["code"] == nsp._A["invalid"]


def test_non_dict_claim_rejected():
    assert nsp.audit("not a dict")["code"] == nsp._A["invalid"]


def test_boundary_fields_fixed():
    for claim in (BASE, dict(BASE, uncertainty_weight="ignored")):
        r = nsp.audit(claim)
        for k, v in nsp._boundary_fields().items():
            assert r[k] == v
        assert r["consumed"] is False and r["is_gate_verdict"] is False


def test_selfcheck():
    r = nsp.selfcheck()
    assert r["passed"] == r["total"] == 12
    assert r["flag"] == nsp._A["selfcheck_ok"]


def test_no_selfseal_l5_in_selfcheck():
    r = nsp.selfcheck()
    assert r["consumed"] is False and r["is_gate_verdict"] is False
    assert r["ambient_still_zero"] is True


def test_no_network_no_key_no_write(monkeypatch):
    import socket
    def deny(*a, **k):
        raise AssertionError("network call blocked")
    monkeypatch.setattr(socket, "socket", deny)
    r = nsp.audit(BASE)
    assert r["code"] == nsp._A["clean"]
