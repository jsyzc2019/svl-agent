# -*- coding: utf-8 -*-
"""§4S843 真实输入管线测试：红绿两态守卫 + 伪造拒绝 + 端到端。

红→绿语义（本文件即检查）：
  - test_01：空事件台账下 M2/M5 必须 NO_LIVE_INPUT（无输入不放水；若有人把门
    改成无输入也 PASS，本测试真实失败 = 红臂）；
  - test_04：真实台账派生注入后 M2/M3/M4/M5/M8/M10 全部转 PASS/GAP（绿臂）；
    派生器被禁用时 test_04 的 PASS 断言真实失败（§4S841 红臂实录同构）。
"""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from tools.agent_handover_board import build_board  # noqa: E402
from tools.real_input_pipeline import (  # noqa: E402
    build_all,
    verify_source_files,
)


def _board(events_path):
    return build_board(root=REPO, tests_green=True, runtime_ok=True,
                       verify_ok=True, baseline_green=True, block_count=0,
                       events_path=events_path)


def _row_map(board):
    return {r["tip"]: r["outcome"] for r in board["rows"]}


def test_01_no_input_no_pass(tmp_path):
    """红臂态：无事件台账 → B/C 级门必须 NO_LIVE_INPUT，绝不放水 PASS。"""
    empty = tmp_path / "events.jsonl"
    empty.write_text("", encoding="utf-8")
    m = _row_map(_board(empty))
    for tip in (2, 3, 4, 5, 8, 10):
        assert m[tip] == "NO_LIVE_INPUT", (tip, m[tip])


def test_02_build_all_candidates_are_real_sourced():
    res = build_all(REPO)
    assert res["rejected"] == []
    events = [c["event"] for c in res["candidates"]]
    for need in ("M2_CLASS_FIX", "M3_OUTCOME_CONTRACT", "M3_GOAL_MEASUREMENT",
                 "M4_DEVIATION", "M5_REFUTATION", "M8_POLICY_HYGIENE",
                 "M10_MAINTENANCE_RESULT", "M10_SCHEDULED_RUN"):
        assert need in events, need
    for c in res["candidates"]:
        assert c["payload"].get("source_files"), c["event"]
        assert verify_source_files(c["payload"], REPO) == []


def test_03_forgery_rejected(tmp_path):
    """无源/失真源一律拒绝（防伪造事件）。"""
    # 篡改 SHA
    res = build_all(REPO)
    c0 = dict(res["candidates"][0])
    p0 = json.loads(json.dumps(c0["payload"], ensure_ascii=False))
    p0["source_files"][0]["sha256"] = "0" * 64
    assert verify_source_files(p0, REPO)[0].startswith("SHA_MISMATCH")
    # 无源
    p1 = json.loads(json.dumps(c0["payload"], ensure_ascii=False))
    p1.pop("source_files")
    assert "NO_SOURCE_FILES" in verify_source_files(p1, REPO)
    # 幽灵文件
    p2 = json.loads(json.dumps(c0["payload"], ensure_ascii=False))
    p2["source_files"][0]["path"] = "no/such/file.md"
    assert verify_source_files(p2, REPO)[0].startswith("MISSING_SOURCE")


def test_04_end_to_end_derived_events_drive_board(tmp_path):
    """绿臂：真实派生事件落 tmp 台账 → 六个门从 NO_LIVE_INPUT 转为已判定。"""
    import hashlib
    from tools import agent_handover_collector as C
    ev_path = tmp_path / "events.jsonl"
    res = build_all(REPO)
    assert res["candidates"]
    for c in res["candidates"]:
        ev = C.make_event(c["event"], c["payload"],
                          dedup_key="T:%s:%s" % (c["event"],
                                                 hashlib.sha256(C._canonical(
                                                     c["payload"]).encode()).hexdigest()[:12]))
        r = C.append_event(ev, ev_path)
        assert r["status"] == "APPENDED", (c["event"], r)
    m = _row_map(_board(ev_path))
    for tip in (2, 3, 4, 5, 8, 10):
        assert m[tip] in ("PASS", "GAP"), (tip, m[tip], "应已获得真实输入判定")
    # 真实数据应达标 → PASS；若真实数据不达标判 GAP，须如实而非放水回 NO_LIVE_INPUT
    assert m[2] == "PASS"          # shift_left 2 条 ACCEPTED：CLASS_VERIFIED
    assert m[3] == "PASS"          # prereg acceptance 真实合同 + 实测达标（顶层键位）
    assert m[4] == "PASS"          # prereg amendment 真实偏离已记录
    assert m[5] == "PASS"          # 红臂见证实录幸存
    assert m[8] == "PASS"          # 权威边界结构化投影（顶层键位）
    assert m[10] == "PASS"         # 维护合同：复现+红臂+连续通过
    # 键位守卫：合同字段/策略字段必须在 payload 顶层（G 评判函数直接读顶层）
    for c in res["candidates"]:
        if c["event"] == "M3_OUTCOME_CONTRACT":
            assert "objective" in c["payload"]
        if c["event"] == "M8_POLICY_HYGIENE":
            assert c["payload"].get("defaults_present") is True


def test_05_idempotent_emit(tmp_path_factory):
    """同 payload 重复落账必须 DUPLICATE（幂等键纪律）。"""
    from tools import agent_handover_collector as C
    res = build_all(REPO)
    c = res["candidates"][0]
    ev1 = C.make_event(c["event"], c["payload"], dedup_key="IDEM:1")
    ev2 = C.make_event(c["event"], c["payload"], dedup_key="IDEM:2")
    assert ev1["payload_sha256"] == ev2["payload_sha256"]
    # 不同 dedup_key 但同 payload 同事件 → append_event 内部 SAME_EVENT_SAME_PAYLOAD 去重
    tmp_ledger = tmp_path_factory.mktemp("idem") / "events.jsonl"
    r1 = C.append_event(ev1, tmp_ledger)
    r2 = C.append_event(ev2, tmp_ledger)
    assert r1["status"] == "APPENDED"
    assert r2["status"] == "DUPLICATE"
    assert tmp_ledger.read_text(encoding="utf-8").count("\n") == 1


def test_06_module_discipline():
    """派生器纪律守卫：不联网、不 spawn、不含硬编码 token。"""
    src = (REPO / "tools" / "real_input_pipeline.py").read_text(encoding="utf-8")
    for banned in ("urllib", "requests", "subprocess", "socket", "os.system",
                   "Authorization", "Bearer", "ghp_", "github_pat"):
        assert banned not in src, banned
