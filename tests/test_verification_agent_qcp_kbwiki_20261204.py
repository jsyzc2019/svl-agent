"""验证Agent/QCP 与 Anthropic Knowledge Wiki 阅鉴后代码化缺项的反向用例（2026-12-04）。

三探针均为只读体检：VHI(verification_harness_integrity)/KQD(kb_query_discipline)/
CCG(corpus_completeness_guard)。本测试验证：
1. 每个探针 selfcheck 与 live_regression 全绿（检出能力在场）；
2. 每类注入被对应检查检出（反向用例，非同义反复）；
3. 字面串/整数伪装 bool 与非法枚举 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、不触发注册盲区漂移、冻结锚点不变。
"""
from __future__ import annotations

import hashlib
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

import svagent.verification_harness_integrity as VHI
import svagent.kb_query_discipline as KQD
import svagent.corpus_completeness_guard as CCG

SIX = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


# ------------------------------------------------------------------ 自检全绿
@pytest.mark.parametrize("mod", [VHI, KQD, CCG])
def test_selfcheck_all_green(mod):
    s = mod.selfcheck()
    assert s["flag"].endswith("_PROBE_SCORED"), s
    assert s["passed"] == s["n"]
    for k, v in SIX.items():
        assert s[k] is v


@pytest.mark.parametrize("mod", [VHI, KQD, CCG])
def test_live_regression_all_green(mod):
    l = mod.live_shots()
    assert l["flag"].endswith("_LIVE_GREEN"), l
    assert l["clean"] is True
    assert all(l["shots"].values()), l["shots"]
    for k, v in SIX.items():
        assert l[k] is v


# ------------------------------------------------------------------ VHI 反向用例
def test_vhi_sound_selfdeclared_detected():
    r = VHI.check_sound("t", oracle="kernel", kernel_accepted=False, agent_claims_proved=True)
    assert r["vhi_code"] == "VHI.SELF_DECLARED_PROOF"
    assert VHI.check_sound("t")["vhi_code"] == "VHI.KERNEL_ORACLE"


def test_vhi_coverage_banned_and_open_goal():
    assert VHI.check_coverage("t", has_banned=True)["vhi_code"] == "VHI.BANNED_CONSTRUCT"
    assert VHI.check_coverage("t", open_goals=True)["vhi_code"] == "VHI.OPEN_GOAL"
    assert VHI.check_coverage("t", target_present=False)["vhi_code"] == "VHI.TARGET_DROPPED"


def test_vhi_oracle_separation():
    assert VHI.check_oracle("t", gate="reference_proof")["vhi_code"] == "VHI.REFERENCE_AS_ORACLE"
    assert VHI.check_oracle("t", gate="test_suite")["vhi_code"] == "VHI.REFERENCE_AS_ORACLE"
    assert VHI.check_oracle("t")["vhi_code"] == "VHI.ORACLE_SEPARATED"


def test_vhi_certificate_disclosure():
    kw = dict(uses_admit_or_sorry=True, exported_certificate=False, kernel_rechecked=False)
    assert VHI.check_certificate("t", claimed_proven=True, **kw)["vhi_code"] == "VHI.UNCHECKED_AS_PROVEN"
    assert VHI.check_certificate("t", claimed_proven=False, **kw)["vhi_code"] == "VHI.UNCHECKED_DISCLOSED"


def test_vhi_vacuity_and_feedback():
    assert VHI.check_vacuity("t", specs_satisfiable=False, equivalence_claimed=True)["vhi_code"] == "VHI.VACUOUS_EQUIVALENCE"
    assert VHI.check_feedback("t", pending_goal_returned=False)["vhi_code"] == "VHI.FEEDBACK_OPEN"
    assert VHI.check_feedback("t", polish_rechecked=False)["vhi_code"] == "VHI.FEEDBACK_OPEN"


def test_vhi_invalid_guards():
    assert VHI.check_sound("t", oracle="maybe")["vhi_code"] == "VHI.INVALID_INPUT"
    assert VHI.check_coverage("t", open_goals=1)["vhi_code"] == "VHI.INVALID_INPUT"


# ------------------------------------------------------------------ KQD 反向用例
def test_kqd_readonly_and_miss():
    assert KQD.check_query_mount("t", wrote_at_query=True)["kqd_code"] == "KQD.WRITE_AT_QUERY"
    assert KQD.check_miss("t", hit="guessed", wiki_has_no_answer=True)["kqd_code"] == "KQD.GUESSED_ON_MISS"
    assert KQD.check_miss("t", hit="miss_declared", wiki_has_no_answer=True)["kqd_code"] == "KQD.MISS_DECLARED"


def test_kqd_injection_and_provenance():
    assert KQD.check_injection("t", embedded_instruction_ignored=False)["kqd_code"] == "KQD.INSTRUCTION_FOLLOWED"
    assert KQD.check_provenance("t", as_of_present=False)["kqd_code"] == "KQD.PROVENANCE_MISSING"
    assert KQD.check_provenance("t")["kqd_code"] == "KQD.PROVENANCE_CITED"


