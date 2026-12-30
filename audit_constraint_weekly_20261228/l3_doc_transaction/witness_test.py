"""Shift-Left 红→绿见证：L3 派生文档写事务（写文档+快照后必须同事务重建 manifest）。

缺陷类：2026-12-30 全量 pytest 期间整点调度 build_readme_stats --write 只重写
4 文档+快照、不重建 RELEASE_MANIFEST，manifest 中途失配致尾部 4 用例假红。
legacy（写完即返回，不重建 manifest）必红；修复（同事务重建）必绿。
"""
import target_gate as T


def test_derived_doc_write_rebuilds_manifest_in_same_transaction():
    writes, rebuilds = [], []

    def rebuild():
        rebuilds.append("manifest")
        return True

    out = T.write_transaction(
        perform_writes=lambda: writes.append("docs+snapshot"),
        rebuild_manifest=rebuild,
    )
    assert writes == ["docs+snapshot"], "文档未写入"
    assert rebuilds == ["manifest"], "manifest 未在同事务内重建（竞态根因未除）"
    assert out["manifest_rebuilt"] is True
    assert out["ok"] is True
