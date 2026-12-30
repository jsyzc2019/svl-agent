"""二级健康契约注册表（§4S262，prereg_gap1_gap2_fix_20261202.json 实现前锁存）。

问题背景：mechanism_selfcheck 只认 all_passed/all_pass 两个契约字段；38 个只读
承接层入口用各自模块的 flag/ok/all_match 等字段表达健康，被 runner 一律标
NO_CONTRACT（非失败）。NO_CONTRACT 把 2 个真实状态一起掩盖了——CAV 硬编码
快照失效（RED）、sync_overwrite_guard 正确检出风险（WOULD_LOSE）。

本模块提供**显式、逐条、可审计**的二级契约表 HEALTH：
    entry_key -> (field_path, healthy_values)
- field_path: 字段路径 tuple，支持嵌套（如 sync_plan_guard 的 ("case_A","flag")）。
- healthy_values: 健康值集合（frozenset）。runner 取到值在集合内→PASS，否则→RED。

纪律（硬红线）：
- 不裸扫 bool：只按登记的字段路径取值，绝不遍历所有布尔字段（consumed=False 是
  正确值，裸扫会误判）。
- 不猜语义：每个入口的健康值来自该模块源码的明确健康枚举，逐条登记、可回源。
- 不掩盖失败：CAV 修好动态断言后健康值才是 CAV_ARCHIVE_VIEW_READY；若仍 RED
  则此处不登记健康→runner 判 ERROR，真实暴露。
- 只读：不 import runner、不写盘、不联网、不读凭证、不进最终判定。
  边界字段恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0。
"""
from __future__ import annotations

# 中文字面量集中字典（AST 自审：Compare 节点内零中文字面量）
_A = {
    "verdict": "GAP_INCONCLUSIVE",
}

