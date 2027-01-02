"""轴 C 红→绿见证测试：派发记录缺 KB 引用段必须 FAIL（§8 纪律）。

红色定义（revert 后）：validate_dispatch 对无引用段记录放行 PASS，
断言「无引用段必须 FAIL」失败——特征级失败，非导入错误。
绿色定义（修复后）：无引用段 FAIL、缺锚 FAIL、item_id 不在 KB FAIL、合法记录 PASS。
"""
import pytest
from tools import dispatch_template as dt


def test_dispatch_without_kb_refs_must_fail():
    rec = {"schema": "dispatch-record/v1", "dispatch_id": "d1", "ts": "t",
           "task": "x", "kb_refs": [], "context_note": ""}
    r = dt.validate_dispatch(rec, kb_ids={"KB-EXT-SAF51"})
    assert r["status"] == "FAIL", "无 KB 引用段的派发记录必须 FAIL（判据 C1 强制引用段）"
    assert any("kb_refs" in x for x in r["reasons"])


def test_dispatch_ref_without_anchor_must_fail():
    rec = {"dispatch_id": "d2", "ts": "t", "task": "x",
           "kb_refs": [{"addressable": "a1"}], "context_note": ""}
    r = dt.validate_dispatch(rec, kb_ids={"KB-EXT-SAF51"})
    assert r["status"] == "FAIL", "引用缺 item_id 锚必须 FAIL"


def test_dispatch_ref_not_in_kb_must_fail():
    rec = {"dispatch_id": "d3", "ts": "t", "task": "x",
           "kb_refs": [{"addressable": "a1", "item_id": "KB-GHOST"}],
           "context_note": ""}
    r = dt.validate_dispatch(rec, kb_ids={"KB-EXT-SAF51"})
    assert r["status"] == "FAIL", "item_id 不在 KB 现场必须 FAIL"


def test_valid_dispatch_passes():
    rec = {"dispatch_id": "d4", "ts": "t", "task": "x",
           "kb_refs": [{"addressable": "surpass-axis-c", "item_id": "KB-EXT-SAF51"}],
           "context_note": "n"}
    r = dt.validate_dispatch(rec, kb_ids={"KB-EXT-SAF51"})
    assert r["status"] == "PASS", "带合法引用段的派发记录必须 PASS"
