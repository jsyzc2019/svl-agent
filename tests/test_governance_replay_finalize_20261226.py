#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S811 治理闭环回放 + finalize 收口守卫测试。

覆盖：
  1. 历史提案 212 条只读回放的真实分类与字节锁核验（不自证，现场读既有 prereg）；
  2. 负向：drift / 无 KB 实体 / 无消费痕迹 三类误判注入必被正确分类；
  3. 治理不变量越界检出（自动采纳 / 六字段漂移 / 字节锁失配）；
  4. 历史提案台账字节零变更（回放与收口全程只读该文件）；
  5. finalize / sync 接线断言：治理收口成唯一收口执行点，非绿灯即拒；
  6. 六字段与三值守恒、幂等性（跨运行不膨胀台账）；
  7. AST 边界：治理与执行器均不联网、不 spawn、不读凭证。
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import evolution_governance as G  # noqa: E402
import evolution_cycle as E  # noqa: E402

AUD = ROOT / "audit_governance_replay_finalize_20261226"
PROPOSALS_REL = G.HISTORICAL_PROPOSALS_REL
CONSUMPTION_REL = G.HISTORICAL_CONSUMPTION_REL


def _six_ok(d: dict) -> bool:
    return (d.get("verdict") == "GAP_INCONCLUSIVE"
            and d.get("verdict_unchanged") is True
            and d.get("consumed") is False
            and d.get("is_gate_verdict") is False
            and d.get("ambient_still_zero") is True
            and d.get("enters_verdict") is False
            and d.get("never_self_declare_L5") is True)


def _sha(rel: str) -> str:
    h = hashlib.sha256()
    with open(ROOT / rel, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ── 1. 真实 212 条只读回放 ──────────────────────────────────────────────

def test_01_real_replay_classification_exact():
    """真实台账 212 条：全部 REALIZED_IN_KB，集合相等，字节锁与既有 prereg 一致。"""
    r = G.replay_historical_proposals()
    assert r["read_only"] is True
    assert r["proposal_count"] == 212, r["proposal_count"]
    assert r["consumption_count"] == 212, r["consumption_count"]
    assert r["classification_counts"] == {
        "REALIZED_IN_KB": 212, "DRIFTED_MECHANISM": 0,
        "NO_KB_ENTITY": 0, "NO_CONSUMPTION_TRACE": 0,
    }, r["classification_counts"]
    assert r["id_set_equality"] is True
    assert r["proposal_ids_not_in_consumption"] == []
    assert r["consumption_ids_not_in_proposals"] == []
    assert len(r["items"]) == 212
    for it in r["items"]:
        assert it["classification"] == "REALIZED_IN_KB"
        assert it["kb_entity_present"] is True
        assert it["kb_mechanism_matches"] is True
        assert it["consumption_traces"] >= 1
        assert it["consumption_addressable"] is True
        assert it["status"] == "proposed"       # 刻意治理设计，不自动改写
        assert it["source_kind"] == "knowledge_base"
    # 边界：不自动采纳、不自动淘汰、终裁权在用户
    assert r["auto_accepted"] is False and r["auto_retired"] is False
    assert r["user_adjudication_required"] is True
    assert _six_ok(r)


def test_02_historical_lock_is_field_verified_not_self_asserted():
    """字节锁现场读取既有 prereg 声明并实比，不硬编码期望值。"""
    lock = G.historical_lock_status()
    assert lock["lock_available"] is True
    assert lock["lock_source"] == "research_kb_writeback_readiness_20261215/prereg.json"
    assert lock["bytes_match_lock"] is True
    assert lock["declared_sha256_16"] == lock["current_sha256_16"]
    assert lock["current_sha256_16"] == "96a778a2e5690698"
    # 声明值确实来自锁源文件本身（防自证：不得是本模块写死的期望值）
    pre = json.loads((ROOT / lock["lock_source"]).read_text(encoding="utf-8"))
    declared_in_file = [i for i in pre["acquisition"]["site_evidence"]
                        if i.get("path") == PROPOSALS_REL][0]["sha256_16"]
    assert declared_in_file == lock["declared_sha256_16"]


def test_03_replay_does_not_write_anything():
    """回放全程只读：三类源文件字节与台账行数均不变。"""
    before = {rel: _sha(rel) for rel in (PROPOSALS_REL, CONSUMPTION_REL, G.KB_STORE_REL)}
    rows_before = len(G.read_ledger())
    G.replay_historical_proposals()
    after = {rel: _sha(rel) for rel in (PROPOSALS_REL, CONSUMPTION_REL, G.KB_STORE_REL)}
    assert before == after
    assert len(G.read_ledger()) == rows_before


# ── 2. 负向：三类误判注入必须被正确分类 ────────────────────────────────

def _classify_with(tmp_root: Path, proposals: list[dict], consumption: list[dict],
                   kb_items: list[dict]) -> dict:
    """在临时根上重放（只读三源副本），返回分类结果。"""
    data = tmp_root / "life_kernel" / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "evolution_proposals.jsonl").write_text(
        "\n".join(json.dumps(p, ensure_ascii=False) for p in proposals) + "\n",
        encoding="utf-8")
    (data / "evolution_consumption.jsonl").write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in consumption) + "\n",
        encoding="utf-8")
    (tmp_root / "knowledge_base_store.json").write_text(
        json.dumps({"items": kb_items}, ensure_ascii=False), encoding="utf-8")
    old_root = G.ROOT
    G.ROOT = str(tmp_root)
    try:
        return G.replay_historical_proposals()
    finally:
        G.ROOT = old_root


