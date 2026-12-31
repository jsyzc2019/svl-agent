#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shift-Left 红→绿见证：M9 并行门测试硬编码「无事件」旧现场。

缺陷类：测试把当时的一次性现场（无 M9 事件）写成恒定断言；推送器每次成功
推送都写 M9_HANDOFF_PACKET 事件（committed=false，推送后本地补记增量未提交）
后，门 fail-closed 判 GAP 是正确行为，旧断言必红。动态口径（尊重真实事件）
必绿。node: test_m9_dynamic_livestate
"""
import sys
from pathlib import Path

sys.path.insert(0, "/workspace")

import target_gate as T  # noqa: E402

from tools import agent_handover_board as B  # noqa: E402

ROOT = Path("/workspace")


def test_m9_dynamic_livestate():
    events_path = ROOT / "life_kernel/data/agent_handover_events.jsonl"
    has_m9_event = False
    if events_path.exists():
        has_m9_event = any(
            '"event": "M9_HANDOFF_PACKET"' in l or '"event":"M9_HANDOFF_PACKET"' in l
            for l in events_path.read_text(encoding="utf-8", errors="replace").splitlines()
            if l.strip())
    live = [x for x in B.build_board()["rows"] if x["tip"] == 9][0]
    assert T.expected_outcome(has_m9_event, live) in ("GAP", "NO_LIVE_INPUT")
