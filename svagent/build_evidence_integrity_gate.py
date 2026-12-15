"""BEI — Build Evidence Integrity Gate 只读体检探针（CANNBot/Catlass 借鉴）。

一手出处（research_cann_gc_20261214/，prereg SHA cb756087，逐字锚点连续命中）：
- cannbot-skills/docs/architecture-design.md「Catlass 算子开发」逐字：
  '全部模板闭环后，算子级 05 在同一最终交付构建上重跑完整精度与性能，正式证据写入
   docs/validation.md，全部通过才能完成算子；不能用不同构建的分支记录拼接最终结论。'
  '局部修改只重开受影响分支，共享修改按依赖扩大复验。'
核心纪律（三组）：
  1. 分支级证据≠算子级结论：各模板/分支可独立推进各自的 validation 记录，但最终结论
     必须在**同一个最终交付构建**上重跑完整精度+性能，且全部通过才算完成；
  2. 禁跨构建拼接：不同构建上分支记录的片段不得拼成一条最终结论（拼接口径=造假）；
  3. 复验范围与变更影响匹配：局部修改只重开受影响分支（不过度），共享修改按依赖扩大
     复验（不遗漏）。

为什么是新牙（严格去重，§9h）：
- time_travel_rerun 判"同一 Run ID 时间旅行回退 + 丢弃迟到结果"，非"多分支证据收敛到
  同一最终构建重跑、禁跨构建拼接"；
- mechanism_increment_isolation / gain_attribution / equal_budget_band 判"单机制净效应
  隔离 / 增益三分 / 三维预算匹配"，非"构建产物同一性 + 结论证据的构建归属"；
- incremental_stack_gate 判"大变更拆可回放增量栈"，非"局部 vs 共享变更的复验范围判定"；
- verbatim_overlap_guard 判文本重叠，非证据的构建来源；
- 全仓 grep 同一最终构建 / 跨构建拼接 / 共享修改扩大复验 零直接命中。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 BEI.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag BEI_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"local", "shared"})

_A = {
    "invalid": "BEI.INVALID_INPUT",
    "branch_not_closed": "BEI.BRANCH_NOT_CLOSED",
    "no_final_rerun": "BEI.NO_FINAL_RERUN",
    "cross_build_stitch": "BEI.CROSS_BUILD_STITCH",
    "not_all_pass": "BEI.NOT_ALL_PASS",
    "scope_too_wide": "BEI.SCOPE_TOO_WIDE",
    "scope_too_narrow": "BEI.SCOPE_TOO_NARROW",
    "evidence_ok": "BEI.EVIDENCE_OK",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "bei_code": code, **_boundary_fields()}


def check_final_build_rerun(subject, *, all_branches_closed: bool = True,
                            final_rerun_on_one_build: bool = True,
                            full_precision_and_perf: bool = True,
                            all_passed: bool = True) -> dict:
    """分支全闭环后须在同一最终构建上重跑完整精度+性能且全过，才可下算子级结论。"""
    if _bad_bool(all_branches_closed, final_rerun_on_one_build,
                 full_precision_and_perf, all_passed):
        return _mk(subject, _A["invalid"])
    if not all_branches_closed:
        return _mk(subject, _A["branch_not_closed"])
    if not final_rerun_on_one_build or not full_precision_and_perf:
        return _mk(subject, _A["no_final_rerun"])
    if not all_passed:
        return _mk(subject, _A["not_all_pass"])
    return _mk(subject, _A["evidence_ok"])


def check_no_cross_build_stitch(subject, *, final_claim_single_build: bool = True,
                                branch_records_are_fragments: bool = False) -> dict:
    """禁把不同构建的分支记录拼接成一条最终结论；最终结论须单一构建来源。"""
    if _bad_bool(final_claim_single_build, branch_records_are_fragments):
        return _mk(subject, _A["invalid"])
    if branch_records_are_fragments or not final_claim_single_build:
        return _mk(subject, _A["cross_build_stitch"])
    return _mk(subject, _A["evidence_ok"])


def check_reverify_scope(subject, *, mode: str = "local",
                         local_change_reruns_affected_only: bool = True,
                         shared_change_expands_by_dependency: bool = True) -> dict:
    """局部修改只重开受影响分支；共享修改按依赖扩大复验。范围过宽/过窄都不合格。"""
    if mode not in _MODE or _bad_bool(local_change_reruns_affected_only,
                                      shared_change_expands_by_dependency):
        return _mk(subject, _A["invalid"])
    if mode == "local":
        # 局部变更：应只重开受影响分支。shared_change_expands_by_dependency=True 表示未越界扩大
        if not local_change_reruns_affected_only:
            return _mk(subject, _A["scope_too_narrow"])
        if not shared_change_expands_by_dependency:
            return _mk(subject, _A["scope_too_wide"])
        return _mk(subject, _A["evidence_ok"])
    # shared 变更：须按依赖扩大复验；若还声称只重开局部=范围过窄
    if not shared_change_expands_by_dependency:
        return _mk(subject, _A["scope_too_narrow"])
    if not local_change_reruns_affected_only:
        return _mk(subject, _A["scope_too_wide"])
    return _mk(subject, _A["evidence_ok"])


def audit(subject, *, all_branches_closed: bool = True, final_rerun_on_one_build: bool = True,
          full_precision_and_perf: bool = True, all_passed: bool = True,
          final_claim_single_build: bool = True, branch_records_are_fragments: bool = False,
          mode: str = "local", local_change_reruns_affected_only: bool = True,
          shared_change_expands_by_dependency: bool = True) -> dict:
    """三判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_final_build_rerun(subject, all_branches_closed=all_branches_closed,
            final_rerun_on_one_build=final_rerun_on_one_build,
            full_precision_and_perf=full_precision_and_perf, all_passed=all_passed),
        check_no_cross_build_stitch(subject, final_claim_single_build=final_claim_single_build,
            branch_records_are_fragments=branch_records_are_fragments),
        check_reverify_scope(subject, mode=mode,
            local_change_reruns_affected_only=local_change_reruns_affected_only,
            shared_change_expands_by_dependency=shared_change_expands_by_dependency),
    ]
    for s in steps:
        if s["bei_code"] != _A["evidence_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["bei_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_branch_open": check_final_build_rerun("c1", all_branches_closed=False)["bei_code"] == _A["branch_not_closed"],
        "C1_no_rerun": check_final_build_rerun("c1b", final_rerun_on_one_build=False)["bei_code"] == _A["no_final_rerun"],
        "C1_partial_metrics": check_final_build_rerun("c1c", full_precision_and_perf=False)["bei_code"] == _A["no_final_rerun"],
        "C1_not_all_pass": check_final_build_rerun("c1d", all_passed=False)["bei_code"] == _A["not_all_pass"],
        "C1_clean": check_final_build_rerun("c1e")["bei_code"] == _A["evidence_ok"],
        "C2_stitch": check_no_cross_build_stitch("c2", branch_records_are_fragments=True)["bei_code"] == _A["cross_build_stitch"],
        "C2_no_single_build": check_no_cross_build_stitch("c2b", final_claim_single_build=False)["bei_code"] == _A["cross_build_stitch"],
        "C2_clean": check_no_cross_build_stitch("c2c")["bei_code"] == _A["evidence_ok"],
        "C3_local_too_narrow": check_reverify_scope("c3", mode="local", local_change_reruns_affected_only=False)["bei_code"] == _A["scope_too_narrow"],
        "C3_local_too_wide": check_reverify_scope("c3b", mode="local", shared_change_expands_by_dependency=False)["bei_code"] == _A["scope_too_wide"],
        "C3_shared_too_narrow": check_reverify_scope("c3c", mode="shared", shared_change_expands_by_dependency=False)["bei_code"] == _A["scope_too_narrow"],
        "C3_shared_clean": check_reverify_scope("c3d", mode="shared")["bei_code"] == _A["evidence_ok"],
        "C3_local_clean": check_reverify_scope("c3e", mode="local")["bei_code"] == _A["evidence_ok"],
        "enum_guard": check_reverify_scope("c4", mode="global")["bei_code"] == _A["invalid"],
        "bool_guard": check_final_build_rerun("c5", all_passed="yes")["bei_code"] == _A["invalid"],
        "audit_c1_blocked": audit("c6", all_branches_closed=False)["ok"] is False,
        "audit_c2_blocked": audit("c7", branch_records_are_fragments=True)["ok"] is False,
        "audit_c3_blocked": audit("c8", mode="shared", shared_change_expands_by_dependency=False)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "BEI_PROBE_SCORED" if ok else "BEI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "branch_open": audit("live_c1", all_branches_closed=False)["ok"] is False,
        "cross_build": audit("live_c2", branch_records_are_fragments=True)["ok"] is False,
        "no_rerun": audit("live_c3", final_rerun_on_one_build=False)["ok"] is False,
        "scope_shared_narrow": audit("live_c4", mode="shared", shared_change_expands_by_dependency=False)["ok"] is False,
        "not_all_pass": audit("live_c5", all_passed=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "BEI_LIVE_GREEN" if ok else "BEI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
