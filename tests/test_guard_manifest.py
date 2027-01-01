# -*- coding: utf-8 -*-
"""G2 守卫清单在位守卫（用户裁定 2026-12-31，对标 OpenFactory safety 行）。

tools/guard_manifest.json 列出的守卫文件任一被删 → 本测试红，
直到有人带着理由（账本留痕）更新清单。静默删除被拦截。
红→绿见证：audit_openfactory_20261231/witness_run_g2_guard_manifest.json
"""
from __future__ import annotations

import json
from pathlib import Path

from svagent.guard_manifest_gate import FROZEN_MEMBERSHIP_FORBIDDEN, check_file

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tools" / "guard_manifest.json"


def test_guard_manifest_exists_and_valid():
    d = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert d["schema"] == "guard-manifest/v1"
    assert d["count"] == len(d["guards"]), "count 与 guards 列表不一致"


def test_all_guarded_files_present():
    r = check_file(root=ROOT)
    assert r["status"] == "ALL_PRESENT", f"守卫文件被静默删除（须带理由更新 guard_manifest.json）: {r['missing']}"


def test_manifest_covers_critical_wiring():
    """清单须覆盖关键接线面：CI、冻结守卫、推送通路、shift-left、KB 信任根。"""
    d = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for must in ("tools/status.py", "tools/forbidden_guard.py", "tools/shift_left.py",
                 "tools/sync_via_api.py", "svagent/knowledge_base.py",
                 ".github/workflows/ci.yml"):
        assert must in d["guards"], f"关键守卫 {must} 不在清单内"


def test_no_frozen_files_in_manifest():
    """冻结面五件套由 --quick 字节锁另行把守，清单不得重复（职责分离）。"""
    d = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert not (FROZEN_MEMBERSHIP_FORBIDDEN & set(d["guards"])), \
        "冻结面文件不应进在位清单（字节锁已覆盖）"
