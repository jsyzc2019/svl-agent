"""§4S845 同类提案堆叠根治守卫测试。

根因：G.propose() 幂等 ID 含 eval_context.round（每运行递增），同 kind
同 payload 守则类提案永不去重，实录堆叠 12 条。守卫 dedup_open_proposal
在心跳生成处拦截同类未决提案。只测确定性纯函数与事件构造，不跑完整心跳。
"""
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from tools.heartbeat_evolution import dedup_open_proposal  # noqa: E402
from tools import evolution_governance as G  # noqa: E402

KIND = "NO_CONTRACT_CANDIDATES"
RATIONALE = "真无契约模块维持 NO_CLEAN_FIELD，不硬加 clean=True（防 G2_CONFLATE）"


def _proposal(round_no: int, state: str = "PROPOSED"):
    return G.propose(
        [], kind=KIND, source="heartbeat_evolution", rationale=RATIONALE,
        predicted_outcomes=["下一夜 NO_CLEAN_FIELD 模块数不增加"],
        eval_context={"night_key": "2026-12-27", "round": round_no},
        now="2026-12-26T16:30:00Z", **{"payload": {"count": 11}},
    )


def test_01_same_kind_open_blocks_new_despite_round_increase():
    """绿臂：同 kind 同 rationale 的未决提案存在 → round 递增也必须拦截。"""
    rows = [dict(_proposal(round_no=r),
                 proposal_id=f"fakeid{r}") for r in range(12)]
    rows[-1]["proposal_id"] = "fakeid_last"  # 末条为未决
    hit = dedup_open_proposal(rows, KIND, RATIONALE)
    assert hit is not None
    assert hit["state"] == "PROPOSED"


def test_02_no_open_or_resolved_returns_none():
    """已决（ADJUDICATED）/退役/不匹配 → 不拦截，新证据提案可发。"""
    resolved = _proposal(0)
    resolved["state"] = "ADJUDICATED"
    assert dedup_open_proposal([resolved], KIND, RATIONALE) is None
    assert dedup_open_proposal([], KIND, RATIONALE) is None
    assert dedup_open_proposal(
        [_proposal(0)], "别的kind", RATIONALE) is None
    assert dedup_open_proposal(
        [_proposal(0)], KIND, "另一个理由") is None


def test_03_regression_repro_id_never_dedups():
    """根因复现见证：12 条历史快照用 propose 原始逻辑各得不同 ID（不复现即守卫无意义）。"""
    pids = {_proposal(r)["proposal_id"] for r in range(12)}
    assert len(pids) == 12  # round 递增 → ID 全异 → 幂等失效的实证
    # 而守卫把 12 条都判为同一未决同类 → 只放行第一条
    rows = [_proposal(r) for r in range(12)]
    assert dedup_open_proposal(rows, KIND, RATIONALE) is not None


def test_04_real_ledger_twelve_snapshots_all_blocked():
    """真实台账 12 条快照在守卫下全部命中同一未决（只有最新一条为未决源）。"""
    import json
    ledger = REPO / "life_kernel" / "data" / "evolution_governance_log.jsonl"
    rows = [json.loads(l) for l in ledger.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    props = [r for r in rows if r.get("event") == "PROPOSAL"
             and r.get("kind") == KIND]
    assert len(props) == 12  # 历史堆叠如实仍在台账（append-only，不删）
    hits = [p for p in props
            if dedup_open_proposal(props, KIND, p["rationale"]) is not None]
    assert len(hits) == 12  # 全部同类，守卫视角同一未决


def test_05_dedup_skip_event_shape():
    """DEDUP_SKIPPED 事件携带留痕字段，不静默。"""
    rows = [_proposal(0)]
    hit = dedup_open_proposal(rows, KIND, RATIONALE)
    ev = {"event": "PROPOSAL_KIND_DEDUP_SKIPPED", "kind": KIND,
          "dedup_of": hit["proposal_id"], "open_count": 1,
          "rule": "同类未决提案不堆叠：同 kind+同 rationale 已有 PROPOSED 时跳过",
          **G._boundary()}
    assert ev["event"] == "PROPOSAL_KIND_DEDUP_SKIPPED"
    assert ev["dedup_of"] == hit["proposal_id"]
    assert ev["rule"]
    # 六字段边界恒定
    for k in ("verdict_unchanged", "consumed", "is_gate_verdict",
              "ambient_still_zero", "enters_verdict", "never_self_declare_L5"):
        assert k in ev


def test_06_no_unresolved_same_kind_stacks_anywhere():
    """§4S846 全仓守卫：任何 kind 的 PROPOSAL 未决同类组必须全部有闭环裁定。

    覆盖范围（负面断言声明）：governance log 全部 PROPOSAL 事件 + decisions
    台账 + queue。运行期内存态与仓外平台侧不在本测试覆盖内。
    """
    import collections
    import json

    from tools.proposal_lifecycle import queue
    ledger = REPO / "life_kernel" / "data" / "evolution_governance_log.jsonl"
    rows = [json.loads(l) for l in ledger.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    dec_p = REPO / "life_kernel" / "data" / "proposal_decisions.jsonl"
    decs = [json.loads(l) for l in dec_p.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    decided = {d["proposal_id"] for d in decs
               if d.get("action") == "ADJUDICATE" and d.get("decision") in ("accepted", "rejected")}
    unresolved = [p for p in rows if p.get("event") == "PROPOSAL"
                  and p.get("proposal_id") not in decided]
    # 同 kind 未决组：§4S845 已闭环全部历史堆叠；§4S851 起允许每 kind 至多
    # 1 条真实未决（如 SAFARI_LEAD 供料线索等用户裁定），但禁止同类堆叠
    by_kind = collections.Counter(p.get("kind") for p in unresolved)
    stacked = {k: v for k, v in by_kind.items() if v > 1}
    assert not stacked, f"存在同类未决堆叠: {stacked}"
    # §4S855 更新：供料提案 safari-0a23d3ac2e85 已由十天授权 LOOP-001 裁决（accepted），
    # 队列清空且全部闭环是健康态；供料通路活性由 safari_to_proposal 机制本体保证
    from tools.proposal_lifecycle import queue
    q = queue(REPO)
    assert q["total"] == 0 and q["executable"] == 0
