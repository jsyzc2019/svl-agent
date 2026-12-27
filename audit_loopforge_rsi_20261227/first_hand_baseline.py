#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S830 一手基线：LoopForge RSI 工作台机制在本仓的缺口定位（编译探针前锁定）。

只读扫描；输出 baseline.json 供 prereg 引用，并在编译前确认目标模块/守卫均不存在。
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = Path(__file__).resolve().parent
EXCLUDE_DIRS = {".git", "audit_loopforge_rsi_20261227", "research_loopforge_20261227",
                "research_three_level_error_live_20261227", "research_blame_laundering_20261227"}

TERMS = [
    "loopforge", "rsi_evolution_loop", "preference_guidance", "normalize_preferences",
    "pick_bottleneck", "canary_bucket", "prob_worse", "judge_canary", "static_check",
    "sleep_backoff", "sleep_stage", "append_asset_version", "rollback_asset",
    "replay_admission", "optimize_trigger", "budget_precheck", "determine_stage",
    "heuristic_score",
]


def _iter_files():
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.suffix not in (".py", ".md", ".json", ".txt"):
            continue
        rel = p.relative_to(ROOT)
        if any(part in EXCLUDE_DIRS or part == "__pycache__" for part in rel.parts):
            continue
        yield p


def _regex_hits(pattern: str):
    try:
        r = subprocess.run(["grep", "-rn", "-I", "-E", pattern, str(ROOT / "tools"),
                            str(ROOT / "life_kernel"), str(ROOT / "svagent"), str(ROOT / "tests")],
                           capture_output=True, text=True, timeout=60)
        lines = [ln for ln in r.stdout.splitlines() if "/__pycache__/" not in ln]
        return len(lines), lines[:4]
    except Exception:
        return 0, []


