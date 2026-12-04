"""H-01 验读同源 TOCTOU 回归（审计 H-01，2026-12-04）。

缺陷：_require_chain 先 verify_sources() 读盘验哈希，adjudicate_* 再
EvidenceBundle.from_files() 二次读盘取内容；两次读之间替换证据即可让门禁在
篡改内容上返回 ok，且 trace 记录替换后的哈希（基线见
H01_TOCTOU_BASELINE_EVIDENCE_20261204.json）。

修复：一次读盘冻结 snapshot，链校验与 bundle 构造共用同一份字节。
本测试验证修复生效且 13 个入口无二次读盘绕过。
"""
from __future__ import annotations

import ast
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_GATE_MODULES = (
    "svagent/forensic_gates.py",
    "svagent/forensic_gates_ext.py",
    "svagent/forensic_gates_ext2.py",
    "svagent/forensic_gates_ext3.py",
    "svagent/forensic_gates_ext4.py",
    "svagent/forensic_gates_ext5.py",
    "svagent/forensic_gates_ext6.py",
    "svagent/forensic_gates_ext7.py",
    "svagent/forensic_gates_ext8.py",
    "svagent/forensic_gates_ext9.py",
    "svagent/forensic_gates_ext10.py",
)


def _boundary(trace: dict) -> None:
    assert trace.get("same_byte_sealed") is True
    assert trace["source_verification"]["same_byte_mode"] is True
    assert trace["source_verification"]["all_verified"] is True


# ---------- 静态：13 入口无验后读残留 ----------

def test_h01_all_gate_entries_use_same_byte_snapshot():
    for rel in _GATE_MODULES:
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "read_sources_snapshot" in src, rel
        assert "from_snapshot" in src, rel
        assert "EvidenceBundle.from_files" not in src, rel
        tree = ast.parse(src)
        # 每个模块至少有一个 adjudicate_* 调用 from_snapshot
        from_snap = [n for n in ast.walk(tree)
                     if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                     and n.func.attr == "from_snapshot"]
        assert from_snap, rel


def test_h01_from_files_only_defined_not_called_in_production():
    for p in (ROOT / "svagent").glob("*.py"):
        src = p.read_text(encoding="utf-8")
        assert ".from_files(" not in src, p.name


# ---------- 动态：验读哈希自洽 ----------

def test_h01_main_gate_digest_selfconsistent():
    import svagent.forensic_gates as fg
    verdict, trace = fg.adjudicate_criterion_origin_honesty()
    assert verdict.action == "ok"
    _boundary(trace)
    assert trace["source_sha256"] == trace["source_verification"]["verified_digests"]


def test_h01_ext_gate_digest_selfconsistent():
    import svagent.forensic_gates_ext as ex
    verdict, trace = ex.adjudicate_silent_failure_honesty()
    assert verdict.action == "ok"
    _boundary(trace)
    assert trace["source_sha256"] == trace["source_verification"]["verified_digests"]


def test_h01_from_files_never_invoked(monkeypatch):
    import svagent.forensic_gates as fg
    def forbidden(*args, **kwargs):
        raise AssertionError("二次读盘 from_files 被调用")
    monkeypatch.setattr(fg.EvidenceBundle, "from_files", forbidden)
    verdict, trace = fg.adjudicate_criterion_origin_honesty()
    assert verdict.action == "ok"
    _boundary(trace)


def test_h01_snapshot_mode_does_not_read_disk(monkeypatch):
    import svagent.evidence_chain as ec
    from svagent.forensics import read_sources_snapshot
    import svagent.forensic_gates as fg
    srcs = fg.default_sources("criterion")
    snap = read_sources_snapshot(srcs)

    def forbidden(self, *args, **kwargs):
        raise AssertionError("验证阶段重新读盘")
    monkeypatch.setattr(Path, "read_bytes", forbidden)
    result = ec.verify_sources(ROOT / "audit_harnesspro", srcs, snapshot=snap)
    assert result["all_verified"] is True
    assert result["same_byte_mode"] is True
    assert result["snapshot_missing"] == []
    assert result["verified_digests"] == {
        Path(p).name: hashlib.sha256(snap[str(Path(p))]).hexdigest() for p in srcs
    }


def test_h01_snapshot_missing_rejected():
    import svagent.forensic_gates as fg
    from svagent.evidence_chain import ChainIntegrityError
    with pytest.raises(ChainIntegrityError):
        fg._require_chain("criterion", True, fg.default_sources("criterion"), snapshot={})


def test_h01_injection_after_freeze_cannot_poison_trace():
    """冻结后替换磁盘证据：裁决与 trace 均只反映冻结字节，不再记录替换后哈希。"""
    import svagent.forensic_gates as fg
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        shutil.copytree(ROOT / "audit_harnesspro", tmp / "audit_harnesspro")
        old_root = fg._ROOT
        fg._ROOT = tmp
        frozen: dict[str, str] = {}
        original = fg.read_sources_snapshot

        def freeze_then_tamper(paths):
            snap = original(paths)
            for p in paths:
                pp = Path(p)
                frozen[pp.name] = hashlib.sha256(snap[str(pp)]).hexdigest()
                pp.write_bytes(pp.read_bytes() + b"\nTOCTOU_INJECT_AFTER_FREEZE\n")
            return snap

        fg.read_sources_snapshot = freeze_then_tamper
        try:
            verdict, trace = fg.adjudicate_criterion_origin_honesty()
        finally:
            fg.read_sources_snapshot = original
            fg._ROOT = old_root
    assert verdict.action == "ok"
    _boundary(trace)
    # trace 哈希 == 冻结字节哈希（而非磁盘上被注入后的哈希）
    assert trace["source_sha256"] == frozen
    assert trace["source_verification"]["verified_digests"] == frozen
    assert trace["source_verification"]["all_verified"] is True


def test_h01_legacy_verify_sources_without_snapshot_still_works():
    """无 snapshot 的旧接口保留：仍是读盘校验，兼容历史调用方。"""
    import svagent.evidence_chain as ec
    import svagent.forensic_gates as fg
    result = ec.verify_sources(ROOT / "audit_harnesspro", fg.default_sources("criterion"))
    assert result["all_verified"] is True
    assert result["same_byte_mode"] is False
    assert result["snapshot_missing"] == []