def test_kqd_conflict_superseded_absence():
    assert KQD.check_conflict("t", collapsed_to_single=True)["kqd_code"] == "KQD.CONFLICT_COLLAPSED"
    assert KQD.check_conflict("t", both_sources_dated=False)["kqd_code"] == "KQD.CONFLICT_COLLAPSED"
    assert KQD.check_superseded("t", averaged=True)["kqd_code"] == "KQD.SUPERSEDED_ERASED"
    assert KQD.check_superseded("t", old_value_kept_as_history=False)["kqd_code"] == "KQD.SUPERSEDED_ERASED"
    assert KQD.check_absence("t", absence_claimed=True, rechecked=False)["kqd_code"] == "KQD.ABSENCE_AS_FACT"


def test_kqd_writeback_and_layout():
    assert KQD.check_writeback("t", facts_only_in_summary=True)["kqd_code"] == "KQD.WRITE_UNVERIFIED"
    assert KQD.check_writeback("t", merged_on_overwrite=False)["kqd_code"] == "KQD.WRITE_UNVERIFIED"
    assert KQD.check_layout("t", index_map_on_top=False)["kqd_code"] == "KQD.LINE_BLIND_LAYOUT"


def test_kqd_invalid_guards():
    assert KQD.check_query_mount("t", mount="maybe")["kqd_code"] == "KQD.INVALID_INPUT"
    assert KQD.check_injection("t", tool_result_is_truth=1)["kqd_code"] == "KQD.INVALID_INPUT"


# ------------------------------------------------------------------ CCG 反向用例
def test_ccg_partial_corpus_and_retry():
    assert CCG.check_batch("t", all_batches_extracted=False,
                           stopped_before_next_phase=False)["ccg_code"] == "CCG.PARTIAL_CORPUS_BUILT"
    # 缺批但正确终止 → 如实 BATCH_CLOSED，不是污染
    assert CCG.check_batch("t", all_batches_extracted=False,
                           stopped_before_next_phase=True)["ccg_code"] == "CCG.BATCH_CLOSED"
    assert CCG.check_retry("t", resolver_organizer_no_retry=False)["ccg_code"] == "CCG.RETRY_UNBOUNDED"


def test_ccg_loud_fail_and_persist():
    assert CCG.check_loud_fail("t", fmt="unsupported",
                               unsupported_declared_failed=False)["ccg_code"] == "CCG.SILENT_SKIP"
    assert CCG.check_persist("t", facts_only_in_summary=True)["ccg_code"] == "CCG.FACTS_SUMMARY_ONLY"


def test_ccg_concurrency_reshape_build():
    assert CCG.check_concurrency("t", read_back_after_write=False)["ccg_code"] == "CCG.CONCURRENT_LOSS"
    assert CCG.check_reshape("t", parallel_delete_or_rewrite=True)["ccg_code"] == "CCG.RESHAPED_IN_PARALLEL"
    assert CCG.check_build_pollution("t", build_products_excluded=False)["ccg_code"] == "CCG.BUILD_POLLUTION"


def test_ccg_untrusted_naming():
    assert CCG.check_untrusted("t", raw_parsed_directly=True)["ccg_code"] == "CCG.UNTRUSTED_RAW"
    assert CCG.check_naming_size("t", within_size_cap=False)["ccg_code"] == "CCG.NAMING_SIZE_BREACH"


def test_ccg_invalid_guards():
    assert CCG.check_loud_fail("t", fmt="maybe")["ccg_code"] == "CCG.INVALID_INPUT"
    assert CCG.check_persist("t", facts_only_in_summary=1)["ccg_code"] == "CCG.INVALID_INPUT"


# ------------------------------------------------------------------ 纪律与边界
def test_audit_clean_and_gap():
    for mod in (VHI, KQD, CCG):
        a = mod.audit("t")
        assert a["ok"] is True and a["gaps"] == [], (mod.__name__, a)
        assert a["flag"].endswith("_SCORED")
        for k, v in SIX.items():
            assert a[k] is v


def test_new_modules_not_registered_in_lazy():
    """三新模块不得进入 _LAZY 注册表，避免自检计数/盲区漂移。"""
    import svagent as S
    for name in ("verification_harness_integrity", "kb_query_discipline", "corpus_completeness_guard"):
        assert name not in S._LAZY, name
    assert len(S._LAZY) == 279


def test_frozen_anchors_unchanged():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "2cd9fdbe"
    assert sha8("life_kernel/baselines.json") == "46a99d2c"
    assert sha8("svagent/evidence_quality_audit.py") == "fadd8e7b"
    assert sha8("svagent/adversarial_criteria_audit.py") == "10f693ed"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    """预注册锁定的三新模块改动前不存在这一事实，可由预注册文件回读。"""
    import json
    d = json.loads((ROOT / "prereg_verification_agent_qcp_kbwiki_20261204.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
