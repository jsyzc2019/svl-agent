# -*- coding: utf-8 -*-
"""VH-6 — vHarness / veriDSH 异步安全结构纪律候选探针（arXiv:2612.20556v1 + github.com/vharness/veriDSH，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手取证：arXiv:2612.20556v1《vHarness: Formally Verifying AI Agent Harnesses via a Microkernel
Architecture》（Submitted 13 Dec 2026）；47 条逐字锚点（论文 33 条 + 仓库 14 条）
落 audit_arxiv_veridsh_20261225/anchors.json（SHA8 16d2f0cb，逐字节回验）；
分析前锁 prereg.json（SHA8 2257f6c8…）。

与既有 CAE4 / CAE4-R / KDA-6 的区别：CAE4 校验声明级六维评估，CAE4-R 校验单次运行
记录级证据与调用基数追踪，KDA-6 校验任务契约/裁判隔离/工作流/集成/技能卫生；本模块
形式化 vHarness 原文特有的**异步安全三性质 G1–G3、微内核窄接口、三层验证链与
『二进制校验一致性 ≠ 证明复现』证据边界纪律**（R0–R6），不吸收任何外部数值阈值、
技术栈实现或形式化验证声明。

仓库公开性事实（R06）：内核与适配器源码私有，公开分发仅能校验固化 Wasm 摘要，
不能复现 Verus 证明；因此本探针仅判结构自洽，绝不把摘要一致性升格为证明有效性。

纪律：纯函数、确定性、无网络/IO/spawn 字面；受控枚举 + 真 bool；R0–R6 短路首红、
不事后加权；六字段固定；flag VH.ASYNC_SAFETY_STRUCTURE_ONLY 不自封 GREEN/L3/L5；
不注册 _LAZY、无 live_regression；不背书真实系统安全、隔离或性能；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_OK = "VH.ASYNC_SAFETY_STRUCTURE_ONLY"
_INVALID = "VH.INVALID_INPUT"
_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
_TOP_KEYS = frozenset({"claim", "kernel_boundary", "context_pairing", "action_mediation",
                       "extension_lifecycle", "proof_chain", "evidence_boundary"})
_KB_KEYS = frozenset({"private_kernel_state", "descriptor_generation_checked",
                      "run_to_completion", "request_action_actions", "four_choke_points",
                      "control_effect_separated", "host_shim_interposed"})
_CP_KEYS = frozenset({"append_only_committed", "call_result_unique_pairing",
                      "cancellation_tombstone", "steering_batch_gated", "epoch_monotonic",
                      "framed_checksummed_journal", "idempotent_prefix_recovery",
                      "rejected_callback_no_mutation"})
_AM_KEYS = frozenset({"single_use_cap", "epoch_bound", "approved_bytes_bound",
                      "schema_path_hook_checks", "synchronous_handoff_no_yield",
                      "receipt_seal_once", "quota_conserved", "child_revocation_transitive",
                      "exact_span_edit"})
_EL_KEYS = frozenset({"acyclic_dependency_graph", "hook_snapshot_pinned",
                      "shadow_staged_reload", "exclusive_lease_unique_owner",
                      "cleanup_reverse_order", "disposal_seal_before_reuse",
                      "timeout_quarantine", "drained_before_reenable"})
_PROOF_KEYS = frozenset({"layers", "no_wildcard_catchall", "bidirectional_postconditions",
                         "fail_closed_error_propagation", "trace_induction_delayed_callbacks",
                         "compositional_host_rules"})
_LAYERS = ("interrupt_safe_causal_refinement", "trace_induction",
           "compositional_host_verification")
_EB_KEYS = frozenset({"proof_reproducible_or_explicitly_unverified", "binary_digest_not_proof",
                      "tcb_explicit", "assumptions_explicit",
                      "external_numbers_not_gate_thresholds", "no_capability_or_L3_claim"})


@dataclass(frozen=True)
class VhDisciplineVerdict:
    claim: str
    verdict: str
    code: str
    dim: str
    msg: str


def _v(claim, verdict, code, dim, msg):
    return VhDisciplineVerdict(str(claim), verdict, code, dim, msg)


def _nonempty_str(x):
    return type(x) is str and bool(x.strip())


def _bool_keys(d, keys):
    return isinstance(d, dict) and set(d) == keys and all(type(v) is bool for v in d.values())


def _kernel_boundary_check(kb):
    """R1：私有内核态 + 代际描述符 + 同步 request–action + 四个 I/O 瓶颈点。"""
    if not _bool_keys(kb, _KB_KEYS):
        return "VH.KB.UNCONTROLLED_KEYS", "kernel_boundary 须为全布尔受控键集合"
    if not (kb["private_kernel_state"] and kb["descriptor_generation_checked"]):
        return "VH.KB.SHARED_CONTROL_STATE", "控制态须隔离于私有内核态并经受控代际描述符引用"
    if not (kb["run_to_completion"] and kb["request_action_actions"]):
        return "VH.KB.REENTRANT_YIELD", "内核调用须 run-to-completion，外部 I/O 以显式 action 返回"
    if not (kb["four_choke_points"] and kb["host_shim_interposed"]):
        return "VH.KB.MEDIATION_BYPASSED", "宿主须在四个外部瓶颈点介入，不得绕过仲裁"
    if not kb["control_effect_separated"]:
        return "VH.KB.CONTROL_EFFECT_ENTANGLED", "控制面与异步效应面须分离"
    return None, None


def _context_pairing_check(cp):
    """R2：G1 因果提示完整性（配对、墓碑、批次门控、纪元、成帧日志、幂等恢复）。"""
    if not _bool_keys(cp, _CP_KEYS):
        return "VH.G1.UNCONTROLLED_KEYS", "context_pairing 须为全布尔受控键集合"
    if not (cp["append_only_committed"] and cp["call_result_unique_pairing"]):
        return "VH.G1.ORPHAN_SETTLEMENT", "已提交历史须 append-only 且调用/结果唯一配对"
    if not (cp["cancellation_tombstone"] and cp["steering_batch_gated"]):
        return "VH.G1.UNCLOSED_BATCH", "取消须写墓碑，转向消息须等批次关闭后提交"
    if not (cp["epoch_monotonic"] and cp["rejected_callback_no_mutation"]):
        return "VH.G1.STALE_CALLBACK", "纪元须单调且被拒的迟到回调不得改写提示历史"
    if not (cp["framed_checksummed_journal"] and cp["idempotent_prefix_recovery"]):
        return "VH.G1.JOURNAL_UNFRAMED", "日志须长度+校验和成帧并支持幂等前缀恢复"
    return None, None


def _action_mediation_check(am):
    """R3：G2 单次能力、纪元与参数字节绑定、同步交接、收据一次消费、配额与子任务传递撤销。"""
    if not _bool_keys(am, _AM_KEYS):
        return "VH.G2.UNCONTROLLED_KEYS", "action_mediation 须为全布尔受控键集合"
    if not (am["single_use_cap"] and am["receipt_seal_once"]):
        return "VH.G2.CAP_REPLAY", "授权能力与宿主收据均须单次消费，不可重放"
    if not (am["epoch_bound"] and am["approved_bytes_bound"]):
        return "VH.G2.UNBOUND_AUTHORITY", "能力须绑定存活纪元与已批准参数字节"
    if not (am["schema_path_hook_checks"] and am["exact_span_edit"]):
        return "VH.G2.MEDIATION_SKIPPED", "须经 schema/路径/hook 检查且文件编辑限于精确字节跨度"
    if not am["synchronous_handoff_no_yield"]:
        return "VH.G2.ASYNC_HANDOFF_WINDOW", "赎回能力与启动外部执行之间不得存在 yield 窗口"
    if not (am["quota_conserved"] and am["child_revocation_transitive"]):
        return "VH.G2.QUOTA_OR_CHILD_UNREVOKED", "配额须守恒且父任务取消须传递撤销子任务能力"
    return None, None


def _extension_lifecycle_check(el):
    """R4：G3 无环依赖、hook 快照、影子热更、租约唯一、逆序清理、超时隔离与排空后重启。"""
    if not _bool_keys(el, _EL_KEYS):
        return "VH.G3.UNCONTROLLED_KEYS", "extension_lifecycle 须为全布尔受控键集合"
    if not (el["acyclic_dependency_graph"] and el["hook_snapshot_pinned"]):
        return "VH.G3.GRAPH_OR_SNAPSHOT_RACE", "依赖图须无环且活跃轮次固定不可变 hook 快照"
    if not (el["shadow_staged_reload"] and el["disposal_seal_before_reuse"]):
        return "VH.G3.UNSTAGED_RELOAD", "热更须在影子表预备并持处置封印后才可切换"
    if not (el["exclusive_lease_unique_owner"] and el["cleanup_reverse_order"]):
        return "VH.G3.LEASE_OR_CLEANUP_RACE", "独占租约须唯一属主且清理按逆注册序完成"
    if not (el["timeout_quarantine"] and el["drained_before_reenable"]):
        return "VH.G3.UNDRAINED_REUSE", "超时清理须隔离资源且前代完全排空后才可重新启用"
    return None, None


def _proof_chain_check(pc):
    """R5：三层验证链、无 wildcard catch-all、双向后置条件、轨迹归纳、组合宿主与 fail-closed。"""
    if not isinstance(pc, dict) or set(pc) != _PROOF_KEYS or any(
            type(pc[k]) is not bool for k in _PROOF_KEYS if k != "layers"):
        return "VH.PROOF.UNCONTROLLED_KEYS", "proof_chain 须为受控键集合且布尔项为真 bool"
    lay = pc["layers"]
    if not isinstance(lay, (list, tuple)) or tuple(lay) != _LAYERS:
        return "VH.PROOF.LAYER_ORDER", "三层验证链顺序须为单步因果精化→轨迹归纳→组合宿主验证"
    if not pc["no_wildcard_catchall"]:
        return "VH.PROOF.WILDCARD_CATCHALL", "抽象规格不得含 wildcard 兜底分支静默丢状态"
    if not pc["bidirectional_postconditions"]:
        return "VH.PROOF.VACUOUS_POSTCONDITION", "后置条件须双向以防平凡拒绝掩盖前进性"
    if not pc["trace_induction_delayed_callbacks"]:
        return "VH.PROOF.TRACE_INDUCTION_MISSING", "须以轨迹归纳证明任意延迟回调永久失效"
    if not pc["compositional_host_rules"]:
        return "VH.PROOF.HOST_COMPOSITION_MISSING", "须以组合式宿主规则覆盖物理效应面"
    if not pc["fail_closed_error_propagation"]:
        return "VH.PROOF.FAIL_OPEN", "非零错误码须 fail-closed 传播，不得静默继续"
    return None, None


def _evidence_boundary_check(eb):
    """R6：校验一致性不等于证明复现；TCB/假设外显；外部数值不吸收为门禁阈值。"""
    if not _bool_keys(eb, _EB_KEYS):
        return "VH.EB.UNCONTROLLED_KEYS", "evidence_boundary 须为全布尔受控键集合"
    if not eb["binary_digest_not_proof"]:
        return "VH.EB.DIGEST_AS_PROOF", "二进制摘要一致性不得升格为形式化证明有效性"
    if not eb["proof_reproducible_or_explicitly_unverified"]:
        return "VH.EB.UNREPRODUCIBLE_CLAIM", "证明不可复现时须显式标注未复现，不得背书"
    if not (eb["tcb_explicit"] and eb["assumptions_explicit"]):
        return "VH.EB.TCB_OPAQUE", "TCB 与假设须显式列出"
    if not eb["external_numbers_not_gate_thresholds"]:
        return "VH.EB.EXTERNAL_NUMBER_LEAK", "外部评测数值不得吸收为门禁阈值"
    if not eb["no_capability_or_L3_claim"]:
        return "VH.EB.OVERCLAIM", "结构自洽不得自封能力证据、L3/L5 或终局判定"
    return None, None


_DIMS = (
    ("kernel_boundary", _kernel_boundary_check, "KB"),
    ("context_pairing", _context_pairing_check, "G1"),
    ("action_mediation", _action_mediation_check, "G2"),
    ("extension_lifecycle", _extension_lifecycle_check, "G3"),
    ("proof_chain", _proof_chain_check, "PROOF"),
    ("evidence_boundary", _evidence_boundary_check, "EB"),
)


def check_vharness_async_safety(record):
    """R0–R6 短路首红；六字段固定，flag 不自封 GREEN/L3/L5。"""
    if not isinstance(record, dict) or set(record) != _TOP_KEYS:
        return _v(record.get("claim") if isinstance(record, dict) else record,
                  "flag", _INVALID, "INPUT", "记录须为七键受控字典")
    claim = record["claim"]
    if not _nonempty_str(claim):
        return _v(claim, "flag", _INVALID, "INPUT", "claim 须为非空字符串")
    for name, fn, prefix in _DIMS:
        code, msg = fn(record[name])
        if code is not None:
            return _v(claim, "flag", code, prefix, msg)
    return _v(claim, "flag", _OK, "ALL", "vHarness 异步安全结构自洽；非形式化证明/能力/安全证据")


def _good():
    return dict(
        claim="live:vharness_structure_good",
        kernel_boundary={k: True for k in _KB_KEYS},
        context_pairing={k: True for k in _CP_KEYS},
        action_mediation={k: True for k in _AM_KEYS},
        extension_lifecycle={k: True for k in _EL_KEYS},
        proof_chain={"layers": list(_LAYERS), "no_wildcard_catchall": True,
                     "bidirectional_postconditions": True,
                     "fail_closed_error_propagation": True,
                     "trace_induction_delayed_callbacks": True,
                     "compositional_host_rules": True},
        evidence_boundary={k: True for k in _EB_KEYS},
    )


def live_checks():
    """每维 1 ok + 失败码、输入伪装、短路首红、六字段恒定与外部数值阈值零吸收。"""
    good = _good()
    results = {}

    def bad(**kw):
        return check_vharness_async_safety({**good, **kw})

    results["r0_ok"] = bad().code == _OK
    results["r1_ok"] = bad().code == _OK
    results["r1_shared_control_state"] = bad(
        kernel_boundary={**good["kernel_boundary"], "private_kernel_state": False}
    ).code == "VH.KB.SHARED_CONTROL_STATE"
    results["r1_reentrant_yield"] = bad(
        kernel_boundary={**good["kernel_boundary"], "run_to_completion": False}
    ).code == "VH.KB.REENTRANT_YIELD"
    results["r1_mediation_bypassed"] = bad(
        kernel_boundary={**good["kernel_boundary"], "four_choke_points": False}
    ).code == "VH.KB.MEDIATION_BYPASSED"
    results["r1_control_effect_entangled"] = bad(
        kernel_boundary={**good["kernel_boundary"], "control_effect_separated": False}
    ).code == "VH.KB.CONTROL_EFFECT_ENTANGLED"

    results["r2_ok"] = bad().code == _OK
    results["r2_orphan_settlement"] = bad(
        context_pairing={**good["context_pairing"], "call_result_unique_pairing": False}
    ).code == "VH.G1.ORPHAN_SETTLEMENT"
    results["r2_unclosed_batch"] = bad(
        context_pairing={**good["context_pairing"], "steering_batch_gated": False}
    ).code == "VH.G1.UNCLOSED_BATCH"
    results["r2_stale_callback"] = bad(
        context_pairing={**good["context_pairing"], "epoch_monotonic": False}
    ).code == "VH.G1.STALE_CALLBACK"
    results["r2_journal_unframed"] = bad(
        context_pairing={**good["context_pairing"], "framed_checksummed_journal": False}
    ).code == "VH.G1.JOURNAL_UNFRAMED"

    results["r3_ok"] = bad().code == _OK
    results["r3_cap_replay"] = bad(
        action_mediation={**good["action_mediation"], "single_use_cap": False}
    ).code == "VH.G2.CAP_REPLAY"
    results["r3_unbound_authority"] = bad(
        action_mediation={**good["action_mediation"], "approved_bytes_bound": False}
    ).code == "VH.G2.UNBOUND_AUTHORITY"
    results["r3_mediation_skipped"] = bad(
        action_mediation={**good["action_mediation"], "exact_span_edit": False}
    ).code == "VH.G2.MEDIATION_SKIPPED"
    results["r3_async_handoff_window"] = bad(
        action_mediation={**good["action_mediation"], "synchronous_handoff_no_yield": False}
    ).code == "VH.G2.ASYNC_HANDOFF_WINDOW"
    results["r3_quota_or_child_unrevoked"] = bad(
        action_mediation={**good["action_mediation"], "child_revocation_transitive": False}
    ).code == "VH.G2.QUOTA_OR_CHILD_UNREVOKED"

    results["r4_ok"] = bad().code == _OK
    results["r4_graph_or_snapshot_race"] = bad(
        extension_lifecycle={**good["extension_lifecycle"], "acyclic_dependency_graph": False}
    ).code == "VH.G3.GRAPH_OR_SNAPSHOT_RACE"
    results["r4_unstaged_reload"] = bad(
        extension_lifecycle={**good["extension_lifecycle"], "shadow_staged_reload": False}
    ).code == "VH.G3.UNSTAGED_RELOAD"
    results["r4_lease_or_cleanup_race"] = bad(
        extension_lifecycle={**good["extension_lifecycle"], "cleanup_reverse_order": False}
    ).code == "VH.G3.LEASE_OR_CLEANUP_RACE"
    results["r4_undrained_reuse"] = bad(
        extension_lifecycle={**good["extension_lifecycle"], "drained_before_reenable": False}
    ).code == "VH.G3.UNDRAINED_REUSE"

    results["r5_ok"] = bad().code == _OK
    results["r5_layer_order"] = bad(
        proof_chain={**good["proof_chain"], "layers": list(reversed(_LAYERS))}
    ).code == "VH.PROOF.LAYER_ORDER"
    results["r5_wildcard_catchall"] = bad(
        proof_chain={**good["proof_chain"], "no_wildcard_catchall": False}
    ).code == "VH.PROOF.WILDCARD_CATCHALL"
    results["r5_vacuous_postcondition"] = bad(
        proof_chain={**good["proof_chain"], "bidirectional_postconditions": False}
    ).code == "VH.PROOF.VACUOUS_POSTCONDITION"
    results["r5_trace_induction_missing"] = bad(
        proof_chain={**good["proof_chain"], "trace_induction_delayed_callbacks": False}
    ).code == "VH.PROOF.TRACE_INDUCTION_MISSING"
    results["r5_host_composition_missing"] = bad(
        proof_chain={**good["proof_chain"], "compositional_host_rules": False}
    ).code == "VH.PROOF.HOST_COMPOSITION_MISSING"
    results["r5_fail_open"] = bad(
        proof_chain={**good["proof_chain"], "fail_closed_error_propagation": False}
    ).code == "VH.PROOF.FAIL_OPEN"

    results["r6_ok"] = bad().code == _OK
    results["r6_digest_as_proof"] = bad(
        evidence_boundary={**good["evidence_boundary"], "binary_digest_not_proof": False}
    ).code == "VH.EB.DIGEST_AS_PROOF"
    results["r6_unreproducible_claim"] = bad(
        evidence_boundary={**good["evidence_boundary"],
                           "proof_reproducible_or_explicitly_unverified": False}
    ).code == "VH.EB.UNREPRODUCIBLE_CLAIM"
    results["r6_tcb_opaque"] = bad(
        evidence_boundary={**good["evidence_boundary"], "tcb_explicit": False}
    ).code == "VH.EB.TCB_OPAQUE"
    results["r6_external_number_leak"] = bad(
        evidence_boundary={**good["evidence_boundary"],
                           "external_numbers_not_gate_thresholds": False}
    ).code == "VH.EB.EXTERNAL_NUMBER_LEAK"
    results["r6_overclaim"] = bad(
        evidence_boundary={**good["evidence_boundary"], "no_capability_or_L3_claim": False}
    ).code == "VH.EB.OVERCLAIM"

    results["disguise_claim"] = bad(claim=123).code == _INVALID
    results["disguise_top_level"] = check_vharness_async_safety(
        {**good, "run_id": "r1"}).code == _INVALID
    results["disguise_bool_as_int"] = bad(
        kernel_boundary={**good["kernel_boundary"], "private_kernel_state": 1}
    ).code == "VH.KB.UNCONTROLLED_KEYS"
    results["six_fields"] = _SIX == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    results["short_circuit_first_red"] = (
        bad(kernel_boundary={**good["kernel_boundary"], "private_kernel_state": False},
            evidence_boundary={**good["evidence_boundary"], "binary_digest_not_proof": False}).code
        == "VH.KB.SHARED_CONTROL_STATE")
    results["no_external_numeric_thresholds"] = (
        "17719" not in __doc__ and "52.0%" not in __doc__ and "14320" not in __doc__
        and "240571" not in __doc__ and "1.09" not in __doc__ and "4096" not in __doc__)
    return {"n": len(results), "all_passed": all(results.values()), "checks": results,
            "good_record": good, "六字段": _SIX}


def selfcheck():
    return live_checks()


if __name__ == "__main__":
    s = live_checks()
    print("VH6_SELFCHECK", s["n"], "ALL_PASS" if s["all_passed"] else "FAIL",
          [k for k, v in s["checks"].items() if not v])
