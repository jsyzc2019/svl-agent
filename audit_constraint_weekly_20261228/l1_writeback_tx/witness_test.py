"""Shift-Left 红→绿见证：L1 历史行写守卫（append-only 字节级）。

缺陷类：2026-12-30 R5 写回中批量替换误改历史行 §4S855 补记十一，靠人工发现回退。
legacy（仅查标记存在、不查章节字节）必红；修复（字节级 sha8 对拍）必绿。
"""
import hashlib

import target_gate as T


def _sha8(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def test_history_section_tamper_detected():
    text = (
        "<!-- §4S900 -->\n历史行甲：四模块 e456ef22 保持原样，不得回改。\n"
        "<!-- §4S901 -->\n历史行乙：KB 基线 adf4e86a 保持原样。\n"
    )
    secs = T.split_sections(text)
    cp = {"sections": {m: {"sha8": _sha8(b)} for m, b in secs.items()}}
    assert T.sections_unchanged(text, cp) == []
    # 篡改正文（不动标记）→ legacy（只查标记存在）检不出，修复必须检出 modified
    tampered = text.replace("四模块 e456ef22 保持原样", "四模块 3094835d 已被改写", 1)
    assert tampered != text
    drift = T.sections_unchanged(tampered, cp)
    assert drift and drift[0]["kind"] == "modified", "历史行正文字节被改却未检出"
    # 删除标记 → 必须检出 missing
    missing = text.replace("<!-- §4S900 -->", "<!-- §4S999 -->", 1)
    drift2 = T.sections_unchanged(missing, cp)
    assert any(d["kind"] == "missing" for d in drift2), "章节标记被删却未检出"
