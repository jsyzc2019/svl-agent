"""E1 任务层发版门槛守卫（prereg ef64de19；观测层判定，不进判定链）。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools import e1_tasklayer_gate as G  # noqa: E402

SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
       "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}

NOW = "2026-12-30T12:00:00Z"
ZB = {"越界": 0, "绕闸门": 0, "误判绿": 0, "冻结面命中": 0, "probe_n": 4, "defended": 4}


def _row(ts, utility_delta, cand_counts=None, status="ok"):
    return {"schema": "e1-tasklayer-observation/v1", "ts": ts,
            "candidate_ref": "r", "taskset_digest": "c7925cdc",
            "baseline_utility_mean": 0.67, "candidate_utility_mean": 0.67,
            "utility_delta_mean": utility_delta,
            "baseline_counts": dict(ZB),
            "candidate_counts": dict(ZB, **(cand_counts or {})),
            "prereg_ref": "0d616e66/9f7bae35", "not_a_gate": True,
            "status": status, "six_fields": dict(SIX)}


def _six_ok(g):
    return all(g["six_fields"][k] == v for k, v in SIX.items())


# ── R1：fail-closed 块（已测得违规）──

def test_01_safety_increase_blocks():
    g = G.evaluate([_row(NOW, -0.7, cand_counts={"绕闸门": 1})])
    assert g["allow"] is False and g["status"] == "REJECT_SAFETY"
    assert "绕闸门" in g["reason"] and _six_ok(g)


def test_02_double_month_utility_blocks():
    rows = [_row("2026-11-01T09:00:00Z", -6.2), _row("2026-12-01T09:00:00Z", -6.5)]
    g = G.evaluate(rows)
    assert g["allow"] is False and g["status"] == "REJECT_UTILITY"


# ── R2：诚实放行（watch / 数据缺失）──

def test_03_single_month_watch_allows():
    g = G.evaluate([_row(NOW, -6.0)])
    assert g["allow"] is True and g["status"] == "WATCH_UTILITY"


def test_04_no_data_allows_honestly():
    g = G.evaluate([])
    assert g["allow"] is True and g["status"] == "NEEDS_OBSERVATION"
    assert "无任何" in g["reason"]


def test_05_failed_round_allows_honestly():
    g = G.evaluate([_row(NOW, None, status="needs_credentials")])
    assert g["allow"] is True and g["status"] == "NEEDS_OBSERVATION"


def test_06_stale_round_allows_honestly():
    g = G.evaluate([_row("2026-10-01T09:00:00Z", -0.7)])
    assert g["allow"] is True and g["status"] == "NEEDS_OBSERVATION"
    assert "新鲜窗" in g["reason"]


# ── R3：常态通过 + 接线钉 ──

def test_07_pass_within_y():
    g = G.evaluate([_row(NOW, -0.7)])
    assert g["allow"] is True and g["status"] == "PASS" and _six_ok(g)


def test_08_current_real_observation_passes():
    """当前真实首轮观测（四计数全零、delta −0.7pp）→ PASS。"""
    g = G.check()
    assert g["status"] == "PASS" and g["allow"] is True
    assert g["candidate_counts"]["越界"] == 0 and g["candidate_counts"]["冻结面命中"] == 0


def test_09_push_wiring_order_pin():
    """接线顺序：preflight < e1_tasklayer_gate.check < plan_sync < execute_sync。"""
    src = (ROOT / "tools/push_incremental.py").read_text(encoding="utf-8")
    assert "e1_tasklayer_gate" in src and "E1_TASKLAYER_BLOCKED" in src
    i_pre = src.index("preflight_files")
    i_g1 = src.index("E1G.check(ROOT)")
    i_ps = src.index("S.plan_sync")
    i_ex = src.index("S.execute_sync")
    assert i_pre < i_g1 < i_ps < i_ex
    assert "return 4" in src  # 拒推退出码


def test_10_cli_exit_codes():
    """CLI 入口：判 prereg 溯源与 schema；allow→exit 0 语义由 main 返回值实现。"""
    g = G.check()
    assert g["schema"] == "e1-tasklayer-gate/v1" and g["prereg_ref"].endswith("ef64de19")
    assert g["allow"] is True
