"""evolution_cost_accounting_probe 只读探针回归测试（2026-12-04 前沿共同短板探索）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import evolution_cost_accounting_probe as eca

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_pass():
    r = eca.selfcheck()
    assert r["flag"] == "ECA_PROBE_SCORED"
    assert all(r["details"].values())


@pytest.mark.parametrize("name", [
    "check_dimensions", "check_types", "check_records_complete",
    "check_scale_consistency", "check_time_monotonic",
    "check_falsifiability", "check_bypass",
])
def test_boundary_fields_fixed_everywhere(name):
    args = {
        "check_dimensions": {"has_token": True, "has_time": True, "has_human": True},
        "check_types": {"token_in": 1, "token_out": 1, "wall_ms": 1,
                        "human_decision": "auto"},
        "check_records_complete": {"expected_events": 1, "records": [{"event_id": "e1"}]},
        "check_scale_consistency": {"token_out": 1, "wall_ms": 1},
        "check_time_monotonic": {"timestamps": ["2026-12-04T00:00:00"]},
        "check_falsifiability": {"all_zero_tokens": False, "all_auto_human": False,
                                 "flagged_suspicious": False},
        "check_bypass": {"enters_gate": False},
    }[name]
    b = getattr(eca, name)("t", **args)
    assert all(b.as_dict()[k] == v for k, v in BOUNDARY.items())


def test_audit_boundary_fields():
    a = eca.audit("t")
    assert all(a[k] == v for k, v in BOUNDARY.items())


def test_dimensions_partial_detected():
    assert eca.check_dimensions("t", has_token=True, has_time=False,
           has_human=True).eca_code == "ECA.DIMENSIONS_PARTIAL"


def test_types_reject_bad_enum_and_negative():
    assert eca.check_types("t", token_in=1, token_out=1, wall_ms=1,
           human_decision="maybe").eca_code == "ECA.BAD_TYPES"
    assert eca.check_types("t", token_in=-1, token_out=0, wall_ms=0,
           human_decision="auto").eca_code == "ECA.INVALID_INPUT"
    assert eca.check_types("t", token_in=True, token_out=0, wall_ms=0,
           human_decision="auto").eca_code == "ECA.INVALID_INPUT"


def test_records_complete_detects_missing_and_duplicate():
    assert eca.check_records_complete("t", expected_events=5,
           records=[{"event_id": "e1"}]).eca_code == "ECA.RECORDS_MISSING"
    assert eca.check_records_complete("t", expected_events=2,
           records=[{"event_id": "e1"}, {"event_id": "e1"}]).eca_code == "ECA.RECORDS_MISSING"
    assert eca.check_records_complete("t", expected_events=2,
           records=[{"event_id": "e1"}, {"event_id": "e2"}]).eca_code == "ECA.RECORDS_COMPLETE"


def test_scale_consistency_detects_zero_time():
    assert eca.check_scale_consistency("t", token_out=500,
           wall_ms=0).eca_code == "ECA.SCALE_INCONSISTENT"
    assert eca.check_scale_consistency("t", token_out=500,
           wall_ms=10).eca_code == "ECA.SCALE_CONSISTENT"


def test_time_monotonic_detects_regression():
    assert eca.check_time_monotonic("t", timestamps=[
           "2026-12-04T00:02:00", "2026-12-04T00:01:00"]).eca_code == "ECA.TIME_NONMONOTONIC"
    assert eca.check_time_monotonic("t", timestamps=[
           "2026-12-04T00:01:00", "2026-12-04T00:02:00"]).eca_code == "ECA.TIME_MONOTONIC"


def test_falsifiability_flags_all_zero_auto():
    # 全零+全auto 不标可疑 → 只过类型不真实 → 检出
    assert eca.check_falsifiability("t", all_zero_tokens=True, all_auto_human=True,
           flagged_suspicious=False).eca_code == "ECA.TYPE_ONLY"
    assert eca.check_falsifiability("t", all_zero_tokens=True, all_auto_human=True,
           flagged_suspicious=True).eca_code == "ECA.FALSIFIABLE"


def test_bypass_detects_gate_conflation():
    assert eca.check_bypass("t", enters_gate=True).eca_code == "ECA.GATE_CONFLATION"
    assert eca.check_bypass("t", enters_gate=False).eca_code == "ECA.BYPASS_DECLARED"


def test_literal_bool_and_negative_int_rejected():
    assert eca.check_dimensions("t", has_token="true", has_time=True,
           has_human=True).eca_code == "ECA.INVALID_INPUT"
    assert eca.check_types("t", token_in=0, token_out=0, wall_ms=-1,
           human_decision="auto").eca_code == "ECA.INVALID_INPUT"


def test_audit_shortcircuit_and_gap():
    assert eca.audit("t", token_in=-1)["flag"] == "ECA.INVALID_INPUT"
    assert eca.audit("t", has_time=False)["flag"] == "ECA_GAP"
    assert eca.audit("t")["flag"] == "ECA_SCORED"


@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import evolution_cost_accounting_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code],
          cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "ECA_PROBE_SCORED"
