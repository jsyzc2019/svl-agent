"""见证：审计目录排除阉割后，audit 目录假见证测试计入全局计数（必须红）。

在 witness 临时仓根构造两类假文件：audit_fake_x/test_probe.py（应被排除）
与 tools_test/test_probe.py（应计入）。绿臂=只计后者；红臂（阉割排除）=两者都计。
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path

spec = importlib.util.spec_from_file_location("target_gate", os.environ["SHIFT_LEFT_TARGET"])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

BODY = "import os\nx = spec_from_file_placeholder\n"  # 无关占位


def test_witness(tmp_path=None):
    import tempfile
    root = Path(mod._ROOT)  # 副本的 _ROOT 即 witness 装配根
    real_dir = root / "kernel_impl_tests"
    audit_dir = root / "audit_fake_20261231"
    real_dir.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)
    payload = ("from importlib.util import spec_from_file_location\n"
               "# kernel related commentary\n")
    (real_dir / "test_probe.py").write_text(payload, encoding="utf-8")
    (audit_dir / "test_probe.py").write_text(payload, encoding="utf-8")
    found = mod._loading_tests_recomputed()
    names = [f for f in found]
    assert any("kernel_impl_tests" in f for f in found), found
    assert not any("audit_fake" in f for f in found), found
