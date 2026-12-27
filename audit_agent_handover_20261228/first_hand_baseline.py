#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S832 一手基线：实现前确认 12 条建议对应的机制在本仓确为缺口。

只读扫描；排除本轮审计目录本身。核验目标模块与守卫测试均不存在（分析前锁条件）。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = Path(__file__).resolve().parent
EXCLUDE = {"audit_agent_handover_20261228", "__pycache__", ".pytest_cache"}

TERMS = [
    "assess_verification_readiness", "verification_runbook",
    "elevate_scope", "class_wide_fix",
    "outcome_contract", "evaluated_goal",
    "clarification_gate", "deviation_ledger",
    "adversarial_verify", "refutation_gate",
    "finish_gate", "stop_hook_gate",
    "correction_to_rule", "rule_promotion",
    "permission_policy", "evaluate_permission",
    "handoff_packet", "handoff_readiness",
    "scheduled_task_contract", "maintenance_contract",
    "ship_preflight", "pre_ship_gate",
    "review_triage", "review_priority",
]

NEAR_NEIGHBORS = [
    ("svagent/self_verification_audit.py", "自验证作为证据范式的审计探针；本轮 M1 是运行手册/验证姿态的开工前就绪门，不判范式"),
    ("svagent/instruction_placement_honesty_gate.py", "指令载体权威/放置矩阵；本轮 M7 只管『两次纠正→规则』触发与缺信息路由，不重做载体矩阵"),
    ("svagent/adversarial_admission_gate.py", "评测装置构造期对抗自检；本轮 M5 是单结论的证伪复核门（运行命令、只报幸存、自述防夸大）"),
    ("svagent/code_review_pipeline_gate.py", "PR 评审流水线门控；本轮 M12 是完成前审查分诊（难回滚优先、自述与独立复跑）"),
    ("svagent/handoff.py", "人工交接卡片；本轮 M9 是云端长任务交接包（push/干净树/同仓/并行隔离）"),
    ("svagent/block_stop_review_gate.py", "多智能体阻断停机复核；本轮 M6 是 Stop hook 完成门与约束冲突/连续阻断熔断"),
    ("tools/principle_preflight.py", "原则预检；本轮 M11 是合并前船闸（临时文件/密文内容扫描/自动合并/分支保护）"),
]


def _iter_files():
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.suffix not in (".py", ".md", ".json", ".txt", ".mjs", ".js"):
            continue
        rel = p.relative_to(ROOT)
        if any(part in EXCLUDE for part in rel.parts):
            continue
        yield p


def main() -> int:
    scan = {}
    hit_files = {}
    for t in TERMS:
        n = 0
        hits = []
        for p in _iter_files():
            try:
                c = p.read_text(encoding="utf-8", errors="ignore").lower().count(t.lower())
            except Exception:
                continue
            if c:
                n += c
                hits.append(str(p.relative_to(ROOT)))
        scan[t] = n
        if hits:
            hit_files[t] = hits

    frozen = {}
    for rel in ("life_kernel/kernel.py", "life_kernel/constitution.json",
                "authoritative_state.json", "audit_l3_gap_targeted/result.json"):
        frozen[rel] = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]
    head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
    frozen["SESSION_HANDOFF.md#head2400"] = hashlib.sha256(head).hexdigest()[:8]

    neighbors = []
    for rel, note in NEAR_NEIGHBORS:
        p = ROOT / rel
        neighbors.append({"file": rel, "exists": p.exists(),
                          "head": p.read_text(encoding="utf-8").splitlines()[0][:160] if p.exists() else "",
                          "relation": note})

    gaps = [
        {"id": "G1", "tip": 1, "name": "自验证运行手册就绪门（测试通过≠应用能启动）",
         "evidence": "assess_verification_readiness/verification_runbook 全仓 0 命中；近邻 self_verification_audit 只判自验证证据范式，无运行手册就绪/未审技能/明文凭据门"},
        {"id": "G2", "tip": 2, "name": "目标升层与类别级修复合同（缺失访问清单不可静默省略）",
         "evidence": "elevate_scope/class_wide_fix 全仓 0 命中"},
        {"id": "G3", "tip": 3, "name": "结果合同（可测目标+约束+不变式+达标判定，步骤只降级为提示）",
         "evidence": "outcome_contract/evaluated_goal 全仓 0 命中"},
        {"id": "G4", "tip": 4, "name": "开工前澄清门（一次一问/影响设计优先/附初步判断/可停）与偏离台账",
         "evidence": "clarification_gate/deviation_ledger 全仓 0 命中"},
        {"id": "G5", "tip": 5, "name": "隔离证伪复核门（运行命令反驳、只报幸存、无尝试不得当已确认）",
         "evidence": "adversarial_verify/refutation_gate 全仓 0 命中"},
        {"id": "G6", "tip": 6, "name": "Stop hook 完成门（基线绿、失败阻断、约束冲突熔断、连续阻断封顶）",
         "evidence": "finish_gate/stop_hook_gate 全仓 0 命中；仅历史下载件出现 completion_gate.mjs 文件名词形"},
        {"id": "G7", "tip": 7, "name": "两次纠正→规则晋升（缺信息走资源接入而非写规则；流程归技能）",
         "evidence": "correction_to_rule/rule_promotion 全仓 0 命中"},
        {"id": "G8", "tip": 8, "name": "auto mode 权限策略（hard_deny 不可覆盖、soft_deny 显式请求可覆盖、$defaults、作用域与内容保护缺口）",
         "evidence": "evaluate_permission 全仓 0 命中；permission_policy 仅 1 次于历史下载件 audit_hermes_agent_20261212/downloads/S_tree.json（非实现）"},
        {"id": "G9", "tip": 9, "name": "云端长任务交接包（干净树/已 push/同仓/环境限制/并行会话隔离）",
         "evidence": "handoff_packet/handoff_readiness 全仓 0 命中"},
        {"id": "G10", "tip": 10, "name": "周期维护任务合同（复现前失败+连续 N 过+不可复现不建 PR+去重未关闭 PR）",
         "evidence": "scheduled_task_contract 全仓 0 命中；maintenance_contract 仅 1 次于历史下载 JSON（非实现）"},
        {"id": "G11", "tip": 11, "name": "合并前船闸（临时文件、密文内容扫描而非文件名、自动合并、分支保护、公开仓库）",
         "evidence": "ship_preflight/pre_ship_gate 全仓 0 命中"},
        {"id": "G12", "tip": 12, "name": "审查分诊（难回滚优先排序+实跑检查自述+未查项披露+独立复跑要求）",
         "evidence": "review_triage/review_priority 全仓 0 命中"},
    ]

    out = {
        "schema": "first_hand_baseline_v1",
        "probe_file_exists_at_lock": (ROOT / "tools/agent_handover_gates.py").exists(),
        "guard_test_exists_at_lock": (ROOT / "tests/test_agent_handover_gates_20261228.py").exists(),
        "scan_terms": len(TERMS),
        "scan_nonzero": {k: v for k, v in scan.items() if v},
        "scan_hit_files": hit_files,
        "near_neighbors": neighbors,
        "gaps": gaps,
        "frozen_five": frozen,
    }
    (A / "baseline.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")
    print(json.dumps({"gaps": len(gaps), "nonzero": out["scan_nonzero"],
                      "probe_exists": out["probe_file_exists_at_lock"],
                      "guard_exists": out["guard_test_exists_at_lock"],
                      "frozen": frozen}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
