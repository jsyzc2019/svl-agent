# -*- coding: utf-8 -*-
"""月度机制评估工具缺陷修复的单测（§4S907）。

缺陷 1（时区月界）：台账 ts 为 UTC，月份过滤原用本地月份前缀startswith，
    GMT+8 月界凌晨写回被错归上一月 → 本月写回 0 的假阴性。
缺陷 2（否定断言文案写死）：『当月无自动强制 CI 门禁记录』为静态串，
    count>0 时与计数自相矛盾，违反负面断言覆盖律精神。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import monthly_mechanism_review as MMR  # noqa: E402


def test_01_utc_ts_counts_in_local_month():
    # 2026-12-31T16:33:10Z = GMT+8 2027-01-01 00:33 → 属 2027-01 月
    assert MMR._local_month("2026-12-31T16:33:10Z") == "2027-01"
    # 未跨月界：2026-12-31T07:00:00Z = GMT+8 15:00 → 属 2026-12
    assert MMR._local_month("2026-12-31T07:00:00Z") == "2026-12"
    # 月内普通点
    assert MMR._local_month("2027-01-15T03:00:00Z") == "2027-01"


def test_02_invalid_ts_returns_none_not_fabricated():
    assert MMR._local_month("not-a-ts") is None
    assert MMR._local_month("") is None
    assert MMR._local_month(None) is None


def test_03_neg_finding_derived_from_count():
    zero = MMR._shift_neg_finding(0)
    assert "无" in zero and "0" not in zero
    pos = MMR._shift_neg_finding(3)
    assert "3 条" in pos and "无" not in pos


def test_04_collect_month_partition_matches_ledger():
    # 分区不变量：collect 对 2026-12 与 2027-01 两个月的当月写回条目数之和
    # 等于台账中可解析 ts 行的 added_item_ids 总数（无行被两个分区都计入或都不计入）。
    import json
    rows = [json.loads(l) for l in open(
        "life_kernel/data/distillation_log.jsonl", encoding="utf-8") if l.strip()]
    dec = MMR.collect("2026-12")["metrics"]["distillation_added_month"]
    jan = MMR.collect("2027-01")["metrics"]["distillation_added_month"]
    total = sum(len(r.get("added_item_ids") or []) for r in rows
                if MMR._local_month(r.get("ts", "")) is not None)
    assert dec + jan == total, (dec, jan, total)
