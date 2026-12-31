#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""红→绿见证：提案自主裁定门禁必须「无证据不采纳、违背即拒、兑现才纳」。

对应缺陷（用户指令 2026-12-30 根治项）：裁定长期依赖逐次人工 user-裁定，
若门禁退化为「无证据放行/违背也放行」，即复发伪造采纳与机制空转——
本见证保证该退化在 CI 层必红。
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import target_gate  # noqa: E402  harness 契约：被测模块必须经 import target_gate 加载


def _tl(*rows):
    return [{"ts": ts, "no_clean": nc, "clean_green": cg, "g2_all_passed": g2}
            for ts, nc, cg, g2 in rows]


def test_missing_evidence_must_hold():
    """提案 ts 后无可核验夜 → held_needs_evidence，绝不 accepted（防伪造）。"""
    tl = _tl(("2026-12-26T16:30:00Z", 11, 25, True))
    assert target_gate.gate("2026-12-26T16:30:00Z", tl) == "held_needs_evidence"


def test_no_clean_increase_must_reject():
    """NO_CLEAN_FIELD 相对基线增加 → rejected（预测违背）。"""
    tl = _tl(("2026-12-26T16:30:00Z", 11, 25, True),
             ("2026-12-27T16:30:00Z", 12, 25, True))
    assert target_gate.gate("2026-12-26T16:30:00Z", tl) == "rejected"


def test_g2_fail_must_reject():
    """CLEAN_GREEN 零虚增守卫（g2_replay）未全过 → rejected。"""
    tl = _tl(("2026-12-26T16:30:00Z", 11, 25, True),
             ("2026-12-27T16:30:00Z", 11, 25, False))
    assert target_gate.gate("2026-12-26T16:30:00Z", tl) == "rejected"


def test_stable_and_verified_must_accept():
    """基线与后续夜全部持平且 g2 全过 → accepted（兑现才纳）。"""
    tl = _tl(("2026-12-26T16:30:00Z", 11, 25, True),
             ("2026-12-27T16:30:00Z", 11, 25, True),
             ("2026-12-28T16:30:00Z", 11, 25, True))
    assert target_gate.gate("2026-12-26T16:30:00Z", tl) == "accepted"


def test_watch_no_new_evidence_must_hold():
    """仅一轮 L4b 基线证据 → watch/retired 处置必须 held，不得 promote/retire。"""
    assert target_gate.watch_gate(False, True, -0.5, 3) == "held"


def test_watch_mismatch_must_hold():
    """复算与官方 summary 失真（≠23/52/137）→ 中止处置（held），不基于失真裁定。"""
    assert target_gate.watch_gate(True, False, -0.5, 3) == "held"


def test_watch_new_evidence_applies_criteria():
    """有新证据且复算一致 → 按判据处置：neg>=3→retire；mean>=0→keep。"""
    assert target_gate.watch_gate(True, True, -0.5, 3) == "retire"
    assert target_gate.watch_gate(True, True, 0.01, 0) == "keep"
    assert target_gate.watch_gate(True, True, -0.1, 2) == "watch"
