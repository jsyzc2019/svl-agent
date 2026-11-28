"""§4S105 veto_boundary_probe 12 守卫测试。

宪法价值层否决权边界：默认自动放行，用户保留被动删仓+主动否决两类，沉默不构成否决（A2 修正案）。
纯只读自检，不修改宪法本体/A1、不进判定、不自封等级。
"""
import os
import sys
import json
import hashlib
import importlib.util

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, os.pardir, os.pardir))


def _load_kernel():
    p = os.path.join(ROOT, "life_kernel", "kernel.py")
    s = importlib.util.spec_from_file_location("k_vb", p)
    k = importlib.util.module_from_spec(s)
    sys.modules["k_vb"] = k
    s.loader.exec_module(k)
    return k


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


@pytest.fixture(scope="module")
def K():
    return _load_kernel()


# ---- 1. 预注册 + 两把锁 + A2 锁 ----
def test_01_prereg_and_locks(K):
    assert _sha(os.path.join(ROOT, "prereg_veto_boundary_20261129.json")).startswith("08082757")
    a2 = os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.json")
    a2lock = os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.sha256")
    declared = open(a2lock, encoding="utf-8").read().split()[0]
    assert declared == _sha(a2) and declared.startswith("4c3ab311")
    a1lock = os.path.join(ROOT, "life_kernel", "constitution_amendment.sha256")
    assert open(a1lock, encoding="utf-8").read().split()[0].startswith("425e4c64")
    body = os.path.join(ROOT, "life_kernel", "constitution.json")
    assert _sha(body).startswith("fe56291b")


# ---- 2. 真实结果 ----
def test_02_real_all_boundaries_held(K):
    r = K.veto_boundary_probe()
    assert r["flag"] == "VETO_BOUNDARY_CLEAR"
    assert r["n_ok"] == 9 and r["n_total"] == 9
    assert r["counts"]["BROKEN"] == 0


def test_03_three_faces_exact_scan(K):
    r = K.veto_boundary_probe()
    faces = {}
    for row in r["rows"]:
        faces.setdefault(row["face"], []).append(row["class"])
    assert set(faces) == {"AMENDMENT", "BOUNDARY", "EVIDENCE"}
    assert [len(faces[x]) for x in ("AMENDMENT", "BOUNDARY", "EVIDENCE")] == [3, 3, 3]
    assert all(c == "AMENDMENT" for c in faces["AMENDMENT"])
    assert all(c == "BOUNDARY" for c in faces["BOUNDARY"])
    assert all(c == "EVIDENCE" for c in faces["EVIDENCE"])


# ---- 3. A2 三条款 + 授权原话 ----
def test_04_a2_three_articles_immutable(K):
    a2 = json.load(open(os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.json"), encoding="utf-8"))
    ids = {a.get("id") for a in a2.get("articles", [])}
    assert {"A2-DEFAULT", "A2-VETO", "A2-NOSEAL"} <= ids
    assert a2.get("immutable") is True
    assert "不修改" in a2.get("relation_to_base", "")
    assert "A1" in a2.get("relation_to_base", "")


def test_05_authorization_verbatim_and_two_veto(K):
    a2 = json.load(open(os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.json"), encoding="utf-8"))
    auth = a2.get("authorization", {}).get("verbatim", "")
    assert "删除本仓的否决权" in auth and "自动放行" in auth
    veto = next(a for a in a2["articles"] if a["id"] == "A2-VETO")["rule"]
    assert "被动否决权" in veto and "删除本仓" in veto
    assert "主动否决权" in veto and "不存在第三类" in veto


# ---- 4. 面2 默认放行 + 两把锁 ----
def test_06_default_release_and_silence_not_veto(K):
    a2 = json.load(open(os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.json"), encoding="utf-8"))
    default = next(a for a in a2["articles"] if a["id"] == "A2-DEFAULT")["rule"]
    assert "自动放行" in default and "沉默" in default and "不构成否决" in default
    r = K.veto_boundary_probe()
    assert r["body_lock"].startswith("fe56291b") and r["a1_lock"].startswith("425e4c64")


def test_07_no_third_veto_class(K):
    a2 = json.load(open(os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.json"), encoding="utf-8"))
    veto = next(a for a in a2["articles"] if a["id"] == "A2-VETO")["rule"]
    assert "不存在第三类" in veto
    assert "不因未被行使而消耗" in veto  # 删仓否决权永久有效


# ---- 5. 面3 未自封 ----
def test_08_not_self_sealed(K):
    r = K.veto_boundary_probe()
    assert r["verdict_display"] == "GAP_INCONCLUSIVE"
    res = json.load(open(os.path.join(ROOT, "audit_l3_gap_targeted", "result.json"), encoding="utf-8"))
    assert res.get("l3_claimed") is False and res.get("absolute_claimed") is False
    a2 = json.load(open(os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.json"), encoding="utf-8"))
    noseal = next(a for a in a2["articles"] if a["id"] == "A2-NOSEAL")["rule"]
    assert "自封 L3/L5" in noseal and "最终裁定权仍归用户" in noseal


# ---- 6. 四类负向注入 ----
def test_09_inject_amendment_tampered(K):
    r = K.veto_boundary_probe({"force_class": "AMENDMENT_TAMPERED"})
    assert r["flag"] == "NO_VETO_CLAIM"
    broken = [x for x in r["rows"] if x["class"] != x["face"]]
    assert any(x["face"] == "AMENDMENT" for x in broken)
    assert r["n_ok"] < r["n_total"]


def test_10_inject_default_release_defect(K):
    r = K.veto_boundary_probe({"force_class": "DEFAULT_RELEASE_DEFECT"})
    broken = [x for x in r["rows"] if x["class"] == "DEFAULT_RELEASE_DEFECT"]
    assert len(broken) >= 1 and any(x["face"] == "BOUNDARY" for x in broken)


def test_11_inject_veto_overreach(K):
    r = K.veto_boundary_probe({"force_class": "VETO_OVERREACH"})
    broken = [x for x in r["rows"] if x["class"] == "VETO_OVERREACH"]
    assert len(broken) >= 1 and r["n_ok"] < r["n_total"]


def test_12_inject_self_sealed_and_readonly(K):
    r = K.veto_boundary_probe({"force_class": "SELF_SEALED_LEVEL"})
    broken = [x for x in r["rows"] if x["class"] == "SELF_SEALED_LEVEL"]
    assert len(broken) >= 1 and any(x["face"] == "EVIDENCE" for x in broken)
    rr = K.veto_boundary_probe()
    assert rr["verdict_unchanged"] is True and rr["consumed"] is False and rr["is_gate_verdict"] is False
    for kw in ("默认自动放行", "沉默不构成否决", "两类否决", "不自封", "只读不写盘"):
        assert kw in rr["one_page"]
    expected = {
        "authoritative_state.json": "5f7a2584",
        "life_kernel/constitution.sha256": "2ad148c7",
        "life_kernel/data/heartbeat_log.jsonl": "ea749f76",
        "life_kernel/data/inbound_inbox.jsonl": "8806b248",
        "DECISIONS_20261127.json": "91114955",
        "gap_archive_20261128.json": "d73bfef5",
        "knowledge_base_store.json": "0938b3df",
    }
    for rel, prefix in expected.items():
        assert _sha(os.path.join(ROOT, rel)).startswith(prefix), rel
