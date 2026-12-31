"""KB 写回枚举闸门红→绿见证（shift_left.py witness 用）。

target_gate = svagent/knowledge_base.py：
  - with_fix（登记表校验在位）：未登记类别构造即拒 → 绿
  - without_fix（revert 摘除校验）：越界类别可构造入载 → 断言失败 = 红
"""
import json
import os
import tempfile


def test_unregistered_class_must_be_rejected():
    import target_gate as tg
    with tempfile.TemporaryDirectory() as td:
        store = os.path.join(td, "kb.json")
        bad = {"items": [{
            "item_id": "KB-WIT-BAD", "kind": "external_insight",
            "mechanism": "未登记类别须被写回闸门拒绝", "improvement_class": "totally_made_up_class",
        }]}
        with open(store, "w", encoding="utf-8") as f:
            json.dump(bad, f)
        try:
            tg.KnowledgeBase.load(store)
        except ValueError as e:
            assert "未知改进分类" in str(e) or "改进分类" in str(e), \
                "拒绝语义错误：%r" % (str(e),)
        else:
            raise AssertionError("写回闸门失守：未登记类别 totally_made_up_class 被放行入载")
