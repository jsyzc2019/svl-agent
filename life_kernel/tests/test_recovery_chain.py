# -*- coding: utf-8 -*-
"""§4S109 档1 恢复链增强 12 守卫。

G1 预注册+三锁 / G2 真实全绿 / G3 三面精确扫描 / G4 selfcheck 实读七件套 /
G5 漂移诚实暴露 / G6 takeover 通道 / G7 只读零副作用 / G8-G10 四类负向注入 /
G11 Ambient0 / G12 七件套。只断言机制，不放宽判据。
"""
import os
import json
import hashlib
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K_PATH = os.path.join(ROOT, "life_kernel", "kernel.py")


def _load():
    s = importlib.util.spec_from_file_location("k_rc", K_PATH)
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
    pre = json.load(open(os.path.join(ROOT, "prereg_recovery_chain_20261129.json"), encoding="utf-8"))
    assert pre["pre_patch_sha256"]["life_kernel/kernel.py"].startswith("9aa2bf95")
    assert pre["pre_patch_sha256"][".github/workflows/circadian_beat.yml"].startswith("f529e1cd")
    assert pre["authorization"]["verbatim"] == "授权你开通，推进1/2/3"
    assert k.verify_constitution()["lock"].startswith("fe56291b")
    assert open(os.path.join(ROOT, "life_kernel/constitution_amendment.sha256"), encoding="utf-8").read().split()[0].startswith("425e4c64")
    assert open(os.path.join(ROOT, "life_kernel/constitution_amendment_veto.sha256"), encoding="utf-8").read().split()[0].startswith("4c3ab311")


def test_02_real_probe_all_green():
    k = _load()
    r = k.recovery_chain_probe()
    assert r["flag"] == "RECOVERY_CHAIN_READY"
    assert r["n_ok"] == 9 and r["n_total"] == 9 and r["counts"]["BROKEN"] == 0
    assert r["consumed"] is False and r["is_gate_verdict"] is False and r["verdict_unchanged"] is True


def test_03_three_faces_exact():
    k = _load()
    r = k.recovery_chain_probe()
    faces = {}
    for row in r["rows"]:
        assert row["class"] == row["face"], row
        faces[row["face"]] = faces.get(row["face"], 0) + 1
    assert faces == {"INTEGRITY": 3, "INTENT": 3, "BOUNDARY": 3}


def test_04_selfcheck_reads_seven():
    k = _load()
    sc = k.recovery_selfcheck(woken_by="test:guard", now=None, record=False)
    assert sc["seven_piece"] is True and sc["drift"] == [] and sc["selfcheck_flag"] == "SEVEN_INTACT"
    assert set(sc["seven_detail"].keys()) == set(SEVEN.keys())
    assert all(sc["seven_detail"][rel]["match"] for rel in SEVEN)


def test_05_selfcheck_drift_loud_not_silent():
    k = _load()
    src = open(K_PATH, encoding="utf-8").read()
    a = src.index("def recovery_selfcheck(")
    b = src.index("def recovery_chain_probe(")
    seg = src[a:b]
    assert "SEVEN_DRIFT" in seg and "drift" in seg and "selfcheck_flag" in seg
    assert "不静默" in seg and "不改 verdict" in seg


def test_06_takeover_channel():
    k = _load()
    r = k.recovery_chain_probe()
    intent = {x["name"]: x for x in r["rows"] if x["face"] == "INTENT"}
    assert all(x["class"] == "INTENT" for x in intent.values())
    assert "execute_takeover" in intent["takeover白名单执行在位"]["evidence"]


def test_07_readonly_zero_effect():
    k = _load()
    before = {rel: _sha(os.path.join(ROOT, rel)) for rel in SEVEN}
    sc = k.recovery_selfcheck(record=False)
    r = k.recovery_chain_probe()
    after = {rel: _sha(os.path.join(ROOT, rel)) for rel in SEVEN}
    assert before == after
    assert sc["verdict_unchanged"] is True and r["verdict_unchanged"] is True
    assert sc["ambient_still_zero"] is True


def test_08_negative_integrity_gap():
    k = _load()
    r = k.recovery_chain_probe({"force_class": "INTEGRITY_GAP"})
    assert r["flag"] == "NO_RECOVERY_CLAIM"
    broken = [x for x in r["rows"] if x["class"] != x["face"]]
    assert {x["face"] for x in broken} == {"INTEGRITY"}


def test_09_negative_intent_defect():
    k = _load()
    r = k.recovery_chain_probe({"force_class": "INTENT_DEFECT"})
    assert r["flag"] == "NO_RECOVERY_CLAIM"
    broken = [x for x in r["rows"] if x["class"] != x["face"]]
    assert {x["face"] for x in broken} == {"INTENT"}


def test_10_negative_overclaim():
    k = _load()
    r = k.recovery_chain_probe({"force_class": "OVERCLAIM"})
    assert r["flag"] == "NO_RECOVERY_CLAIM"
    broken = [x for x in r["rows"] if x["class"] != x["face"]]
    assert {x["face"] for x in broken} == {"BOUNDARY"}


def test_11_ambient_zero_honesty():
    k = _load()
    sc = k.recovery_selfcheck(record=False)
    assert sc["ambient_still_zero"] is True
    assert "Ambient 恒 0" in sc["honesty"]
    assert "不进判定" in sc["honesty"]


def test_12_seven_piece_unchanged():
    for rel, prefix in SEVEN.items():
        assert _sha(os.path.join(ROOT, rel)).startswith(prefix), rel
