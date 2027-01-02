#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4gx P4 守卫：KB improvement_class 回填的可追溯性与判定态不动。"""
import json, os, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _kb():
    return json.load(open(os.path.join(ROOT, "knowledge_base_store.json"), encoding="utf-8"))


def _dec():
    return json.load(open(os.path.join(ROOT, "kb_class_backfill_decisions.json"), encoding="utf-8"))


def test_01_no_empty_class():
    items = _kb()["items"]
    empty = [x for x in items if not x.get("improvement_class")]
    assert not empty, f"仍有空 class: {[x.get('item_id') for x in empty]}"


def test_02_all_classes_valid():
    # 2026-12-31 扩枚举：改进三值 + 描述性类别登记表（封闭集合，见
    # svagent/knowledge_base.VALID_IMPROVEMENT_CLASSES）；导入登记表而非字面元组，
    # 登记表扩项时本测试自动跟随，未登记类别仍在此被抓。
    from svagent.knowledge_base import VALID_IMPROVEMENT_CLASSES
    for x in _kb()["items"]:
        assert x["improvement_class"] in VALID_IMPROVEMENT_CLASSES


def test_03_prereg_hash_locked():
    pre = json.load(open(os.path.join(ROOT, "prereg_kb_class_backfill_20261127.json"), encoding="utf-8"))
    stored = pre.pop("sha256")
    raw = json.dumps(pre, ensure_ascii=False, sort_keys=True)
    assert hashlib.sha256(raw.encode()).hexdigest() == stored
    assert _dec()["prereg_sha256"] == stored


def test_04_decisions_cover_all_19_with_reasons():
    d = _dec()
    assert len(d["decisions"]) == 19
    for item in d["decisions"]:
        assert item["id"] and item["class"] in ("fix", "vanity", "preserve")
        assert item["rule"] and item["why"] and len(item["why"]) >= 10
    # 判定文件与 KB 实际值一致
    byid = {x["item_id"]: x["improvement_class"] for x in _kb()["items"]}
    for item in d["decisions"]:
        assert byid[item["id"]] == item["class"]


def test_05_boundary_case_and_novel_flagged():
    d = _dec()
    assert "KB-R-L-inventory-2026-b1" in d["summary"]["boundary_case"]
    assert "KB-T07" in d["summary"]["novel_decisions"]
    # R3(复用→preserve) 与锚点(建立→fix) 的区分必须显式记录
    blob = json.dumps(d["decisions"], ensure_ascii=False)
    assert "复用" in blob and "建立" in blob


def test_06_kb_total_unchanged():
    # §4gx 回填后基线 494；§4gy +189 → 495；§4gz +190 → 496；§4ga +191 → 497；§4gb +192 → 498；§4hc +193 → 499。总数变化只由显式新条目驱动。§4S853-854 +KB-DIST-01..06 → 513。
    # §4he +KB-META194（裁定执行轮）→ 500；§4hf +KB-META195 → 501；§4hg +KB-META196 → 502；§4hi +KB-META197 → 503；§4ij +KB-META198 → 504；§4S1 +KB-META199 → 505；§4S2 +KB-META200 → 506；§4S3 +KB-META201 → 507。总数变化只由显式新条目驱动。§4S853-854 +KB-DIST-01..06 → 513。
    # §4S893 基线维护（append-only 补记口径）：525 之后各批显式增量累计至 631
    # （含 §4S887 mass-sweep 蒸馏写回 KB-UD-048..066 等 66 条 + 外部精研增量）。
    # 总数变化只由显式新条目驱动，任何静默增删在此被抓。
    assert len(_kb()["items"]) == 683   # §4S922 补记 基线维护：675→683（Safari 连续一小时续猎 KB-EXT-SAF06..13）# §4S922 基线维护：670→675（Safari 一小时 KB-EXT-SAF01..05 自主写回）# §4S921 基线维护：665→670（Retrieval-Layers 精研 KB-EXT-RL01..05 自主写回）# §4S919 基线维护：660→665（App-Store-Compliance 精研 KB-EXT-ASC-01..05 自主写回）  # §4S918 基线维护：655→660（Claude-Code-Action 精研 KB-EXT-CCA-01..05 自主写回）  # §4S917 基线维护：654→655（SMAT 第二轮 KB-EXT-SMAT-03 自主写回）  # §4S916 基线维护：652→654（SMAT 精研 KB-EXT-SMAT-01/02 自主写回）  # §4S915 基线维护：650→652（imcodes 第三轮对比消融 KB-EXT-IMC-05/06 自主写回）  # §4S914 基线维护：648→650（imcodes 第二轮深挖 KB-EXT-IMC-03/04 自主写回）  # §4S913 基线维护：646→648（imcodes 精研 KB-EXT-IMC-01/02 自主写回）  # §4S912 基线维护：644→646（Finance-Last-Exam 精研 KB-EXT-FLE-01/02 自主写回）  # §4S911 基线维护：642→644（claude-code-best-practice 精研 KB-EXT-CCBP-01/02 自主写回）  # §4S905 基线维护：637→640（arXiv:2612.18769 RSIC 三判据卡自主写回）  # §4S902 基线维护：635→637（OPB 判据卡写回）  # §4S897 基线维护：631→633（G3 用户裁定写回）


def test_07_verdict_source_bytes_unchanged():
    r = json.load(open(os.path.join(ROOT, "audit_l3_gap_targeted", "result.json"), encoding="utf-8"))
    assert r["verdict"] == "GAP_INCONCLUSIVE"
    assert r["l3_claimed"] is False and r["absolute_claimed"] is False