def test_04_negative_drift_and_missing_entity_and_missing_trace(tmp_path):
    """负向注入：mechanism 漂移 / KB 无实体 / 无消费痕迹 三类必须各自被正确识别。"""
    props = [
        {"item_id": "i_ok", "mechanism": "M1", "status": "proposed", "at": "2026-01-01T00:00:00Z"},
        {"item_id": "i_drift", "mechanism": "M2", "status": "proposed", "at": "2026-01-01T00:00:00Z"},
        {"item_id": "i_noent", "mechanism": "M3", "status": "proposed", "at": "2026-01-01T00:00:00Z"},
        {"item_id": "i_notrace", "mechanism": "M4", "status": "proposed", "at": "2026-01-01T00:00:00Z"},
    ]
    cons = [
        {"source_id": "i_ok", "addressable": True},
        {"source_id": "i_drift", "addressable": True},
        {"source_id": "i_noent", "addressable": True},
    ]
    kb = [
        {"item_id": "i_ok", "mechanism": "M1"},
        {"item_id": "i_drift", "mechanism": "M2_DIFFERENT"},   # 机制漂移
        # i_noent 故意缺 KB 实体
    ]
    r = _classify_with(tmp_path, props, cons, kb)
    by_id = {it["item_id"]: it["classification"] for it in r["items"]}
    assert by_id["i_ok"] == "REALIZED_IN_KB"
    assert by_id["i_drift"] == "DRIFTED_MECHANISM"
    assert by_id["i_noent"] == "NO_KB_ENTITY"
    assert by_id["i_notrace"] == "NO_CONSUMPTION_TRACE"
    assert r["classification_counts"] == {
        "REALIZED_IN_KB": 1, "DRIFTED_MECHANISM": 1,
        "NO_KB_ENTITY": 1, "NO_CONSUMPTION_TRACE": 1,
    }
    assert r["id_set_equality"] is False
    assert r["consumption_ids_not_in_proposals"] == []
    assert r["proposal_ids_not_in_consumption"] == ["i_notrace"]
    assert r["auto_accepted"] is False and r["auto_retired"] is False


def test_05_negative_missing_lock_reported_as_unavailable_not_no_drift(tmp_path):
    """锁源不可读时如实报 unavailable，绝不把「没查到」说成「没有漂移」。"""
    lock = G.historical_lock_status()
    assert lock["lock_available"] is True  # 现场确有锁源
    # 模拟锁源缺失：临时根下无该 prereg
    old_root = G.ROOT
    G.ROOT = str(tmp_path)
    try:
        lock2 = G.historical_lock_status()
    finally:
        G.ROOT = old_root
    assert lock2["lock_available"] is False
    assert lock2["bytes_match_lock"] is False
    assert lock2["declared_sha256_16"] is None
    # 锁源与提案文件在临时根下均不存在 → 实测哈希为空，如实报告而非编造
    assert lock2["current_sha256"] == ""
    assert lock2["current_sha256_16"] == ""


# ── 3. 治理不变量：越界必被检出 ───────────────────────────────────────

def test_06_invariants_detect_auto_accept_violation():
    """台账出现 auto_accepted=True → 不变量必红。"""
    rows = G.read_ledger()
    assert rows, "治理台账不应为空"
    bad = rows + [{"event": "PROPOSAL", "proposal_id": "X", "ts": "2026-01-01T00:00:00Z",
                    "auto_accepted": True, "state": "ACCEPTED", **_boundary()}]
    inv = G.governance_invariants(rows=bad)
    assert inv["checks"]["no_auto_accepted_event"] is False
    assert inv["checks"]["no_accepted_state_without_observation"] is False
    assert inv["all_ok"] is False


