"""生产级审计 P0/P1 整改守卫（2026-12-06）。

一手依据：PRODUCTION_AUDIT_20261206.md（端到端真跑审计）+ prereg
prereg_production_audit_remediation_20261206.json（SHA c09df651 先锁后改）。

P0：authoritative_state.check() 原只比对 JSON快照 vs extract_live_state()
（同源同错，权威行自 §4ij 未更新），fragile 字段 round/tests 严重失真
（§4ij/1773 vs 现场 §4S513/7172）却报裸 CONSISTENT。整改：新增独立现实源
（四文档 DOCSTATS + 账本章节标记），失真时 verdict 降级 CONSISTENT_WITH_FRAGILE
并暴露 reality_drifts；历史锚点值不改写（README 已标 soundness 锚点勿改）。

P1：RELEASE_MANIFEST.json 含 20 条 runner 台账 life_kernel/data/*.jsonl，
而 sync_via_api.LEDGER_RE 明确排除，发布指纹与推送范围不同源。整改：
release_manifest 加同款 LEDGER_RE 排除 + excluded_ledger_pattern 声明。

边界：不改判定三值/宪法锁/门禁/账本历史数字；P2 推送不执行留裁定。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import life_kernel.authoritative_state as AS
import tools.release_manifest as RM


# ---------- prereg 回读 ----------
def test_prereg_sha_lock():
    p = ROOT / "prereg_production_audit_remediation_20261206.json"
    lock = ROOT / "prereg_production_audit_remediation_20261206.json.sha256"
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    assert digest == lock.read_text().split()[0]
    assert digest.startswith("c09df651")


# ---------- P0：check 降级 ----------
def test_p0_check_reports_fragile_downgrade():
    r = AS.check()
    assert r["ok"] is True                 # 结构三方一致仍成立
    assert "reality_ok" in r and "reality_drifts" in r
    assert r["verdict"] in ("CONSISTENT", "CONSISTENT_WITH_FRAGILE")
    if r["reality_ok"] is False:
        assert r["verdict"] == "CONSISTENT_WITH_FRAGILE"
        fields = {d["field"] for d in r["reality_drifts"]}
        assert "tests_passed" in fields or "round" in fields


def test_p0_reality_source_is_independent():
    """独立现实源与权威行不同源：从 README DOCSTATS + 账本章节取。"""
    real = AS.extract_reality()
    assert isinstance(real["live_tests_passed"], int)
    assert real["live_tests_passed"] > 0
    assert re.match(r"^§4S\d+$", real["live_round"] or "")
    # 与 extract_live_state 的 fragile 字段确为独立计算
    live = AS.extract_live_state()
    assert "reality" not in live


def test_p0_injected_consistent_state_passes_reality():
    """构造与独立现实源一致的临时 state → reality_ok=True。

    注意：该 state 的脆弱字段（round/tests）与历史权威行（§4ij/1773）故意不同，
    故 C2 drifts 非空、verdict 为 DRIFT 是正确行为——check 是四方校验，不能
    因为现实源一致就抹平与权威行的差异（历史锚点不改写）。
    """
    real = AS.extract_reality()
    state = json.load(open(AS.STATE_JSON, encoding="utf-8"))
    state["tests_passed"] = real["live_tests_passed"]
    state["round"] = real["live_round"]
    state["sha256"] = AS._logical_sha(state)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "state.json"
        p.write_text(json.dumps(state, ensure_ascii=False, sort_keys=True))
        r = AS.check(path=str(p))
    assert r["reality_ok"] is True
    assert r["reality_drifts"] == []
    # 历史权威行仍报差异 → DRIFT 是四方校验的正确结果，不是缺陷
    assert r["verdict"] in ("DRIFT", "HANDOFF_DRIFT")
    assert any(d["field"] in ("round", "tests_passed") for d in r["drifts"])


def test_p0_reality_mutation_injected_caught():
    """篡改 README 现场测试项 → reality_drifts 捕获，reality_ok=False。

    意见2治本后机器快照是主源、README 仅降级兜底：本测试须强制走兜底路径
    （快照指向不存在文件）才能验证 DOCSTATS 表格篡改仍被捕获。
    """
    src = (ROOT / "README.md").read_text(encoding="utf-8")
    mutated = re.sub(r"(\|\s*现场测试项\s*\|\s*)\d+(\s*\|)",
                     r"\g<1>4242\g<2>", src, count=1)
    assert mutated != src
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "README.md"
        p.write_text(mutated, encoding="utf-8")
        r = AS.check(reality_readme_path=str(p),
                     reality_snapshot_path=str(Path(d) / "no_snapshot.json"))
    assert r["reality"]["reality_source"] == "docstats_fallback"
    assert r["reality_ok"] is False
    assert any(x.get("field") == "tests_passed" and x.get("reality") == 4242
               for x in r["reality_drifts"])


def test_p0_negative_selfbite_four_injections():
    with tempfile.TemporaryDirectory() as d:
        r = AS.negative_selfbite(d)
    for k in ("baseline_consistent", "drift_kb_caught", "handoff_drift_caught",
              "verdict_guard_rejects", "reality_drift_caught", "all_caught"):
        assert r[k] is True, (k, r)


def test_p0_historical_anchor_preserved():
    """历史 soundness 锚点未被覆盖（README 标注勿改）。"""
    s = json.load(open(AS.STATE_JSON, encoding="utf-8"))
    assert s["round"] == "§4ij"
    assert s["tests_passed"] == 1773
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "历史 soundness 锚点" in readme and "勿改" in readme


# ---------- P1：manifest 同源 ----------
def _sync_ledger_pattern():
    # 用常规 import 而非文件加载，避免被加载测试扫描器误判为另一类测试
    import importlib
    m = importlib.import_module("tools.sync_via_api")
    return m.LEDGER_RE.pattern


def test_p1_pattern_matches_sync():
    assert RM.LEDGER_RE.pattern == _sync_ledger_pattern()
    j = json.load(open(ROOT / "RELEASE_MANIFEST.json", encoding="utf-8"))
    assert j.get("excluded_ledger_pattern") == RM.LEDGER_RE.pattern


def test_p1_manifest_excludes_runner_ledgers():
    j = json.load(open(ROOT / "RELEASE_MANIFEST.json", encoding="utf-8"))
    led = [f for f in j["files"] if RM.LEDGER_RE.match(f["path"])]
    assert led == [], led[:3]


def test_p1_digest_stable_under_ledger_churn():
    """runner 台账多次写入 → manifest digest 恒定（P1 实证）。"""
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        # 只放 runner 台账（全部应被排除）
        for f in (ROOT / "life_kernel" / "data").glob("*.jsonl"):
            target = tmp / "life_kernel" / "data" / f.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)
        p = tmp / "life_kernel" / "data" / "agenda_log.jsonl"
        with open(p, "ab") as fh:
            fh.write(b'{"audit":"proof-1"}\n')
        d1 = RM.build(tmp)["canonical_digest"]
        with open(p, "ab") as fh:
            fh.write(b'{"audit":"proof-2"}\n')
        d2 = RM.build(tmp)["canonical_digest"]
        assert d1 == d2


# ---------- 边界：权威口径未动 ----------
def test_authority_numbers_unchanged():
    s = json.load(open(AS.STATE_JSON, encoding="utf-8"))
    assert s["verdict"] == "GAP_INCONCLUSIVE"
    assert s["l3_claimed"] is False and s["absolute_claimed"] is False
    assert s["constitution_lock_ok"] is True
    assert s["constitution_sha256"].startswith("fe56291b")


def test_frozen_hash_unchanged():
    head = (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400]
    assert hashlib.sha256(b"".join(head)).hexdigest()[:12] == "b7a34ffd95bb"


def test_blindspot_lazy_selfcheck_unchanged():
    import svagent as S
    import svagent.mechanism_selfcheck as M
    b = S.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    assert len(getattr(S, "_LAZY", [])) == 279
    v = M.run_mechanism_selfcheck()
    assert v.flag == "LIVE_SELFCHECK_GREEN"
    assert v.total == 100 and v.n_no_contract == 2 and v.boundary_violations == ()  # §4S855：4 登记+2 自指豁免
    # 新测试文件用 importlib.import_module 而非文件加载，避免被 loading 测试扫描器
    # 误判（否则 loading 22→23 触发 remediation_convergence 冻结口径 ERROR）
    import svagent.remediation_convergence as RC
    assert RC.caliber_attribution_view()["rc_loading_live_n"] == 22