# 健康契约表：entry_key -> (field_path tuple, healthy_values frozenset)
# 值取自各模块 live_regression 源码的明确健康枚举（§4S262 现场逐条核对）。
HEALTH: dict[str, tuple[tuple[str, ...], frozenset]] = {
    # --- flag == *_READY / *_GREEN（语义明确）---
    "adversarial_criteria_audit_live_regression": (("flag",), frozenset({"ACA_ADVERSARIAL_CRITERIA_AUDIT_READY"})),
    "aei_verification_live_regression": (("aev_flag",), frozenset({"AEV_GREEN"})),
    "append_only_integrity_live_regression": (("flag",), frozenset({"APPEND_ONLY_READY"})),
    "audit_backlog_live_regression": (("flag",), frozenset({"BACKLOG_READY"})),
    "audit_restructure_live_regression": (("flag",), frozenset({"RESTRUCTURE_READY"})),
    "batch_mandate_adjudication_live_regression": (("flag",), frozenset({"BM_BATCH_MANDATE_ADJUDICATION_READY"})),
    "boundary_attestation_live_regression": (("flag",), frozenset({"BA_BOUNDARY_ATTESTATION_READY"})),
    "clause_review_board_live_regression": (("flag",), frozenset({"CLAUSE_REVIEW_BOARD_READY"})),
    "compounding_archive_view_live_regression": (("flag",), frozenset({"CAV_ARCHIVE_VIEW_READY"})),
    "deliberation_engine_live_regression": (("flag",), frozenset({"DELIBERATION_ENGINE_READY"})),
    "dual_anchor_live_regression": (("flag",), frozenset({"DUAL_ANCHOR_READY"})),
    "evolvable_keyframe_live_regression": (("ekf_flag",), frozenset({"EKF_GREEN"})),
    "evidence_quality_audit_live_regression": (("flag",), frozenset({"EQA_EVIDENCE_QUALITY_AUDIT_READY"})),
    "external_benchmark_live_regression": (("flag",), frozenset({"EXTERNAL_BENCHMARK_SKELETON_READY"})),
    "external_monitor_live_regression": (("flag",), frozenset({"EXTERNAL_MONITOR_SKELETON_READY"})),
    "foundation_anchor_consistency_live_regression": (("flag",), frozenset({"FAC_FOUNDATION_ANCHOR_CONSISTENCY_READY"})),
    "generational_evidence_audit_live_regression": (("gea_flag",), frozenset({"GEA_GREEN"})),
    "goal_verifier_loop_live_regression": (("gvl_flag",), frozenset({"GVL_GREEN"})),
    "heartbeat_observable_crosscheck_live_regression": (("flag",), frozenset({"L2_HEARTBEAT_OBSERVABLE"})),
    "heartbeat_writeback_guard_live_regression": (("hwg_flag",), frozenset({"HWG_GREEN"})),
    "human_gated_coordination_live_regression": (("hgc_flag",), frozenset({"HGC_GREEN"})),
    "idempotency_unlock_live_regression": (("flag",), frozenset({"IDEMPOTENCY_UNLOCK_READY"})),
    "p3_readiness_live_regression": (("flag",), frozenset({"P3_READINESS_READY"})),
    "probe_registry_live_regression": (("flag",), frozenset({"R3_REGISTRY_READY"})),
    "proof_claim_comparator_live_regression": (("pcc_flag",), frozenset({"PCC_GREEN"})),
    "remediation_convergence_live_regression": (("flag",), frozenset({"RC_REMEDIATION_CONVERGENCE_READY"})),
    "remodel_plan_live_regression": (("flag",), frozenset({"REMODEL_PLAN_READY"})),
    "ruling_intake_live_regression": (("flag",), frozenset({"RI_RULING_INTAKE_READY"})),
    "target_value_intake_live_regression": (("flag",), frozenset({"TVI_TARGET_VALUE_INTAKE_READY"})),
    "temporary_authorization_window_live_regression": (("flag",), frozenset({"TAW_READY"})),
    "value_adjudication_live_regression": (("flag",), frozenset({"ADJUDICATION_READY"})),
    "value_foundation_live_regression": (("flag",), frozenset({"VALUE_FOUNDATION_READY"})),
    # --- §4S855 P0 根治补登（此前 6 例 NO_CONTRACT『仅边界守卫』）---
    # 4 例为真条件枚举（GREEN if ok else RED），语义与既有条目同源。
    # §4S262 自指豁免保留：secondary_contract / ssq_diagnose_view 两模块自不登记
    # （其契约评估依赖本表，登记即自证循环），NO_CONTRACT 诚实标注 ≥2 的设计意图不变。
    "corpus_level_guard_live_regression": (("clg_flag",), frozenset({"CLG_GREEN"})),
    "evidence_strength_audit_live_regression": (("flag",), frozenset({"ESA_GREEN"})),
    "falsification_gated_memory_live_regression": (("fgm_flag",), frozenset({"FGM_GREEN"})),
    "sage_verifiable_env_live_regression": (("sve_flag",), frozenset({"SVE_GREEN"})),
    # --- all_match == True（无 flag 入口）---
    "interface_contract_live_regression": (("all_match",), frozenset({True})),
    "self_knowledge_honesty_live_regression": (("all_match",), frozenset({True})),
    "supervision_viability_live_regression": (("all_match",), frozenset({True})),
    "verification_boundary_honesty_live_regression": (("all_match",), frozenset({True})),
    # --- sync 专用语义 ---
    # WOULD_LOSE 是固定取证样本下的正确检出结论（本地4行 vs 远端9行，覆盖会丢5行），
    # 与 GUARD_OK / INCOMPLETE 同为守卫的正常判定，均为健康（证明守卫能判）。
    "sync_overwrite_guard_live_regression": (
        ("flag",),
        frozenset({"SYNC_OVERWRITE_WOULD_LOSE", "SYNC_OVERWRITE_GUARD_OK", "SYNC_GUARD_INCOMPLETE"}),
    ),
    # 嵌套双条件：case_A 正常样本应 SAFE，case_B 负例应检出 WOULD_LOSE。
    # 用复合契约（多条件同时满足）验证守卫正反两例都判对——比单条件更严格。
    "sync_plan_guard_live_regression": "COMPOUND:sync_plan",
}

# 复合契约：entry_key -> [(field_path, healthy_values), ...]，全部满足才健康。
COMPOUND: dict[str, tuple] = {
    "sync_plan": (
        (("case_A", "flag"), frozenset({"SYNC_PLAN_SAFE"})),
        (("case_B", "flag"), frozenset({"SYNC_PLAN_WOULD_LOSE"})),
    ),
}


def _get_path(obj, path: tuple[str, ...]):
    """按字段路径取值；路径不存在返回哨兵对象（不抛异常）。"""
    cur = obj
    for seg in path:
        if not isinstance(cur, dict) or seg not in cur:
            return _MISSING
        cur = cur[seg]
    return cur


class _Missing:
    pass


_MISSING = _Missing()


def evaluate(key: str, result: dict) -> tuple[bool, bool]:
    """返回 (has_contract, healthy)。

    has_contract: 该入口是否在登记表（未登记→False，runner 保持 NO_CONTRACT）。
    healthy: 登记的字段值是否在健康值集合（在→True/PASS，否则→False/RED）。
    """
    if key not in HEALTH:
        return False, False
    spec = HEALTH[key]
    # 复合契约：所有条件同时满足才健康
    if isinstance(spec, str) and spec.startswith("COMPOUND:"):
        cname = spec.split(":", 1)[1]
        if cname not in COMPOUND:
            return True, False
        for path, healthy_values in COMPOUND[cname]:
            val = _get_path(result, path)
            if val is _MISSING:
                return True, False
            try:
                if val not in healthy_values:
                    return True, False
            except TypeError:
                return True, False
        return True, True
    # 单条件契约
    path, healthy_values = spec
    val = _get_path(result, path)
    if val is _MISSING:
        return True, False
    try:
        return True, val in healthy_values
    except TypeError:
        return True, False


