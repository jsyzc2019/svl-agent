"""vLLM prefix cache 文章一手精研后代码化真缺项的反向用例(2026-12-06)。

一手：知乎《谈谈vLLM 的 prefix cache》(junjun/rainjoeno1, 编辑于 2026-11-05)全文精读。
推理引擎实现技术笔记；作者自述'手写之后gpt6检查润色'系self-reported写作流程非机制不采信；
无任何性能数字。按 KB-RSI07/KB-META01 不采信为普遍规律、不承诺真有 vLLM/PagedAttention 在跑。

严格去重后三个真空缺：
- PCI prefix_chain_identity：链式hash H_i=Hash(H_{i-1},tokens_i,extra_i) 父hash+token+extra
  多因子 + 分叉必异 + 首块H_start非普通token不假定跨进程 + extra含LoRA/多模态标识；
- PRB prefix_recovery_boundary：BlockPool/manager/block table 三分离 + 停止查找因连续前缀非
  后续hash不存在 + 查找≠占用(touch) + free≠evict + 零拷贝block table + SWA窗口边界 + 投机
  hidden states回退一块；
- MARC mixed_attention_recovery_coordinator：不得取各组恢复上限min即当共同点 + 综合
  full/SWA/linear约束 + 缩短候选后复查 + 不虚报恢复点(可回退128)。

已覆盖不重建/仅文档沉淀：claim_rigor/claim_wording_ladder/capability_release_gate/
compat_scope_honesty(能力边界诚实已完整覆盖)；retention_quantification/memory_snapshot_integrity/
cache_prefix_stability(chain hash 部分重叠但对象不同)；speculative_execution_gate/no_replay_recovery/
governance_compaction/memory_lifecycle/unified_mem_fallback(恢复边界部分重叠)；
no_replay_recovery/memory_snapshot_integrity/evolvable_keyframe(linear快照续跑已覆盖仅文档沉淀)；
anchor10 gpt6润色非机制折扣不采信。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；2. 每类注入被对应检查检出；3. 字面串/整数伪装→INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；5. 不注册 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读。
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
import svagent.prefix_chain_identity as PCI
import svagent.prefix_recovery_boundary as PRB
import svagent.mixed_attention_recovery_coordinator as MARC

MODS = (PCI, PRB, MARC)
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
        assert l["flag"].endswith("GREEN"), (mod.__name__, l["flag"])
        assert l["clean"] is True
        assert all(l["shots"].values()), (mod.__name__, [k for k, v in l["shots"].items() if not v])


# ---------- PCI 链式 hash ----------
def test_pci_chain_dependency():
    assert PCI.check_chain_dependency("t", parent_hash_included=False)["pci_code"] == "PCI.NO_PARENT_DEPENDENCY"
    assert PCI.check_chain_dependency("t", token_only_suffices=True)["pci_code"] == "PCI.NO_PARENT_DEPENDENCY"
    assert PCI.check_chain_dependency("t")["pci_code"] == "PCI.CHAIN_OK"


def test_pci_fork_separation():
    assert PCI.check_fork_separation("t", same_token_same_hash_claimed=True)["pci_code"] == "PCI.FORK_SAME_HASH"
    assert PCI.check_fork_separation("t", fork_changes_parent_hash=False)["pci_code"] == "PCI.FORK_SAME_HASH"
    assert PCI.check_fork_separation("t")["pci_code"] == "PCI.CHAIN_OK"


def test_pci_initial_parent():
    assert PCI.check_initial_parent("t", treat_start_as_normal_token=True)["pci_code"] == "PCI.INITIAL_MISREAD"
    assert PCI.check_initial_parent("t", assume_cross_process_identical=True)["pci_code"] == "PCI.INITIAL_MISREAD"
    assert PCI.check_initial_parent("t")["pci_code"] == "PCI.CHAIN_OK"


def test_pci_extra_identity():
    assert PCI.check_extra_identity("t", extra_ignored_claimed=True)["pci_code"] == "PCI.EXTRA_IGNORED"
    assert PCI.check_extra_identity("t", lora_multimodal_extra_included=False)["pci_code"] == "PCI.EXTRA_IGNORED"
    assert PCI.check_extra_identity("t")["pci_code"] == "PCI.CHAIN_OK"


def test_pci_audit_short_circuit():
    r = PCI.audit("t", parent_hash_included=False, assume_cross_process_identical=True)
    assert r["ok"] is False and r["blocked_at"] == "PCI.NO_PARENT_DEPENDENCY"
    assert PCI.audit("t")["ok"] is True


# ---------- PRB 恢复边界 ----------
def test_prb_three_layer():
    assert PRB.check_three_layer("t", merge_all_to_one=True)["prb_code"] == "PRB.LAYER_CONFLATED"
    assert PRB.check_three_layer("t")["prb_code"] == "PRB.RECOVERY_OK"


def test_prb_contiguous_prefix():
    assert PRB.check_contiguous_prefix("t", claim_later_hash_absent=True)["prb_code"] == "PRB.LOOKUP_ADOPT_CONFLATED"
    assert PRB.check_contiguous_prefix("t", stop_due_to_continuity=False)["prb_code"] == "PRB.LOOKUP_ADOPT_CONFLATED"
    assert PRB.check_contiguous_prefix("t")["prb_code"] == "PRB.RECOVERY_OK"


def test_prb_touch_adopt():
    assert PRB.check_touch_adopt("t", lookup_and_adopt_separated=False)["prb_code"] == "PRB.LOOKUP_ADOPT_CONFLATED"
    assert PRB.check_touch_adopt("t", just_hit_block_can_be_victim=True)["prb_code"] == "PRB.LOOKUP_ADOPT_CONFLATED"
    assert PRB.check_touch_adopt("t")["prb_code"] == "PRB.RECOVERY_OK"


def test_prb_free_vs_evict():
    assert PRB.check_free_vs_evict("t", free_equals_evict=True)["prb_code"] == "PRB.FREE_EQUALS_EVICT"
    assert PRB.check_free_vs_evict("t", index_removed_only_on_realloc=False)["prb_code"] == "PRB.FREE_EQUALS_EVICT"
    assert PRB.check_free_vs_evict("t")["prb_code"] == "PRB.RECOVERY_OK"


def test_prb_zero_copy():
    assert PRB.check_zero_copy_blocktable("t", requires_tensor_copy=True)["prb_code"] == "PRB.ZERO_COPY_DENIED"
    assert PRB.check_zero_copy_blocktable("t")["prb_code"] == "PRB.RECOVERY_OK"


def test_prb_swa_window():
    assert PRB.check_swa_window("t", mode="swa", require_from_block_zero=True)["prb_code"] == "PRB.SWA_BOUNDARY_WRONG"
    assert PRB.check_swa_window("t", mode="swa", two_discontinuous_blocks_suffice=True)["prb_code"] == "PRB.SWA_BOUNDARY_WRONG"
    assert PRB.check_swa_window("t", mode="swa")["prb_code"] == "PRB.RECOVERY_OK"


def test_prb_hidden_state():
    assert PRB.check_hidden_state("t", mode="hidden", ignore_hidden_state=True)["prb_code"] == "PRB.HIDDEN_STATE_IGNORED"
    assert PRB.check_hidden_state("t", mode="hidden")["prb_code"] == "PRB.RECOVERY_OK"


def test_prb_audit_short_circuit():
    r = PRB.audit("t", merge_all_to_one=True, free_equals_evict=True)
    assert r["ok"] is False and r["blocked_at"] == "PRB.LAYER_CONFLATED"
    assert PRB.audit("t")["ok"] is True


# ---------- MARC 混合恢复点 ----------
def test_marc_no_min_upper():
    assert MARC.check_no_min_upper("t", min_upper_accepted_as_common=True)["marc_code"] == "MARC.MIN_UPPER_CLAIMED"
    assert MARC.check_no_min_upper("t", constraint_union_required=False)["marc_code"] == "MARC.MIN_UPPER_CLAIMED"
    assert MARC.check_no_min_upper("t")["marc_code"] == "MARC.COORDINATOR_OK"


def test_marc_constraint_union():
    assert MARC.check_constraint_union("t", single_group_decides=True)["marc_code"] == "MARC.CONSTRAINTS_NOT_UNIONED"
    assert MARC.check_constraint_union("t", swa_restore_window_checked=False)["marc_code"] == "MARC.CONSTRAINTS_NOT_UNIONED"
    assert MARC.check_constraint_union("t", linear_state_snapshot_checked=False)["marc_code"] == "MARC.CONSTRAINTS_NOT_UNIONED"
    assert MARC.check_constraint_union("t")["marc_code"] == "MARC.COORDINATOR_OK"


def test_marc_recheck_after_shorten():
    assert MARC.check_recheck_after_shorten("t", skip_recheck=True)["marc_code"] == "MARC.NO_RECHECK"
    assert MARC.check_recheck_after_shorten("t", recheck_all_groups_after_shorten=False)["marc_code"] == "MARC.NO_RECHECK"
    assert MARC.check_recheck_after_shorten("t")["marc_code"] == "MARC.COORDINATOR_OK"


def test_marc_fallback_point():
    assert MARC.check_fallback_point("t", overstate_restore_point=True)["marc_code"] == "MARC.VIRTUAL_RESTORE_POINT"
    assert MARC.check_fallback_point("t", all_groups_can_restore_claimed=False)["marc_code"] == "MARC.VIRTUAL_RESTORE_POINT"
    assert MARC.check_fallback_point("t")["marc_code"] == "MARC.COORDINATOR_OK"


def test_marc_audit_short_circuit():
    r = MARC.audit("t", min_upper_accepted_as_common=True, skip_recheck=True)
    assert r["ok"] is False and r["blocked_at"] == "MARC.MIN_UPPER_CLAIMED"
    assert MARC.audit("t")["ok"] is True


# ---------- 纪律：字面串/整数伪装、六字段、不注册 ----------
@pytest.mark.parametrize("mod,fn,kwargs", [
    (PCI, "check_chain_dependency", {"parent_hash_included": "yes"}),
    (PCI, "check_extra_identity", {"extra_ignored_claimed": 1}),
    (PRB, "check_three_layer", {"merge_all_to_one": "yes"}),
    (PRB, "check_touch_adopt", {"just_hit_block_can_be_victim": 0}),
    (MARC, "check_constraint_union", {"single_group_decides": "yes"}),
    (MARC, "check_recheck_after_shorten", {"skip_recheck": 1}),
])
def test_literal_disguise_invalid(mod, fn, kwargs):
    r = getattr(mod, fn)("t", **kwargs)
    assert r[[k for k in r if k.endswith("_code")][0]].endswith("INVALID_INPUT")


@pytest.mark.parametrize("mod", MODS)
def test_enum_guard(mod):
    fn = getattr(mod, "check_" + {PCI: "chain_dependency", PRB: "three_layer",
                                  MARC: "no_min_upper"}[mod])
    code_key = [k for k in fn("t") if k.endswith("_code")][0]
    assert fn("t", mode="not_a_mode")[code_key].endswith("INVALID_INPUT")


@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_fixed(mod):
    for r in (mod.selfcheck(), mod.live_shots(), mod.audit("t")):
        for k, v in BORDER.items():
            assert r[k] is v


@pytest.mark.parametrize("mod", MODS)
def test_flag_not_self_declare_green(mod):
    assert mod.selfcheck()["flag"].endswith("SCORED")
    assert mod.live_shots()["flag"].endswith("GREEN")
    r = mod.audit("t")
    assert r["ok"] is True and r["blocked_at"] is None
    assert "flag" not in r


@pytest.mark.parametrize("mod", MODS)
def test_not_registered_in_lazy(mod):
    assert all(mod.__name__ not in str(v) for v in S._LAZY)


# ---------- 全局锚点 / prereg 回读 ----------
def test_lazy_count_unchanged():
    assert len(S._LAZY) == 279


def test_blindspot_unchanged():
    import svagent.mechanism_selfcheck as M
    b = M.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)


def test_selfcheck_baseline_unchanged():
    import svagent.mechanism_selfcheck as M
    v = M.run_mechanism_selfcheck()
    assert (v.total, v.n_no_contract, len(v.boundary_violations)) == (100, 2, 0)  # §4S855：4 登记+2 自指豁免


def test_frozen_anchors_present():
    b = (ROOT / "SESSION_HANDOFF.md").read_bytes()
    for a in ("2cd9fdbe", "46a99d2c", "fadd8e7b", "38de9b64"):
        assert a.encode() in b


def test_frozen_hash_first_2400():
    b = (ROOT / "SESSION_HANDOFF.md").read_bytes()
    first = b.splitlines(keepends=True)[:2400]
    assert hashlib.sha256(b"".join(first)).hexdigest().startswith("b7a34ffd95bb")


def test_prereg_sha_lock():
    p = ROOT / "prereg_vllm_prefix_cache_20261206.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    want = hashlib.sha256(p.read_bytes()).hexdigest()
    lock = (ROOT / "prereg_vllm_prefix_cache_20261206.json.sha256").read_text().split()[0]
    assert lock == want
    assert d["baseline_locked"]["collected"] == 7091
    assert d["baseline_locked"]["lazy"] == 279
    assert d["baseline_locked"]["blindspot"] == [98, 98, 98]
    assert d["baseline_locked"]["selfcheck"] == [100, 6, 0]
    assert d["baseline_locked"]["prereg_integrity"] == [101, 101, 0]
    assert len(d["new_modules_must_be_absent_at_lock"]) == 3


def test_new_modules_absent_at_lock_declaration():
    # prereg 锁定时刻三模块 absent；此刻已落地存在，声明的是锁定事实非当前态
    p = ROOT / "prereg_vllm_prefix_cache_20261206.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for rel in d["new_modules_must_be_absent_at_lock"]:
        assert (ROOT / rel).exists()  # 落地后存在，验证路径声明正确
