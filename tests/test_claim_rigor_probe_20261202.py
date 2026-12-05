"""claim_rigor_probe 单元测试（arXiv:2611.08438 声明层严谨性机制化）。
纪律：不进判定、不注册_LAZY、不读 key、不发网络、不写外部。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from svagent import claim_rigor_probe as gcp  # noqa: E402


BASE = dict(subject="t", status="hypothesis", independent_check=False,
            certainty="qualified", has_ci=True, is_automated=True,
            error_rate_reported=True, claim_scope="in_distribution",
            validated_scope="in_distribution", clarity="moderate", causal_check=True)


def test_selfcheck_all_pass():
    r = gcp.selfcheck()
    assert r["flag"] == "CLAIM_RIGOR_PROBE_SCORED"
    assert r["passed"] == r["total"] == 12
    assert all(r["cases"].values())


def test_boundary_fields_fixed_everywhere():
    b = gcp._boundary_fields()
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["ambient_still_zero"] is True
    r = gcp.audit(BASE)
    for k, v in b.items():
        assert r[k] == v


def test_clean_claim_passes():
    r = gcp.audit(BASE)
    assert r["code"] == "CLAIM_RIGOR_CLEAN"
    assert r["gcp_gaps"] == []
    assert r["gcp_flags"] == []


def test_validated_without_independent_check_is_gap():
    r = gcp.audit(dict(BASE, status="validated", independent_check=False))
    assert r["code"] == "CLAIM_RIGOR_GAP_DETECTED"
    assert "VALIDATED_WITHOUT_CHECK" in r["gcp_gaps"]


def test_validated_with_check_is_clean():
    r = gcp.audit(dict(BASE, status="validated", independent_check=True))
    assert "VALIDATED_WITHOUT_CHECK" not in r["gcp_gaps"]


def test_hypothesis_is_weak_evidence_not_gap():
    r = gcp.audit(dict(BASE, status="hypothesis", independent_check=False))
    assert "VALIDATED_WITHOUT_CHECK" not in r["gcp_gaps"]
    assert r["gcp_dimensions"][0]["gcp_status"] == "hypothesis"


def test_overconfidence_without_ci_is_gap():
    r = gcp.audit(dict(BASE, certainty="certain", has_ci=False))
    assert "OVERCONFIDENCE_UNCALIBRATED" in r["gcp_gaps"]


def test_overconfidence_with_ci_is_clean():
    r = gcp.audit(dict(BASE, certainty="certain", has_ci=True))
    assert "OVERCONFIDENCE_UNCALIBRATED" not in r["gcp_gaps"]


def test_underconfidence_allowed():
    r = gcp.audit(dict(BASE, certainty="hedged", has_ci=False))
    assert r["code"] == "CLAIM_RIGOR_CLEAN"


def test_error_rate_unreported_is_gap():
    r = gcp.audit(dict(BASE, error_rate_reported=False))
    assert "ERROR_RATE_UNREPORTED" in r["gcp_gaps"]


def test_non_automated_no_error_rate_ok():
    r = gcp.audit(dict(BASE, is_automated=False, error_rate_reported=False))
    assert "ERROR_RATE_UNREPORTED" not in r["gcp_gaps"]


def test_scope_extrapolation_is_gap():
    r = gcp.audit(dict(BASE, claim_scope="far_ood", validated_scope="in_distribution"))
    assert "SCOPE_EXTRAPOLATED" in r["gcp_gaps"]


def test_scope_equal_or_narrower_is_clean():
    assert gcp.audit(dict(BASE, claim_scope="in_distribution", validated_scope="far_ood"))["code"] == "CLAIM_RIGOR_CLEAN"
    assert gcp.audit(dict(BASE, claim_scope="near_shift", validated_scope="near_shift"))["code"] == "CLAIM_RIGOR_CLEAN"


def test_persuasive_not_faithful_is_flag_not_gap():
    r = gcp.audit(dict(BASE, clarity="high", causal_check=False))
    assert r["code"] == "CLAIM_RIGOR_FLAG"
    assert "PERSUASIVE_NOT_FAITHFUL" in r["gcp_flags"]
    assert "PERSUASIVE_NOT_FAITHFUL" not in r["gcp_gaps"]


def test_faithfulness_anchored_clean():
    r = gcp.audit(dict(BASE, clarity="high", causal_check=True))
    assert r["code"] == "CLAIM_RIGOR_CLEAN"


def test_literal_string_cannot_forge_truth():
    # "yes"/"no" 字面串不是真 bool，必须 INVALID_INPUT（控制信号不可伪造）
    assert gcp.audit(dict(BASE, independent_check="yes"))["code"] == "gcp_.INVALID_INPUT"
    assert gcp.audit(dict(BASE, has_ci="true"))["code"] == "gcp_.INVALID_INPUT"
    assert gcp.audit(dict(BASE, causal_check="no"))["code"] == "gcp_.INVALID_INPUT"


def test_bad_enum_rejected():
    assert gcp.audit(dict(BASE, status="VALIDATED"))["code"] == "gcp_.INVALID_INPUT"
    assert gcp.audit(dict(BASE, certainty="very_sure"))["code"] == "gcp_.INVALID_INPUT"
    assert gcp.audit(dict(BASE, claim_scope="everywhere"))["code"] == "gcp_.INVALID_INPUT"


def test_non_dict_rejected():
    assert gcp.audit("not a dict")["code"] == "gcp_.INVALID_INPUT"
    assert gcp.audit(None)["code"] == "gcp_.INVALID_INPUT"


def test_multi_gap_aggregation():
    r = gcp.audit(dict(BASE, status="validated", independent_check=False,
                       certainty="certain", has_ci=False,
                       claim_scope="far_ood", validated_scope="in_distribution"))
    assert r["code"] == "CLAIM_RIGOR_GAP_DETECTED"
    assert len(r["gcp_gaps"]) == 3
    assert "VALIDATED_WITHOUT_CHECK" in r["gcp_gaps"]
    assert "OVERCONFIDENCE_UNCALIBRATED" in r["gcp_gaps"]
    assert "SCOPE_EXTRAPOLATED" in r["gcp_gaps"]


def test_scope_rank_is_hash_seed_independent():
    """回归锁：_SCOPE 必须是有序 tuple，不得退回 set。
    set 枚举顺序随 PYTHONHASHSEED 漂移,会让 far_ood 误排到 in_distribution 之前,
    scope 判定在部分 seed 下静默失效(2026-12-02 实测 seed=0/1/3/42 复现)。"""
    assert isinstance(gcp._SCOPE, tuple)
    assert list(gcp._SCOPE) == ["in_distribution", "near_shift", "far_ood"]
    assert gcp._SCOPE_RANK == {"in_distribution": 0, "near_shift": 1, "far_ood": 2}


def test_no_network_no_key_no_write(monkeypatch):
    # 模块导入与运行不触发 socket / 环境变量 key
    assert "socket" not in dir(gcp)
    assert "requests" not in dir(gcp)
    src = open(os.path.join(ROOT, "svagent", "claim_rigor_probe.py"), encoding="utf-8").read()
    assert "sk-" not in src
    assert "api_key" not in src
    assert "open(" not in src.replace("# ", "")  # 只读模块，无文件写出
