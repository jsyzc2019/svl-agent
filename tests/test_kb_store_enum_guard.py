#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""2026-12-31 KB 写回枚举闸门（shift-left：ci_gate 级守卫）。

背景缺陷（§4S893）：外部精研写回经直接 JSON 落盘绕过 KnowledgeItem 校验，
74 条 improvement_class 越界三值枚举，growth_bridge/p3_readiness/evolution_closure
三条 live_regression 级联 RED，推送双闸门被正确拦截。
守卫：真实 KB store 必须经 KnowledgeBase.load 全量校验净载——写回后任何
未登记类别在 CI 即被抓，不再等到 live_regression。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_real_kb_store_loads_clean():
    """真店净载：任何未登记 improvement_class 在此断言失败（红→绿见证用真店）。"""
    from svagent.knowledge_base import KnowledgeBase
    kb = KnowledgeBase.load(os.path.join(ROOT, "knowledge_base_store.json"))
    assert len(kb.items) > 0
