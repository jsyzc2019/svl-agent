# -*- coding: utf-8 -*-
"""§4S851 采纳通路全链测试：SAFARI 供料转化 + 批量裁定 + 闭环示范守卫。"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from tools.safari_to_proposal import (  # noqa: E402
    build_leads, match_mechanism_words, pick_picked_entries,
)
from tools.proposal_lifecycle import adjudicate_batch, adjudicate  # noqa: E402

AUTH = "user-裁定-2026-12-29-交钥匙打通采纳通路全链"


def _tmp_heartbeat(tmp_path: Path, rows: list[dict]) -> Path:
    rel = tmp_path / "life_kernel" / "data" / "heartbeat_evolution_log.jsonl"
    rel.parent.mkdir(parents=True, exist_ok=True)
    rel.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                   encoding="utf-8")
    (tmp_path / "life_kernel" / "data" / "evolution_governance_log.jsonl").write_text("")
    return tmp_path


def _safari_row(arxiv_id: str, title: str, summary: str, sha: str = "a" * 64):
    return {
        "action_kind": "SAFARI", "status": "SUCCESS", "ts": "2026-12-28T15:03:37Z",
        "night_key": "2026-12-29",
        "evidence": {"picked_entry": {"id": arxiv_id, "title": title,
                                      "published": "2026-12-24T18:59:54Z",
                                      "summary_excerpt": summary},
                     "source_sha256": sha},
    }


def test_01_mechanism_word_match_verbatim():
    hits = match_mechanism_words("We improve agent gates via LLM feedback")
    words = {h["word"] for h in hits}
    assert {"agent", "gate", "LLM", "feedback"} <= words
    assert all(h["anchor"] for h in hits)              # 逐字锚点留痕
    assert match_mechanism_words("today the weather is nice") == []


def test_02_safari_to_proposal_fail_honest():
    """命中→PROPOSED 带一手源；零命中→如实拒绝；同 id→幂等拒绝。"""
    rows = [
        _safari_row("http://arxiv.org/abs/1111.11111v1",
                    "Recursive Self-Improvement of LLM Agents",
                    "a benchmark for gate criterion verification", sha="b" * 64),
        _safari_row("http://arxiv.org/abs/2222.22222v1",
                    "A New Recipe for Apple Pie",
                    "we bake apples with sugar and cinnamon", sha="c" * 64),
    ]
    root = _tmp_heartbeat(Path(str(Path(__file__).parent / "_noop_") or "."), rows) \
        if False else None
    # 直接用 tmp_path 的替代：手工目录
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _tmp_heartbeat(Path(td), rows)
        r = build_leads(root)
        assert r["generated"] == 1 and r["picked_total"] == 2
        assert r["rejected"][0]["reason"] == "REJECTED_NO_MECHANISM_MATCH"
        gov = [json.loads(l) for l in (root / "life_kernel/data/evolution_governance_log.jsonl")
               .read_text(encoding="utf-8").splitlines() if l.strip()]
        lead = gov[-1]
        assert lead["kind"] == "SAFARI_LEAD" and lead["state"] == "PROPOSED"
        assert lead["payload"]["arxiv_id"].endswith("1111.11111v1")
        assert lead["payload"]["source_sha256"] == "b" * 64     # 一手源 SHA
        assert lead["payload"]["mechanism_hits"]                # 逐字锚点
        assert "PROPOSED" in lead["payload"]["authorization_source"] or "另行裁定" in \
            lead["payload"]["authorization_source"]
        # 幂等：复跑零新增
        r2 = build_leads(root)
        assert r2["generated"] == 0


def test_03_adjudicate_batch_mixed_and_guards():
    """批量：有效 id 落 APPENDED、幽灵 id REFUSED；同批重放全 DUPLICATE。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        gov = root / "life_kernel" / "data" / "evolution_governance_log.jsonl"
        gov.parent.mkdir(parents=True, exist_ok=True)
        base = {"event": "PROPOSAL", "state": "PROPOSED",
                "kind": "K", "source": "t", "rationale": "r",
                "predicted_outcomes": ["p"], "payload": {},
                "evaluation_context": {"round": 0}}
        ids = []
        buf = ""
        for i in range(3):
            pid = f"batch{i:08d}0000"
            ids.append(pid)
            buf += json.dumps({**base, "proposal_id": pid}, ensure_ascii=False) + "\n"
        gov.write_text(buf, encoding="utf-8")
        r = adjudicate_batch(ids + ["deadbeefdeadbeef"], "rejected", AUTH,
                             note="批量降噪", root=root)
        assert r["appended"] == 3 and r["refused"] == 1
        assert r["results"][3]["status"] == "REFUSED"
        # 重放：全 DUPLICATE（幂等）
        r2 = adjudicate_batch(ids, "rejected", AUTH, note="批量降噪", root=root)
        assert r2["duplicate"] == 3 and r2["appended"] == 0
        # 状态转移事件落 governance（CAP 通路根治证据）
        rows = [json.loads(l) for l in gov.read_text(encoding="utf-8").splitlines()
                if l.strip()]
        trans = [x for x in rows if x.get("event") == "PROPOSAL_STATE_TRANSITION"]
        assert len(trans) == 3 and all(t["to_state"] == "REJECTED" for t in trans)


