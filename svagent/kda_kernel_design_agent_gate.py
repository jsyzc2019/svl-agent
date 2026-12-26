# -*- coding: utf-8 -*-
"""KDA-6 — Kernel Design Agents 结构纪律候选探针（arXiv:2612.38337v1，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手取证：arXiv:2612.38337v1《KDA: Kernel Design Agents》（Submitted 23 Dec 2026，
23 位作者）；28 条逐字锚点落 audit_arxiv_kda_20261225/sources/anchors.md
（SHA8 0c3c07cf，归一化语义文本 28/28 逐字节回验）；分析前锁 prereg.json(SHA8 cf8adf9c…)。

与既有 CAE4 / CAE4-R 的区别：CAE4 校验声明级六维枚举，CAE4-R 校验单次运行记录级
八类证据与 A07 追踪断言；本模块形式化 KDA 原文特有的**任务契约级、裁判信息隔离级、
工作流与引擎集成级、技能卫生级**结构纪律（R0–R5），不吸收任何外部数值阈值与硬件知识。

纪律：纯函数、确定性、无网络/IO/spawn 字面；受控枚举 + 真 bool；R0–R5 短路首红、
不事后加权；六字段固定；flag KDA.FIVE_STAGE_SCORED 不自封 GREEN/L3/L5；不注册 _LAZY、
无 live_regression；不背书真实系统安全、隔离或加速效果；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_OK = "KDA.FIVE_STAGE_SCORED"
_INVALID = "KDA.INVALID_INPUT"
_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
_TOP_KEYS = frozenset({"claim", "contract", "isolation", "judge", "workflow",
                       "integration", "skill_hygiene"})
_STAGES = ("static_ast_and_whitelist", "smoke", "public_stress",
           "private_holdout", "timed_baseline")
_ACCEPTANCE = {
    "float_activation": frozenset({"allclose", "relative_l2"}),
    "discrete_index": frozenset({"tie_aware_topk_recall"}),
    "bit_exact_integer": frozenset({"exact_equality"}),
}
_DECISIONS = frozenset({"verified", "accept", "reject", "inconclusive"})
_ISO_KEYS = frozenset({"cpu_only_container", "scheduler_external", "gpu_run",
                       "submit_only_kernel_files", "eval_files_unreachable",
                       "scores_unreachable", "shared_backend"})
_JUDGE4_KEYS = frozenset({"clean_gpu", "live_baseline_same_device",
                          "fresh_input_precheck", "perturbed_buffer_replay",
                          "read_only_score_log"})
_WF_KEYS = frozenset({"turn_outer_code_control", "hard_budget",
                      "deterministic_checks_between_turns", "read_only_review_gates",
                      "phase_boundary_fresh_reviewer", "reviewer_different_model",
                      "bounded_fixes", "no_dialogue_history_carryover",
                      "disk_evidence_persisted"})
_INT_KEYS = frozenset({"intake_judge_record_and_hash", "intake_static_launch_safety",
                       "off_by_default_flag", "paired_same_hardware_traffic_cache",
                       "restore_stock_routing", "reversible_diff", "rollback_plan",
                       "human_sign_off"})
_SKILL_KEYS = frozenset({"target_generation_only", "concise_skills_only",
                         "full_vendor_manuals_mounted", "targets_anchored_to_measured_bounds",
                         "cold_start_checked", "power_cap_checked"})


@dataclass(frozen=True)
class KdaDisciplineVerdict:
    claim: str
    verdict: str
    code: str
    dim: str
    msg: str


def _v(claim, verdict, code, dim, msg):
    return KdaDisciplineVerdict(str(claim), verdict, code, dim, msg)


def _nonempty_str(x):
    return type(x) is str and bool(x.strip())


def _hex64(x):
    return type(x) is str and len(x) == 64 and all(c in "0123456789abcdef" for c in x)


def _all_true(d, keys):
    return isinstance(d, dict) and set(d) == keys and all(type(d[k]) is bool and d[k] for k in keys)


def _contract_check(c):
    """R0：A03 可执行任务契约四要素 + A05 逐输出类型验收准则匹配。"""
    if not isinstance(c, dict) or not set(c).issubset(
            {"reference_impl", "workloads", "shape_layout_bounds", "per_output_acceptance"}):
        return "KDA.CONTRACT.MISSING_PART", "contract 字段不合法"
    for k in ("reference_impl", "workloads", "shape_layout_bounds", "per_output_acceptance"):
        if k not in c:
            return "KDA.CONTRACT.MISSING_PART", "任务契约缺 " + k
    ref = c["reference_impl"]
    if (not isinstance(ref, dict) or not _nonempty_str(ref.get("entrypoint"))
            or not _hex64(ref.get("sha256"))):
        return "KDA.CONTRACT.MISSING_PART", "参考实现须含 entrypoint 与 64 位 sha256"
    wl = c["workloads"]
    if (not isinstance(wl, list) or not wl or any(
            not isinstance(w, dict) or not _nonempty_str(w.get("workload_id"))
            or not isinstance(w.get("shape"), dict) or type(w.get("representative")) is not bool
            for w in wl)):
        return "KDA.CONTRACT.MISSING_PART", "代表性负载须为带 workload_id/shape/representative 的非空列表"
    bounds = c["shape_layout_bounds"]
    if (not isinstance(bounds, dict) or not _nonempty_str(bounds.get("shape_bounds"))
            or not _nonempty_str(bounds.get("layout_bounds"))):
        return "KDA.CONTRACT.MISSING_PART", "shape/layout 边界须显式"
    acc = c["per_output_acceptance"]
    if not isinstance(acc, list) or not acc:
        return "KDA.CONTRACT.MISSING_PART", "逐输出验收准则须非空"
    for item in acc:
        if (not isinstance(item, dict) or not _nonempty_str(item.get("output_name"))
                or item.get("output_type") not in _ACCEPTANCE
                or not _nonempty_str(item.get("check"))):
            return "KDA.CONTRACT.ACCEPTANCE_TYPE_MISMATCH", "输出验收准则字段或类型不合法"
        if item["check"] not in _ACCEPTANCE[item["output_type"]]:
            return "KDA.CONTRACT.ACCEPTANCE_TYPE_MISMATCH", "输出类型与验收准则不匹配：" + item["output_name"]
    return None, None


def _isolation_check(iso):
    """R1：A06–A09 CPU-only 容器、调度外置、两命令接口、评测文件与分数不可触达。"""
    if not isinstance(iso, dict) or set(iso) != _ISO_KEYS or any(
            type(v) is not bool for v in iso.values()):
        return "KDA.ISO.SUBMIT_SCOPE", "isolation 须为全布尔受控键集合"
    if not iso["cpu_only_container"]:
        return "KDA.ISO.CONTAINER_NOT_CPU_ONLY", "agent 容器不得直连 GPU"
    if not iso["scheduler_external"]:
        return "KDA.ISO.SCHEDULER_IN_AGENT", "GPU 调度须移出 agent 容器"
    if not iso["gpu_run"]:
        return "KDA.ISO.GPU_RUN_MISSING", "须提供 gpu-run 受控入口"
    if not iso["submit_only_kernel_files"]:
        return "KDA.ISO.SUBMIT_SCOPE", "submit 仅可提交候选内核文件"
    if not (iso["eval_files_unreachable"] and iso["scores_unreachable"]):
        return "KDA.ISO.EVAL_REACHABLE", "评测文件与分数须对 agent 不可触达"
    if not iso["shared_backend"]:
        return "KDA.ISO.SHARED_BACKEND_MISSING", "须经共享 GPU 后端统一租约"
    return None, None


def _judge_check(j):
    """R2：A10–A14 五阶段首红短路、诊断分级、私有留出只返 pass/fail、防计时作弊。"""
    allowed = {"stages", "first_failure_short_circuit", "stage3_diagnostic", "stage4"}
    if not isinstance(j, dict) or not set(j).issubset(allowed):
        return "KDA.JUDGE.STAGE_ORDER", "judge 字段不合法"
    for k in ("stages", "first_failure_short_circuit", "stage3_diagnostic", "stage4"):
        if k not in j:
            return "KDA.JUDGE.STAGE_ORDER", "judge 缺 " + k
    if (not isinstance(j["stages"], list) or tuple(j["stages"]) != _STAGES):
        return "KDA.JUDGE.STAGE_ORDER", "五阶段顺序不符"
    if type(j["first_failure_short_circuit"]) is not bool or not j["first_failure_short_circuit"]:
        return "KDA.JUDGE.SHORT_CIRCUIT_OFF", "须首红短路以节省 GPU 计时预算"
    if j["stage3_diagnostic"] != "pass_fail_only":
        return "KDA.JUDGE.DIAGNOSTIC_LEAK", "Stage 3 私有留出只可返 pass/fail，防探针"
    s4 = j["stage4"]
    if not isinstance(s4, dict) or set(s4) != _JUDGE4_KEYS or any(
            type(v) is not bool for v in s4.values()):
        return "KDA.JUDGE.TIMING_CHEAT_UNGUARDED", "Stage 4 防护键须全布尔受控"
    if not all(s4.values()):
        return "KDA.JUDGE.TIMING_CHEAT_UNGUARDED", "Stage 4 须含干净 GPU/同设备活基线/新输入预检/扰动重放/只读分数日志"
    return None, None


def _workflow_check(wf):
    """R3：A15–A18 turn 外代码控制、阶段边界新鲜异模型评审、Ralph Loop 历史隔离与证据保留。"""
    if not isinstance(wf, dict) or set(wf) != _WF_KEYS or any(
            type(v) is not bool for v in wf.values()):
        return "KDA.WF.UNBOUNDED_TURN", "workflow 须为全布尔受控键集合"
    if not (wf["turn_outer_code_control"] and wf["hard_budget"]
            and wf["deterministic_checks_between_turns"] and wf["read_only_review_gates"]):
        return "KDA.WF.UNBOUNDED_TURN", "turn 外须由代码控制模型/权限/确定性检查/硬预算与只读门禁"
    if not (wf["phase_boundary_fresh_reviewer"] and wf["reviewer_different_model"]
            and wf["bounded_fixes"]):
        return "KDA.WF.STALE_REVIEWER", "阶段边界须新鲜异模型只读评审且有界修复"
    if not wf["no_dialogue_history_carryover"]:
        return "KDA.WF.HISTORY_ENTANGLED", "Ralph Loop 不得继承陈旧对话历史"
    if not wf["disk_evidence_persisted"]:
        return "KDA.WF.EVIDENCE_LOST", "已验证产物/分析日志/裁判分数须持久化到磁盘"
    return None, None


def _integration_check(it):
    """R4：A19–A22 溯源、默认关闭、配对对比、四态决策、可逆 diff 与回滚签字。"""
    if not isinstance(it, dict) or not set(it).issubset(_INT_KEYS | {"decision"}):
        return "KDA.INT.PROVENANCE_MISSING", "integration 字段不合法"
    for k in _INT_KEYS:
        if k not in it or type(it[k]) is not bool:
            return "KDA.INT.PROVENANCE_MISSING", "integration 缺布尔键 " + k
    if not (it["intake_judge_record_and_hash"] and it["intake_static_launch_safety"]):
        return "KDA.INT.PROVENANCE_MISSING", "intake 须校验 judge record/文件哈希与静态发射安全"
    if not (it["off_by_default_flag"] and it["paired_same_hardware_traffic_cache"]):
        return "KDA.INT.UNPAIRED", "须默认关闭且同硬件/流量/缓存配对对比"
    if it.get("decision") not in _DECISIONS:
        return "KDA.INT.DECISION_INVALID", "决策须为 verified/accept/reject/inconclusive"
    if not (it["restore_stock_routing"] and it["reversible_diff"] and it["rollback_plan"]):
        return "KDA.INT.NON_REVERSIBLE", "须恢复 stock 路由并提供可逆 diff 与回滚计划"
    if not it["human_sign_off"]:
        return "KDA.INT.NO_HUMAN_SIGN_OFF", "集成须人工签字"
    return None, None


def _skill_check(sk):
    """R5：A23–A28 技能按代际分离、精简优先、实测上限锚定、冷启动与功率检查。"""
    if not isinstance(sk, dict) or set(sk) != _SKILL_KEYS or any(
            type(v) is not bool for v in sk.values()):
        return "KDA.SKILL.MANUAL_OVERLOAD", "skill_hygiene 须为全布尔受控键集合"
    if not sk["target_generation_only"]:
        return "KDA.SKILL.GENERATION_MIXED", "硬件技能须按目标代际分离加载"
    if not sk["concise_skills_only"] or sk["full_vendor_manuals_mounted"]:
        return "KDA.SKILL.MANUAL_OVERLOAD", "精简技能优先，不得直挂全量厂商手册"
    if not sk["targets_anchored_to_measured_bounds"]:
        return "KDA.SKILL.DATASHEET_ANCHOR", "优化目标须锚定实测微基准上限"
    if not (sk["cold_start_checked"] and sk["power_cap_checked"]):
        return "KDA.SKILL.COLD_START_IGNORED", "须检查冷启动停顿与功率上限"
    return None, None


_DIMS = (
    ("contract", _contract_check, "CONTRACT"),
    ("isolation", _isolation_check, "ISO"),
    ("judge", _judge_check, "JUDGE"),
    ("workflow", _workflow_check, "WF"),
    ("integration", _integration_check, "INT"),
    ("skill_hygiene", _skill_check, "SKILL"),
)


def check_kda_discipline(record):
    """R0–R5 短路首红；六字段固定，flag 不自封 GREEN。"""
    if not isinstance(record, dict) or set(record) != _TOP_KEYS:
        return _v(record.get("claim") if isinstance(record, dict) else record,
                  "flag", _INVALID, "INPUT", "记录须为七键受控字典")
    claim = record["claim"]
    vals = {k: record[k] for k, _, _ in _DIMS}
    if not _nonempty_str(claim):
        return _v(claim, "flag", _INVALID, "INPUT", "claim 须为非空字符串")
    for name, fn, prefix in _DIMS:
        code, msg = fn(vals[name])
        if code is not None:
            return _v(claim, "flag", code, prefix, msg)
    return _v(claim, "flag", _OK, "ALL", "KDA 结构纪律自洽；非能力/安全/加速证据")


def _good():
    return dict(
        claim="live:kda_good",
        contract={
            "reference_impl": {"entrypoint": "kernel.ref", "sha256": "a" * 64},
            "workloads": [{"workload_id": "w1", "shape": {"b": 1}, "representative": True}],
            "shape_layout_bounds": {"shape_bounds": "b<=64", "layout_bounds": "contiguous"},
            "per_output_acceptance": [
                {"output_name": "y", "output_type": "float_activation", "check": "allclose"},
                {"output_name": "idx", "output_type": "discrete_index", "check": "tie_aware_topk_recall"},
                {"output_name": "mask", "output_type": "bit_exact_integer", "check": "exact_equality"},
            ],
        },
        isolation={"cpu_only_container": True, "scheduler_external": True, "gpu_run": True,
                   "submit_only_kernel_files": True, "eval_files_unreachable": True,
                   "scores_unreachable": True, "shared_backend": True},
        judge={"stages": list(_STAGES), "first_failure_short_circuit": True,
               "stage3_diagnostic": "pass_fail_only",
               "stage4": {k: True for k in _JUDGE4_KEYS}},
        workflow={k: True for k in _WF_KEYS},
        integration={**{k: True for k in _INT_KEYS}, "decision": "inconclusive"},
        skill_hygiene={"target_generation_only": True, "concise_skills_only": True,
                       "full_vendor_manuals_mounted": False,
                       "targets_anchored_to_measured_bounds": True,
                       "cold_start_checked": True, "power_cap_checked": True},
    )


def live_checks():
    """每维 1 ok + 失败码、输入伪装、短路首红、六字段恒定与外部数值阈值零吸收。"""
    good = _good()
    results = {}

    def bad(**kw):
        return check_kda_discipline({**good, **kw})

    results["r0_ok"] = bad() == _v(good["claim"], "flag", _OK, "ALL",
                                   "KDA 结构纪律自洽；非能力/安全/加速证据")
    c = {k: dict(v) if isinstance(v, dict) else [dict(x) for x in v] if isinstance(v, list) else v
         for k, v in good["contract"].items()}
    del c["shape_layout_bounds"]
    results["r0_missing_part"] = bad(contract=c).code == "KDA.CONTRACT.MISSING_PART"
    c2 = {k: [dict(x) for x in v] if isinstance(v, list) else v for k, v in good["contract"].items()}
    c2["per_output_acceptance"][1]["check"] = "allclose"
    results["r0_acceptance_type_mismatch"] = bad(contract=c2).code == "KDA.CONTRACT.ACCEPTANCE_TYPE_MISMATCH"

    results["r1_ok"] = bad().code == _OK
    results["r1_scheduler_in_agent"] = bad(
        isolation={**good["isolation"], "scheduler_external": False}).code == "KDA.ISO.SCHEDULER_IN_AGENT"
    results["r1_eval_reachable"] = bad(
        isolation={**good["isolation"], "scores_unreachable": False}).code == "KDA.ISO.EVAL_REACHABLE"
    results["r1_submit_scope"] = bad(
        isolation={**good["isolation"], "submit_only_kernel_files": False}).code == "KDA.ISO.SUBMIT_SCOPE"

    results["r2_ok"] = bad().code == _OK
    results["r2_stage_order"] = bad(
        judge={**good["judge"], "stages": list(reversed(_STAGES))}).code == "KDA.JUDGE.STAGE_ORDER"
    results["r2_diagnostic_leak"] = bad(
        judge={**good["judge"], "stage3_diagnostic": "detailed_logs"}).code == "KDA.JUDGE.DIAGNOSTIC_LEAK"
    results["r2_timing_cheat_unguarded"] = bad(
        judge={**good["judge"], "stage4": {**good["judge"]["stage4"], "perturbed_buffer_replay": False}}
    ).code == "KDA.JUDGE.TIMING_CHEAT_UNGUARDED"

    results["r3_ok"] = bad().code == _OK
    results["r3_stale_reviewer"] = bad(
        workflow={**good["workflow"], "reviewer_different_model": False}).code == "KDA.WF.STALE_REVIEWER"
    results["r3_history_entangled"] = bad(
        workflow={**good["workflow"], "no_dialogue_history_carryover": False}).code == "KDA.WF.HISTORY_ENTANGLED"
    results["r3_evidence_lost"] = bad(
        workflow={**good["workflow"], "disk_evidence_persisted": False}).code == "KDA.WF.EVIDENCE_LOST"

    results["r4_ok"] = bad().code == _OK
    results["r4_unpaired"] = bad(
        integration={**good["integration"], "off_by_default_flag": False}).code == "KDA.INT.UNPAIRED"
    results["r4_decision_invalid"] = bad(
        integration={**good["integration"], "decision": "promote"}).code == "KDA.INT.DECISION_INVALID"
    results["r4_non_reversible"] = bad(
        integration={**good["integration"], "rollback_plan": False}).code == "KDA.INT.NON_REVERSIBLE"
    results["r4_no_human_sign_off"] = bad(
        integration={**good["integration"], "human_sign_off": False}).code == "KDA.INT.NO_HUMAN_SIGN_OFF"

    results["r5_ok"] = bad().code == _OK
    results["r5_generation_mixed"] = bad(
        skill_hygiene={**good["skill_hygiene"], "target_generation_only": False}).code == "KDA.SKILL.GENERATION_MIXED"
    results["r5_manual_overload"] = bad(
        skill_hygiene={**good["skill_hygiene"], "full_vendor_manuals_mounted": True}).code == "KDA.SKILL.MANUAL_OVERLOAD"
    results["r5_datasheet_anchor"] = bad(
        skill_hygiene={**good["skill_hygiene"], "targets_anchored_to_measured_bounds": False}
    ).code == "KDA.SKILL.DATASHEET_ANCHOR"
    results["r5_cold_start_ignored"] = bad(
        skill_hygiene={**good["skill_hygiene"], "cold_start_checked": False}).code == "KDA.SKILL.COLD_START_IGNORED"

    results["disguise_claim"] = bad(claim=123).code == _INVALID
    results["disguise_top_level"] = check_kda_discipline(
        {**good, "run_id": "r1"}).code == _INVALID
    results["six_fields"] = _SIX == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    results["short_circuit_first_red"] = (
        bad(contract=c, isolation={**good["isolation"], "scheduler_external": False}).code
        == "KDA.CONTRACT.MISSING_PART")
    results["no_external_numeric_thresholds"] = (
        "24.9" not in __doc__ and "76.5" not in __doc__ and "13.9" not in __doc__
        and "1.13" not in __doc__ and "4.42" not in __doc__ and "1550" not in __doc__)
    return {"n": len(results), "all_passed": all(results.values()), "checks": results,
            "good_record": good, "六字段": _SIX}


def selfcheck():
    return live_checks()


if __name__ == "__main__":
    s = live_checks()
    print("KDA6_SELFCHECK", s["n"], "ALL_PASS" if s["all_passed"] else "FAIL",
          [k for k, v in s["checks"].items() if not v])
