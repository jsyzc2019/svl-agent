"""hook_dispatch_governance_probe 只读探针回归测试（2026-12-03 ECC 精研借鉴落地）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import hook_dispatch_governance_probe as hdg


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = hdg.selfcheck()
    assert r["flag"] == "HDG_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = hdg.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "single_source_defer", "multi_source_contradiction",
        "default_inert", "self_activated_enforce",
        "strict_int_parse", "silent_parse_drift",
        "oneshot_warn", "config_silent",
        "trusted_root_enforced", "path_unbounded",
        "fail_visible_nonblocking", "fail_silent", "fail_blocking",
        "dryrun_available", "no_dryrun_preview",
    }
    assert want <= set(hdg._A)
    for key in want:
        assert hdg._A[key][0].startswith("HDG.")


@pytest.mark.parametrize("fn,args", [
    (hdg.check_single_source_defer, ("s", 3, False)),
    (hdg.check_default_inert, ("s", "enforce", False)),
    (hdg.check_strict_int_parse, ("s", "90abc", False)),
    (hdg.check_oneshot_warn, ("s", True, False)),
    (hdg.check_trusted_root, ("s", False, False)),
    (hdg.check_fail_visible_nonblocking, ("s", False, False)),
    (hdg.check_fail_visible_nonblocking, ("s", True, True)),
    (hdg.check_dryrun_preview, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.hdg_code != "HDG.INVALID_INPUT"
    assert v.hdg_code not in hdg._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (hdg.check_default_inert, ("s", "maybe", True)),
    (hdg.check_default_inert, ("s", "partial", True)),
    (hdg.check_default_inert, ("s", 1, True)),
])
def test_mode_invalid(fn, args):
    assert fn(*args).hdg_code == "HDG.INVALID_INPUT"


def test_bool_as_int_rejected():
    assert hdg.check_single_source_defer("s", 1, 1).hdg_code == "HDG.INVALID_INPUT"
    assert hdg.check_dryrun_preview("s", 1, True).hdg_code == "HDG.INVALID_INPUT"


def test_pure_int_no_drift():
    assert hdg.check_strict_int_parse("s", "90", False).hdg_code == "HDG.STRICT_INT_PARSE"
    assert hdg.check_strict_int_parse("s", "-5", True).hdg_code == "HDG.STRICT_INT_PARSE"


def test_off_mode_inert():
    assert hdg.check_default_inert("s", "off", False).hdg_code == "HDG.DEFAULT_INERT"


def test_audit_boundary():
    r = hdg.audit("s", advisory_count=3, defers_to_gate=False, mode="enforce",
                  enforce_explicit=False)
    assert r["ok"] is False
    assert "V1_single_source" in r["gaps"]
    assert "V2_default_inert" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "HDG_SCORED"


def test_audit_clean():
    r = hdg.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in hdg.selfcheck()
    assert "all_passed" not in hdg.audit("s")
