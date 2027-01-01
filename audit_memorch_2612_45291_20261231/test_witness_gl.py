"""GL 见证：空转候选判定阉割后 test 必红（SHIFT_LEFT_TARGET 机制）。"""
from __future__ import annotations

import importlib.util
import os

spec = importlib.util.spec_from_file_location("target_gate", os.environ["SHIFT_LEFT_TARGET"])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_witness():
    idle = mod.failure_lift([{"flagged": True, "failed": True},
                             {"flagged": True, "failed": False},
                             {"flagged": False, "failed": True},
                             {"flagged": False, "failed": False}])
    assert idle["status"] == "IDLE_CANDIDATE" and idle["lift"] == 1.0, idle
