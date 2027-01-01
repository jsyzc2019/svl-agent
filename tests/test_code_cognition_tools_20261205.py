"""代码认知工具(AOCI/CodeGraph/Graphify)一手精研后代码化缺项的反向用例(2026-12-05)。

一手：微信 DeepHub/IMBA《我用了7亿token测试AOCI/CodeGraph/Graphify》(mp.weixin.qq.com/s/A1E4auKm4CRmDj_A3ohFnQ)
深度检索三仓一手 tar：aoci-spec/aoci-code v0.1.14(42247b49...)、colbymchenry/codegraph(3a6dcd12...)、
Graphify-Labs/graphify(b91233a9...)。严格去重后三个真空缺：
- ODI overview_delivery_integrity：概览交付链须完整送达模型、chunk 顺序/无跳过/绑 Index/绑 config、
  Entry 边界完整、超大 Entry 失败、v2 token 不重建正文；
- CAB contract_authority_boundary：静态文本 vs 机器结果冲突以机器为准、资源缺失 fail closed 不 fallback、
  golden 不作事实源、机器词表单一 authority；
- CRG cognition_refresh_gate：compaction handoff 只留 receipt 不留正文、check_only 不发正文、
  阈值/阶段仅 advice 不 veto 显式 Overview。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出（反向用例，非同义反复）；
3. 字面串/整数伪装 bool → INVALID_INPUT；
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
import svagent.overview_delivery_integrity as ODI
import svagent.contract_authority_boundary as CAB
import svagent.cognition_refresh_gate as CRG

BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in (ODI, CAB, CRG):
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in (ODI, CAB, CRG):
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- ODI 反向注入 ----------
def test_odi_preview_only_detected():
    assert ODI.check_body_delivery("t", body_in_model_context=False)["odi_code"] == "ODI.BODY_NOT_DELIVERED"
    assert ODI.check_body_delivery("t", preview_only_on_disk=True)["odi_code"] == "ODI.BODY_NOT_DELIVERED"


def test_odi_chunk_chain_detected():
    assert ODI.check_chunk_chain("t", ordinals_in_order=False)["odi_code"] == "ODI.CHUNK_ORDER_BROKEN"
    assert ODI.check_chunk_chain("t", no_skipped_ordinal=False)["odi_code"] == "ODI.CHUNK_SKIPPED"
    assert ODI.check_chunk_chain("t", index_bound=False)["odi_code"] == "ODI.CROSS_INDEX"
    assert ODI.check_chunk_chain("t", config_bound=False)["odi_code"] == "ODI.CROSS_CONFIG"


def test_odi_entry_integrity_detected():
    assert ODI.check_entry_integrity("t", complete_entry_boundaries=False)["odi_code"] == "ODI.ENTRY_BOUNDARY_BROKEN"
    assert ODI.check_entry_integrity("t", single_oversize_entry_fails=False)["odi_code"] == "ODI.ENTRY_TRUNCATED"


def test_odi_cursor_detected():
    assert ODI.check_cursor_replay("t", exact_replay_idempotent=False)["odi_code"] == "ODI.CURSOR_REPLAY_MISMATCH"
    assert ODI.check_cursor_replay("t", v2_reconstruct_attempted=True)["odi_code"] == "ODI.V2_RECONSTRUCTION"


def test_odi_audit_blocks():
    assert ODI.audit("t", preview_only_on_disk=True)["ok"] is False
    assert ODI.audit("t", index_bound=False)["ok"] is False
    assert ODI.audit("t", v2_reconstruct_attempted=True)["ok"] is False
    assert ODI.audit("t")["ok"] is True


def test_odi_enum_and_bool_guard():
    assert ODI.check_chunk_chain("t", index_bound="yes")["odi_code"] == "ODI.INVALID_INPUT"
    assert ODI.check_body_delivery("t", preview_only_on_disk=1)["odi_code"] == "ODI.INVALID_INPUT"


# ---------- CAB 反向注入 ----------
def test_cab_conflict_detected():
    assert CAB.check_conflict_source("t", silent_reinterpreted=True)["cab_code"] == "CAB.SILENT_REINTERPRET"
    assert CAB.check_conflict_source("t", resolved_from_machine=False)["cab_code"] == "CAB.MACHINE_ADJUSTED_TO_COPY"


def test_cab_resource_detected():
    assert CAB.check_resource_integrity("t", fallback_used=True)["cab_code"] == "CAB.FALLBACK_USED"
    assert CAB.check_resource_integrity("t", resource_present=False)["cab_code"] == "CAB.RESOURCE_DEFECT_PASSED"
    assert CAB.check_resource_integrity("t", resource_isomorphic=False)["cab_code"] == "CAB.RESOURCE_DEFECT_PASSED"
    assert CAB.check_resource_integrity("t", manifest_consistent=False)["cab_code"] == "CAB.RESOURCE_DEFECT_PASSED"


def test_cab_golden_detected():
    assert CAB.check_golden_usage("t", golden_as_truth_source=True)["cab_code"] == "CAB.GOLDEN_AS_TRUTH"
    assert CAB.check_golden_usage("t", golden_read_by_production=True)["cab_code"] == "CAB.GOLDEN_AS_TRUTH"


def test_cab_vocabulary_detected():
    assert CAB.check_vocabulary_authority("t", copied_into_scripts=True)["cab_code"] == "CAB.VOCABULARY_DUPLICATED"
    assert CAB.check_vocabulary_authority("t", single_authority=False)["cab_code"] == "CAB.VOCABULARY_DUPLICATED"


def test_cab_audit_blocks():
    assert CAB.audit("t", fallback_used=True)["ok"] is False
    assert CAB.audit("t", golden_as_truth_source=True)["ok"] is False
    assert CAB.audit("t", silent_reinterpreted=True)["ok"] is False
    assert CAB.audit("t")["ok"] is True


def test_cab_enum_and_bool_guard():
    assert CAB.check_conflict_source("t", resolved_from_machine="yes")["cab_code"] == "CAB.INVALID_INPUT"
    assert CAB.check_resource_integrity("t", fallback_used=1)["cab_code"] == "CAB.INVALID_INPUT"


# ---------- CRG 反向注入 ----------
def test_crg_handoff_detected():
    assert CRG.check_handoff_content("t", body_retained=True)["crg_code"] == "CRG.BODY_IN_HANDOFF"
    assert CRG.check_handoff_content("t", receipt_identity_only=False)["crg_code"] == "CRG.RECEIPT_AS_PROOF"
    assert CRG.check_handoff_content("t", reload_instruction=False)["crg_code"] == "CRG.NO_RELOAD_INSTRUCTION"


def test_crg_checkonly_detected():
    assert CRG.check_checkonly("t", check_only=True, body_sent=True)["crg_code"] == "CRG.CHECK_ONLY_WITH_BODY"


def test_crg_refresh_advice_detected():
    assert CRG.check_refresh_advice("t", vetoes_explicit_overview=True)["crg_code"] == "CRG.THRESHOLD_VETO"


def test_crg_audit_blocks():
    assert CRG.audit("t", body_retained=True)["ok"] is False
    assert CRG.audit("t", vetoes_explicit_overview=True)["ok"] is False
    assert CRG.audit("t")["ok"] is True


def test_crg_enum_and_bool_guard():
    assert CRG.check_checkonly("t", check_only="yes")["crg_code"] == "CRG.INVALID_INPUT"
    assert CRG.check_handoff_content("t", body_retained=1)["crg_code"] == "CRG.INVALID_INPUT"


# ---------- 边界 / 纪律 ----------
@pytest.mark.parametrize("mod", [ODI, CAB, CRG])
def test_boundary_fields_constant(mod):
    assert mod._boundary_fields() == BORDER


@pytest.mark.parametrize("mod", [ODI, CAB, CRG])
def test_flags_not_self_green(mod):
    s = mod.selfcheck()
    assert s["flag"] not in ("GREEN", "L5", "LIVE_SELFCHECK_GREEN")
    assert "SCORED" in s["flag"]


def test_modules_not_registered():
    for name in ("overview_delivery_integrity", "contract_authority_boundary", "cognition_refresh_gate"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("overview_delivery_integrity", "contract_authority_boundary", "cognition_refresh_gate"):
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
    assert sha8("svagent/adversarial_criteria_audit.py") == "9a3e8103"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_code_cognition_tools_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6605
    assert d["base_state_locked"]["prereg_integrity"] == [86, 86, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_code_cognition_tools_20261205.json"
    want = (ROOT / "prereg_code_cognition_tools_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
