# -*- coding: utf-8 -*-
"""§4S840 红→绿见证：vendor_proposer 响应提取必须兼容 reasoning_content 字段。

由 tools/shift_left.py witness 在临时目录分别对 with_fix / without_fix 副本运行。
背景（§4S840 实测缺陷）：deepseek-flash 真实响应的推理字段是 reasoning_content，
旧实现只回退读 reasoning，导致 HTTP 200 但 text=None（empty_response），实验单元
被误判失败。
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path


def _load_target():
    target = Path(os.environ["SHIFT_LEFT_TARGET"])
    spec = importlib.util.spec_from_file_location("vp_target", target)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_reasoning_content_field_is_supported():
    mod = _load_target()
    # DeepSeek 真实字段名 reasoning_content 必须被读取
    text, src = mod._extract_message_text(
        {"message": {"content": "", "reasoning_content": "the answer is X", "role": "assistant"}})
    assert src == "reasoning" and "the answer is X" in (text or "")
    # content 优先
    text2, src2 = mod._extract_message_text({"message": {"content": "OK", "role": "assistant"}})
    assert src2 == "content" and text2 == "OK"
    # 旧字段 reasoning 仍兼容
    text3, src3 = mod._extract_message_text({"message": {"content": None, "reasoning": "fallback"}})
    assert src3 == "reasoning" and text3 == "fallback"
    # 全空如实 none
    text4, src4 = mod._extract_message_text({"message": {"content": None}})
    assert src4 == "none" and text4 is None
