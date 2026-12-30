"""L1 历史行写守卫见证目标（修复臂）。legacy 臂由 witness_spec.revert_patch 还原。"""
import re

MARKER_RE = re.compile(r"<!-- §4S\d+[^>]*-->")


def split_sections(text):
    marks = list(MARKER_RE.finditer(text))
    out = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out[m.group(0)] = text[m.start():end]
    return out


def sections_unchanged(text, checkpoint):
    # FIXED：对登记过的章节做字节级 sha8 对拍（不只查标记存在）
    import hashlib
    secs = split_sections(text)
    drifted = []
    for mark, expect in checkpoint.get("sections", {}).items():
        cur = secs.get(mark)
        if cur is None:
            drifted.append({"marker": mark, "kind": "missing"})
        elif hashlib.sha256(cur.encode("utf-8")).hexdigest()[:8] != expect["sha8"]:
            drifted.append({"marker": mark, "kind": "modified"})
    return drifted
