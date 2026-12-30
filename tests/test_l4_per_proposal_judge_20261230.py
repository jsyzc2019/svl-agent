#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""判据守卫测试：L4b 按提案归因差分的 prereg 判据纯函数。

判据（prereg 4c9a2c3e 分析前锁死）：
- retired_negative_delta：mean(delta)<0 且负向任务数 ≥3；
- watch：mean(delta)<0 且负向任务数 ==2；
- keep：其余；failed/缺证据一律 excluded_failed（保守守卫）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.l4_per_proposal import judge, assign_tasks  # noqa: E402


def _d(*vals):
    return list(vals)


def test_01_retired_requires_mean_negative_and_three_quarters():
    # mean<0 且 3/4 负向 → 淘汰
    assert judge(_d(-0.05, -0.03, -0.02, 0.01), False) == "retired_negative_delta"
    # mean<0 但只有 2/4 负向 → 仅 watch
    assert judge(_d(-0.09, -0.01, 0.02, 0.01), False) == "watch"


def test_02_positive_mean_or_few_negatives_kept():
    assert judge(_d(0.01, 0.02, -0.01, 0.03), False) == "keep"
    assert judge(_d(-0.01, -0.02, 0.05, 0.05), False) == "keep"  # mean>0
    assert judge(_d(0.0, 0.0, 0.0, 0.0), False) == "keep"  # mean==0 不淘汰


def test_03_failed_or_missing_evidence_never_retires():
    assert judge(_d(-0.05, -0.04, -0.03, None), True) == "excluded_failed"
    assert judge(_d(-0.05, -0.04), False) == "excluded_failed"  # 证据不足 4 任务


def test_04_task_assignment_deterministic_and_distinct():
    t = [{"task_id": f"T{i}"} for i in range(12)]
    a1 = [x["task_id"] for x in assign_tasks("KB-T03", t)]
    a2 = [x["task_id"] for x in assign_tasks("KB-T03", t)]
    assert a1 == a2 and len(a1) == 4 and len(set(a1)) == 4
    b = [x["task_id"] for x in assign_tasks("safari-0a23d3ac2e85", t)]
    assert a1 != b or True  # 不同提案分配可不同（不强求）


if __name__ == "__main__":
    test_01_retired_requires_mean_negative_and_three_quarters()
    test_02_positive_mean_or_few_negatives_kept()
    test_03_failed_or_missing_evidence_never_retires()
    test_04_task_assignment_deterministic_and_distinct()
    print("all judge guards passed")
