"""§4S915 shift-left：ingest schema 门拒未知字段（根修 KB-EXT-IMC-05/06 写回污染缺陷）。

缺陷史：第三轮写回候选携带 schema 外字段（title/created_at）——schema 门只查必填
键不拒未知键，脏字段入主档后 KnowledgeItem.__init__ 拒绝构造，级联三项自检 ERROR。
本检查在临时 KB 根上复现该路径，要求：未知字段 → SKIP_SCHEMA_UNKNOWN_FIELDS，不写回。
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import memory_distiller as md  # noqa: E402

_VALID = {
    "item_id": "KB-TEST-UNKNOWN-01",
    "kind": "external_finding",
    "improvement_class": "external_discipline",
    "mechanism": "测试机制文本",
    "trigger": ["测试"],
    "action": "测试动作",
    "provenance": "test",
    "timestamp": "2027-01-01T00:00:00+00:00",
    "support": ["x sha256=" + "a" * 64],
    "evidence": [{"type": "first_hand", "ref": "x sha256=" + "a" * 64, "statement": "s"}],
    "addressable": True,
}


def _make_root(tmp: str) -> str:
    shutil.copy("knowledge_base_store.json", os.path.join(tmp, "knowledge_base_store.json"))
    return tmp


class TestIngestSchemaUnknownFields(unittest.TestCase):
    def test_01_unknown_field_skipped_not_written(self):
        """红→绿核心：未知字段候选必须被拒，不得写回主档。"""
        cand = dict(_VALID)
        cand["title"] = "多余字段"  # 2027-01-01 真实缺陷字段
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_root(tmp)
            r = md.ingest({"candidates": [cand]}, write=True,
                          authorization_ref="operational-autonomy-2027-01-01-S4S915-unknown-fields-test",
                          root=root, trust_root_ack=md.TRUST_ROOT_ACK)
            self.assertEqual(r["written"], 0, "未知字段候选被写回=缺陷复现")
            skips = {s["item_id"]: s.get("reason") for s in r["skipped"]}
            self.assertEqual(skips.get("KB-TEST-UNKNOWN-01"), "SKIP_SCHEMA_UNKNOWN_FIELDS",
                             f"拒绝理由不符：{skips}")

    def test_02_validate_kb_reports_unknown_drift(self):
        """存量主档若被污染，validate_kb 须能报告（只报告不回改）。"""
        bad = dict(_VALID)
        bad["item_id"] = "KB-TEST-UNKNOWN-02"
        bad["created_at"] = "多余"
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_root(tmp)
            p = os.path.join(root, "knowledge_base_store.json")
            d = json.load(open(p))
            d["items"].append(bad)
            json.dump(d, open(p, "w"), ensure_ascii=False)
            rep = md.validate_kb(root)
            ids = {e["item_id"]: e for e in rep["drift_sample"]}
            self.assertIn("KB-TEST-UNKNOWN-02", ids)
            self.assertTrue(ids["KB-TEST-UNKNOWN-02"].get("unknown"),
                             "validate_kb 未报告未知字段")

    def test_03_clean_candidate_still_passes(self):
        """守卫不放水：字段集恰为 11 必填键的候选照常写回。"""
        cand = dict(_VALID)
        cand["item_id"] = "KB-TEST-CLEAN-01"
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_root(tmp)
            r = md.ingest({"candidates": [cand]}, write=True,
                          authorization_ref="operational-autonomy-2027-01-01-S4S915-unknown-fields-test",
                          root=root, trust_root_ack=md.TRUST_ROOT_ACK)
            self.assertEqual(r["written"], 1)
            self.assertEqual(r["added"][0]["item_id"], "KB-TEST-CLEAN-01")


if __name__ == "__main__":
    unittest.main()
