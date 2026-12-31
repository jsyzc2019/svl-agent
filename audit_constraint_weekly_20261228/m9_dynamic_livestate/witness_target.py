#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M9 并行门「动态现场口径」目标模块（被 witness_test.py 经 target_gate 加载）。

fixed 版本：尊重推送器 §4S835 写入的真实 M9_HANDOFF_PACKET 事件——
门对 committed=false 的事件 fail-closed 判 GAP 是正确行为；
仅当事件台账确无该事件时才应 NO_LIVE_INPUT。
"""


def expected_outcome(has_m9_event: bool, live_row: dict) -> str:
    if has_m9_event:
        assert live_row["outcome"] == "GAP"
        assert any("blockers=" in e for e in live_row["evidence"])
        return "GAP"
    assert live_row["outcome"] == "NO_LIVE_INPUT"
    assert "M9_PARALLEL_SESSIONS" in live_row["missing_input"]
    return "NO_LIVE_INPUT"
