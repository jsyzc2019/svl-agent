"""§4S583 PRG paired 双向发版门控探针守卫测试（RSI-PDEbench 机制代码化）。

纪律：标准 import 不误触全局加载计数探针（_LAZY=279）；只读无网络；
不碰冻结面/判定三值/六字段；flag 不进 verdict、不自封 GREEN。
"""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from svagent import paired_release_gate as prg  # noqa: E402
import svagent  # noqa: E402

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def _sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


# --- G1 净增 ---
def test_g1_net_gain():
    assert prg.check_net_gain("t")["prg_code"] == "PRG.NET_GAIN_OK"
    assert prg.check_net_gain("t", gained=0, lost=0)["prg_code"] == "PRG.NO_NET_GAIN"
    assert prg.check_net_gain("t", gained=2, lost=1)["prg_code"] == "PRG.NET_GAIN_OK"


# --- G2 零丢失 ---
def test_g2_no_lost():
    assert prg.check_no_lost_pass("t")["prg_code"] == "PRG.NO_LOST_PASS"
    assert prg.check_no_lost_pass("t", lost=1)["prg_code"] == "PRG.LOST_PASS"


# --- G3 零新增破坏 ---
def test_g3_no_break():
    assert prg.check_no_new_break("t")["prg_code"] == "PRG.NO_NEW_BREAK"
    assert prg.check_no_new_break("t", newly_broken=1)["prg_code"] == "PRG.NEWLY_BROKEN"


# --- G4 误差增幅 cap ---
def test_g4_regression_cap():
    assert prg.check_regression_cap("t")["prg_code"] == "PRG.REGRESSION_WITHIN_CAP"
    assert prg.check_regression_cap("t", error_increase_pct=25.0)["prg_code"] == "PRG.REGRESSION_WITHIN_CAP"
    assert prg.check_regression_cap("t", error_increase_pct=25.1)["prg_code"] == "PRG.REGRESSION_OVER_CAP"


# --- G5 拒绝回执 ---
def test_g5_reject_reason():
    assert prg.check_reject_reason("t")["prg_code"] == "PRG.REASON_ATTACHED"
    assert prg.check_reject_reason("t", has_reason=False)["prg_code"] == "PRG.REJECT_NO_REASON"
    assert prg.check_reject_reason("t", append_only=False)["prg_code"] == "PRG.REJECT_NO_REASON"


# --- G6a prereg 先锁 ---
def test_g6a_prereg():
    assert prg.check_threshold_prereg("t")["prg_code"] == "PRG.THRESHOLD_PRELOCKED"
    assert prg.check_threshold_prereg("t", threshold_posthoc_adjustable=True)["prg_code"] == "PRG.THRESHOLD_POSTHOC"


# --- G6b 控制器不自封 ---
def test_g6b_controller_honesty():
    assert prg.check_controller_honesty("t")["prg_code"] == "PRG.CONTROLLER_HONEST"
    assert prg.check_controller_honesty("t", claims_controller_improved=True)["prg_code"] == "PRG.CONTROLLER_SELFCLAIM"
    assert prg.check_controller_honesty("t", equal_budget_paired=True,
                                        claims_controller_improved=True)["prg_code"] == "PRG.CONTROLLER_HONEST"


# --- 伪装防护 ---
@pytest.mark.parametrize("fn,kw", [
    (prg.check_net_gain, {"gained": "1"}),
    (prg.check_no_lost_pass, {"lost": True}),
    (prg.check_no_new_break, {"newly_broken": True}),
    (prg.check_regression_cap, {"error_increase_pct": "30"}),
    (prg.check_reject_reason, {"decision": "maybe"}),
    (prg.check_threshold_prereg, {"prereg_locked": 1}),
    (prg.check_controller_honesty, {"equal_budget_paired": "yes"}),
])
def test_invalid_disguises(fn, kw):
    assert fn("t", **kw)["prg_code"] == "PRG.INVALID_INPUT"


# --- audit 综合 ---
def test_audit_clean_and_gaps():
    assert prg.audit("clean")["ok"] is True
    bad = prg.audit("bad", gained=0, lost=1, newly_broken=1, error_increase_pct=40.0,
                    has_reason=False, threshold_posthoc_adjustable=True,
                    claims_controller_improved=True)
    assert bad["ok"] is False
    assert len(bad["gaps"]) >= 6


# --- selfcheck / live ---
def test_selfcheck_all_green():
    s = prg.selfcheck()
    assert s["flag"] == "PRG_PROBE_SCORED"
    assert s["passed"] == s["n"] and s["n"] == 20
    assert all(s["detected"].values())


def test_live_shots_all_green():
    live = prg.live_shots()
    assert live["flag"] == "PRG_LIVE_GREEN"
    assert live["clean"] is True and all(live["shots"].values())


# --- 边界常量 ---
def test_boundary_fields_fixed():
    # 只有 audit/selfcheck/live_shots 携带六字段（轻量 check_* 直接返回码，不伪装边界）
    for r in (prg.audit("t"), prg.selfcheck(), prg.live_shots()):
        for k, v in BOUNDARY.items():
            assert r[k] is v
    assert BOUNDARY == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_no_live_regression_and_lazy_279():
    assert not hasattr(prg, "live_regression")
    assert "paired_release_gate" not in svagent._LAZY
    assert len(svagent._LAZY) == 279


# --- 冻结面 ---
def test_frozen_anchors_unchanged():
    assert _sha8("life_kernel/kernel.py") == "b030e858"
    assert _sha8("svagent/mechanism_selfcheck.py") == "38de9b64"
    # 与 status.py --quick 同口径：readline 逐行读前 2400 行（含行尾换行符）
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"


def test_probe_source_is_readonly_no_network():
    src = (ROOT / "svagent" / "paired_release_gate.py").read_text(encoding="utf-8")
    assert "urllib" not in src and "socket" not in src and "requests" not in src
    assert "subprocess" not in src and "open(" not in src.replace("#", "")
