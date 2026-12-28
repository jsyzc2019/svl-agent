# -*- coding: utf-8 -*-
"""§4S839 红→绿见证用例：同一检查在修复前失败、修复后通过。

由 tools/shift_left.py witness 在临时目录分别对 with_fix / without_fix 两个
模块副本运行；本文件不是普通仓内测试（不会被 pytest 全量收集，文件名亦非 test_*.py
之外的收集路径只在 audit 目录下）。
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path


def _load_target():
    target = Path(os.environ["SHIFT_LEFT_TARGET"])
    spec = importlib.util.spec_from_file_location("shift_left_target", target)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _record(without: str, with_fix: str, wf_rc: int, fx_rc: int) -> dict:
    return {
        "defect": "endpoint 漏 permission check",
        "caught_at": "human_review",
        "check_kind": "unit_guard",
        "check_ref": "tests/test_endpoint_permissions.py",
        "witness": {
            "without_fix": without,
            "with_fix": with_fix,
            "without_fix_exit_code": wf_rc,
            "with_fix_exit_code": fx_rc,
            "command": "pytest -q tests/test_endpoint_permissions.py",
        },
    }


def test_requires_red_witness():
    mod = _load_target()
    # 修复前就通过 -> 该「检查」什么也没证明，必须拒绝
    bad = _record("passed", "passed", 0, 0)
    w = mod.validate_witness(bad["witness"])
    assert w["status"] == "WITNESS_MISSING_RED", w
    assert w["witness_proven"] is False
    rec = mod.validate_record(bad)
    assert rec["status"] == "REJECTED", rec
    assert "witness:WITNESS_MISSING_RED" in rec["reasons"], rec

    # 真实红→绿才是检查；正对照必须被接受
    good = _record("failed", "passed", 1, 0)
    assert mod.validate_witness(good["witness"])["status"] == "WITNESS_PROVEN"
    ok = mod.validate_record(good)
    assert ok["status"] == "ACCEPTED", ok
    assert ok["red_green_proven"] is True