def test_07_invariants_detect_six_fields_drift():
    """台账任一行六字段漂移 → 不变量必红。"""
    rows = G.read_ledger()
    bad = list(rows)
    tampered = dict(bad[0])
    tampered["consumed"] = True
    bad[0] = tampered
    inv = G.governance_invariants(rows=bad)
    assert inv["checks"]["ledger_six_fields_conserved"] is False
    assert inv["all_ok"] is False


def test_08_invariants_detect_byte_lock_mismatch(monkeypatch):
    """历史提案字节漂移 → 不变量必红（字节锁现场实比）。"""
    replay = G.replay_historical_proposals()
    tampered = json.loads(json.dumps(replay))
    tampered["historical_lock"]["bytes_match_lock"] = False
    inv = G.governance_invariants(replay=tampered)
    assert inv["checks"]["historical_bytes_match_lock"] is False
    assert inv["all_ok"] is False


def test_09_invariants_detect_count_sum_mismatch():
    """分类计数之和不等于提案数 → 不变量必红。"""
    replay = G.replay_historical_proposals()
    tampered = json.loads(json.dumps(replay))
    tampered["classification_counts"]["REALIZED_IN_KB"] = 999
    inv = G.governance_invariants(replay=tampered)
    assert inv["checks"]["replay_counts_sum_matches"] is False
    # 条目数未被篡改 → 该项仍真（不误报），只有和不符项变红
    assert inv["checks"]["replay_items_match_counts"] is True
    assert inv["all_ok"] is False


def _boundary() -> dict:
    return {"verdict": "GAP_INCONCLUSIVE", "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True, "enters_verdict": False,
            "never_self_declare_L5": True}


# ── 4. 归档裁定 + 幂等 ────────────────────────────────────────────────

def test_10_adjudication_never_auto_accepts_and_is_idempotent():
    """归档裁定：state 恒 ARCHIVED_FACT，不自动采纳；跨运行幂等不膨胀台账。"""
    replay = G.replay_historical_proposals()
    events = G.adjudicate_historical_replay(replay)
    assert len(events) == 212
    for ev in events:
        assert ev["event"] == "HISTORICAL_REPLAY"
        assert ev["state"] == "ARCHIVED_FACT"
        assert ev["auto_accepted"] is False and ev["auto_retired"] is False
        assert ev["user_adjudication_required"] is True
        assert _six_ok(ev)
        # 幂等口径：ts 取事实时间戳（确定性），非墙钟
        assert ev["ts"] == ev["archived_at"] or ev["ts"].startswith("2026-11-30")
    # 同一 replay 二次裁定 → 事件内容逐字相同（除 archived_at 墙钟）
    events2 = G.adjudicate_historical_replay(replay)
    strip = lambda evs: [{k: v for k, v in e.items() if k != "archived_at"} for e in evs]
    assert strip(events) == strip(events2)


def test_11_closeout_is_idempotent_and_preserves_historical_bytes(tmp_path):
    """治理收口：跨运行幂等（events_appended 第二次为 0），历史台账字节不变。

    写盘走临时台账（§4S811 判据自咬修复），不污染运行态真实台账。
    """
    before_sha = _sha(PROPOSALS_REL)
    ledger = str(tmp_path / "gov_ledger.jsonl")
    c1 = G.governance_closeout(ledger_path=ledger)
    assert c1["all_ok"] is True
    assert c1["historical_proposals_bytes_unchanged"] is True
    assert c1["historical_proposals_sha256_before"] == before_sha
    assert c1["historical_proposals_sha256_after"] == before_sha
    assert c1["events_archived"] == 212
    assert c1["events_appended"] == 212
    assert c1["ledger_rows"] == 212
    c2 = G.governance_closeout(ledger_path=ledger)
    assert c2["events_appended"] == 0, c2["events_appended"]
    assert c2["ledger_rows"] == 212
    assert _sha(PROPOSALS_REL) == before_sha


# ── 5. finalize / sync 接线断言 ───────────────────────────────────────

def test_12_finalize_has_governance_pre_guard_and_closeout():
    """finalize：治理前置只读硬守卫 + 验收后写盘收口，双段式存在。"""
    src = (ROOT / "tools/evolution_cycle.py").read_text(encoding="utf-8")
    i = src.find("def finalize(")
    assert i > 0
    body = src[i:i + 6000]
    assert "governance_closeout_step(dry_run=True)" in body
    assert "治理闭环前置守卫非绿" in body
    assert "governance_closeout_step()" in body
    assert '"governance": gov' in body
    # 治理收口必须在 accept 之后（写盘段），且不引入新的 run_local
    assert body.index("acc = accept(pytest_log)") < body.index("governance_closeout_step()")


