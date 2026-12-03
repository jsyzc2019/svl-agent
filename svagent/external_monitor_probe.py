"""P4-4 外部 monitor 只读探针骨架（§4S218）。

诚实定位（KB-RSI07 折价）：本探针**只读观测本仓导出的证据文件**（心跳落账、
账本、三探针 flag 的存在性与一致性），它不是外部独立 monitor，不联网、
不建任务、不代跳、不改 kernel/权威态/workflow，**不证明调度更实时或系统更健康**。
它只提供「若将来接真外部 monitor，可观测哪些信号」的接口契约与当前可得信号分类。

verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
Ambient 恒 0，不自封 L5。
"""
from __future__ import annotations

import glob
import json
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LEDGER = os.path.join(_ROOT, "life_kernel", "data")
_HANDOFF = os.path.join(_ROOT, "SESSION_HANDOFF.md")

_SIGNALS = (
    "base_beat_log_present",
    "heartbeat_log_present",
    "handoff_present",
    "handoff_has_latest_section",
)


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def observe() -> dict:
    """只读观测：导出证据文件的存在性与账本最新章节标记。"""
    base_beat = os.path.join(_LEDGER, "base_beat_log.jsonl")
    heartbeat = os.path.join(_LEDGER, "heartbeat_log.jsonl")
    handoff_txt = ""
    if os.path.exists(_HANDOFF):
        with open(_HANDOFF, encoding="utf-8") as fh:
            handoff_txt = fh.read()
    obs = {
        "base_beat_log_present": os.path.exists(base_beat),
        "heartbeat_log_present": os.path.exists(heartbeat),
        "handoff_present": bool(handoff_txt),
        "handoff_has_latest_section": "§4S218" in handoff_txt,
    }
    n_signal = sum(1 for k in _SIGNALS if obs[k])
    out = {
        "probe": "external_monitor_probe.observe",
        "observed_signals": obs,
        "signal_count": n_signal,
        "signal_total": len(_SIGNALS),
        "external_independent": False,
        "connected_to_real_monitor": False,
        "one_page": (
            "外部monitor只读探针骨架:本仓导出信号%d/%d可见;本探针非外部独立monitor,"
            "不联网不建任务不代跳,不证明调度更实时或系统更健康(KB-RSI07折价);"
            "verdict恒GAP_INCONCLUSIVE/consumed=False/不进判定,Ambient=0不自封L5。"
            % (n_signal, len(_SIGNALS))),
    }
    out.update(_boundary_fields())
    return out


def interface_contract() -> dict:
    """若接真外部 monitor，所需信号契约（当前均未接入，诚实标注）。"""
    return {
        "probe": "external_monitor_probe.interface_contract",
        "required_signals": list(_SIGNALS),
        "external_anchor": None,
        "status": "NOT_CONNECTED",
        "note": "未接入任何外部独立monitor；以上仅为本仓当前可导出信号，不构成外部佐证。",
        **_boundary_fields(),
    }


def live_regression() -> dict:
    checks = {}
    o = observe()
    c = interface_contract()
    checks["signals_within_total"] = 0 <= o["signal_count"] <= o["signal_total"]
    checks["not_external"] = (o["external_independent"] is False
                              and o["connected_to_real_monitor"] is False)
    checks["contract_not_connected"] = c["status"] == "NOT_CONNECTED"
    checks["boundary_fields"] = all(
        x["verdict_unchanged"] is True and x["consumed"] is False
        and x["is_gate_verdict"] is False and x["ambient_still_zero"] is True
        for x in (o, c))
    ok = all(checks.values())
    return {
        "probe": "external_monitor_probe_live_regression",
        "flag": "EXTERNAL_MONITOR_SKELETON_READY" if ok else "EXTERNAL_MONITOR_GAP",
        "checks": checks, "ok": ok,
        **_boundary_fields(),
    }


if __name__ == "__main__":
    print(observe()["one_page"])
