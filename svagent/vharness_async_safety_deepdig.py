# -*- coding: utf-8 -*-
"""VH-7 — vHarness / veriDSH 二轮深挖候选探针：封闭分发、物理效应守卫、反例回归与证明诚实性（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手取证：arXiv:2612.20556v1 PDF（SHA `3f8d6a2b…`）+ 公开仓库 `veriDSH` 分支
commit `ddbd1481…` 的 7 份新增一手文件（runtime.mjs、Wasm 二进制、
verified-publish.spec.ts、spill.spec.ts、veridsh-ci.yml、tool-history.ts、
generation.ts）；46 条逐字锚点落 audit_arxiv_veridsh_deepdig_20261225/anchors.json
（SHA8 15aae871，逐字节回验）；分析前锁 prereg.json（SHA8 ff9b0dd6…）。

与 VH-6 正交：VH-6 形式化 G1–G3 概念级结构、三层验证链与抽象证据边界；本模块
形式化**封闭分发与窄 ABI、物理效应守卫 D1–D3、反例回归与会话级文件身份授权、
以及『不得为通过检查而弱化后置条件』的证明诚实性**（R0–R5），不吸收任何外部
数值阈值、特定技术栈或形式化验证声明。

独立复核事实：公开 Wasm 二进制摘要与 runtime.json / wasm-manifest.json / CI 记录
逐字节一致；但内核与适配器源码私有，Verus 证明不可复现，摘要一致性不等于证明有效性。

纪律：纯函数、确定性、无网络/IO/spawn 字面；受控枚举 + 真 bool；R0–R5 短路首红、
不事后加权；六字段固定；flag VH7.PHYSICAL_AND_PROOF_HONESTY_STRUCTURE_ONLY 不自封
GREEN/L3/L5；不注册 _LAZY、无 live_regression；不背书真实系统安全或性能；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_OK = "VH7.PHYSICAL_AND_PROOF_HONESTY_STRUCTURE_ONLY"
_INVALID = "VH7.INVALID_INPUT"
_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
_TOP_KEYS = frozenset({"claim", "distribution", "physical_guards",
                       "counterexample_regression", "proof_honesty", "evidence_scope"})
_DIST_KEYS = frozenset({"inventory_sha_pinned", "path_whitelist_and_regex",
                        "per_file_sha256_checked", "no_source_maps_or_sources_content",
                        "no_unexpected_sdk_checkout", "wasm_zero_imports",
                        "scalar_abi_four_functions", "format_endpoint_bytes_digest_checked"})
_PHYS_KEYS = frozenset({"d1_disposer_timeout_quarantine",
                        "d2_length_checksum_framed_journal",
                        "d2_longest_intact_prefix_recovery",
                        "d2_torn_tail_vs_interior_corruption",
                        "d3_same_dir_staged_temp", "d3_fdatasync_before_publish",
                        "d3_inode_and_sha256_basis_compare",
                        "d3_atomic_rename_and_parent_sync", "commit_gated_flush"})
_REG_KEYS = frozenset({"stale_basis_replace_blocked", "stale_basis_modify_blocked",
                       "wrong_digest_blocked", "target_not_clobbered", "no_temp_residue",
                       "spill_issuing_session_only", "spill_file_identity_bound",
                       "spill_write_denied", "spill_sibling_path_denied",
                       "spill_symlink_rechecked"})
_PROOF_KEYS = frozenset({"no_postcondition_weakening_to_pass",
                         "bidirectional_postconditions", "no_wildcard_catchall",
                         "causal_result_binding", "idempotent_recovery_equation",
                         "liveness_counterexamples_3_4_steps",
                         "five_quota_dimensions_conserved",
                         "no_admitted_axioms_claim_without_reproducible_proof",
                         "line_by_line_human_review"})
_EB_KEYS = frozenset({"binary_digest_not_proof", "external_numbers_not_gate_thresholds",
                      "no_capability_or_L3_claim", "tcb_explicit",
                      "no_frozen_baseline_change"})


@dataclass(frozen=True)
class Vh7DisciplineVerdict:
    claim: str
    verdict: str
    code: str
    dim: str
    msg: str


def _v(claim, verdict, code, dim, msg):
    return Vh7DisciplineVerdict(str(claim), verdict, code, dim, msg)


def _nonempty_str(x):
    return type(x) is str and bool(x.strip())


def _bool_keys(d, keys):
    return isinstance(d, dict) and set(d) == keys and all(type(v) is bool for v in d.values())


def _distribution_check(d):
    """R1：清单 SHA 锁定、路径白名单、逐文件摘要、禁 source map、窄 ABI 与零 imports。"""
    if not _bool_keys(d, _DIST_KEYS):
        return "VH7.DIST.UNCONTROLLED_KEYS", "distribution 须为全布尔受控键集合"
    if not (d["inventory_sha_pinned"] and d["path_whitelist_and_regex"]
            and d["per_file_sha256_checked"]):
        return "VH7.DIST.INVENTORY_UNPINNED", "分发清单须 SHA 锁定并逐文件校验且限制路径白名单"
    if not (d["no_source_maps_or_sources_content"] and d["no_unexpected_sdk_checkout"]):
        return "VH7.DIST.SOURCEMAP_LEAK", "不得嵌入 source map/sourcesContent 或携带意外 SDK 检出"
    if not d["wasm_zero_imports"]:
        return "VH7.DIST.WASM_IMPORTS", "内核模块不得含外部 Wasm imports"
    if not d["scalar_abi_four_functions"]:
        return "VH7.DIST.ABI_MISSING", "标量 ABI 四项函数须齐备"
    if not d["format_endpoint_bytes_digest_checked"]:
        return "VH7.DIST.DIGEST_MISMATCH", "格式/端点/字节长度/摘要须逐项一致"
    return None, None


def _physical_guards_check(p):
    """R2：D1 超时隔离、D2 成帧日志与前缀恢复、D3 同目录暂存+摘要复核+原子发布。"""
    if not _bool_keys(p, _PHYS_KEYS):
        return "VH7.PHYS.UNCONTROLLED_KEYS", "physical_guards 须为全布尔受控键集合"
    if not p["d1_disposer_timeout_quarantine"]:
        return "VH7.PHYS.D1_NO_QUARANTINE", "处置器超时须隔离资源而非静默放行"
    if not (p["d2_length_checksum_framed_journal"] and p["d2_longest_intact_prefix_recovery"]):
        return "VH7.PHYS.D2_UNFRAMED", "日志须长度+校验和成帧并支持最长完整前缀恢复"
    if not p["d2_torn_tail_vs_interior_corruption"]:
        return "VH7.PHYS.D2_INTERIOR_CORRUPTION", "恢复须区分残尾截断与日志内部损坏"
    if not (p["d3_same_dir_staged_temp"] and p["d3_fdatasync_before_publish"]
            and p["d3_inode_and_sha256_basis_compare"]):
        return "VH7.PHYS.D3_NO_BASIS_CHECK", "编辑须同目录私有暂存、fdatasync 并复核 (inode, SHA-256) 基线后再发布"
    if not p["d3_atomic_rename_and_parent_sync"]:
        return "VH7.PHYS.D3_NO_ATOMIC_RENAME", "发布须原子 rename 并同步父目录"
    if not p["commit_gated_flush"]:
        return "VH7.PHYS.NON_COMMIT_GATED_SYNC", "刷盘须门控于不可逆提交点而非逐块同步"
    return None, None


def _counterexample_regression_check(r):
    """R3：三类陈旧基线反例、无覆盖/无残留、会话级文件身份读授权与符号链接复核。"""
    if not _bool_keys(r, _REG_KEYS):
        return "VH7.REG.UNCONTROLLED_KEYS", "counterexample_regression 须为全布尔受控键集合"
    if not (r["stale_basis_replace_blocked"] and r["stale_basis_modify_blocked"]
            and r["wrong_digest_blocked"]):
        return "VH7.REG.STALE_BASIS_NOT_BLOCKED", "替换/修改/错误摘要三类陈旧基线反例均须被拒"
    if not r["target_not_clobbered"] or not r["no_temp_residue"]:
        return ("VH7.REG.TARGET_CLOBBERED" if not r["target_not_clobbered"]
                else "VH7.REG.TEMP_RESIDUE"), "拒绝后目标文件不得被覆盖且不得残留临时文件"
    if not (r["spill_issuing_session_only"] and r["spill_file_identity_bound"]
            and r["spill_write_denied"] and r["spill_sibling_path_denied"]):
        return "VH7.REG.SPILL_SCOPE_ESCAPE", "私有 spill 仅限发起会话对该文件身份只读，写与兄弟路径均拒绝"
    if not r["spill_symlink_rechecked"]:
        return "VH7.REG.SYMLINK_RECHECK_MISSING", "路径解析须复核符号链接目标，防止替换绕过"
    return None, None


def _proof_honesty_check(h):
    """R4：禁止为过检查弱化后置条件、无 wildcard、因果绑定、幂等恢复、活跃性反例与人工逐行评审。"""
    if not _bool_keys(h, _PROOF_KEYS):
        return "VH7.PROOF.UNCONTROLLED_KEYS", "proof_honesty 须为全布尔受控键集合"
    if not (h["no_postcondition_weakening_to_pass"] and h["bidirectional_postconditions"]):
        return "VH7.PROOF.WEAKENED_POSTCONDITION", "不得为通过检查弱化后置条件，且须双向保证前进性"
    if not h["no_wildcard_catchall"]:
        return "VH7.PROOF.WILDCARD_CATCHALL", "抽象规格不得含 wildcard 兜底分支静默丢状态"
    if not (h["causal_result_binding"] and h["idempotent_recovery_equation"]):
        return ("VH7.PROOF.CAUSAL_BINDING_MISSING" if not h["causal_result_binding"]
                else "VH7.PROOF.IDEMPOTENT_RECOVERY_MISSING"), "须有因果结果绑定与幂等日志恢复等式"
    if not (h["liveness_counterexamples_3_4_steps"] and h["five_quota_dimensions_conserved"]):
        return "VH7.PROOF.VACUOUS_WEDGE", "须有活跃性反例防空洞卡死并守恒五维配额"
    if not h["no_admitted_axioms_claim_without_reproducible_proof"]:
        return "VH7.PROOF.UNREPRODUCIBLE_AXIOM_CLAIM", "证明不可复现时不得宣称无公理或完整验证"
    if not h["line_by_line_human_review"]:
        return "VH7.PROOF.NO_LINE_BY_LINE_REVIEW", "AI 辅助证明须逐行人工复核并承担全部责任"
    return None, None


def _evidence_scope_check(e):
    """R5：摘要一致性不等于证明有效性、外部数值零吸收、不越界、TCB 外显、冻结面不动。"""
    if not _bool_keys(e, _EB_KEYS):
        return "VH7.EB.UNCONTROLLED_KEYS", "evidence_scope 须为全布尔受控键集合"
    if not e["binary_digest_not_proof"]:
        return "VH7.EB.DIGEST_AS_PROOF", "二进制摘要一致性不得升格为形式化证明有效性"
    if not e["external_numbers_not_gate_thresholds"]:
        return "VH7.EB.EXTERNAL_NUMBER_LEAK", "外部评测数值不得吸收为门禁阈值"
    if not e["no_capability_or_L3_claim"]:
        return "VH7.EB.OVERCLAIM", "结构自洽不得自封能力证据、L3/L5 或终局判定"
    if not e["tcb_explicit"]:
        return "VH7.EB.TCB_OPAQUE", "TCB 与假设须显式列出"
    if not e["no_frozen_baseline_change"]:
        return "VH7.EB.FROZEN_BASELINE_TOUCHED", "候选探针不得改动冻结基线"
    return None, None


_DIMS = (
    ("distribution", _distribution_check, "DIST"),
    ("physical_guards", _physical_guards_check, "PHYS"),
    ("counterexample_regression", _counterexample_regression_check, "REG"),
    ("proof_honesty", _proof_honesty_check, "PROOF"),
    ("evidence_scope", _evidence_scope_check, "EB"),
)


def check_vharness_deepdig(record):
    """R0–R5 短路首红；六字段固定，flag 不自封 GREEN/L3/L5。"""
    if not isinstance(record, dict) or set(record) != _TOP_KEYS:
        return _v(record.get("claim") if isinstance(record, dict) else record,
                  "flag", _INVALID, "INPUT", "记录须为六键受控字典")
    claim = record["claim"]
    if not _nonempty_str(claim):
        return _v(claim, "flag", _INVALID, "INPUT", "claim 须为非空字符串")
    for name, fn, prefix in _DIMS:
        code, msg = fn(record[name])
        if code is not None:
            return _v(claim, "flag", code, prefix, msg)
    return _v(claim, "flag", _OK, "ALL", "vHarness 深挖结构自洽；非证明/能力/安全证据")


def _good():
    return dict(
        claim="live:vharness_deepdig_good",
        distribution={k: True for k in _DIST_KEYS},
        physical_guards={k: True for k in _PHYS_KEYS},
        counterexample_regression={k: True for k in _REG_KEYS},
        proof_honesty={k: True for k in _PROOF_KEYS},
        evidence_scope={k: True for k in _EB_KEYS},
    )


def live_checks():
    """每维 1 ok + 失败码、输入伪装、短路首红、六字段恒定与外部数值阈值零吸收。"""
    good = _good()
    results = {}

    def bad(**kw):
        return check_vharness_deepdig({**good, **kw})

    results["r0_ok"] = bad().code == _OK
    results["r1_inventory_unpinned"] = bad(
        distribution={**good["distribution"], "inventory_sha_pinned": False}
    ).code == "VH7.DIST.INVENTORY_UNPINNED"
    results["r1_sourcemap_leak"] = bad(
        distribution={**good["distribution"], "no_source_maps_or_sources_content": False}
    ).code == "VH7.DIST.SOURCEMAP_LEAK"
    results["r1_wasm_imports"] = bad(
        distribution={**good["distribution"], "wasm_zero_imports": False}
    ).code == "VH7.DIST.WASM_IMPORTS"
    results["r1_abi_missing"] = bad(
        distribution={**good["distribution"], "scalar_abi_four_functions": False}
    ).code == "VH7.DIST.ABI_MISSING"
    results["r1_digest_mismatch"] = bad(
        distribution={**good["distribution"], "format_endpoint_bytes_digest_checked": False}
    ).code == "VH7.DIST.DIGEST_MISMATCH"

    results["r2_d1_no_quarantine"] = bad(
        physical_guards={**good["physical_guards"], "d1_disposer_timeout_quarantine": False}
    ).code == "VH7.PHYS.D1_NO_QUARANTINE"
    results["r2_d2_unframed"] = bad(
        physical_guards={**good["physical_guards"], "d2_length_checksum_framed_journal": False}
    ).code == "VH7.PHYS.D2_UNFRAMED"
    results["r2_d2_interior_corruption"] = bad(
        physical_guards={**good["physical_guards"], "d2_torn_tail_vs_interior_corruption": False}
    ).code == "VH7.PHYS.D2_INTERIOR_CORRUPTION"
    results["r2_d3_no_basis_check"] = bad(
        physical_guards={**good["physical_guards"], "d3_inode_and_sha256_basis_compare": False}
    ).code == "VH7.PHYS.D3_NO_BASIS_CHECK"
    results["r2_d3_no_atomic_rename"] = bad(
        physical_guards={**good["physical_guards"], "d3_atomic_rename_and_parent_sync": False}
    ).code == "VH7.PHYS.D3_NO_ATOMIC_RENAME"
    results["r2_non_commit_gated_sync"] = bad(
        physical_guards={**good["physical_guards"], "commit_gated_flush": False}
    ).code == "VH7.PHYS.NON_COMMIT_GATED_SYNC"

    results["r3_stale_basis_not_blocked"] = bad(
        counterexample_regression={**good["counterexample_regression"], "wrong_digest_blocked": False}
    ).code == "VH7.REG.STALE_BASIS_NOT_BLOCKED"
    results["r3_target_clobbered"] = bad(
        counterexample_regression={**good["counterexample_regression"], "target_not_clobbered": False}
    ).code == "VH7.REG.TARGET_CLOBBERED"
    results["r3_temp_residue"] = bad(
        counterexample_regression={**good["counterexample_regression"], "no_temp_residue": False}
    ).code == "VH7.REG.TEMP_RESIDUE"
    results["r3_spill_scope_escape"] = bad(
        counterexample_regression={**good["counterexample_regression"], "spill_issuing_session_only": False}
    ).code == "VH7.REG.SPILL_SCOPE_ESCAPE"
    results["r3_symlink_recheck_missing"] = bad(
        counterexample_regression={**good["counterexample_regression"], "spill_symlink_rechecked": False}
    ).code == "VH7.REG.SYMLINK_RECHECK_MISSING"

    results["r4_weakened_postcondition"] = bad(
        proof_honesty={**good["proof_honesty"], "no_postcondition_weakening_to_pass": False}
    ).code == "VH7.PROOF.WEAKENED_POSTCONDITION"
    results["r4_wildcard_catchall"] = bad(
        proof_honesty={**good["proof_honesty"], "no_wildcard_catchall": False}
    ).code == "VH7.PROOF.WILDCARD_CATCHALL"
    results["r4_causal_binding_missing"] = bad(
        proof_honesty={**good["proof_honesty"], "causal_result_binding": False}
    ).code == "VH7.PROOF.CAUSAL_BINDING_MISSING"
    results["r4_idempotent_recovery_missing"] = bad(
        proof_honesty={**good["proof_honesty"], "idempotent_recovery_equation": False}
    ).code == "VH7.PROOF.IDEMPOTENT_RECOVERY_MISSING"
    results["r4_vacuous_wedge"] = bad(
        proof_honesty={**good["proof_honesty"], "liveness_counterexamples_3_4_steps": False}
    ).code == "VH7.PROOF.VACUOUS_WEDGE"
    results["r4_unreproducible_axiom_claim"] = bad(
        proof_honesty={**good["proof_honesty"],
                       "no_admitted_axioms_claim_without_reproducible_proof": False}
    ).code == "VH7.PROOF.UNREPRODUCIBLE_AXIOM_CLAIM"
    results["r4_no_line_by_line_review"] = bad(
        proof_honesty={**good["proof_honesty"], "line_by_line_human_review": False}
    ).code == "VH7.PROOF.NO_LINE_BY_LINE_REVIEW"

    results["r5_digest_as_proof"] = bad(
        evidence_scope={**good["evidence_scope"], "binary_digest_not_proof": False}
    ).code == "VH7.EB.DIGEST_AS_PROOF"
    results["r5_external_number_leak"] = bad(
        evidence_scope={**good["evidence_scope"], "external_numbers_not_gate_thresholds": False}
    ).code == "VH7.EB.EXTERNAL_NUMBER_LEAK"
    results["r5_overclaim"] = bad(
        evidence_scope={**good["evidence_scope"], "no_capability_or_L3_claim": False}
    ).code == "VH7.EB.OVERCLAIM"
    results["r5_tcb_opaque"] = bad(
        evidence_scope={**good["evidence_scope"], "tcb_explicit": False}
    ).code == "VH7.EB.TCB_OPAQUE"
    results["r5_frozen_baseline_touched"] = bad(
        evidence_scope={**good["evidence_scope"], "no_frozen_baseline_change": False}
    ).code == "VH7.EB.FROZEN_BASELINE_TOUCHED"

    results["disguise_claim"] = bad(claim=123).code == _INVALID
    results["disguise_top_level"] = check_vharness_deepdig(
        {**good, "run_id": "r1"}).code == _INVALID
    results["disguise_bool_as_int"] = bad(
        distribution={**good["distribution"], "wasm_zero_imports": 1}
    ).code == "VH7.DIST.UNCONTROLLED_KEYS"
    results["six_fields"] = _SIX == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    results["short_circuit_first_red"] = (
        bad(distribution={**good["distribution"], "wasm_zero_imports": False},
            evidence_scope={**good["evidence_scope"], "binary_digest_not_proof": False}).code
        == "VH7.DIST.WASM_IMPORTS")
    results["no_external_numeric_thresholds"] = (
        "240571" not in __doc__ and "17719" not in __doc__ and "14320" not in __doc__
        and "4096" not in __doc__ and "52.0%" not in __doc__ and "1995" not in __doc__)
    return {"n": len(results), "all_passed": all(results.values()), "checks": results,
            "good_record": good, "六字段": _SIX}


def selfcheck():
    return live_checks()


if __name__ == "__main__":
    s = live_checks()
    print("VH7_SELFCHECK", s["n"], "ALL_PASS" if s["all_passed"] else "FAIL",
          [k for k, v in s["checks"].items() if not v])
