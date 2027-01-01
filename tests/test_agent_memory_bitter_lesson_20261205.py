"""《关于 Agent 记忆的苦涩的教训》一手精研后代码化缺项的反向用例(2026-12-05)。

一手溯源链：知乎二手转述→Hatchery官方博客Arjun Kumar《The bitter lesson for agent
memory》(2026-12-02)→Anthropic官方《The components of agent memory》(2026-11-06)。
严格去重后三个真空缺：
- CTG compression_timing_gate：压缩时机依查询可预测性选择/难预测保留原始日志/预计算带源引用；
- ISG information_scent_gate：高scent索引/降低检索跳数/防过早放弃/scent锚定原始日志；
- CIL cache_invalidation_link：缓存带源事件引用/矛盾触发失效/链接新事件/失效模式声明。

已覆盖不重建：append_only_integrity(日志完整性)、compounding_archive_view(派生视图重建)、
memory_lifecycle_probe(压缩前judge筛查保全)、memory_provenance_honesty(抽象记忆溯源)、
memory_curation/memory_consolidation_governance_honesty(内容质量/巩固决策可信性)、
adaptive_compute_routing_probe(按难度算力路由非压缩时机)。

所有benchmark数字(85.7%/94.6%/0.422→0.768/+0.227→-0.011/模型代号等)全是特定toy值,不采信不映射判定。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出(反向用例,非同义反复)；
3. 字面串/整数伪装 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent as S
import svagent.compression_timing_gate as CTG
import svagent.information_scent_gate as ISG
import svagent.cache_invalidation_link as CIL

MODS = (CTG, ISG, CIL)
BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in MODS:
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- CTG 反向注入 ----------
def test_ctg_undisclosed_detected():
    assert CTG.check_strategy_declared("t", timing_disclosed=False)["ctg_code"] == "CTG.WRITE_TIME_BLIND_GUESS"


def test_ctg_hard_predict_no_log_detected():
    assert CTG.check_predictability_fit("t", queries_predictable=False, strategy="write_time", raw_log_retained=False)["ctg_code"] == "CTG.HARD_PREDICT_NO_RAW_LOG"
    assert CTG.check_predictability_fit("t", queries_predictable=False, raw_log_retained=False)["ctg_code"] == "CTG.HARD_PREDICT_NO_RAW_LOG"


def test_ctg_precompute_no_source_detected():
    assert CTG.check_precompute_source("t", uses_precompute=True, source_ref_kept=False)["ctg_code"] == "CTG.PRECOMPUTE_NO_SOURCE_REF"


def test_ctg_enum_bool_guard():
    assert CTG.check_strategy_declared("t", strategy="compress_all")["ctg_code"] == "CTG.INVALID_INPUT"
    assert CTG.check_predictability_fit("t", queries_predictable="yes")["ctg_code"] == "CTG.INVALID_INPUT"
    assert CTG.check_precompute_source("t", uses_precompute=1)["ctg_code"] == "CTG.INVALID_INPUT"


def test_ctg_audit_clean_and_predictable_write_ok():
    assert CTG.audit("t")["ok"] is True
    assert CTG.audit("t", queries_predictable=True, strategy="write_time")["ok"] is True
    assert CTG.audit("t", queries_predictable=False, raw_log_retained=False)["ok"] is False


# ---------- ISG 反向注入 ----------
def test_isg_no_scent_detected():
    assert ISG.check_high_scent_index("t", has_scent_index=False)["isg_code"] == "ISG.NO_HIGH_SCENT_INDEX"


def test_isg_hops_not_reduced_detected():
    assert ISG.check_hops_reduced("t", hops_reduced=False)["isg_code"] == "ISG.HOPS_NOT_REDUCED"
    assert ISG.check_hops_reduced("t", scent_used=False)["isg_code"] == "ISG.HOPS_NOT_REDUCED"


def test_isg_early_abandon_detected():
    assert ISG.check_no_early_abandon("t", gave_up_early=True)["isg_code"] == "ISG.EARLY_ABANDON"
    assert ISG.check_no_early_abandon("t", scent_guides_continuation=False)["isg_code"] == "ISG.EARLY_ABANDON"


def test_isg_unanchored_detected():
    assert ISG.check_scent_anchored("t", scent_points_to_log=False)["isg_code"] == "ISG.SCENT_NOT_ANCHORED"
    assert ISG.check_scent_anchored("t", raw_log_source=False)["isg_code"] == "ISG.SCENT_NOT_ANCHORED"


def test_isg_enum_bool_guard():
    assert ISG.check_high_scent_index("t", source_type="vague")["isg_code"] == "ISG.INVALID_INPUT"
    assert ISG.check_hops_reduced("t", hops_reduced=1)["isg_code"] == "ISG.INVALID_INPUT"


def test_isg_audit_clean():
    assert ISG.audit("t")["ok"] is True
    assert ISG.audit("t", gave_up_early=True)["ok"] is False
    assert ISG.audit("t", has_scent_index=False)["ok"] is False


# ---------- CIL 反向注入 ----------
def test_cil_no_source_ref_detected():
    assert CIL.check_source_ref("t", carries_source_ref=False)["cil_code"] == "CIL.NO_SOURCE_EVENT_REF"
    assert CIL.check_source_ref("t", source_event_addressable=False)["cil_code"] == "CIL.NO_SOURCE_EVENT_REF"


def test_cil_no_invalidate_detected():
    assert CIL.check_contradiction_invalidation("t", contradiction_invalidates=False)["cil_code"] == "CIL.CONTRADICTION_NOT_INVALIDATED"
    assert CIL.check_contradiction_invalidation("t", stale_cache_detectable=False)["cil_code"] == "CIL.CONTRADICTION_NOT_INVALIDATED"


def test_cil_no_link_detected():
    assert CIL.check_new_event_link("t", linked_to_new_event=False)["cil_code"] == "CIL.NO_NEW_EVENT_LINK"
    assert CIL.check_new_event_link("t", invalidation_reason_traced=False)["cil_code"] == "CIL.NO_NEW_EVENT_LINK"


def test_cil_no_conditional_detected():
    assert CIL.check_conditional_invalidation("t", declared=False)["cil_code"] == "CIL.NO_CONDITIONAL_INVALIDATION"


def test_cil_enum_bool_guard():
    assert CIL.check_conditional_invalidation("t", mode="whenever")["cil_code"] == "CIL.INVALID_INPUT"
    assert CIL.check_source_ref("t", carries_source_ref=1)["cil_code"] == "CIL.INVALID_INPUT"


def test_cil_audit_clean():
    assert CIL.audit("t")["ok"] is True
    assert CIL.audit("t", carries_source_ref=False)["ok"] is False
    assert CIL.audit("t", contradiction_invalidates=False)["ok"] is False
    assert CIL.audit("t", mode="time_period")["ok"] is True


# ---------- 边界字段 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_locked(mod):
    s = mod.selfcheck()
    for k, v in BORDER.items():
        assert s[k] is v
    assert "GREEN" not in s["flag"]  # scored flag 不自封 GREEN


@pytest.mark.parametrize("mod", MODS)
def test_check_result_has_boundary(mod):
    r = mod.audit("t")
    for k, v in BORDER.items():
        assert r[k] is v


# ---------- 注册/盲区/锚点/prereg ----------
def test_modules_not_registered():
    for name in ("compression_timing_gate", "information_scent_gate", "cache_invalidation_link"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("compression_timing_gate", "information_scent_gate", "cache_invalidation_link"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_blindspot_and_selfcheck_unchanged():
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
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_agent_memory_bitter_lesson_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6826
    assert d["base_state_locked"]["prereg_integrity"] == [93, 93, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_agent_memory_bitter_lesson_20261205.json"
    want = (ROOT / "prereg_agent_memory_bitter_lesson_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