def test_04_adjudicate_batch_requires_authorization():
    """批量接口语义=逐条拒绝不中断：无授权 → 全 REFUSED 且 decisions 零写入。"""
    import tempfile
    root = Path(tempfile.mkdtemp())
    gov = root / "life_kernel" / "data" / "evolution_governance_log.jsonl"
    gov.parent.mkdir(parents=True, exist_ok=True)
    pid = "auth00000000000"
    gov.write_text(json.dumps(
        {"event": "PROPOSAL", "proposal_id": pid, "state": "PROPOSED",
         "kind": "K", "source": "t", "rationale": "r",
         "predicted_outcomes": ["p"], "payload": {},
         "evaluation_context": {"round": 0}}, ensure_ascii=False) + "\n",
        encoding="utf-8")
    r = adjudicate_batch([pid], "accepted", "", root=root)
    assert r["refused"] == 1 and r["appended"] == 0
    assert "授权" in r["results"][0]["reason"] or "authorization" in r["results"][0]["reason"].lower()
    dec = root / "life_kernel" / "data" / "proposal_decisions.jsonl"
    assert not dec.exists()   # 零写入（红线守卫在批量路径同样生效）


def test_05_real_closure_evidence():
    """真实仓闭环先例守卫：钥匙提案 accepted + 状态收敛 + 采纳追踪 + 供料提案在册。"""
    dec = [json.loads(l) for l in (REPO / "life_kernel/data/proposal_decisions.jsonl")
           .read_text(encoding="utf-8").splitlines() if l.strip()]
    rec = [d for d in dec if d.get("proposal_id") == "6d8c7c6497a896c0"
           and d.get("decision") == "accepted"]
    assert rec and rec[0]["authorization_ref"] == AUTH
    gov = [json.loads(l) for l in (REPO / "life_kernel/data/evolution_governance_log.jsonl")
           .read_text(encoding="utf-8").splitlines() if l.strip()]
    trans = [t for t in gov if t.get("event") == "PROPOSAL_STATE_TRANSITION"
             and t.get("proposal_id") == "6d8c7c6497a896c0"
             and t.get("to_state") == "ACCEPTED"]
    assert trans, "闭环提案状态未收敛"
    leads = [p for p in gov if p.get("kind") == "SAFARI_LEAD"
             and p.get("state") == "PROPOSED"]
    assert leads, "SAFARI 供料提案丢失"
    ado = [a for a in (REPO / "life_kernel/data/improvement_adoptions.jsonl")
           .read_text(encoding="utf-8").splitlines() if a.strip()]
    tracked = [json.loads(a) for a in ado
               if json.loads(a).get("proposal_id") == "6d8c7c6497a896c0"
               and json.loads(a).get("status") == "adopted"]
    assert tracked, "采纳追踪行缺失"
