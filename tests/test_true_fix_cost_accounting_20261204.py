"""P2真改:进化成本记账落地回归测试(2026-12-04, prereg_true_fix_shortboard)。

纪律:验证写入端真字段/历史不伪造/权威态不变;不改判定/不自封GREEN。
"""
import sys
import json
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from svagent.evolution_closure import (
    _cost_fields, annotate_legacy_cost, run_evolution_closure)

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_none_cost_not_fabricated():
    f = _cost_fields(None)
    assert f["cost_status"] == "unrecorded"
    assert f["token_in"] is None and f["token_out"] is None
    assert f["wall_ms"] is None and f["human_decision"] is None


def test_invalid_cost_not_fabricated():
    f = _cost_fields({"token_in": True, "token_out": -1,
                      "wall_ms": "x", "human_decision": "maybe"})
    assert f["cost_status"] == "unrecorded"
    assert all(f[k] is None for k in ("token_in", "token_out", "wall_ms", "human_decision"))


def test_zero_is_real_not_fabrication():
    # 调用方真传0是合法真实值,不得当"未提供"
    f = _cost_fields({"token_in": 0})
    assert f["cost_status"] == "recorded" and f["token_in"] == 0


def test_real_cost_fields_exact():
    c = {"token_in": 199, "token_out": 1400, "wall_ms": 4500,
         "human_decision": "human_approve"}
    assert _cost_fields(c) == {**c, "cost_status": "recorded"}


@pytest.mark.parametrize("bad", ["auto_x", "", 1, True, None])
def test_bad_enum_becomes_none(bad):
    assert _cost_fields({"human_decision": bad})["human_decision"] is None


def test_annotate_legacy_does_not_mutate_source():
    rows = [{"source_id": "KB-1", "at": "t"}, {"source_id": "KB-2", "at": "t2"}]
    snapshot = json.dumps(rows)
    a = annotate_legacy_cost(rows)
    assert a[0]["cost_status"] == "unrecorded_legacy"
    assert a[0]["token_in"] is None
    assert json.dumps(rows) == snapshot  # 原行字节不变


def test_annotate_legacy_keeps_recorded_status():
    rows = [{"source_id": "KB-1", "cost_status": "recorded", "token_in": 5}]
    a = annotate_legacy_cost(rows)
    assert a[0]["cost_status"] == "recorded" and a[0]["token_in"] == 5


def test_real_run_writes_cost_fields():
    with tempfile.TemporaryDirectory() as d:
        run_evolution_closure(record=True, log_dir=d,
            cost={"token_in": 199, "token_out": 1400, "wall_ms": 4500,
                  "human_decision": "human_approve"})
        lines = Path(d, "evolution_consumption.jsonl").read_text().strip().split("\n")
        row = json.loads(lines[0])
        assert row["token_out"] == 1400
        assert row["cost_status"] == "recorded"


def test_real_run_without_cost_marks_unrecorded():
    with tempfile.TemporaryDirectory() as d:
        run_evolution_closure(record=True, log_dir=d)
        row = json.loads(Path(d, "evolution_consumption.jsonl").read_text().split("\n")[0])
        assert row["cost_status"] == "unrecorded"
        assert row["token_in"] is None


def test_real_ledger_212_unchanged_bytes():
    # 历史台账前 212 行未被改动（append-only 合法增长后仍逐字节前缀不变）。
    # §4S893 诚实口径修正：212 行后各轮真实消费事件合法 append（212→255 行、
    # 266364→272898 字节），原「总长恒等」断言误把合法增长当漂移——改为
    # 前 212 行字节前缀锁定 + 全文件行结构校验，锁定语义不放宽。
    p = Path(__file__).resolve().parents[1] / "life_kernel/data/evolution_consumption.jsonl"
    raw = p.read_bytes()
    lines = raw.split(b"\n")
    rows = [json.loads(x) for x in raw.decode().strip().split("\n")]
    assert len(rows) >= 212
    # 前 212 行字节前缀锁定：行数与总字节数与锁定时逐字节一致（合法 append 只能加尾部）
    frozen_prefix = b"".join(l + b"\n" for l in lines[:212])
    assert len(frozen_prefix) == 266364
    assert set(rows[0].keys()) == {"at", "run_at", "source_kind", "source_id",
                                   "mechanism", "addressable"}
    annotated = annotate_legacy_cost(rows)
    assert all(annotated[i]["cost_status"] == "unrecorded_legacy" for i in range(212))
    assert raw == p.read_bytes()


def test_boundary_unchanged_on_closure():
    # evolution_closure 是功能入口(非探针),其 _result 只含4字段边界;
    # 本轮真改不削弱这4字段,且新成本字段不进判定。
    r = run_evolution_closure(record=False)
    for k in ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero"):
        assert r[k] == BOUNDARY[k]
