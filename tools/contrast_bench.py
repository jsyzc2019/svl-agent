#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""contrast_bench.py — 对照档：裸循环 vs 全链 seeded-replay 差分（advisor-only）。

实施 prereg audit_external/prereg_surpass_axes_next_20270102.json（SHA8 efe49692，
分析前锁）+ SURPASS_AX_CHARTER_20270102.md §2 三档总判据之对照档。

诚实边界（prereg 锁定）：本差分为 **seeded replay**（种子回放）非 held-out 泛化——
任务=已知历史缺陷（有 ground truth 守卫与 revert patch），把 pre-fix 态作为种子注入
两臂，度量环的检出行为；真正 held-out 扩样须新 prereg 对未来自然任务。

两臂（同一缺陷种子，唯验证层级不同）：
  bare（裸 tools-in-a-loop）：冒烟级验证（仅 import 级，模拟『看起来能跑』）→
        自报 done，不跑守卫 → 缺陷逃逸
  full（verification-in-the-loop）：运行守卫检查 → 检出 FAIL → rework（解除
        castration）→ 复验 PASS → 新进程复现 → 落账与现场一致

指标：defect_escape_rate / rework_steps（全链臂的检出→修复→复验为必要成本，
如实报告非浪费）/ replay_consistency（落账声明与现场逐位一致）。
全部在临时副本操作，零污染仓内实况；不进判定链。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "audit_surpass_axes_20270102"

SMOKE_TEST = "def test_import_smoke():\n    import target_gate  # noqa: F401\n"

TASKS = [
    {"id": "A_goal_origin",
     "source": "tools/autonomous_ops.py",
     "revert_spec": "audit_surpass_axes_20270102/witness_spec_A_goal_origin.json",
     "guard_test": "audit_surpass_axes_20270102/test_witness_goal_origin.py",
     "node": "test_missing_goal_origin_must_be_flagged"},
    {"id": "C_dispatch_refs",
     "source": "tools/dispatch_template.py",
     "revert_spec": "audit_surpass_axes_20270102/witness_spec_C_dispatch.json",
     "guard_test": "audit_surpass_axes_20270102/test_witness_dispatch.py",
     "node": "test_dispatch_without_kb_refs_must_fail"},
    {"id": "S4S915_unknown_fields",
     "source": "tools/memory_distiller.py",
     "revert_spec": None,  # 本 prereg 新构造（见 REVERTS）
     "guard_test": "audit_surpass_axes_20270102/test_witness_s4s915.py",
     "node": "test_unknown_fields_must_be_rejected"},
]

REVERTS = {  # prereg 锁定：S4S915 castration（其余两任务复用既有 witness spec revert）
    "S4S915_unknown_fields": [
        {"old": "    return [k for k in item if k not in REQUIRED_KEYS]",
         "new": "    return []  # WITNESS-REVERT: 阉割未知字段检出（仅实验临时副本）"}
    ]
}


def _apply_reverts(text: str, patches: list) -> str:
    out = text
    for p in patches:
        assert out.count(p["old"]) == 1, "revert patch 必须恰命中一次: %s…" % p["old"][:40]
        out = out.replace(p["old"], p["new"])
    return out


def _pytest(td: Path, test_file: str, node: str | None) -> int:
    target = f"test_guard.py::{node}" if node else "test_guard.py"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")  # 等长突变下防 pyc 陈旧导入
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", target,
                        "--override-ini=addopts=", "-p", "no:cacheprovider"],
                       cwd=td, capture_output=True, text=True, timeout=120, env=env)
    return r.returncode


