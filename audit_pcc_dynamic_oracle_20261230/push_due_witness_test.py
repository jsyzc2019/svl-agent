"""Shift-left 红→绿见证测试 2：B62 推送后硬编码 23 批欠账必红、动态口径必绿。"""
import target_gate as T

POLICY_B62 = (
    "> **B62 推送结果补记（2026-12-30）**：commit `d46e1bedad14`，"
    "parent `f6048f753629`（账本 §4S827–§4S855），245 文件。\n"
)
HANDOFF_B62 = "".join(f"<!-- §4S{s} -->\n" for s in (854, 855))


def test_dynamic_push_due_after_b62():
    ok, out = T.check_dynamic(POLICY_B62, HANDOFF_B62)
    assert ok, out
    assert out["pending_batch_count"] == 0
    assert out["status"] == "PUSH_NOT_DUE"
    # 新增未推章节后自动反映欠账，不因推送后归零而恒绿
    ok2, out2 = T.check_dynamic(POLICY_B62, HANDOFF_B62 + "<!-- §4S856 -->\n")
    assert ok2 and out2["pending_batch_count"] == 1 and out2["status"] == "PUSH_NOT_DUE"