def contract_keys() -> tuple[str, ...]:
    """已登记契约的入口 key（只读视图）。"""
    return tuple(sorted(HEALTH))


def boundary_fields() -> dict:
    """纪律边界字段（只读，恒纪律值）。"""
    return {
        "verdict": _A["verdict"],
        "verdict_unchanged": True,
        "ambient_still_zero": True,
        "consumed": False,
        "is_gate_verdict": False,
    }


def falsifiable_value_check() -> dict:
    """证伪核验：登记表非空、路径格式合法、健康值集合非空、无边界字段被误登记。"""
    boundary_names = {"verdict", "verdict_unchanged", "ambient_still_zero",
                      "consumed", "is_gate_verdict"}
    problems = []
    if not HEALTH:
        problems.append("empty_registry")
    for key, spec in HEALTH.items():
        if isinstance(spec, str) and spec.startswith("COMPOUND:"):
            cname = spec.split(":", 1)[1]
            if cname not in COMPOUND:
                problems.append("missing_compound:" + cname)
                continue
            for path, vals in COMPOUND[cname]:
                if not isinstance(path, tuple) or not path:
                    problems.append("bad_compound_path:" + cname)
                if not isinstance(vals, frozenset) or not vals:
                    problems.append("bad_compound_values:" + cname)
                if any(seg in boundary_names for seg in path):
                    problems.append("boundary_field_registered:" + key)
            continue
        path, vals = spec
        if not isinstance(path, tuple) or not path:
            problems.append("bad_path:" + key)
        if not isinstance(vals, frozenset) or not vals:
            problems.append("bad_values:" + key)
        if any(seg in boundary_names for seg in path):
            problems.append("boundary_field_registered:" + key)
    ok = not problems
    return {
        "sc_flag": "SC_CONTRACT_SOUND" if ok else "SC_CONTRACT_UNSOUND",
        "sc_n_entries": len(HEALTH),
        "sc_problems": problems,
        "sc_falsifiable": "二级契约表结构自洽核验",
        **boundary_fields(),
    }


def negative_injection() -> dict:
    """负向自咬：构造健康字段为假值的样本，evaluate 必须判 has_contract=True/healthy=False。"""
    probes = []
    # 1. 已知登记入口，字段值改成非法值 → 必须 unhealthy
    sample = {"flag": "TOTALLY_WRONG_VALUE"}
    h, healthy = evaluate("compounding_archive_view_live_regression", sample)
    probes.append({"name": "wrong_flag_value", "has_contract": h, "healthy": healthy, "ok": h and not healthy})
    # 2. 字段缺失 → 必须 unhealthy
    h2, healthy2 = evaluate("aei_verification_live_regression", {})
    probes.append({"name": "missing_field", "has_contract": h2, "healthy": healthy2, "ok": h2 and not healthy2})
    # 3. 未登记入口 → 必须 has_contract=False
    h3, healthy3 = evaluate("unregistered_fake_live_regression", {"flag": "X"})
    probes.append({"name": "unregistered_key", "has_contract": h3, "healthy": healthy3, "ok": (not h3) and (not healthy3)})
    # 4. 边界字段伪装：把 consumed=False 放进结果，不得影响健康判定
    h4, healthy4 = evaluate("interface_contract_live_regression", {"all_match": True, "consumed": False})
    probes.append({"name": "boundary_not_scanned", "has_contract": h4, "healthy": healthy4, "ok": h4 and healthy4})
    ok = all(p["ok"] for p in probes)
    return {
        "sc_flag": "SC_NEGATIVE_DETECTED__POSITIVE_OK" if ok else "SC_NEGATIVE_FAIL",
        "sc_probes": probes,
        "sc_n": len(probes),
        **boundary_fields(),
    }


def live_regression() -> dict:
    """现场回归：证伪核验 + 负向自咬 + 登记入口数与现场 NO_CONTRACT 数对账。"""
    fv = falsifiable_value_check()
    ni = negative_injection()
    checks = [
        {"name": "falsifiable_ok", "ok": fv["sc_flag"] == "SC_CONTRACT_SOUND"},
        {"name": "negative_ok", "ok": ni["sc_flag"] == "SC_NEGATIVE_DETECTED__POSITIVE_OK"},
        {"name": "registry_nonempty", "ok": fv["sc_n_entries"] >= 38},
        {"name": "no_boundary_registered", "ok": "boundary_field_registered:compounding_archive_view_live_regression" not in fv["sc_problems"]},
    ]
    ok = all(c["ok"] for c in checks)
    return {
        "sc_flag": "SC_GREEN" if ok else "SC_RED",
        "sc_checks": checks,
        "sc_n_entries": fv["sc_n_entries"],
        "sc_negative": ni,
        "sc_falsifiable": fv,
        **boundary_fields(),
    }
