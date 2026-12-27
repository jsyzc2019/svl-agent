#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S831 一手基线（第二层深挖）：本仓对 LoopForge 路由/断言/分诊/安全/轨迹机制的缺口定位。

只读扫描；在实现前运行，核验目标模块与守卫测试均不存在（分析前锁条件）。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = Path(__file__).resolve().parent
EXCLUDE = {".git", "audit_loopforge_deep_20261227", "audit_loopforge_rsi_20261227",
           "research_loopforge_20261227", "__pycache__"}

TERMS = [
    "criterion_backtest", "unsatisfiable", "assertion_backtest", "content_fingerprint",
    "routing_fingerprint", "drift_guard", "reference_declaration", "undeclared_reference",
    "runs_to_decide", "beta_quantile", "sample_size_required", "call_signature",
    "tool_signature", "collapsed_call", "explicit_degradation", "capability_warning",
]

NEAR_NEIGHBORS = [
    ("svagent/backtest_integrity.py", "回测信息污染隔离（防答案泄露），管样本污染，不管判据本身是否可满足"),
    ("svagent/evaluation_rigor_probe.py", "评估集复用/噪声带纪律，与本轮『判定所需样本量』部分重叠但不同量"),
    ("svagent/judge_invariance_probe.py", "换序不变性诊断已存在 → 本轮不落地『换序双评采纳门禁』避免同构轮子"),
    ("svagent/trustworthy_verdict_probe.py", "可信判决率三维体检（复现∧顺序不变∧正确）"),
    ("svagent/construct_validity_probe.py", "评估集构念效度（混淆变量致监控虚高）"),
]


def _iter_files():
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.suffix not in (".py", ".md", ".json", ".txt"):
            continue
        rel = p.relative_to(ROOT)
        if any(part in EXCLUDE for part in rel.parts):
            continue
        yield p


def main() -> int:
    scan = {}
    for t in TERMS:
        n = 0
        for p in _iter_files():
            try:
                n += p.read_text(encoding="utf-8", errors="ignore").lower().count(t.lower())
            except Exception:
                pass
        scan[t] = n
    frozen = {}
    for rel in ("life_kernel/kernel.py", "life_kernel/constitution.json", "authoritative_state.json",
                "audit_l3_gap_targeted/result.json"):
        frozen[rel] = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]
    head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
    frozen["SESSION_HANDOFF.md#head2400"] = hashlib.sha256(head).hexdigest()[:8]

    gov_path = ROOT / "life_kernel/data/evolution_governance_log.jsonl"
    hb_path = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    gov_rows = [l for l in gov_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    hb_rows = [l for l in hb_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    neighbors = []
    for rel, note in NEAR_NEIGHBORS:
        p = ROOT / rel
        neighbors.append({"file": rel, "exists": p.exists(),
                          "head": p.read_text(encoding="utf-8").splitlines()[0][:220] if p.exists() else "",
                          "relation": note})

    gaps = [
        {"id": "G1", "name": "判据回测与不可满足诊断（0/N → 暂停自动优化）",
         "evidence": "criterion_backtest/unsatisfiable/assertion_backtest 全仓 0 命中；本仓守卫断言靠人工同步精确计数",
         "nearest": {"file": "svagent/backtest_integrity.py", "note": "只管回测样本是否被答案污染，不管判据可满足性"}},
        {"id": "G2", "name": "可执行内容指纹 + 复用/重跑前漂移守卫（fail-closed）",
         "evidence": "content_fingerprint/routing_fingerprint 全仓 0 命中；drift_guard 词形 32 次命中均为 anti_drift_guardrail（尺度漂移护栏声明，见 svagent/scale_transition_truthfulness_gate.py），与『资产内容指纹漂移』非同构；本仓有 sha256 但无『指纹漂移即拒绝复用』",
         "nearest": {"file": "tools/evolution_governance.py", "note": "proposal_id 内容寻址，不做资产指纹守卫"}},
        {"id": "G3", "name": "声明—引用一致性静态校验（引用必须先声明、标量比较、指针格式、跨作用域歧义）",
         "evidence": "reference_declaration/undeclared_reference 全仓 0 命中",
         "nearest": {"file": "tools/evolution_cycle.py", "note": "审计目录旁车校验只覆盖本仓目录，不覆盖业务引用图"}},
        {"id": "G4", "name": "判定所需样本量（Beta 基线 + 『还差多少次可判定』）",
         "evidence": "runs_to_decide/beta_quantile 全仓 0 命中；本仓只有 INSUFFICIENT_REAL_EVIDENCE 阈值常量",
         "nearest": {"file": "tools/self_evolution_engine.py", "note": "REJUDGE_MIN_PAIRS 等常量是固定门槛，不随基线推算样本量"}},
        {"id": "G5", "name": "工具调用重复折叠与失败聚类（按 tool+target 签名归一化）",
         "evidence": "call_signature/tool_signature/collapsed_call 全仓 0 命中；『重复调用』词形全仓 0 命中",
         "nearest": {"file": "tools/harness_loop_attribution.py", "note": "§4S827 折叠的是异常节点，不是同签名调用重复次数"}},
        {"id": "G6", "name": "能力缺失的显式降级声明（不静默降级）",
         "evidence": "explicit_degradation/capability_warning 全仓 0 命中",
         "nearest": {"file": "tools/heartbeat_evolution.py", "note": "失败走 status/error 字段，无统一的显式降级警告面"}},
        {"id": "G7", "name": "假凭据 + 隔离环境的协议级实验范式",
         "evidence": "全仓无此类探针；本仓 token 仅内存规则由纪律约束，无协议实验载体",
         "nearest": {"file": "life_kernel/egress_forager.py", "note": "allowlist 与凭证边界为静态检查，非协议级实验"}},
        {"id": "G8", "name": "验收记录的结构化反夸大检查（不得把原始失败跑描述为零失败、未完全实测清单）",
         "evidence": "本仓诚实边界为散落文字，无结构化检查项",
         "nearest": {"file": "SESSION_HANDOFF.md", "note": "台账有边界声明段落，但无机器可检字段"}},
    ]

    out = {
        "schema": "first_hand_baseline_v1",
        "captured_at_utc": "2026-12-27T15:45:00Z",
        "probe_exists_at_lock": (ROOT / "tools/deep_mechanisms.py").exists(),
        "guard_test_exists_at_lock": (ROOT / "tests/test_deep_mechanisms_20261227.py").exists(),
        "scan": scan,
        "scan_nonzero": {k: v for k, v in scan.items() if v},
        "ledger_snapshot": {"governance_rows": len(gov_rows), "heartbeat_rows": len(hb_rows)},
        "near_neighbors": neighbors,
        "gaps": gaps,
        "frozen_five": frozen,
        "note": "负面断言只声称『在本脚本扫描的词形/文件范围内零命中』（负面断言覆盖律）。",
    }
    p = A / "baseline.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (A / "baseline.json.sha256").write_text(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  baseline.json\n", encoding="utf-8")
    print(json.dumps({"probe_exists": out["probe_exists_at_lock"], "scan_nonzero": out["scan_nonzero"],
                      "gov_rows": len(gov_rows), "hb_rows": len(hb_rows),
                      "sha8": hashlib.sha256(p.read_bytes()).hexdigest()[:8]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
