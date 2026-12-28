# -*- coding: utf-8 -*-
"""§4S838 守卫：可恢复压缩与缺口触发机制门（FishWoWaterA 长文深研借鉴）。"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "audit_context_compaction_20261228"

from svagent import recoverable_compaction_gates as G  # noqa: E402


def _six(d):
    return {k: d[k] for k in G.EXPECTED_SIX} == G.EXPECTED_SIX and d.get("auto_accepted") is False and d.get("auto_adopt_allowed") is False


def test_01_primary_sources_and_verbatim_anchors():
    raw = AUDIT / "fxtwitter_raw.json"
    art = AUDIT / "article_full.md"
    anchors = AUDIT / "verbatim_anchors.json"
    for p in (raw, art, anchors, AUDIT / "prereg.json", AUDIT / "ablation_20261228.json",
              AUDIT / "codex_compact_token_budget.rs", AUDIT / "pi_compaction.md"):
        sidecar = AUDIT / (p.name + ".sha256")
        assert sidecar.is_file(), p.name
        expected = sidecar.read_text(encoding="utf-8").split()[0]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == expected
    d = json.loads(raw.read_text(encoding="utf-8"))
    assert d["code"] == 200 and d["tweet"]["id"] == "2137102686830899375"
    assert d["tweet"]["article"]["id"] == "2137101490087149568"
    assert len(d["tweet"]["article"]["content"]["blocks"]) == 233
    a = json.loads(anchors.read_text(encoding="utf-8"))
    assert a["total"] == len(a["anchors"]) == 29 and a["all_passed"] is True
    for x in a["anchors"]:
        src = ROOT / x["file"]
        assert hashlib.sha256(src.read_bytes()).hexdigest() == x["source_sha256"]
        assert src.read_text(encoding="utf-8").count(x["text"]) == 1
    prereg = json.loads((AUDIT / "prereg.json").read_text(encoding="utf-8"))
    assert prereg["section"] == "§4S838"
    assert prereg["acceptance"]["frozen_five_unchanged"] == [
        "b030e858", "fe56291b", "5f7a2584", "0f3ccb13", "b7a34ffd"]


def test_02_tiered_selector_cost_order_and_circuit_breaker():
    items = [
        {"id": "sys", "kind": "system", "tokens": 800, "pinned": True},
        {"id": "u1", "kind": "user", "tokens": 200, "pinned": True},
        {"id": "obs1", "kind": "observation", "tokens": 3000, "age": 9},
        {"id": "obs2", "kind": "observation", "tokens": 200, "age": 1},
    ]
    r1 = G.tiered_compaction_selector(context_items=items, budget=1500,
                                      recent_observation_keep=1)
    assert r1["tier"] == G.TIER_OBSERVATION_MASKING
    assert r1["masked_ids"] == ["obs1"] and r1["model_invocation_avoided"] is True
    assert _six(r1)
    r2 = G.tiered_compaction_selector(context_items=items, budget=1200,
                                      recent_observation_keep=1,
                                      session_notes_available=True, session_notes_tokens=100)
    assert r2["tier"] == G.TIER_REUSE_SESSION_NOTES
    r3 = G.tiered_compaction_selector(context_items=items, budget=900,
                                      recent_observation_keep=1,
                                      session_notes_available=False)
    assert r3["tier"] == G.TIER_STRUCTURED_HANDOFF
    assert r3["cache_safe_append_required"] is True
    r4 = G.tiered_compaction_selector(context_items=items, budget=900,
                                      recent_observation_keep=1, consecutive_failures=3)
    assert r4["tier"] == G.TIER_CIRCUIT_OPEN and r4["action"] == "STOP_AND_REPORT"
    assert _six(r4)


def test_03_handoff_contract_verbatim_constraints_and_explicit_omissions():
    constraints = ["临时脚本用后即删、篡改测试只在临时副本", "内核层不联网"]
    ok = G.handoff_summary_contract(
        goal="维持自进化链路", constraints=constraints, progress=["核验"],
        decisions=[{"decision": "不建 .git", "reason": "PUSH_POLICY §7", "pointer": "W0:I3"}],
        next_steps=["现场核验"], critical_context=["冻结五件套"],
        omitted=[{"item": "旧附件不可用", "pointer": "W1:I1"}],
        user_messages_verbatim=["临时脚本用后即删、篡改测试只在临时副本"],
    )
    assert ok["valid"] and ok["violations"] == []
    assert all(s in ok["summary"] for s in G.HANDOFF_SECTIONS)
    assert all(c in ok["summary"] for c in constraints)
    assert "OMITTED: 旧附件不可用 -> W1:I1" in ok["summary"]
    assert _six(ok)
    bad = G.handoff_summary_contract(
        goal="", constraints=constraints, progress=[], decisions=[{"decision": "x", "reason": ""}],
        next_steps=[], critical_context=[], omitted=[{"item": "无指针省略"}],
        user_messages_verbatim=["内核层不联网"], user_message_budget=1,
    )
    assert not bad["valid"]
    for v in ("missing_goal", "omission_0_without_pointer", "decision_0_without_reason",
              "user_message_budget_exceeded"):
        assert v in bad["violations"]


def test_04_pointer_index_literal_search_and_budget_guard():
    entries = [
        {"window_id": "W0", "item_id": "I1", "role": "user", "text": "connection refused"},
        {"window_id": "W0", "item_id": "I2", "role": "assistant", "text": "Connection Refused"},
    ]
    idx = G.build_pointer_index(entries)
    assert idx["count"] == 2
    got = G.lookup_by_id(idx, "W0", "I1")
    assert got["found"] and got["entry"]["text"] == "connection refused"
    assert _six(got)
    assert not G.lookup_by_id(idx, "W0", "I9")["found"]
    lit = G.literal_search(idx, "connection refused", budget=2)
    assert lit["total_hits"] == 1 and lit["case_sensitive"] and not lit["embedding_used"]
    assert G.literal_search(idx, "Connection Refused", budget=2)["total_hits"] == 1
    guard = G.retrieve_with_budget(idx, pointers=[("W0", "I1"), ("W0", "I2")],
                                   token_budget=1, max_fragments=1)
    assert guard["within_budget"] and len(guard["blocked"]) == 2
    assert _six(guard)
    notes = G.notes_with_addresses([{"fact_id": "a", "window_id": "W0", "item_id": "I1"},
                                    {"fact_id": "b", "text": "无地址"}])
    assert not notes["valid"] and notes["missing_address_indices"] == [1]


def test_05_gap_triggered_action_gate_environment_authority():
    idx = G.build_pointer_index([
        {"window_id": "W0", "item_id": "I1", "role": "assistant",
         "text": "测试通过（旧记录）"},
    ])
    notes = [{"fact_id": "test_state", "window_id": "W0", "item_id": "I1",
              "value": "测试通过", "note": "旧笔记"}]
    required = [{"fact_id": "test_state", "needle": "测试", "env_key": "test_state",
                 "pointer": ("W0", "I1")}]
    env = {"test_state": "测试失败"}
    r = G.gap_triggered_action_gate(
        trigger="irreversible_action", required_facts=required, context_known=set(),
        notes=notes, history_index=idx, environment=env,
    )
    # 冲突由真实环境权威消解，但必须显式记录 notes 待更新；不可逆且仍有真实缺口时才要求用户确认
    assert r["status"] == "EXECUTE"
    assert r["conflicts"][0]["authority"] == "environment"
    assert r["conflicts"][0]["notes_update_required"] is True
    assert [s["step"] for s in r["steps"]] == [
        "gap_detection", "retrieve_in_order", "verify_against_environment", "decide_action"]
    assert _six(r)
    missing_env = G.gap_triggered_action_gate(
        trigger="irreversible_action", required_facts=required, context_known=set(),
        notes=[], history_index=G.build_pointer_index([]), environment={},
    )
    assert missing_env["status"] == "CONFIRM_WITH_USER"
    assert missing_env["remaining_gaps"] == ["test_state"]
    rev = G.gap_triggered_action_gate(
        trigger="same_error_second_time", required_facts=required, context_known=set(),
        notes=[], history_index=G.build_pointer_index([]), environment={}, reversible=True,
    )
    assert rev["status"] == "CHOOSE_REVERSIBLE_ACTION"
    no_trig = G.gap_triggered_action_gate(
        trigger="every_step", required_facts=required, context_known=set(),
        notes=notes, history_index=idx, environment=env,
    )
    assert no_trig["status"] == "NO_GAP_CHECK_TRIGGER"
    ok = G.gap_triggered_action_gate(
        trigger="window_replaced", required_facts=required, context_known=["test_state"],
        notes=notes, history_index=idx, environment=env,
    )
    assert ok["status"] == "EXECUTE"


def test_06_metrics_portable_record_and_ablation_consistency():
    rounds = [{"retained_constraints": 3, "violated_constraints": 0, "recalled_decisions": 2,
               "missed_decisions": 0, "repeat_failures": 0, "recovery_tokens": 100,
               "recovery_steps": 4, "cache_read_tokens": 900, "full_input_tokens": 1000}]
    m = G.compaction_quality_metrics(rounds)
    assert m["status"] == "MEASURED" and m["constraint_retention_rate"] == 1.0
    assert m["cache_hit_rate"] == 0.9 and _six(m)
    assert G.compaction_quality_metrics([{}])["status"] == "INSUFFICIENT_DATA"
    split = G.portable_record_split({"append_only_entries": ["e1"], "notes_plain_text": ["n1"],
                                     "pointers": ["W0:I1"], "sha_sidecars": ["a.sha256"],
                                     "encrypted_compaction_item": "opaque", "cache_markers": ["c"]})
    assert "encrypted_compaction_item" in split["derived_data"]
    assert "encrypted_compaction_item" not in split["base_record"] and _six(split)
    d = json.loads((AUDIT / "ablation_20261228.json").read_text(encoding="utf-8"))
    assert d["kind"] == "deterministic_replay_not_llm_measurement" and d["rounds"] >= 3
    assert d["contract_valid"] and d["six_fields_constant"]
    assert d["arm_summary_only"]["constraint_retention_rate"] < d["arm_summary_plus_pointer_index"]["constraint_retention_rate"]
    assert d["live_facts"]["verdict"]["matches_expected"]
    assert all(v["ok"] for v in d["live_facts"]["frozen"].values())


def test_07_module_boundaries_stdlib_only_no_network_no_write():
    src = (ROOT / "svagent/recoverable_compaction_gates.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split(".")[0])
    assert mods <= {"__future__", "collections", "hashlib", "json"}
    for banned in ("urllib", "requests", "subprocess", "socket", "open(", "Path(", "os.environ"):
        assert banned not in src
    ab = (ROOT / "tools/compaction_ablation.py").read_text(encoding="utf-8")
    assert "audit_context_compaction_20261228" in ab
    for banned in ("urllib.request", "requests.get", "subprocess.run", "os.environ"):
        assert banned not in ab