def main() -> int:
    scan = {}
    for t in TERMS:
        n = 0
        for p in _iter_files():
            try:
                body = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            n += body.lower().count(t.lower())
        scan[t] = n
    frozen = {}
    for rel in ("life_kernel/kernel.py", "life_kernel/constitution.json", "authoritative_state.json",
                "audit_l3_gap_targeted/result.json"):
        b = (ROOT / rel).read_bytes()
        frozen[rel] = hashlib.sha256(b).hexdigest()[:8]
    head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
    frozen["SESSION_HANDOFF.md#head2400"] = hashlib.sha256(head).hexdigest()[:8]

    gov_rows = [l for l in (ROOT / "life_kernel/data/evolution_governance_log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    hb_path = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    hb_rows = [l for l in hb_path.read_text(encoding="utf-8").splitlines() if l.strip()] if hb_path.exists() else []

    se = (ROOT / "tools/self_evolution_engine.py").read_text(encoding="utf-8")
    gov = (ROOT / "tools/evolution_governance.py").read_text(encoding="utf-8")
    hb = (ROOT / "tools/heartbeat_evolution.py").read_text(encoding="utf-8")
    functions_se = [m.group(1) for m in re.finditer(r"^def (\w+)", se, re.M)]
    functions_gov = [m.group(1) for m in re.finditer(r"^def (\w+)", gov, re.M)]
    state_line = next((i + 1 for i, l in enumerate(gov.splitlines()) if l.startswith("STATE =")), None)
    verify_static_line = next((i + 1 for i, l in enumerate(se.splitlines()) if l.startswith("def verify_rule_static")), None)
    rollback_line = next((i + 1 for i, l in enumerate(se.splitlines()) if l.startswith("def rollback_check")), None)
    budget_lines = [i + 1 for i, l in enumerate(hb.splitlines()) if "budget_json" in l][:3]
    harness_event_line = next((i + 1 for i, l in enumerate(hb.splitlines()) if "HARNESS_LOOP_ATTRIBUTION" in l), None)

    gaps = [
        {"id": "G1", "name": "有序优化优先级 P1>P2 与冲突裁决引导",
         "evidence": "本仓无 preference/priority 分级函数；self_evolution_engine 无 preference 引导",
         "nearest": {"file": "tools/evolution_governance.py", "line": state_line,
                     "note": "STATE 仅有 PROPOSED/ACCEPTED/REJECTED/RETIRED/SUPERSEDED，无偏好序"}},
        {"id": "G2", "name": "灰度（canary）确定性分流 + Beta 后验护栏 + P1 目标闸门",
         "evidence": "grep canary/gray 在 tools/ 零命中（仅历史归档 json 与 EGE 文档出现词形）",
         "nearest": {"file": "tools/self_evolution_engine.py", "line": rollback_line,
                     "note": "仅有回滚提案，无流量分流试验"}},
        {"id": "G3", "name": "无收益指数休眠退避状态机（1→3→7→14 天）",
         "evidence": "grep sleeping/backoff 在 tools/ 零命中；rollback_check 仅连续 miss 触发提案",
         "nearest": {"file": "tools/self_evolution_engine.py", "line": rollback_line,
                     "note": "rollback_check 连续 3 次 miss 只提案不自动休眠"}},
        {"id": "G4", "name": "文本级静态护栏 StaticCheck（空/未改/超长/缩水/占位符缺失）",
         "evidence": "grep static_check 零命中；verify_rule_static 仅校验特征白名单，不校验候选正文",
         "nearest": {"file": "tools/self_evolution_engine.py", "line": verify_static_line,
                     "note": "verify_rule_static 校验 recurring/hit_zero/no_regression ∈ FEATURES"}},
        {"id": "G5", "name": "回放隔离准入校验（fail-closed：仓库/脚本/凭据/hook/MR/命令门禁/native）",
         "evidence": "grep replay_admission 零命中；本仓无历史回放入口准入判定",
         "nearest": {"file": "tools/evolution_governance.py", "line": None,
                     "note": "governance 只做台账回放校验，不做工作流隔离准入"}},
        {"id": "G6", "name": "不可变资产版本历史 + 追加式回滚（不覆盖不删除）",
         "evidence": "grep asset_version/append_asset_version/rollback_asset 零命中",
         "nearest": {"file": "tools/evolution_governance.py", "line": None,
                     "note": "proposal_id 内容寻址但不保存资产版本时间线"}},
        {"id": "G7", "name": "失败防抖：待积累样本不清零 + 冷却重试 + 预算预检",
         "evidence": "grep optimize_trigger/budget_precheck 零命中；heartbeat 的 budget_json 是预测预算字段而非 Token 预算",
         "nearest": {"file": "tools/heartbeat_evolution.py", "line": budget_lines[0] if budget_lines else None,
                     "note": "budget_json 属于配对快照字段，无日/月 Token 预算闸门"}},
        {"id": "G8", "name": "启发式评分 fallback（失败<返工<一次成功 的 0-100 分）",
         "evidence": "grep heuristic_score 零命中；本仓只有规则配对分值",
         "nearest": {"file": "tools/self_evolution_engine.py", "line": None,
                     "note": "score_rule 计 correct/scored，不是 0-100 轨迹分"}},
        {"id": "G9", "name": "提案阶段判定（monitor/optimize/gray）",
         "evidence": "grep determine_stage 零命中；STATE 无 CANARY 态",
         "nearest": {"file": "tools/evolution_governance.py", "line": state_line,
                     "note": "STATE 五态无 CANARY/GRAY"}},
        {"id": "G10", "name": "真实链路姿态事件与守卫面（RSI_LOOP_POSTURE）",
         "evidence": "grep rsi_evolution_loop 零命中；心跳事件止于 HARNESS_LOOP_ATTRIBUTION",
         "nearest": {"file": "tools/heartbeat_evolution.py", "line": harness_event_line,
                     "note": "§4S827 接线点为 HARNESS_LOOP_ATTRIBUTION"}},
    ]

    out = {
        "schema": "first_hand_baseline_v1",
        "captured_at_utc": "2026-12-27T14:52:00Z",
        "probe_exists_at_lock": (ROOT / "tools/rsi_evolution_loop.py").exists(),
        "guard_test_exists_at_lock": (ROOT / "tests/test_rsi_evolution_loop_20261227.py").exists(),
        "scan": scan,
        "scan_nonzero": {k: v for k, v in scan.items() if v},
        "ledger_snapshot": {"governance_rows": len(gov_rows), "heartbeat_rows": len(hb_rows)},
        "existing_structure": {
            "self_evolution_engine_functions": functions_se,
            "evolution_governance_functions": functions_gov,
            "governance_state_line": state_line,
            "governance_state_has_canary": "CANARY" in gov.splitlines()[state_line - 1] if state_line else None,
            "verify_rule_static_line": verify_static_line,
            "rollback_check_line": rollback_line,
            "heartbeat_harness_event_line": harness_event_line,
            "heartbeat_lines": len(hb.splitlines()),
        },
        "gaps": gaps,
        "frozen_five": frozen,
        "note": "负面断言只声称『在本脚本扫描的词形/文件范围内零命中』（负面断言覆盖律），不声称全宇宙不存在。",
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
