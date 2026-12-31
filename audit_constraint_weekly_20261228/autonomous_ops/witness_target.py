#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""见证目标（shift-left harness 契约）：把 tools/autonomous_ops 的裁定门禁
模块化暴露给 target_gate。逻辑单一事实源在 tools/autonomous_ops.verify_predictions，
本文件只做加载与映射，避免复制产生分叉。"""
import sys

sys.path.insert(0, "/workspace")  # 见证在临时目录运行，绝对路径回仓加载真实实现
from tools.autonomous_ops import verify_predictions  # noqa: E402


def decide(v: dict) -> str:
    """裁定门禁：verifiable+held→accepted；verifiable+违背→rejected；证据不足→held。"""
    if not v.get("verifiable"):
        return "held_needs_evidence"
    return "accepted" if v.get("held") else "rejected"


def gate(prop_ts: str, timeline: list) -> str:
    return decide(verify_predictions(prop_ts, timeline))


def watch_gate(new_evidence_available: bool, recomputed_ok: bool,
               mean, neg) -> str:
    """watch 处置门禁：无新差分证据或分类复算失真 → 一律 held（不伪造裁定）；
    有新证据才按 prereg a4557b9b 判据处置。"""
    if not new_evidence_available or not recomputed_ok:
        return "held"
    if mean is None or neg is None:
        return "held"
    if mean >= 0:
        return "keep"
    if neg >= 3:
        return "retire"
    if neg == 2:
        return "watch"
    return "keep"
