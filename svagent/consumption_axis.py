"""消费事件 axis 枚举登记（CA，consumption-axis/v1）——纯登记与校验，只读，不进判定链。

来源（2026-12-31 arXiv:2612.45291 精研 G2，audit_memorch_2612_45291_20261231/report.md §6）：

- MemOrch 记忆三分区 act/shadow/un 语义代码化为消费事件轴：
    · active —— 判定链内引用该判据（对 KB advisor-only 条目本身就是泄漏，
      MUP P2 ACTIVE_IN_JUDGEMENT）；
    · shadow —— 能力层行为与其一致但判定链不消费（consumed=False 承诺的合法消费方式，
      如把 KB 判据用于审读/分类逻辑/机会编译）；
    · un     —— 本任务下该判据不相关，不应影响输出。
- 旧消费事件无 axis 字段 → 消费方如实计 UNCLASSIFIED，不回改历史行、不臆断补齐。
- 单源登记：growth_bridge.ConsumptionRecord 与写点经本模块校验；
  svagent/memory_utilization_partition_gate.py（MUP）按其孤立副本纪律自持枚举，
  两处枚举一致性由 tests/test_consumption_axis.py cross-check 锁定。

纪律：校验失败抛 ValueError（登记表封闭，拒绝未登记轴），不静默放行；
不进判定链、不碰冻结面、六字段恒定、终局裁定权在用户。
"""
from __future__ import annotations

from typing import Any, Dict

SCHEMA = "consumption-axis/v1"

AXES = frozenset({"active", "shadow", "un"})

AXIS_SEMANTICS = {
    "active": "判定链内引用该判据（对 advisor-only 条目=泄漏，须被 MUP P2 拦截）",
    "shadow": "能力层与其一致但判定链不消费（consumed=False 的合法消费方式）",
    "un": "本任务下不相关，不应影响输出",
}

SIX_FIELDS: Dict[str, Any] = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def validate_axis(axis: str) -> str:
    """校验 axis；未登记轴抛 ValueError（封闭登记表，拒绝静默放行）。"""
    if axis not in AXES:
        raise ValueError("unregistered consumption axis: %r (allowed: %s)"
                         % (axis, ",".join(sorted(AXES))))
    return axis


def make_event(*, at: str, source_kind: str, source_id: str, mechanism: str,
               addressable: bool, axis: str, context: str = "") -> Dict[str, Any]:
    """构造带 axis 的消费事件 dict；axis 必填且经封闭登记表校验。"""
    return {
        "schema": SCHEMA,
        "at": at,
        "source_kind": source_kind,
        "source_id": source_id,
        "mechanism": mechanism,
        "addressable": addressable,
        "axis": validate_axis(axis),
        "context": context,
        **SIX_FIELDS,
    }


def selfcheck() -> Dict[str, Any]:
    """可证伪自检：合法轴过、未登记轴必拒、shadow 事件字段齐、六字段。"""
    det = {}
    try:
        make_event(at="t", source_kind="knowledge_base", source_id="KB-X",
                   mechanism="m", addressable=True, axis="nonsense")
        det["bad_axis_rejected"] = False
    except ValueError:
        det["bad_axis_rejected"] = True
    ev = make_event(at="t", source_kind="knowledge_base", source_id="KB-X",
                    mechanism="m", addressable=True, axis="shadow", context="c")
    det["good_axis_ok"] = ev["axis"] == "shadow"
    det["schema_carried"] = ev["schema"] == SCHEMA
    det["semantics_complete"] = set(AXIS_SEMANTICS) == set(AXES)
    det["six"] = all(ev[k] is v for k, v in SIX_FIELDS.items())
    return {"flag": "CA_SELFCHECK_GREEN" if all(det.values()) else "CA_SELFCHECK_RED",
            "clean": all(det.values()), "detail": det, **SIX_FIELDS}


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(selfcheck(), ensure_ascii=False))
