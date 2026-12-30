"""L3 派生文档写事务见证目标（修复臂）。legacy 臂由 witness_spec.revert_patch 还原。"""


def write_transaction(perform_writes, rebuild_manifest):
    # FIXED：写文档 + 快照后，同事务内重建 RELEASE_MANIFEST，不留失配窗口
    perform_writes()
    rebuilt = bool(rebuild_manifest())
    return {"manifest_rebuilt": rebuilt, "ok": rebuilt}