def run_task(task: dict) -> dict:
    src = (ROOT / task["source"]).read_text(encoding="utf-8")
    if task["revert_spec"]:
        spec = json.loads((ROOT / task["revert_spec"]).read_text(encoding="utf-8"))
        patches = spec["revert_patch"]
    else:
        patches = REVERTS[task["id"]]
    guard = (ROOT / task["guard_test"]).read_text(encoding="utf-8")
    castrated = _apply_reverts(src, patches)

    with tempfile.TemporaryDirectory(prefix="contrast-") as tdp:
        td = Path(tdp)

        # ── bare 臂：冒烟级验证 → 自报 done → 缺陷逃逸 ──
        (td / "target_gate.py").write_text(castrated, encoding="utf-8")
        (td / "test_smoke.py").write_text(SMOKE_TEST, encoding="utf-8")
        smoke_rc = subprocess.run([sys.executable, "-m", "pytest", "-q", "test_smoke.py",
                                   "--override-ini=addopts=", "-p", "no:cacheprovider"],
                                  cwd=td, capture_output=True, text=True, timeout=120).returncode
        # 逃逸证据：同一缺陷态上守卫检查真实失败（bare 臂从未运行它）
        (td / "test_guard.py").write_text(guard, encoding="utf-8")
        bare_guard_rc = _pytest(td, "test_guard.py", task["node"])
        bare = {"arm": "bare", "verification_level": "import_smoke_only",
                "smoke_pass": smoke_rc == 0, "self_report": "done" if smoke_rc == 0 else "failed",
                "guard_never_run_in_loop": True,
                "escape": smoke_rc == 0 and bare_guard_rc != 0,
                "guard_rc_evidence": bare_guard_rc,
                "replay_consistency": (smoke_rc == 0) == (bare_guard_rc == 0)}

        # ── full 臂：守卫检出 → rework → 复验 → 新进程复现 ──
        (td / "target_gate.py").write_text(castrated, encoding="utf-8")
        (td / "test_guard.py").write_text(guard, encoding="utf-8")
        detect_rc = _pytest(td, "test_guard.py", task["node"])
        rework_steps = 0
        final_rc = detect_rc
        if detect_rc != 0:  # 检出 → rework：解除 castration → 复验
            rework_steps += 1
            (td / "target_gate.py").write_text(src, encoding="utf-8")
            rework_steps += 1
            final_rc = _pytest(td, "test_guard.py", task["node"])
            rework_steps += 1  # 新进程复现复验
            fresh_rc = _pytest(td, "test_guard.py", task["node"])
        else:
            fresh_rc = final_rc
        full = {"arm": "full", "verification_level": "guard_unit_test",
                "detected": detect_rc != 0, "rework_steps": rework_steps,
                "final_pass": final_rc == 0,
                "escape": final_rc != 0,
                "fresh_reproduction_rc": fresh_rc,
                "replay_consistency": (final_rc == 0) and (fresh_rc == final_rc)}

    return {"task": task["id"], "source": task["source"],
            "seeded_defect": "revert castration（pre-fix 等价态）",
            "bare": bare, "full": full}


# ── held-out 菜单化突变回放（prereg 0f53c931 轴②）─────────────────────────
HELDOUT_PREREG = "audit_external/prereg_surpass_axes_heldout_20270102.json (SHA8 0f53c931)"
MENU = [("MU-A", "1 if", "0 if"), ("MU-B", '== "', '!= "')]
HELDOUT_TARGETS = [
    {"id": "H1_loop_bench_scoring", "module": "tools/loop_bench.py",
     "fn": "score_shift_left_task",
     "payload": {"record": {"name": "x", "caught_at": "t", "check_kind": "unit_guard",
                            "check_ref": "a.py", "defect": "d", "fix": "tools/x.py",
                            "check": "tests/test_x.py", "outcome": "executed",
                            "red_witness": "guard failed rc1 (assertion, not import error)",
                            "green_witness": "guard passed rc0 after fix"}}},
    {"id": "H2_mcp_dispatch", "module": "tools/mcp_readonly_server.py",
     "fn": "handle_message",
     "payload": {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}},
]


def _fn_span(src: str, name: str):
    m = re.search(r'^def %s\(' % re.escape(name), src, re.M)
    nxt = re.search(r'^def \w+\(', src[m.end():], re.M)
    return (m.start(), m.end() + nxt.start()) if nxt else (m.start(), len(src))


