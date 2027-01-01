"""MUP 见证测试：经 SHIFT_LEFT_TARGET 导入被测模块（shift_left witness 机制）。"""
from __future__ import annotations

import json
import os
from pathlib import Path

TARGET = os.environ["SHIFT_LEFT_TARGET"]


def _load():
    import importlib.util
    spec = importlib.util.spec_from_file_location("target_gate", TARGET)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_witness():
    import tempfile
    mod = _load()
    root = Path(tempfile.mkdtemp())
    (root / "authoritative_state.json").write_text(
        json.dumps({"note": "based on KB-EXT-OFI-01"}), encoding="utf-8")
    r = mod.scan_judgement_surface(root, ["authoritative_state.json"])
    assert r["status"] == "SHADOW_LEAK" and r["leak_count"] == 1, r
    clean = mod.scan_judgement_surface(root, ["nonexistent.json"])
    assert clean["missing_files"] == ["nonexistent.json"], clean
