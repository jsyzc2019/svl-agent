"""Best-Paper-Writing-Skill 阅鉴后代码化缺项的反向用例（2026-12-04）。

三探针均为只读体检：CWL(claim_wording_ladder)/BCG(bidirectional_calibration_guard)/
VOG(verbatim_overlap_guard)。本测试验证：
1. 每个探针 selfcheck 与 live_shots 全绿（检出能力在场）；
2. 每类注入被对应检查检出（反向用例，非同义反复）；
3. 字面串/整数伪装 bool/数值/词序列 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、盲区 98/98/98 不变、冻结锚点不变、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

import svagent.claim_wording_ladder as CWL
import svagent.bidirectional_calibration_guard as BCG
import svagent.verbatim_overlap_guard as VOG

SIX = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}

DUP = tuple("we show that method alpha outperforms baseline beta by a large margin on three benchmarks".split())


# ------------------------------------------------------------------ 自检全绿（3）
@pytest.mark.parametrize("mod", [CWL, BCG, VOG])
def test_selfcheck_all_green(mod):
    s = mod.selfcheck()
    assert s["flag"].endswith("_PROBE_SCORED"), s
    assert s["passed"] == s["n"]
    for k, v in SIX.items():
        assert s[k] is v


@pytest.mark.parametrize("mod", [CWL, BCG, VOG])
def test_live_shots_all_green(mod):
    l = mod.live_shots()
    assert l["flag"].endswith("_LIVE_GREEN"), l
    assert l["clean"] is True
    assert all(l["shots"].values()), l["shots"]
    for k, v in SIX.items():
        assert l[k] is v


# ------------------------------------------------------------------ CWL 反向用例（9）
def test_cwl_wording_ladder_bidirectional():
    assert CWL.check_wording("t", evidence="single", wording="prove")["cwl_code"] == "CWL.OVERCLAIM"
    assert CWL.check_wording("t", evidence="proof", wording="suggest")["cwl_code"] == "CWL.UNDERCLAIM"
    assert CWL.check_wording("t", evidence="controlled", wording="find")["cwl_code"] == "CWL.WORDING_CALIBRATED"


def test_cwl_idea_assertion():
    assert CWL.check_idea("t", hedged_as_hypothesis=True)["cwl_code"] == "CWL.IDEA_DOWNGRADED"
    assert CWL.check_idea("t", stmt="empirical", hedged_as_hypothesis=True)["cwl_code"] == "CWL.IDEA_ASSERTED"
    assert CWL.check_idea("t")["cwl_code"] == "CWL.IDEA_ASSERTED"


def test_cwl_scope_word():
    assert CWL.check_scope("t", evidence="single", scope_word_present=False)["cwl_code"] == "CWL.SCOPE_MISSING"
    assert CWL.check_scope("t", evidence="controlled", scope_word_present=False)["cwl_code"] == "CWL.SCOPE_PRESENT"


def test_cwl_front_disclosure():
    assert CWL.check_front_disclosure("t", in_front=True, has_disclaimer=True)["cwl_code"] == "CWL.DISCLAIMER_IN_FRONT"
    assert CWL.check_front_disclosure("t", in_front=True, losses_stated=True)["cwl_code"] == "CWL.DISCLAIMER_IN_FRONT"
    assert CWL.check_front_disclosure("t")["cwl_code"] == "CWL.LOSSES_IN_LIMITATIONS"


def test_cwl_first_scoped():
    assert CWL.check_first("t", uses_first_or_sota=True, scoped=False)["cwl_code"] == "CWL.FIRST_UNSCOPED"
    assert CWL.check_first("t", uses_first_or_sota=True, named_comparison=False)["cwl_code"] == "CWL.FIRST_UNSCOPED"
    assert CWL.check_first("t", uses_first_or_sota=True)["cwl_code"] == "CWL.FIRST_SCOPED"


def test_cwl_claim_once():
    assert CWL.check_claim_once("t", paragraph_ids=(1, 3, 1))["cwl_code"] == "CWL.CLAIM_DUPLICATED"
    assert CWL.check_claim_once("t", paragraph_ids=(1, 3))["cwl_code"] == "CWL.CLAIM_ONCE"


def test_cwl_invalid_guards():
    assert CWL.check_wording("t", evidence="maybe")["cwl_code"] == "CWL.INVALID_INPUT"
    assert CWL.check_idea("t", hedged_as_hypothesis=1)["cwl_code"] == "CWL.INVALID_INPUT"
    assert CWL.check_wording("t", wording="true")["cwl_code"] == "CWL.INVALID_INPUT"
    assert CWL.check_claim_once("t", paragraph_ids=("1", 2))["cwl_code"] == "CWL.INVALID_INPUT"


def test_cwl_evidence_max_rank_ordering():
    # 证据越强允许的最强措辞越靠前（rank 单调不增）
    ranks = [CWL._EVIDENCE_MAX_RANK[e] for e in CWL._EVIDENCE]
    assert ranks == sorted(ranks)


def test_cwl_audit_clean_and_gap():
    assert CWL.audit("t")["ok"] is True
    a = CWL.audit("t", evidence="single", wording="prove", in_front=True,
                  has_disclaimer=True, paragraph_ids=(1, 1))
    assert a["ok"] is False and "C1_wording" in a["gaps"] and "C6_once" in a["gaps"]


# ------------------------------------------------------------------ BCG 反向用例（8）
def test_bcg_ceiling_and_floor():
    assert BCG.check_ceiling("t", value=2.0, p90=1.0)["bcg_code"] == "BCG.ABOVE_CEILING"
    assert BCG.check_ceiling("t")["bcg_code"] == "BCG.UNDER_CEILING"
    assert BCG.check_floor("t", value=-1.0, p10=0.0)["bcg_code"] == "BCG.BELOW_FLOOR"
    assert BCG.check_floor("t")["bcg_code"] == "BCG.ABOVE_FLOOR"


def test_bcg_both_bounds():
    assert BCG.check_both_bounds("t", has_floor=False)["bcg_code"] == "BCG.ONE_SIDED"
    assert BCG.check_both_bounds("t", has_ceiling=False)["bcg_code"] == "BCG.ONE_SIDED"
    assert BCG.check_both_bounds("t")["bcg_code"] == "BCG.BOTH_BOUNDS"


def test_bcg_percentiles_monotone():
    assert BCG.check_percentiles("t", p10=0.9, p50=0.5, p90=0.1)["bcg_code"] == "BCG.PERCENTILES_INVERTED"
    assert BCG.check_percentiles("t")["bcg_code"] == "BCG.PERCENTILES_VALID"
    assert BCG.check_percentiles("t", p10=0.1, p50=0.1, p90=0.1)["bcg_code"] == "BCG.PERCENTILES_VALID"


def test_bcg_tier_assigned():
    assert BCG.check_tier("t", tier="error")["bcg_code"] == "BCG.TIER_ASSIGNED"
    assert BCG.check_tier("t", tier="note")["bcg_code"] == "BCG.TIER_ASSIGNED"
    assert BCG.check_tier("t", tier="critical")["bcg_code"] == "BCG.INVALID_INPUT"


def test_bcg_no_over_correction():
    assert BCG.check_no_over_correction("t", kept_pivot_sentence=False)["bcg_code"] == "BCG.OVER_CORRECTION"
    assert BCG.check_no_over_correction("t", kept_memorable_handle=False)["bcg_code"] == "BCG.OVER_CORRECTION"
    assert BCG.check_no_over_correction("t")["bcg_code"] == "BCG.NO_OVER_CORRECTION"


def test_bcg_invalid_guards():
    assert BCG.check_ceiling("t", value="2.0")["bcg_code"] == "BCG.INVALID_INPUT"
    assert BCG.check_both_bounds("t", has_floor=1)["bcg_code"] == "BCG.INVALID_INPUT"
    assert BCG.check_ceiling("t", value=True)["bcg_code"] == "BCG.INVALID_INPUT"
    assert BCG.check_percentiles("t", p10="0")["bcg_code"] == "BCG.INVALID_INPUT"


def test_bcg_audit_clean_and_gap():
    assert BCG.audit("t")["ok"] is True
    a = BCG.audit("t", value=5.0, p10=0.0, p90=1.0, has_floor=False,
                  kept_pivot_sentence=False)
    assert a["ok"] is False
    assert {"B1_ceiling", "B3_both", "B6_nocorr"}.issubset(set(a["gaps"]))


def test_bcg_symmetric_failure_detected():
    # 证明双侧护栏能分别检出上限越界与下限坍缩（本仓此前只防单向）
    high = BCG.audit("h", value=5.0)["gaps"]
    low = BCG.audit("l", value=-5.0)["gaps"]
    assert "B1_ceiling" in high and "B2_floor" not in high
    assert "B2_floor" in low and "B1_ceiling" not in low


# ------------------------------------------------------------------ VOG 反向用例（8）
def test_vog_memorization_detected():
    assert VOG.check_overlap("t", draft=DUP, reference=DUP, prompt=(), max_overlap=0)["vog_code"] == "VOG.MEMORIZED"


def test_vog_input_exemption():
    # 输入里已有的 n-gram 被豁免——合理复述不算记忆化
    assert VOG.check_overlap("t", draft=DUP, reference=DUP, prompt=DUP, max_overlap=0)["vog_code"] == "VOG.NO_MEMORIZATION"
    assert VOG.check_overlap("t", draft=DUP, reference=DUP, prompt=DUP, max_overlap=0,
                             exemption_on=False)["vog_code"] == "VOG.EXEMPTION_OFF"


def test_vog_longest_run():
    assert VOG.check_longest_run("t", draft=DUP, reference=DUP, limit=6)["vog_code"] == "VOG.RUN_TOO_LONG"
    assert VOG.check_longest_run("t", draft=("a b",), reference=("c d",), limit=6)["vog_code"] == "VOG.RUN_SHORT"


def test_vog_heldout_leak():
    assert VOG.check_heldout("t", heldout_in_bank=True)["vog_code"] == "VOG.HELDOUT_LEAKED"
    assert VOG.check_heldout("t", rule_mentions_heldout=True)["vog_code"] == "VOG.HELDOUT_LEAKED"
    assert VOG.check_heldout("t")["vog_code"] == "VOG.HELDOUT_EXCLUDED"


def test_vog_threshold_and_signal():
    assert VOG.check_threshold("t", n=0)["vog_code"] == "VOG.INVALID_INPUT"
    assert VOG.check_threshold("t")["vog_code"] == "VOG.THRESHOLD_VALID"
    assert VOG.check_one_signal("t", fabricated_number_checked=False, citation_checked=False,
                                style_error_checked=False)["vog_code"] == "VOG.SOLE_SIGNAL"
    assert VOG.check_one_signal("t")["vog_code"] == "VOG.ONE_SIGNAL"


def test_vog_invalid_guards():
    assert VOG.check_longest_run("t", draft="not-a-seq", reference=())["vog_code"] == "VOG.INVALID_INPUT"
    assert VOG.check_heldout("t", heldout_in_bank=1)["vog_code"] == "VOG.INVALID_INPUT"
    assert VOG.check_threshold("t", n=True)["vog_code"] == "VOG.INVALID_INPUT"
    assert VOG.check_overlap("t", draft=DUP, reference=DUP, max_overlap=-1)["vog_code"] == "VOG.INVALID_INPUT"


def test_vog_audit_clean_and_gap():
    assert VOG.audit("t")["ok"] is True
    a = VOG.audit("t", draft=DUP, reference=DUP, prompt=(), heldout_in_bank=True,
                  fabricated_number_checked=False, citation_checked=False, style_error_checked=False)
    assert a["ok"] is False
    assert {"V1_overlap", "V2_run", "V4_heldout", "V6_signal"}.issubset(set(a["gaps"]))


def test_vog_gram_and_run_helpers():
    assert VOG._grams(("a", "b", "c"), 2) == {"a b", "b c"}
    assert VOG._longest_run(("a", "b", "c"), ("x", "a", "b", "c", "y")) == 3


# ------------------------------------------------------------------ 纪律与边界（4）
def test_audit_clean_flag_and_boundary():
    for mod in (CWL, BCG, VOG):
        a = mod.audit("t")
        assert a["ok"] is True and a["gaps"] == [], (mod.__name__, a)
        assert a["flag"].endswith("_SCORED")
        for k, v in SIX.items():
            assert a[k] is v


def test_new_modules_not_registered_in_lazy():
    import svagent as S
    for name in ("claim_wording_ladder", "bidirectional_calibration_guard", "verbatim_overlap_guard"):
        assert name not in S._LAZY, name
    assert len(S._LAZY) == 279


def test_blindspot_and_selfcheck_unchanged():
    import svagent as S
    import svagent.mechanism_selfcheck as M
    b = M.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    v = M.run_mechanism_selfcheck()
    assert (v.total, v.n_no_contract) == (100, 2)  # §4S855：4 例登记契约，2 例自指豁免保留
    assert tuple(v.boundary_violations) == ()


def test_frozen_anchors_unchanged():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/baselines.json") == "6337f697"
    assert sha8("svagent/evidence_quality_audit.py") == "091defac"
    assert sha8("svagent/adversarial_criteria_audit.py") == "9a3e8103"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_bestpaper_writing_skill_20261204.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