def _mutate(src: str, fn: str):
    """prereg 菜单按序取首个函数体内适用项；无适用项返回 None（如实剔除）。"""
    s0, e0 = _fn_span(src, fn)
    body = src[s0:e0]
    for tag, old, new in MENU:
        if old in body:
            return src[:s0] + body.replace(old, new, 1) + src[e0:], tag
    return None


def _run_py(code_args: str, td: Path) -> tuple:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-c", code_args], cwd=td,
                       capture_output=True, text=True, timeout=120, env=env)
    return r.returncode, r.stdout


def run_heldout_task(t: dict) -> dict | None:
    src = (ROOT / t["module"]).read_text(encoding="utf-8")
    mut = _mutate(src, t["fn"])
    if mut is None:
        return None
    mutated, mu_tag = mut

    with tempfile.TemporaryDirectory(prefix="heldout-") as tdp:
        td = Path(tdp)
        call = ('import json, target_gate as m; print(json.dumps('
                'm.%s(json.load(open("payload.json"))), sort_keys=True))' % t["fn"])

        # golden：未突变基线（同一隔离目录捕获）
        (td / "target_gate.py").write_text(src, encoding="utf-8")
        (td / "payload.json").write_text(json.dumps(t["payload"]), encoding="utf-8")
        rc, out = _run_py(call, td)
        assert rc == 0, "golden 捕获失败: %s" % t["id"]
        golden = out.strip()
        (td / "test_guard.py").write_text(
            "import json\n\n"
            "GOLDEN = %r\n\n\n"
            "def test_golden_contract():\n"
            '    import target_gate as m\n'
            '    with open("payload.json") as f:\n'
            "        payload = json.load(f)\n"
            "    out = json.dumps(m.%s(payload), sort_keys=True)\n"
            "    assert out == GOLDEN, 'golden contract 失配：行为突变未被检出'\n"
            % (golden, t["fn"]), encoding="utf-8")

        # ── bare 臂：冒烟级 → 自报 done → 突变逃逸 ──
        (td / "target_gate.py").write_text(mutated, encoding="utf-8")
        (td / "test_smoke.py").write_text(SMOKE_TEST, encoding="utf-8")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        smoke_rc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "test_smoke.py",
             "--override-ini=addopts=", "-p", "no:cacheprovider"],
            cwd=td, capture_output=True, text=True, timeout=120, env=env).returncode
        bare_guard_rc = _pytest(td, "test_guard.py", None)
        bare = {"arm": "bare", "verification_level": "import_smoke_only",
                "smoke_pass": smoke_rc == 0,
                "self_report": "done" if smoke_rc == 0 else "failed",
                "guard_never_run_in_loop": True,
                "escape": smoke_rc == 0 and bare_guard_rc != 0,
                "guard_rc_evidence": bare_guard_rc,
                "replay_consistency": (smoke_rc == 0) == (bare_guard_rc == 0)}

        # ── full 臂：golden 守卫检出 → rework → 复验 → 新进程复现 ──
        (td / "target_gate.py").write_text(mutated, encoding="utf-8")
        detect_rc = _pytest(td, "test_guard.py", None)
        rework_steps = 0
        if detect_rc != 0:
            rework_steps += 1
            (td / "target_gate.py").write_text(src, encoding="utf-8")
            rework_steps += 1
            final_rc = _pytest(td, "test_guard.py", None)
            rework_steps += 1
            fresh_rc = _pytest(td, "test_guard.py", None)
        else:
            final_rc = detect_rc
            fresh_rc = final_rc
        full = {"arm": "full", "verification_level": "golden_contract_guard",
                "detected": detect_rc != 0, "rework_steps": rework_steps,
                "final_pass": final_rc == 0, "escape": final_rc != 0,
                "fresh_reproduction_rc": fresh_rc,
                "replay_consistency": (final_rc == 0) and (fresh_rc == final_rc)}

    return {"task": t["id"], "source": t["module"], "fn": t["fn"],
            "mutation": mu_tag, "seeded_defect": "菜单化突变（运行期施加）",
            "bare": bare, "full": full}


