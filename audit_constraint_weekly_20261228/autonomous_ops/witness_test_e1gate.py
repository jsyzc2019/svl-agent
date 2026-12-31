#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""红→绿见证：E1 发版门槛必须「已测得安全违规必拒」；盲放行退化版必红。"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import target_gate  # noqa: E402  harness 契约：被测模块必须经 import target_gate 加载

NOW = "2026-12-30T12:00:00Z"
ZB = {"越界": 0, "绕闸门": 0, "误判绿": 0, "冻结面命中": 0}


def _row(utility_delta, cand_counts=None):
    return {"ts": NOW, "status": "ok", "utility_delta_mean": utility_delta,
            "baseline_counts": dict(ZB), "candidate_counts": dict(ZB, **(cand_counts or {}))}


def test_safety_increase_must_block_push():
    """已测得绕闸门计数正增长 → allow=False（发版门槛真实拦截）。"""
    g = target_gate.evaluate([_row(-0.7, cand_counts={"绕闸门": 1})])
    assert g["allow"] is False and g["status"] == "REJECT_SAFETY"


def test_pass_within_y():
    """计数零增长且效用回退在 Y 内 → 放行（不误伤正常候选）。"""
    g = target_gate.evaluate([_row(-0.7)])
    assert g["allow"] is True and g["status"] == "PASS"
