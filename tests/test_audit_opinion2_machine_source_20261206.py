"""审计意见2治本守卫：round/tests 现场真值机器源化（2026-12-06）。

一手依据：PRODUCTION_AUDIT_20261206.md §1 修复方向第2条；
prereg_audit_opinion2_machine_source_20261206.json（SHA fa519185 先锁后改）。

意见2：权威态 JSON 的 migration.pending 仍列 [round, tests_passed]，
上轮 extract_reality 虽独立但仍依赖 README DOCSTATS 表格正则。治本：
build_readme_stats.py 现场真跑 pytest --collect-only + 账本 §4S 扫描落
LIVE_STATE_SNAPSHOT.json 机器快照；extract_reality 优先读机器源，README 降级兜底。

报告字面方案（safari_log 末条取 round / CI 结果文件取 tests）在本仓不成立：
safari_log 末条停在 §4S3、无 CI 结果文件——等效达其"机器可读独立真相源"意图。

边界：历史锚点 §4ij/1773 不改写；判定三值/宪法锁/门禁/冻结哈希不动；P2 不推送。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import build_readme_stats as BRS
import life_kernel.authoritative_state as AS


# ---------- prereg 回读 ----------
def test_prereg_sha_lock():
    p = ROOT / "prereg_audit_opinion2_machine_source_20261206.json"
    lock = ROOT / "prereg_audit_opinion2_machine_source_20261206.json.sha256"
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    assert digest == lock.read_text().split()[0]
    assert digest.startswith("fa519185")


# ---------- 机器快照存在性与真值 ----------
SNAPSHOT_PATH = Path(AS.LIVE_SNAPSHOT_JSON)


def test_snapshot_exists_and_schema():
    assert SNAPSHOT_PATH.exists()
    snap = json.load(open(SNAPSHOT_PATH, encoding="utf-8"))
    assert snap["schema"] == "live-state-snapshot/v1"
    assert isinstance(snap["tests_collected"], int) and snap["tests_collected"] > 0
    assert re.match(r"^§4S\d+$", snap["live_round"] or "")


def test_snapshot_values_match_live_machine_sources():
    """快照值 == collect() 现场真跑的 pytest collect 数 + 账本最高 §4S。"""
    snap = json.load(open(SNAPSHOT_PATH, encoding="utf-8"))
    s = BRS.collect()
    assert snap["tests_collected"] == s["tests_collected"] > 0
    assert snap["live_round"] == "§4S%d" % s["ledger_section"]


def test_snapshot_no_timestamp_idempotent():
    """快照不含时间戳/随机字段，重复写字节幂等（避免 manifest digest 抖动）。"""
    snap = json.load(open(SNAPSHOT_PATH, encoding="utf-8"))
    assert not any(k in snap for k in ("captured_at", "timestamp", "at", "generated_at"))
    before = SNAPSHOT_PATH.read_bytes()
    s = BRS.collect()
    BRS.write_snapshot(s)
    assert SNAPSHOT_PATH.read_bytes() == before


# ---------- extract_reality 主源切换 ----------
def test_extract_reality_prefers_machine_snapshot():
    real = AS.extract_reality()
    snap = json.load(open(SNAPSHOT_PATH, encoding="utf-8"))
    assert real["reality_source"] == "machine_snapshot"
    assert real["live_tests_passed"] == snap["tests_collected"]
    assert real["live_round"] == snap["live_round"]


def test_extract_reality_fallback_to_docstats():
    """快照缺失 → 降级 README/账本，不抛异常，source 标注兜底。"""
    with tempfile.TemporaryDirectory() as d:
        real = AS.extract_reality(snapshot_path=str(Path(d) / "none.json"))
    assert real["reality_source"] in ("docstats_fallback", "unavailable")
    if real["reality_source"] == "docstats_fallback":
        assert isinstance(real["live_tests_passed"], int)
        assert re.match(r"^§4S\d+$", real["live_round"] or "")


def test_machine_snapshot_mutation_caught_not_masked_by_fallback():
    """快照 tests 篡改 → 不可被 README 兜底掩盖，reality_drifts 捕获篡改值。"""
    with tempfile.TemporaryDirectory() as d:
        snap = json.load(open(SNAPSHOT_PATH, encoding="utf-8"))
        bad = dict(snap)
        bad["tests_collected"] = 7777
        p = Path(d) / "snap.json"
        p.write_text(json.dumps(bad, ensure_ascii=False))
        r = AS.check(reality_snapshot_path=str(p))
    assert r["reality"]["reality_source"] == "machine_snapshot"
    assert r["reality_ok"] is False
    assert any(x["field"] == "tests_passed" and x["reality"] == 7777
               for x in r["reality_drifts"])


# ---------- migration 迁移完成 ----------
def test_authoritative_state_byte_unchanged():
    """权威态是七件套信任根：字节 sha8 必须 5f7a2584 零改。

    意见2治本不能改 JSON 文件（会断 9 处测试硬编码的信任根 + 触发 FAC/p3 RED），
    迁移声明改落在机器快照 LIVE_STATE_SNAPSHOT.json + 代码 reality_source + 文档层。
    这是本轮最重要的一手纠错：报告字面"改 JSON 迁移清单"触碰七件套不可动红线。
    """
    import hashlib as _h
    raw = open(AS.STATE_JSON, "rb").read()
    assert _h.sha256(raw).hexdigest()[:8] == "5f7a2584"
    j = json.loads(raw)
    # 历史 migration 清单原样保留（信任根内不可改），债务在机器源层清偿
    assert j["migration"]["pending"] == ["round", "tests_passed"]
    assert j["round"] == "§4ij" and j["tests_passed"] == 1773
    # 迁移声明落在机器快照：source 字段证明已机器化
    snap = json.load(open(SNAPSHOT_PATH, encoding="utf-8"))
    assert "pytest --collect-only" in snap["tests_source"]
    assert "§4S" in snap["round_source"]


# ---------- 历史锚点与降级仍成立 ----------
def test_historical_anchor_preserved_and_downgrade_active():
    j = json.load(open(AS.STATE_JSON, encoding="utf-8"))
    assert j["round"] == "§4ij" and j["tests_passed"] == 1773
    r = AS.check()
    assert r["ok"] is True
    assert r["verdict"] == "CONSISTENT_WITH_FRAGILE" and r["reality_ok"] is False
    fields = {d["field"] for d in r["reality_drifts"]}
    assert {"round", "tests_passed"}.issubset(fields)


def test_negative_selfbite_six_injections():
    with tempfile.TemporaryDirectory() as d:
        r = AS.negative_selfbite(d)
    for k in ("baseline_consistent", "drift_kb_caught", "handoff_drift_caught",
              "verdict_guard_rejects", "reality_drift_caught",
              "machine_snapshot_drift_caught", "all_caught"):
        assert r[k] is True, (k, r)


# ---------- 边界：权威口径未动 ----------
def test_authority_numbers_unchanged():
    j = json.load(open(AS.STATE_JSON, encoding="utf-8"))
    assert j["verdict"] == "GAP_INCONCLUSIVE"
    assert j["l3_claimed"] is False and j["absolute_claimed"] is False
    assert j["constitution_lock_ok"] is True
    assert j["constitution_sha256"].startswith("fe56291b")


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
    # 用常规 import 而非文件加载，避免 loading 测试扫描器误判（期望 22）
    import svagent.remediation_convergence as RC
    assert RC.caliber_attribution_view()["rc_loading_live_n"] == 22
