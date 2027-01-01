"""KB 写回授权语义同步守卫（§4S901 治理变更：operational-autonomy 封闭白名单）。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from tools.memory_distiller import (
    AUTONOMY_ALLOWED,
    AUTONOMY_PATTERN,
    AUTH_PATTERN,
    ingest,
)

AUTH_U = "user-裁定-2026-12-31-测试"
AUTH_A = "operational-autonomy-2026-12-31-用户裁定外部精研KB写回属自主操作范畴"


def _card(item_id="KB-EXT-T-01", sha="a" * 8):
    return {"item_id": item_id, "kind": "external_finding", "addressable": True,
            "improvement_class": "external_discipline",
            "mechanism": "测试判据卡 %s" % item_id,
            "trigger": ["测试"], "action": "测试动作",
            "provenance": "test:local", "timestamp": "2026-12-31T00:00:00+00:00",
            "support": ["support sha8=%s" % sha], "evidence": "audit"}


def test_01_auth_patterns():
    assert AUTH_PATTERN.match(AUTH_U)
    assert AUTONOMY_PATTERN.match(AUTH_A)
    assert not AUTONOMY_PATTERN.match("operational-autonomy-2026-13-99-坏日期")
    assert not AUTONOMY_PATTERN.match("agent-自动-2026-12-31")
    assert not AUTONOMY_PATTERN.match(AUTH_U) and not AUTH_PATTERN.match(AUTH_A)


def _tmp_kb(tmp_path: Path):
    import tools.memory_distiller as md
    root = tmp_path / "repo"
    (root / "life_kernel" / "data").mkdir(parents=True)
    shutil.copy("knowledge_base_store.json", root / "knowledge_base_store.json")
    return str(root), md


def test_02_autonomy_whitelist_external_finding_ok(tmp_path):
    root, md = _tmp_kb(tmp_path)
    r = ingest({"candidates": [_card()]}, write=True,
               authorization_ref=AUTH_A, root=root,
               trust_root_ack=md.TRUST_ROOT_ACK)
    assert len(r["added"]) == 1 and r["added"][0]["item_id"] == "KB-EXT-T-01"


def test_03_autonomy_blocked_for_governance_kind(tmp_path):
    root, md = _tmp_kb(tmp_path)
    bad = _card("KB-GOV-01")
    bad["kind"] = "criterion"  # 治理层/判据类不在白名单
    r = ingest({"candidates": [bad]}, write=True,
               authorization_ref=AUTH_A, root=root,
               trust_root_ack=md.TRUST_ROOT_ACK)
    assert r["added"] == []
    assert any(s["reason"] == "SKIP_AUTONOMY_WHITELIST" for s in r["skipped"])


def test_04_user_ruling_still_covers_all_kinds(tmp_path):
    root, md = _tmp_kb(tmp_path)
    bad = _card("KB-GOV-02")
    bad["kind"] = "criterion"
    r = ingest({"candidates": [bad]}, write=True,
               authorization_ref=AUTH_U, root=root,
               trust_root_ack=md.TRUST_ROOT_ACK)
    assert len(r["added"]) == 1  # user-裁定不设白名单


def test_05_bad_auth_refused(tmp_path):
    root, md = _tmp_kb(tmp_path)
    with pytest.raises(SystemExit):
        ingest({"candidates": [_card()]}, write=True,
               authorization_ref="agent-自动-2026-12-31", root=root,
               trust_root_ack=md.TRUST_ROOT_ACK)
