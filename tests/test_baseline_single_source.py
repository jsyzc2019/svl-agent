"""§4S216 第一阶段框架层：七件套基线单一数据源回归测试。

预注册 6b22fbef…：kernel 4处字典改从 baselines.json 读，值逐字不变；
测试文件保留独立硬编码作交叉验证（不 import baselines，避免自证）。
"""
import json
import os
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from life_kernel import kernel as K


# 独立硬编码（交叉验证基准，不读 baselines.json）
EXPECTED = {
    "authoritative_state.json": "5f7a2584",
    "life_kernel/constitution.sha256": "2ad148c7",
    "life_kernel/data/heartbeat_log.jsonl": "ea749f76",
    "life_kernel/data/inbound_inbox.jsonl": "8806b248",
    "DECISIONS_20261127.json": "91114955",
    "gap_archive_20261128.json": "d73bfef5",
    "knowledge_base_store.json": "0938b3df",
}


def test_baseline_file_matches_frozen_values():
    doc = json.load(open(os.path.join(ROOT, "life_kernel", "baselines.json"), encoding="utf-8"))
    assert doc["seven_piece"] == EXPECTED
    assert doc["_prefix_len"] == 8


def test_loader_returns_frozen_values():
    assert K._load_seven_baseline() == EXPECTED


def test_loader_rejects_malformed(monkeypatch, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"seven_piece": {"only_one": "5f7a2584"}}), encoding="utf-8")
    with pytest.raises(ValueError, match="BASELINES_MALFORMED"):
        K._load_seven_baseline(str(bad))


def test_loader_rejects_wrong_keys(tmp_path):
    bad = tmp_path / "bad2.json"
    wrong = dict(EXPECTED)
    wrong["bogus.json"] = wrong.pop("authoritative_state.json")
    bad.write_text(json.dumps({"seven_piece": wrong}), encoding="utf-8")
    with pytest.raises(ValueError, match="BASELINES_MALFORMED"):
        K._load_seven_baseline(str(bad))


def test_kernel_no_hardcoded_dict_remains():
    """4处字典已接入 loader；源码里 seven_baseline/_seven 字面量字典不再出现。"""
    src = open(os.path.join(ROOT, "life_kernel", "kernel.py"), encoding="utf-8").read()
    # 4处调用
    assert src.count("_load_seven_baseline()") >= 4
    # 基线前缀不应再出现在赋值字典里（文档叙事3处除外，均为字符串内描述）
    assert src.count('"authoritative_state.json": "5f7a2584"') == 0


def test_seven_piece_bytes_unchanged():
    import hashlib
    for rel, prefix in EXPECTED.items():
        actual = hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]
        assert actual == prefix, (rel, actual)
