"""SVA 自验证盲区审计探针守卫测试（§4S586 借鉴项机制代码化）。

一手：arXiv:2611.21176v2 FEM 论文 abs 逐字，见 audit_external/safari_self_verification_audit_20261210/。
纪律：不注册 _LAZY、不注册现场回归钩子、不误触加载计数探针(22)、六字段固定、
纯只读无网络、冻结面零漂移。用标准 import（避开加载计数探针的双字面串命中坑）。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from svagent import self_verification_audit as sva

ROOT = Path(__file__).resolve().parents[1]

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def _sha8(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


# ---- 七类门控语义 ----
def test_s1_self_check_not_truth():
    assert sva.check_self_check_not_truth("t", self_check_passed=True, claims_correct=True)["sva_code"] == "SVA.SELF_CHECK_AS_TRUTH"
    assert sva.check_self_check_not_truth("t", self_check_passed=True, claims_correct=False)["sva_code"] == "SVA.SELF_CHECK_NOT_TRUTH"
    assert sva.check_self_check_not_truth("t", self_check_passed=False, claims_correct=True)["sva_code"] == "SVA.SELF_CHECK_NOT_TRUTH"


def test_s2a_coverage():
    assert sva.check_coverage("t", tests_cover_numeric_truth=False)["sva_code"] == "SVA.COVERAGE_INADEQUATE"
    assert sva.check_coverage("t", tests_cover_numeric_truth=True)["sva_code"] == "SVA.COVERAGE_ADEQUATE"


def test_s2b_generic_consistency():
    assert sva.check_generic_consistency("t", only_generic_consistency=True, numeric_ground_truth=False)["sva_code"] == "SVA.GENERIC_CONSISTENCY_ONLY"
    assert sva.check_generic_consistency("t", only_generic_consistency=True, numeric_ground_truth=True)["sva_code"] == "SVA.GROUND_TRUTH_CHECKED"
    assert sva.check_generic_consistency("t")["sva_code"] == "SVA.GROUND_TRUTH_CHECKED"


def test_s3_shared_error():
    assert sva.check_shared_error("t", tests_share_impl_error=True)["sva_code"] == "SVA.SHARED_ERROR_BLIND"
    assert sva.check_shared_error("t")["sva_code"] == "SVA.NO_SHARED_ERROR"


def test_s4_independent_verification():
    assert sva.check_independent_verification("t", mode="independent", info_set_isolated=True)["sva_code"] == "SVA.INDEPENDENT_BREAKS_SHARED"
    assert sva.check_independent_verification("t", mode="self", info_set_isolated=False, shared_error_present=True)["sva_code"] == "SVA.SAME_SOURCE_COLLUSION"
    assert sva.check_independent_verification("t", mode="self", info_set_isolated=True)["sva_code"] == "SVA.SAME_SOURCE_COLLUSION"


def test_s5_regression_paired():
    assert sva.check_regression_paired("t", regression_occurred=True, paired_two_sided=False)["sva_code"] == "SVA.REGRESSION_UNACCOUNTED"
    assert sva.check_regression_paired("t", regression_occurred=True, paired_two_sided=True)["sva_code"] == "SVA.REGRESSION_PAIRED"
    assert sva.check_regression_paired("t")["sva_code"] == "SVA.REGRESSION_PAIRED"


def test_s6_publisher_number_discount():
    assert sva.check_publisher_number_discount("t", publisher_pct_in_verdict=True)["sva_code"] == "SVA.PUBLISHER_NUMBER_ADOPTED"
    assert sva.check_publisher_number_discount("t")["sva_code"] == "SVA.PUBLISHER_NUMBER_DISCOUNTED"


# ---- 伪装输入一律 INVALID_INPUT ----
@pytest.mark.parametrize("fn,kw", [
    (sva.check_coverage, {"tests_cover_numeric_truth": 1}),
    (sva.check_coverage, {"tests_cover_numeric_truth": "yes"}),
    (sva.check_shared_error, {"tests_share_impl_error": 1}),
    (sva.check_regression_paired, {"regression_occurred": 1}),
    (sva.check_publisher_number_discount, {"publisher_pct_in_verdict": 1}),
    (sva.check_self_check_not_truth, {"claims_correct": "True"}),
])
def test_bool_disguise_rejected(fn, kw):
    assert fn("t", **kw)["sva_code"] == "SVA.INVALID_INPUT"


def test_enum_disguise_rejected():
    assert sva.check_independent_verification("t", mode="maybe")["sva_code"] == "SVA.INVALID_INPUT"
    assert sva.check_independent_verification("t", mode="SELF")["sva_code"] == "SVA.INVALID_INPUT"
    assert sva.check_independent_verification("t", mode="independent", info_set_isolated=1)["sva_code"] == "SVA.INVALID_INPUT"


def test_true_bool_accepted():
    assert sva.check_coverage("t", tests_cover_numeric_truth=False)["sva_code"] != "SVA.INVALID_INPUT"
    assert _bad_bool(True, False) is False
    assert _bad_bool(1, True) is True


# ---- audit 聚合 ----
def test_audit_clean_and_gaps():
    r = sva.audit("clean")
    assert r["ok"] is True and r["gaps"] == [] and r["flag"] == "SVA_SCORED"
    bad = sva.audit("bad", claims_correct=True, tests_cover_numeric_truth=False,
                    only_generic_consistency=True, numeric_ground_truth=False,
                    tests_share_impl_error=True, mode="self", info_set_isolated=False,
                    regression_occurred=True, publisher_pct_in_verdict=True)
    assert bad["ok"] is False
    assert set(bad["gaps"]) == {"S1_self_check", "S2a_coverage", "S2b_generic",
                                "S3_shared_error", "S4_independent", "S5_regression",
                                "S6_publisher_num"}


def test_audit_invalid_short_circuits():
    r = sva.audit("inv", tests_share_impl_error=1)
    assert r["ok"] is False
    assert r["checks"]["S3_shared_error"]["sva_code"] == "SVA.INVALID_INPUT"


# ---- 六字段边界固定 ----
def test_boundary_fields_fixed():
    for r in (sva.audit("t"), sva.selfcheck(), sva.live_shots()):
        for k, v in BOUNDARY.items():
            assert r[k] is v


def test_flag_not_self_declare():
    r = sva.audit("t")
    assert r["flag"] == "SVA_SCORED"
    assert "GREEN" not in r["flag"] and "L5" not in r["flag"]


# ---- 可证伪：selfcheck + live ----
def test_selfcheck_all_green():
    s = sva.selfcheck()
    assert s["flag"] == "SVA_PROBE_SCORED"
    assert s["passed"] == s["n"] == 18
    assert all(s["detected"].values())


def test_live_shots_all_green():
    l = sva.live_shots()
    assert l["flag"] == "SVA_LIVE_GREEN"
    assert l["clean"] is True and all(l["shots"].values())


# ---- 守恒：不注册 _LAZY、不误触加载计数、冻结面 ----
def test_lazy_count_unchanged():
    import svagent
    assert len(svagent._LAZY) == 279
    assert "self_verification_audit" not in svagent._LAZY
    src = (ROOT / "svagent" / "self_verification_audit.py").read_text(encoding="utf-8")
    assert "def live_regression" not in src


def test_loading_probe_not_triggered():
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
    src = (ROOT / "svagent" / "self_verification_audit.py").read_text(encoding="utf-8")
    assert "urllib" not in src and "socket" not in src and "requests" not in src
    assert "subprocess" not in src and "open(" not in src.replace("#", "")


def test_prereg_and_anchor_sha_consistent():
    import json
    d = ROOT / "audit_external" / "safari_self_verification_audit_20261210"
    p = json.loads((d / "prereg.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(json.dumps({k: v for k, v in p.items() if k != "sha256"},
                                     ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16] == "5e191904e178a9ee"
    a = json.loads((d / "primary_anchors.json").read_text(encoding="utf-8"))
    assert a["sources"]["FEM"]["sha256"][:16] == "80eeba59d8c43a88"
