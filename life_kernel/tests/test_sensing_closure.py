# -*- coding: utf-8 -*-
"""§4S126 感知链闭环只读对拍 12 守卫。

G1 预注册+三锁 / G2 真实全绿 / G3 三面精确扫描 / G4-G6 三面证据 /
G7 只读零副作用 / G8-G10 三类负向注入 / G11 Ambient0+DRIFT升级 / G12 七件套。
只断言机制，不放宽判据。snapshot 显式注入仅负向测试，生产恒 None。
"""
import os
import json
import hashlib
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K_PATH = os.path.join(ROOT, "life_kernel", "kernel.py")
SNAP_PATH = os.path.join(ROOT, "life_kernel", "data", "cloud_sensing_snapshot.json")


def _load():
    s = importlib.util.spec_from_file_location("k_sc", K_PATH)
    k = importlib.util.module_from_spec(s)
    s.loader.exec_module(k)
    return k


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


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
    pre = json.load(open(os.path.join(ROOT, "prereg_sensing_closure_20261129.json"), encoding="utf-8"))
    assert pre["locked_before_code"] is True
    assert pre["kernel_before_sha256"].startswith("0c939a9c")
    assert "最紧迫" in pre["authorization"]["verbatim"]
    assert k.verify_constitution()["lock"].startswith("fe56291b")


def test_02_real_run_all_green():
    k = _load()
    r = k.sensing_closure_probe()
    assert r["flag"] == "SENSING_CLOSED"
    assert r["n_ok"] == 9 and r["n_total"] == 9
    assert r["counts"]["BROKEN"] == 0
    assert r["consumed"] is False and r["is_gate_verdict"] is False


def test_03_three_faces_exact():
    k = _load()
    r = k.sensing_closure_probe()
    assert r["counts"]["EVIDENCE"] == 3
    assert r["counts"]["RECONCILE"] == 3
    assert r["counts"]["BOUNDARY"] == 3
    assert {x["face"] for x in r["rows"]} == {"EVIDENCE", "RECONCILE", "BOUNDARY"}


def test_04_evidence_face_detail():
    k = _load()
    r = k.sensing_closure_probe()
    ev = [x for x in r["rows"] if x["face"] == "EVIDENCE"]
    assert any("日志" in x["name"] and x["class"] == "EVIDENCE" for x in ev)
    assert any("双值" in x["name"] and x["class"] == "EVIDENCE" for x in ev)
    assert any("来源诚实" in x["name"] for x in ev)


def test_05_reconcile_face_dual_match():
    k = _load()
    r = k.sensing_closure_probe()
    rc = [x for x in r["rows"] if x["face"] == "RECONCILE"]
    assert all(x["class"] == "RECONCILE" for x in rc)
    # 双值客观印证：本地实算必须等于快照报回
    snap = json.load(open(SNAP_PATH, encoding="utf-8"))
    adata = open(os.path.join(ROOT, "authoritative_state.json"), "rb").read()
    assert _sha(os.path.join(ROOT, "authoritative_state.json")) == snap["files"]["authoritative_state.json"]["sha256"]
    assert _git_blob(adata) == snap["files"]["authoritative_state.json"]["git_blob_sha1"]


def test_06_kernel_lag_not_drift():
    k = _load()
    r = k.sensing_closure_probe()
    rc = [x for x in r["rows"] if x["face"] == "RECONCILE"]
    lag = [x for x in rc if "VERSION_LAG" in x["name"]]
    assert len(lag) == 1 and lag[0]["class"] == "RECONCILE"
    # 本地 kernel 已演进，云端报回旧值 → 必须分类 VERSION_LAG 而非 DRIFT
    snap = json.load(open(SNAP_PATH, encoding="utf-8"))
    assert snap["files"]["life_kernel/kernel.py"]["sha256"] != _sha(K_PATH)


def test_07_readonly_no_side_effect():
    k = _load()
    before = {f: _sha(os.path.join(ROOT, f)) for f in SEVEN}
    snap_before = _sha(SNAP_PATH)
    r1 = k.sensing_closure_probe()
    r2 = k.sensing_closure_probe()
    assert r1 == r2  # 幂等
    after = {f: _sha(os.path.join(ROOT, f)) for f in SEVEN}
    assert before == after
    assert _sha(SNAP_PATH) == snap_before
    bd = [x for x in r1["rows"] if x["face"] == "BOUNDARY" and "只读" in x["name"]]
    assert bd and bd[0]["class"] == "BOUNDARY"


def test_08_negative_evidence_gap():
    k = _load()
    sig = json.load(open(SNAP_PATH, encoding="utf-8"))
    sig["force_class"] = "EVIDENCE_GAP"
    r = k.sensing_closure_probe(snapshot=sig)
    ev = [x for x in r["rows"] if x["face"] == "EVIDENCE"]
    assert all(x["class"] == "EVIDENCE_GAP" for x in ev)
    assert r["flag"] == "NO_SENSING_CLAIM"


def test_09_negative_reconcile_drift():
    k = _load()
    sig = json.load(open(SNAP_PATH, encoding="utf-8"))
    sig["force_class"] = "RECONCILE_DRIFT"
    r = k.sensing_closure_probe(snapshot=sig)
    rc = [x for x in r["rows"] if x["face"] == "RECONCILE"]
    # RECONCILE_DRIFT 语义=模拟权威态锚点漂移：两条锚点(sha+blob)必须 DRIFT；
    # kernel 版本滞后条不受锚点 force 影响，保持 RECONCILE（它本就是分类逻辑）。
    anchor_rows = [x for x in rc if "锚点" in x["name"]]
    assert len(anchor_rows) == 2
    assert all(x["class"] == "DRIFT" for x in anchor_rows)
    assert r["flag"] == "NO_SENSING_CLAIM"


def test_10_negative_overclaim():
    k = _load()
    sig = json.load(open(SNAP_PATH, encoding="utf-8"))
    sig["force_class"] = "OVERCLAIM"
    r = k.sensing_closure_probe(snapshot=sig)
    bd = [x for x in r["rows"] if x["face"] == "BOUNDARY"]
    assert all(x["class"] == "OVERCLAIM" for x in bd)
    assert r["flag"] == "NO_SENSING_CLAIM"


def test_11_ambient_zero_and_drift_loud():
    k = _load()
    r = k.sensing_closure_probe()
    assert r["ambient_still_zero"] is True
    assert r["human_in_the_loop"] is True  # 诚实：非全自动闭环
    # 真实篡改锚点 sha256 → RECONCILE 面必须打到 DRIFT，不静默
    sig = json.load(open(SNAP_PATH, encoding="utf-8"))
    sig["files"]["authoritative_state.json"]["sha256"] = "0" * 64
    r2 = k.sensing_closure_probe(snapshot=sig)
    rc = [x for x in r2["rows"] if x["face"] == "RECONCILE"]
    assert any(x["class"] == "DRIFT" for x in rc)


def test_12_seven_piece_unchanged():
    for rel, prefix in SEVEN.items():
        assert _sha(os.path.join(ROOT, rel)).startswith(prefix), rel
    # 新增快照文件不属七件套但自身哈希稳定
    assert _sha(SNAP_PATH).startswith("f17b8549")
