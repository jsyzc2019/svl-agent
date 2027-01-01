"""CA 见证：非法轴校验阉割后 test 必红（SHIFT_LEFT_TARGET 机制）。"""
from __future__ import annotations

import importlib.util
import os

spec = importlib.util.spec_from_file_location("target_gate", os.environ["SHIFT_LEFT_TARGET"])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_witness():
    try:
        mod.validate_axis("nonsense")
        raise AssertionError("unregistered axis must raise ValueError")
    except ValueError:
        pass