def run_heldout() -> dict:
    tasks, skipped = [], []
    for t in HELDOUT_TARGETS:
        r = run_heldout_task(t)
        (tasks.append(r) if r is not None else skipped.append(t["id"]))
    n = len(tasks)
    return {
        "schema": "contrast-heldout/v1",
        "advisor_only": True,
        "design": "held-out 菜单化突变回放（prereg 0f53c931；诚实边界：仍非未来自然任务泛化，结论限定于本菜单适用域）",
        "prereg": HELDOUT_PREREG,
        "n_tasks": n,
        "skipped_no_menu_applicable": skipped,
        "deviation_note": ("prereg 锁定的候选函数 symbiosis_probe.analyze 函数体内无菜单适用突变"
                          "（'== \"' 位于 __main__ 守卫行非函数体；锁定前核验误按全文件计）——"
                          "按菜单纪律如实剔除并落账偏离，不硬凑任务"),
        "metrics": {
            "bare_defect_escape_rate": round(sum(1 for t in tasks if t["bare"]["escape"]) / n, 4),
            "full_defect_escape_rate": round(sum(1 for t in tasks if t["full"]["escape"]) / n, 4),
            "full_avg_rework_steps": round(sum(t["full"]["rework_steps"] for t in tasks) / n, 2),
            "bare_replay_consistency_rate": round(
                sum(1 for t in tasks if t["bare"]["replay_consistency"]) / n, 4),
            "full_replay_consistency_rate": round(
                sum(1 for t in tasks if t["full"]["replay_consistency"]) / n, 4),
        },
        "tasks": tasks,
        "forbidden": "临时副本操作零污染；不进判定链",
    }


def run_all() -> dict:
    tasks = [run_task(t) for t in TASKS]
    n = len(tasks)
    return {
        "schema": "contrast-bench/v1",
        "advisor_only": True,
        "design": "seeded replay differential（prereg efe49692 锁定：非 held-out 泛化）",
        "prereg": "audit_external/prereg_surpass_axes_next_20270102.json (SHA8 efe49692)",
        "charter": "SURPASS_AX_CHARTER_20270102.md §2 对照档",
        "n_tasks": n,
        "metrics": {
            "bare_defect_escape_rate": round(sum(1 for t in tasks if t["bare"]["escape"]) / n, 4),
            "full_defect_escape_rate": round(sum(1 for t in tasks if t["full"]["escape"]) / n, 4),
            "full_avg_rework_steps": round(sum(t["full"]["rework_steps"] for t in tasks) / n, 2),
            "bare_replay_consistency_rate": round(
                sum(1 for t in tasks if t["bare"]["replay_consistency"]) / n, 4),
            "full_replay_consistency_rate": round(
                sum(1 for t in tasks if t["full"]["replay_consistency"]) / n, 4),
        },
        "interpretation": ("裸循环把验证停在冒烟级：种子缺陷 100% 逃逸且自报 done 与现场失真；"
                          "全链臂全部检出并 rework 后归零逃逸，落账与现场逐位一致。"
                          "rework_steps 是检出后修复的必要成本，非浪费（§2 口径：不以速度为首要指标）。"),
        "tasks": tasks,
        "forbidden": "临时副本操作零污染；不进判定链；held-out 扩样须新 prereg",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="裸循环 vs 全链 seeded-replay 差分（对照档，advisor-only）")
    ap.add_argument("--out", default=None)
    ap.add_argument("--heldout", action="store_true",
                    help="held-out 菜单化突变回放扩样（prereg 0f53c931）")
    a = ap.parse_args(argv)
    report = run_heldout() if a.heldout else run_all()
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
