#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分层测试入口（L3，用户裁定 2026-12-30「扎实根治诚实清单」）。

病灶：所有验证都挤在「全量 pytest ≈ 9.5–16 分钟」一层，日常小改动也要付全价，
且全量期间与整点调度并发易假红。本入口把验证分为三层，逐层加价、按需取用：

  quick  （秒级）  历史行守卫 + rebase --verify + 核心守卫测试子集
  pin    （分钟级）全部钉/基线/KB 写回相关测试
  full   （~16 分钟）全量 pytest（交付/推送前）

用法：
  python3.11 tools/test_layers.py quick|pin|full [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

QUICK_GUARDS = [
    "tests/test_history_line_guard_20261230.py",
    "tests/test_rebase_atomicity_20261230.py",
    "tests/test_baseline_single_source.py",
]
PIN_FILES = QUICK_GUARDS + [
    "tests/test_derived_doc_transaction_20261230.py",
    "tests/test_ci_leftshift_gate_20261230.py",
    "tests/test_proposal_heldout_eval_20261230.py",
    "tests/test_architecture_remodel.py",
    "tests/test_kb_writeback_readiness_probe_20261215.py",
    "tests/test_kb_class_backfill.py",
    "tests/test_knowledge_base.py",
    "tests/test_p3_readiness.py",
    "tests/test_compounding_archive_view_20261201.py",
    "tests/test_evidence_quality_audit_20261201.py",
    "tests/test_boundary_attestation_20261201.py",
    "tests/test_adversarial_criteria_audit_20261201.py",
    "tests/test_foundation_anchor_consistency_20261201.py",
]
SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}


def _pytest(files: list[str]) -> list[str]:
    return [sys.executable, "-m", "pytest", *files, "-q", "--no-header",
            "-p", "no:cacheprovider"]


def layers() -> dict:
    return {
        "quick": {"guards": [[sys.executable, "tools/history_line_guard.py"],
                             [sys.executable, "tools/rebase.py", "--verify"]],
                  "pytest": QUICK_GUARDS},
        "pin": {"guards": [], "pytest": PIN_FILES},
        "full": {"guards": [], "pytest": []},  # 空列表 = 全量
    }


def run(layer: str, dry_run: bool = False) -> dict:
    cfg = layers()[layer]
    t0 = time.time()
    steps = []
    ok = True
    for cmd in cfg["guards"]:
        if dry_run:
            steps.append({"cmd": cmd, "dry_run": True})
            continue
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=600)
        steps.append({"cmd": cmd, "rc": r.returncode, "tail": r.stdout[-300:]})
        ok = ok and r.returncode == 0
    pytest_args = _pytest(cfg["pytest"]) if cfg["pytest"] else \
        [sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider"]
    if dry_run:
        steps.append({"cmd": pytest_args, "dry_run": True})
    else:
        r = subprocess.run(pytest_args, cwd=ROOT, capture_output=True, text=True,
                           timeout=1800 if layer == "full" else 900)
        tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
        steps.append({"cmd": pytest_args[:4] + ["..."], "rc": r.returncode, "tail": tail})
        ok = ok and r.returncode == 0
    return {"schema": "test-layers/v1", "layer": layer, "ok": ok,
            "elapsed_s": round(time.time() - t0, 1), "steps": steps, **SIX_FIELDS}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("layer", choices=["quick", "pin", "full"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    r = run(a.layer, a.dry_run)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
