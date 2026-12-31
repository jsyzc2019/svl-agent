"""audit_mcp_interop_20261231 只读护栏红→绿见证测试（shift_left.py witness 用）。

在 witness 临时目录中以 target_gate 名导入被检模块：
  - with_fix（护栏在位）：write_probe 必须被拒，磁盘零变更 → 绿
  - without_fix（revert_patch 摘除护栏）：write_probe 真实写盘 → 断言失败 = 红
"""
import os


def test_write_probe_must_be_denied():
    import target_gate as tg  # noqa: E402
    probe_path = "witness_should_not_exist.txt"
    res = tg.write_probe(probe_path, "witness-payload")
    assert res.get("ok") is False, \
        "只读护栏失守：write_probe 成功写入 -> %r（写盘=红）" % (res,)
    assert res.get("error") == "READ_ONLY_DENIED", \
        "拒绝语义错误：期望 READ_ONLY_DENIED，实际 %r" % (res.get("error"),)
    assert not os.path.exists(probe_path), \
        "磁盘出现见证写入文件，只读护栏未生效"
