#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""守卫测试：月度增益曲线的语料选取规则与曲线台账语义（协议 c6a2bbdc）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.gain_curve_monthly import active_corpus  # noqa: E402


def test_01_retired_and_rejected_excluded_from_corpus():
    props = [{"item_id": "A", "mechanism": "m-a"}, {"item_id": "B", "mechanism": "m-b"},
             {"item_id": "C", "mechanism": "m-c"}, {"item_id": "D", "mechanism": "m-d"}]
    dec = [{"decision": "retired_negative_delta", "proposal_id": "A"},
           {"decision": "rejected", "proposal_id": "B"}]
    c = active_corpus(props, dec)
    assert c == ["m-c", "m-d"], c


def test_02_accepted_and_watch_stay_in_corpus():
    props = [{"item_id": "A", "mechanism": "m-a"}, {"item_id": "B", "mechanism": "m-b"}]
    dec = [{"decision": "accepted", "proposal_id": "A"},
           {"decision": "watch", "proposal_id": "B"}]
    assert active_corpus(props, dec) == ["m-a", "m-b"]


def test_03_corpus_order_follows_ledger_order():
    props = [{"item_id": "X", "mechanism": "1"}, {"item_id": "Y", "mechanism": "2"}]
    assert active_corpus(props, []) == ["1", "2"]


if __name__ == "__main__":
    test_01_retired_and_rejected_excluded_from_corpus()
    test_02_accepted_and_watch_stay_in_corpus()
    test_03_corpus_order_follows_ledger_order()
    print("gain curve guards passed")
