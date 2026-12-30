# -*- coding: utf-8 -*-
"""§4S844 提案采纳通路测试：无授权拒绝（红臂）+ 归档幂等 + 幽灵拒绝 + 采纳追踪。"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import pytest  # noqa: E402

from tools.proposal_lifecycle import (  # noqa: E402
    AUTH_PATTERN,
    adjudicate,
    archive_inexecutable,
    inventory,
    queue,
)


def test_01_inventory_three_sources():
    inv = inventory(REPO)
    assert inv["kb_replay_batch"]["total"] == 212
    assert inv["kb_replay_batch"]["executable"] == 0     # 知识句回放不可执行（机械判据）
    # §4S851 起供料与闭环提案持续入账（SAFARI_LEAD、ADJUDICATE_BATCH_INTERFACE）
    kinds = inv["governance_proposals"].get("kinds") or []
    assert inv["governance_proposals"]["total"] >= 12
    if kinds:
        assert any("SAFARI_LEAD" in str(k) for k in kinds)
        assert any("ADJUDICATE_BATCH_INTERFACE" in str(k) for k in kinds)
    assert inv["improvement_proposals"]["total"] == 3
    assert inv["auto_adopt_allowed"] is False


def test_02_archive_batch_and_idempotent():
    r1 = archive_inexecutable(REPO)
    assert r1["count"] == 212
    r2 = archive_inexecutable(REPO)
    assert r2["status"] == "DUPLICATE"                   # 幂等：同 digest 只落一次
    # 原始台账逐字不动（append-only 纪律）
    rows = [json.loads(l) for l in
            (REPO / "life_kernel/data/evolution_proposals.jsonl").read_text().splitlines()]
    assert len(rows) == 212 and all(r["status"] == "proposed" for r in rows)


def test_03_adjudicate_requires_authorization():
    """红臂：无授权/授权格式不符 → SystemExit，且不产生任何写入。"""
    dec_p = REPO / "life_kernel/data/proposal_decisions.jsonl"
    before = dec_p.read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        adjudicate("4ef7e92a4cb86132", "accepted", "", root=REPO)
    with pytest.raises(SystemExit):
        adjudicate("4ef7e92a4cb86132", "accepted", "我觉得可以", root=REPO)
    with pytest.raises(SystemExit):
        adjudicate("4ef7e92a4cb86132", "accepted", "agent-自动-2026-12-29", root=REPO)
    assert dec_p.read_text(encoding="utf-8") == before   # 零写入


def test_04_adjudicate_ghost_proposal_rejected():
    with pytest.raises(SystemExit):
        adjudicate("deadbeefdeadbeef", "accepted",
                   "user-裁定-2026-12-29-测试", root=REPO)


def _tmp_repo(tmp_path: Path, n_proposals: int = 12) -> Path:
    """隔离合成仓：12 条同 kind 同 payload 的 governance 提案（不复现历史台账）。"""
    gov = tmp_path / "life_kernel" / "data" / "evolution_governance_log.jsonl"
    gov.parent.mkdir(parents=True, exist_ok=True)
    rows = [{
        "event": "PROPOSAL",
        "proposal_id": f"syn{i:08d}0000",
        "ts": "2026-12-26T16:30:00Z",
        "state": "PROPOSED",
        "kind": "NO_CONTRACT_CANDIDATES",
        "source": "heartbeat_evolution",
        "rationale": "真无契约模块维持 NO_CLEAN_FIELD，不硬加 clean=True（防 G2_CONFLATE）",
        "predicted_outcomes": ["下一夜 NO_CLEAN_FIELD 模块数不增加"],
        "evaluation_context": {"night_key": "2026-12-27", "round": i},
        "payload": {"count": 11, "modules": ["m1", "m2", "m3", "m4", "m5"]},
    } for i in range(n_proposals)]
    gov.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n"
                           for r in rows), encoding="utf-8")
    return tmp_path


def test_05_adjudicate_rejected_decision_records(tmp_path):
    """rejected 裁定走通（隔离合成仓，与真实台账裁定进度解耦）。"""
    repo = _tmp_repo(tmp_path)
    q = queue(repo)
    assert q["total"] == 12 and q["executable"] == 12
    first_id = None
    for line in q["text"].splitlines():
        if line.startswith("## 1. "):
            first_id = line.split()[2]      # "## 1. <id> (...)": 第 3 个词才是 id
    assert first_id
    r = adjudicate(first_id, "rejected", "user-裁定-2026-12-29-同类重复降噪测试",
                   note="同 kind 重复 12 条，择一裁定即可", root=repo)
    assert r["decision_record"]["status"] == "APPENDED"
    # 幂等：同 digest 重放 DUPLICATE
    r2 = adjudicate(first_id, "rejected", "user-裁定-2026-12-29-同类重复降噪测试",
                    note="同 kind 重复 12 条，择一裁定即可", root=repo)
    assert r2["decision_record"]["status"] == "DUPLICATE"
    # 已裁定 id 从 queue 退出
    q2 = queue(repo)
    assert first_id not in q2["text"]
    assert q2["total"] == 11


def test_06_queue_groups_recurring_and_auth_pattern(tmp_path):
    repo = _tmp_repo(tmp_path)
    q = queue(repo)
    assert q["groups"] < q["total"]          # 同类合并生效（12 → 少于 12 组）
    assert AUTH_PATTERN.match("user-裁定-2026-12-29-主题")
    assert not AUTH_PATTERN.match("agent-自动-2026-12-29")
    assert not AUTH_PATTERN.match("user-裁定-2026-13-99")
