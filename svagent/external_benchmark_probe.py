"""P4-5 外部基准占位探针骨架（§4S218）。

诚实定位（KB-RSI07 / KB-R07）：当前**未接入任何真外部基准**，本探针只提供
接口契约与诚实声明，不产出、不声称任何 benchmark 分数。自洽 ≠ 有效；
本仓机制可运行 ≠ 能力被外部基准证明。

verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
Ambient 恒 0，不自封 L5。

边界六字段（经 external_monitor_probe._boundary_fields 导入，保持单一真源）：
verdict_unchanged=True / consumed=False / is_gate_verdict=False /
ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True。
"""
from __future__ import annotations

from .external_monitor_probe import _boundary_fields


def interface_contract() -> dict:
    """外部基准接入契约：字段齐备但状态为未接入。"""
    return {
        "probe": "external_benchmark_probe.interface_contract",
        "status": "NOT_CONNECTED",
        "benchmark_id": None,
        "score": None,
        "score_unit": None,
        "external_anchor": None,
        "required_fields": [
            "benchmark_id", "score", "score_unit",
            "evaluator", "external_anchor", "reproducibility",
        ],
        "note": ("未接入任何真外部基准；score=None 表示无分数。"
                 "不得据本骨架声称能力有效性或给出任何 benchmark 数字。"),
        **_boundary_fields(),
    }


def assess() -> dict:
    """占位评估：因未接入，恒返回 NO_EXTERNAL_BENCHMARK。"""
    contract = interface_contract()
    out = {
        "probe": "external_benchmark_probe.assess",
        "flag": "NO_EXTERNAL_BENCHMARK",
        "status": "NOT_CONNECTED",
        "score": None,
        "capability_effective_claimed": False,
        "one_page": (
            "外部基准未接入:无benchmark_id/无分数/无外部锚;"
            "不声称能力有效,不给出任何分数(KB-RSI07折价);"
            "verdict恒GAP_INCONCLUSIVE/不进判定,Ambient=0不自封L5。"),
        **_boundary_fields(),
    }
    return out


def live_regression() -> dict:
    c, a = interface_contract(), assess()
    checks = {
        "not_connected": c["status"] == "NOT_CONNECTED" and a["status"] == "NOT_CONNECTED",
        "no_score": c["score"] is None and a["score"] is None,
        "no_capability_claim": a["capability_effective_claimed"] is False,
        "contract_fields_complete": len(c["required_fields"]) == 6,
        "boundary_fields": all(
            x["verdict_unchanged"] is True and x["consumed"] is False
            and x["is_gate_verdict"] is False and x["ambient_still_zero"] is True
            for x in (c, a)),
    }
    ok = all(checks.values())
    return {
        "probe": "external_benchmark_probe_live_regression",
        "flag": "EXTERNAL_BENCHMARK_SKELETON_READY" if ok else "EXTERNAL_BENCHMARK_GAP",
        "checks": checks, "ok": ok,
        **_boundary_fields(),
    }


if __name__ == "__main__":
    print(assess()["one_page"])
