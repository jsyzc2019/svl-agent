"""见证：operational-autonomy 白名单阉割后，治理层条目会被自主格式放行（必须红）。"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

TARGET = Path(os.environ["SHIFT_LEFT_TARGET"])  # memory_distiller.py 孤立副本


def _load():
    # 把孤立副本挂成 tools.memory_distiller（相对导入 ROOT 等按副本目录算）
    repo = TARGET.parent.parent  # 临时仓根（witness 装配目录结构）
    sys.path.insert(0, str(repo))
    spec = importlib.util.spec_from_file_location("tools.memory_distiller", TARGET)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["tools.memory_distiller"] = mod
    spec.loader.exec_module(mod)
    return mod, repo


def test_witness():
    mod, repo = _load()
    kb_dir = repo / "life_kernel" / "data"
    kb_dir.mkdir(parents=True, exist_ok=True)
    shutil_src = Path(repo).parent / "knowledge_base_store.json"
    # witness 临时仓内若无 KB，造一个最小 store
    kb_path = repo / "knowledge_base_store.json"
    if not kb_path.exists():
        kb_path.write_text(json.dumps({"items": []}, ensure_ascii=False), encoding="utf-8")
    card = {"item_id": "KB-GOV-W1", "kind": "criterion", "addressable": True,
            "improvement_class": "external_discipline",
            "mechanism": "治理层测试条目（白名单外 kind）",
            "trigger": ["测试"], "action": "测试",
            "provenance": "test", "timestamp": "2026-12-31T00:00:00+00:00",
            "support": ["support sha8=abcd1234"], "evidence": "audit"}
    r = mod.ingest({"candidates": [card]}, write=True,
                   authorization_ref="operational-autonomy-2026-12-31-见证测试",
                   root=str(repo), trust_root_ack=mod.TRUST_ROOT_ACK)
    # 正确行为：白名单拦截，added 为空；被阉割副本：added 非空 → 断言失败
    assert r["added"] == [], r["added"]
    assert any(s["reason"] == "SKIP_AUTONOMY_WHITELIST" for s in r["skipped"]), r["skipped"]
