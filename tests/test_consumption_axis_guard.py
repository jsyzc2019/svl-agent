"""消费轴登记（CA）与守卫 lift 探针（GL）守卫测试（§4S899 G1/G2，来源 arXiv:2612.45291 精研）。"""
from __future__ import annotations

import pytest

from svagent.consumption_axis import (
    AXIS_SEMANTICS,
    AXES,
    make_event,
    selfcheck as ca_selfcheck,
    validate_axis,
)
from svagent.guard_lift_probe import failure_lift, selfcheck as gl_selfcheck
from svagent.growth_bridge import ConsumptionRecord


def test_01_ca_selfcheck_green():
    assert ca_selfcheck()["flag"] == "CA_SELFCHECK_GREEN"


def test_02_gl_selfcheck_green():
    assert gl_selfcheck()["flag"] == "GL_SELFCHECK_GREEN"


def test_03_axis_closed_registry():
    assert validate_axis("shadow") == "shadow"
    with pytest.raises(ValueError):
        validate_axis("unused-typo")
    with pytest.raises(ValueError):
        make_event(at="t", source_kind="knowledge_base", source_id="KB-X",
                   mechanism="m", addressable=True, axis="nonsense")


def test_04_mup_cross_check_enum_identity():
    """MUP（孤立副本纪律自持枚举）与 CA 单源登记必须逐字一致。"""
    from svagent.memory_utilization_partition_gate import AXES as MUP_AXES
    assert MUP_AXES == AXES, (MUP_AXES, set(AXES))


def test_05_consumption_record_axis():
    r = ConsumptionRecord(source_kind="knowledge_base", source_id="KB-X",
                          mechanism="m", injected_at="t", addressable=True,
                          axis="shadow")
    assert r.axis == "shadow"
    with pytest.raises(ValueError):
        ConsumptionRecord(source_kind="knowledge_base", source_id="KB-X",
                          mechanism="m", injected_at="t", addressable=True,
                          axis="bogus")
    # forensic_gap：axis 缺省 None（不适用），不臆断
    r2 = ConsumptionRecord(source_kind="forensic_gap", source_id="g.code",
                           mechanism="m", injected_at="t", addressable=False)
    assert r2.axis is None


def test_06_lift_math_and_honesty():
    samples = ([{"flagged": True, "failed": True}] * 2 +
               [{"flagged": True, "failed": False}] * 2 +
               [{"flagged": False, "failed": True}] +
               [{"flagged": False, "failed": False}] * 3)
    r = failure_lift(samples)
    assert r["status"] == "LIFT_REPORTED" and r["lift"] == 2.0, r
    idle = failure_lift([{"flagged": True, "failed": True},
                         {"flagged": True, "failed": False},
                         {"flagged": False, "failed": True},
                         {"flagged": False, "failed": False}])
    assert idle["status"] == "IDLE_CANDIDATE" and idle["lift"] == 1.0
    insuf = failure_lift([{"flagged": True, "failed": True}])
    assert insuf["status"] == "INSUFFICIENT_EVIDENCE" and "lift" not in insuf
    bad = failure_lift([{"flagged": "yes", "failed": True}, "x"])
    assert bad["status"] == "INSUFFICIENT_EVIDENCE" and bad["bad_rows"] == 2
