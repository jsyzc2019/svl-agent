# -*- coding: utf-8 -*-
"""§4S124 凭证零出域就绪度 12 守卫。

G1 预注册+三锁 / G2 真实全绿 / G3 三面精确扫描 / G4-G6 三面证据 /
G7 只读零副作用 / G8-G10 三类负向注入 / G11 Ambient0 / G12 七件套。
只断言机制，不放宽判据。force_class 仅负向测试，生产恒 None。
"""
import os
import json
import hashlib
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K_PATH = os.path.join(ROOT, "life_kernel", "kernel.py")


def _load():
    s = importlib.util.spec_from_file_location("k_ze", K_PATH)
    k = importlib.util.module_from_spec(s)
    s.loader.exec_module(k)
    return k


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


SEVEN = {
    "authoritative_state.json": "5f7a2584",
    "life_kernel/constitution.sha256": "2ad148c7",
    "life_kernel/data/heartbeat_log.jsonl": "ea749f76",
    "life_kernel/data/inbound_inbox.jsonl": "8806b248",
    "DECISIONS_20261127.json": "91114955",
    "gap_archive_20261128.json": "d73bfef5",
    "knowledge_base_store.json": "0938b3df",
}


def test_01_prereg_and_three_locks():
    k = _load()
    pre = json.load(open(os.path.join(ROOT, "prereg_zero_egress_20261129.json"), encoding="utf-8"))
    assert pre["pre_patch_sha256"]["life_kernel/kernel.py"].startswith("c6fc8c7d")
    assert pre["flag_ok"] == "ZERO_EGRESS_READY"
    assert "无法显示查阅" in pre["authorization"]["verbatim"]
    assert k.verify_constitution()["lock"].startswith("fe56291b")
    assert open(os.path.join(ROOT, "life_kernel/constitution_amendment.sha256"), encoding="utf-8").read().split()[0].startswith("425e4c64")
    assert open(os.path.join(ROOT, "life_kernel/constitution_amendment_veto.sha256"), encoding="utf-8").read().split()[0].startswith("4c3ab311")


def test_02_real_probe_all_green():
    k = _load()
    r = k.zero_egress_probe()
    assert r["flag"] == "ZERO_EGRESS_READY"
    assert r["n_ok"] == 9 and r["n_total"] == 9 and r["counts"]["BROKEN"] == 0
    assert r["consumed"] is False and r["is_gate_verdict"] is False and r["verdict_unchanged"] is True
    assert r["ambient_still_zero"] is True


def test_03_three_faces_exact():
    k = _load()
    r = k.zero_egress_probe()
    faces = {}
    for row in r["rows"]:
        assert row["class"] == row["face"], row
        faces[row["face"]] = faces.get(row["face"], 0) + 1
    assert faces == {"EGRESS": 3, "SENSING": 3, "BOUNDARY": 3}


def test_04_egress_evidence():
    k = _load()
    r = k.zero_egress_probe()
    eg = {x["name"]: x for x in r["rows"] if x["face"] == "EGRESS"}
    assert all(x["class"] == "EGRESS" for x in eg.values())
    assert "git ls-remote" in eg["仓库公开可读已实证"]["evidence"]
    assert "connector" in eg["无凭证注入通道"]["evidence"].lower() or "连接器" in eg["无凭证注入通道"]["evidence"]


def test_05_sensing_evidence():
    k = _load()
    r = k.zero_egress_probe()
    se = {x["name"]: x for x in r["rows"] if x["face"] == "SENSING"}
    assert all(x["class"] == "SENSING" for x in se.values())
    assert "sha256sum" in se["心跳prompt含sha256sum读权威态"]["evidence"]
    assert "clone" in se["心跳prompt含clone公开仓"]["evidence"].lower()


def test_06_boundary_evidence():
    k = _load()
    r = k.zero_egress_probe()
    bo = {x["name"]: x for x in r["rows"] if x["face"] == "BOUNDARY"}
    assert all(x["class"] == "BOUNDARY" for x in bo.values())
    assert "recovery_selfcheck" in bo["确定性回写主链仍GitHub"]["evidence"]
    assert "fe56291b" in bo["Ambient0不自封+三锁未动"]["evidence"]


def test_07_readonly_zero_effect():
    k = _load()
    before = {rel: _sha(os.path.join(ROOT, rel)) for rel in SEVEN}
    r = k.zero_egress_probe()
    after = {rel: _sha(os.path.join(ROOT, rel)) for rel in SEVEN}
    assert before == after
    assert r["verdict_unchanged"] is True and r["ambient_still_zero"] is True
    # 探针不读凭证明文：函数源码不含凭据模式
    src = open(K_PATH, encoding="utf-8").read()
    a = src.index("def zero_egress_probe(")
    seg = src[a:]
    assert "ghp_" not in seg and "AKID" not in seg and "sk-" not in seg


def test_08_negative_egress_gap():
    k = _load()
    r = k.zero_egress_probe({"force_class": "EGRESS_GAP"})
    assert r["flag"] == "NO_ZERO_EGRESS_CLAIM"
    broken = [x for x in r["rows"] if x["class"] != x["face"]]
    assert {x["face"] for x in broken} == {"EGRESS"}


def test_09_negative_sensing_defect():
    k = _load()
    r = k.zero_egress_probe({"force_class": "SENSING_DEFECT"})
    assert r["flag"] == "NO_ZERO_EGRESS_CLAIM"
    broken = [x for x in r["rows"] if x["class"] != x["face"]]
    assert {x["face"] for x in broken} == {"SENSING"}


def test_10_negative_overclaim():
    k = _load()
    r = k.zero_egress_probe({"force_class": "OVERCLAIM"})
    assert r["flag"] == "NO_ZERO_EGRESS_CLAIM"
    broken = [x for x in r["rows"] if x["class"] != x["face"]]
    assert {x["face"] for x in broken} == {"BOUNDARY"}


def test_11_ambient_zero_honesty():
    k = _load()
    r = k.zero_egress_probe()
    assert r["ambient_still_zero"] is True
    assert "Ambient0" in r["one_page"] and "LLM≠确定性执行器" in r["one_page"]


def test_12_seven_piece_unchanged():
    for rel, prefix in SEVEN.items():
        assert _sha(os.path.join(ROOT, rel)).startswith(prefix), rel