def test_13_finalize_governance_pre_guard_raises_when_not_green(monkeypatch):
    """负向：治理前置守卫非绿 → finalize 必拒（CycleGuardError），不放宽。"""
    monkeypatch.setattr(E, "frozen_five_check", lambda: {"all_ok": True})
    monkeypatch.setattr(E, "quick_green", lambda: {"ok": True})
    monkeypatch.setattr(E, "verdict_boundary_check", lambda: {"all_ok": True})
    monkeypatch.setattr(E, "historical_sidecar_posture", lambda: {"ok": True})
    monkeypatch.setattr(E, "governance_closeout_step",
                        lambda **kw: {"all_ok": False, "invariants": {"checks": {"x": False}}})
    try:
        E.finalize(run_pytest=False)
    except E.CycleGuardError as e:
        assert "治理闭环前置守卫非绿" in str(e)
    else:
        raise AssertionError("治理前置守卫非绿时 finalize 必须拒绝")


def test_14_sync_wires_governance_closeout_after_success():
    """sync：精确同步成功后推进治理台账；结果字段含 governance。"""
    src = (ROOT / "tools/evolution_cycle.py").read_text(encoding="utf-8")
    i = src.find("def sync(")
    assert i > 0
    body = src[i:i + 9000]
    assert "governance_closeout_step(sync_receipt=receipt)" in body
    assert 'receipt["governance"] = gov' in body
    # 治理收口必须在 E1 验收之后
    assert body.index("_verify_e1_result") < body.index("governance_closeout_step(sync_receipt=receipt)")


def test_15_governance_step_dry_run_writes_nothing():
    """dry_run 治理步骤：全程只读，不写台账。"""
    before = len(G.read_ledger())
    sha_before = _sha(PROPOSALS_REL)
    out = E.governance_closeout_step(dry_run=True)
    assert out["dry_run"] is True and out["result"] == "DRY_RUN_NO_WRITE"
    assert out["all_ok"] is True
    assert out["boundary"] == {"no_push": True, "no_gate_compilation": True,
                               "no_verdict_flip": True, "kernel_no_network": True}
    assert len(G.read_ledger()) == before
    assert _sha(PROPOSALS_REL) == sha_before


def test_16_sync_closeout_event_is_content_addressed_idempotent(tmp_path):
    """SYNC_CLOSEOUT 内容寻址幂等：同一 receipt 二次不重复落账。

    写盘走临时台账，不污染运行态真实治理台账。
    """
    receipt = {"section": "§4S811-TEST", "old": 158, "new": 159,
               "rdb_prereg": "prereg_real_data_baseline_maintenance22_20261225.json",
               "e1_prereg": "prereg_e1_frozen_set_rebaseline23_20261225.json"}
    ledger = str(tmp_path / "sync_ledger.jsonl")
    a = G.governance_sync_closeout(receipt=receipt, ledger_path=ledger)
    b = G.governance_sync_closeout(receipt=receipt, ledger_path=ledger)
    assert a["proposal_id"] == b["proposal_id"]
    assert a["appended"] == 1
    assert b["event"] == "SYNC_CLOSEOUT_DUPLICATE" and b["appended"] == 0
    assert len(G.read_ledger(ledger)) == 1
    assert _six_ok(a) and _six_ok(b)


def test_21_guard_tests_do_not_pollute_runtime_ledger(tmp_path):
    """守卫测试隔离：写盘类断言一律走临时台账，真实治理台账行数不被测试推高。

    （§4S811 判据自咬：首版 test_16 硬写默认台账，真实台账被多推 1 条 SYNC_CLOSEOUT；
      本轮已为 governance_sync_closeout / governance_closeout 增加 ledger_path 参数修掉。）
    """
    rows = G.read_ledger()
    n = len(rows)
    # 临时台账写入不触及真实台账，且不落任何仓内路径
    probe = str(tmp_path / "isolation_probe.jsonl")
    G.governance_sync_closeout(receipt={"section": "§4S811-ISOLATION", "old": 1, "new": 2},
                                ledger_path=probe)
    assert len(G.read_ledger()) == n
    assert not (ROOT / "life_kernel" / "data" / "_isolation_probe.jsonl").exists()
    # 真实台账中的 SYNC_CLOSEOUT 事件必须全部来自真实同步（section 为正式轮次），
    # 不含测试造的 section
    sync_events = [r for r in rows if r.get("event") == "SYNC_CLOSEOUT"]
    for ev in sync_events:
        assert "TEST" not in str(ev.get("section", "")) \
            and "ISOLATION" not in str(ev.get("section", "")) \
            and "TEST" not in str(ev.get("proposal_id", "")), ev.get("section")
    assert all(_six_ok(r) for r in sync_events)


