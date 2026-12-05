"""secondary_source_probe 单元测试（微信二手稿→三篇一手原文精研的保真度机制化）。
一手源：CASS arXiv:2609.34184 / EvoGM arXiv:2605.29295 / DuetMerging CVPR2026 CVF。
纪律：不进判定、不注册_LAZY、不读 key、不发网络、不写外部。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from svagent import secondary_source_probe as ssp  # noqa: E402


BASE = dict(subject="t", claim_strength="qualified", evidence_strength="partial",
            has_limitation_in_primary=True, limitation_conveyed=True,
            residual_treated_as="information", number_anchor="primary_anchored")


def test_selfcheck_all_pass():
    r = ssp.selfcheck()
    assert r["flag"] == "SECONDARY_SOURCE_PROBE_SCORED"
    assert r["passed"] == r["total"] == 11
    assert all(r["cases"].values())


def test_boundary_fields_fixed_everywhere():
    b = ssp._boundary_fields()
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["ambient_still_zero"] is True
    for r in (ssp.audit(BASE), ssp.selfcheck(), ssp.check_strength_exaggerated("t", "absolute", "partial")):
        for k, v in b.items():
            assert r[k] == v


def test_clean_passes():
    r = ssp.audit(BASE)
    assert r["code"] == "SECONDARY_SOURCE_CLEAN"
    assert r["ssp_gaps"] == []


def test_strength_exaggerated_cass_case():
    # CASS 一手 partially/largely disjoint，二手写成绝对分离
    r = ssp.check_strength_exaggerated("cass", "absolute", "partial")
    assert r["code"] == "SECONDARY_SOURCE_GAP_DETECTED"
    assert r["ssp_detail"] == "STRENGTH_EXAGGERATED"


def test_absolute_with_strict_evidence_clean():
    r = ssp.check_strength_exaggerated("ok", "absolute", "strict")
    assert r["code"] == "SECONDARY_SOURCE_CLEAN"


def test_qualified_claim_clean():
    r = ssp.check_strength_exaggerated("ok", "qualified", "partial")
    assert r["code"] == "SECONDARY_SOURCE_CLEAN"


def test_omission_of_limitation_evogm_case():
    # EvoGM 一手 600 epochs 掉 0.0035 过拟合限定，二手略去
    r = ssp.check_omission_of_limitation("evogm", True, False)
    assert r["code"] == "SECONDARY_SOURCE_GAP_DETECTED"
    assert r["ssp_detail"] == "OMISSION_OF_LIMITATION"


def test_limitation_conveyed_clean():
    r = ssp.check_omission_of_limitation("evogm", True, True)
    assert r["code"] == "SECONDARY_SOURCE_CLEAN"


def test_no_limitation_nothing_to_convey_clean():
    r = ssp.check_omission_of_limitation("x", False, False)
    assert r["code"] == "SECONDARY_SOURCE_CLEAN"


def test_residual_not_noise_duet_case():
    # DuetMerging 一手 residual is not merely noise
    r = ssp.check_residual_not_noise("duet", "noise")
    assert r["code"] == "SECONDARY_SOURCE_GAP_DETECTED"
    assert r["ssp_detail"] == "RESIDUAL_MISCLASSIFIED"


def test_residual_as_information_clean():
    r = ssp.check_residual_not_noise("duet", "information")
    assert r["code"] == "SECONDARY_SOURCE_CLEAN"
    assert r["ssp_detail"] == "RESIDUAL_AS_INFORMATION"


def test_number_unanchored_case():
    r = ssp.check_secondary_number_unanchored("82.4", "secondary_only")
    assert r["code"] == "SECONDARY_SOURCE_GAP_DETECTED"
    assert r["ssp_detail"] == "SECONDARY_NUMBER_UNANCHORED"


def test_number_primary_anchored_clean():
    r = ssp.check_secondary_number_unanchored("89.8", "primary_anchored")
    assert r["code"] == "SECONDARY_SOURCE_CLEAN"


def test_audit_collects_four_gaps():
    r = ssp.audit(dict(BASE, claim_strength="absolute", limitation_conveyed=False,
                       residual_treated_as="noise", number_anchor="secondary_only"))
    assert r["code"] == "SECONDARY_SOURCE_GAP_DETECTED"
    assert r["ssp_gaps"] == ["STRENGTH_EXAGGERATED", "OMISSION_OF_LIMITATION",
                             "RESIDUAL_MISCLASSIFIED", "SECONDARY_NUMBER_UNANCHORED"]
    assert len(r["ssp_dimensions"]) == 4


def test_literal_string_rejected():
    assert ssp.check_omission_of_limitation("t", True, "yes")["code"] == "ssp_.INVALID_INPUT"
    assert ssp.check_strength_exaggerated("t", "very_absolute", "partial")["code"] == "ssp_.INVALID_INPUT"
    assert ssp.check_residual_not_noise("t", True)["code"] == "ssp_.INVALID_INPUT"


def test_audit_any_invalid_field_rejects_all():
    bad = dict(BASE, number_anchor="maybe")
    r = ssp.audit(bad)
    assert r["code"] == "ssp_.INVALID_INPUT"
    assert r["ok"] is False


def test_one_page_honest_wording():
    assert "绝对化" in ssp.check_strength_exaggerated("t", "absolute", "partial")["one_page"]
    assert "不采信" in ssp.check_secondary_number_unanchored("t", "secondary_only")["one_page"]


def test_no_external_side_effect_imports():
    import inspect
    src = inspect.getsource(ssp)
    for banned in ("requests", "urllib", "socket", "open(", "subprocess"):
        assert banned not in src