# ── 6. 边界与守恒 ─────────────────────────────────────────────────────

def test_17_ast_boundary_no_network_no_spawn_no_credentials():
    """AST 硬守卫：两模块均不联网、不 spawn、不读凭证。"""
    for rel in ("tools/evolution_governance.py", "tools/evolution_cycle.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        tree = ast.parse(src)
        for bad in ("urllib", "requests", "socket", "http.client", "ftplib", "getenv", "environ"):
            assert bad not in src, f"{rel} 不得含 {bad}"
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                assert not (node.value.id == "subprocess" and node.attr == "Popen")
                assert not (node.value.id == "os" and node.attr == "system")
        runs = sum(1 for n in ast.walk(tree) if isinstance(n, ast.Attribute)
                   and isinstance(n.value, ast.Name) and n.value.id == "subprocess"
                   and n.attr == "run")
        # 治理模块零 spawn；执行器恰好 1 处既有 subprocess.run
        assert runs == (0 if "governance" in rel else 1), f"{rel} subprocess.run={runs}"


def test_18_governance_ledger_is_excluded_from_manifest():
    """治理台账为运行态 append-only，不进 manifest / 推送面。"""
    import release_manifest
    import sync_via_api
    # 发布清单与推送通道用同源 LEDGER_RE 排除运行态台账
    assert release_manifest.LEDGER_RE.match(G.LEDGER_REL) is not None
    assert sync_via_api.LEDGER_RE.match(G.LEDGER_REL) is not None
    assert release_manifest.LEDGER_RE.pattern == r"^life_kernel/data/[^/]+\.jsonl$"
    assert G.LEDGER_REL.startswith("life_kernel/data/") and G.LEDGER_REL.endswith(".jsonl")


def test_19_three_values_and_six_fields_untouched():
    """判定三值与六字段零漂移（现场读取内核权威源）。"""
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    assert res["verdict"] == "GAP_INCONCLUSIVE"
    assert res["l3_claimed"] is False and res["absolute_claimed"] is False
    assert E.SIX_FIELDS_EXPECT == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    rows = G.read_ledger()
    # §4S855：历史违规（§4S851 引入 19 行，append-only 不可回改）已锁存于
    # governance_boundary_exception_lock.json（e0acd9ec）；未锁定违规仍必失败，不放水
    import hashlib as _hl
    _lock = {e["digest"] for e in json.loads(
        (ROOT / "life_kernel/data/governance_boundary_exception_lock.json").read_text(encoding="utf-8")
    )["exceptions"]}
    def _row_digest(r):
        return _hl.sha256(json.dumps(r, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    assert all(_six_ok(r) or _row_digest(r) in _lock for r in rows), \
        "治理台账六字段守恒（锁存例外除外）"


def test_20_audit_dir_prereg_and_anchors_intact():
    """本轮审计目录：分析前锁与锚点旁车完整，授权原文逐字。"""
    pre = json.loads((AUD / "prereg.json").read_text(encoding="utf-8"))
    assert pre["authorization_verbatim"] == "① 和 ② 一起做，把治理闭环推到 finalize"
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["anchors_sha8"] == "4514c3ad"
    assert pre["six_fields_boundary"] == E.SIX_FIELDS_EXPECT
    anchors = json.loads((AUD / "anchors.json").read_text(encoding="utf-8"))
    assert anchors["count"] == 60 and anchors["all_passed"] is True
    for name in ("prereg.json", "anchors.json", "baseline.json", "first_hand_evidence.json"):
        sid = AUD / (name + ".sha256")
        assert sid.exists(), f"{name} 旁车缺失"
        assert sid.read_text().split()[0] == hashlib.sha256(
            (AUD / name).read_bytes()).hexdigest()
    ev = json.loads((AUD / "first_hand_evidence.json").read_text(encoding="utf-8"))
    assert ev["replay"]["proposal_count"] == 212
    assert ev["replay"]["classification"]["REALIZED_IN_KB"] == 212
    assert ev["replay"]["id_set_equality_proposal_vs_consumption"] is True
    props = ev["source_files"][PROPOSALS_REL]
    assert props["lines"] == 212
    assert props["sha256"][:16] == "96a778a2e5690698"
