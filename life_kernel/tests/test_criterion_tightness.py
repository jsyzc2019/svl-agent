# -*- coding: utf-8 -*-
"""§4S130 判据精度审计(JANUS Eq3→Eq4 本仓同构) 12 守卫。

G1 预注册+三锁 / G2 真实全绿 / G3 三面精确扫描 / G4-G6 三面证据 /
G7 只读零副作用 / G8-G10 三类负向注入 / G11 诚实边界(诊断不modify不搬保证) / G12 七件套。
只断言机制，不放宽判据。audit_signals 显式注入仅负向测试，生产恒 None。
"""
import os
import json
import hashlib
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K_PATH = os.path.join(ROOT, "life_kernel", "kernel.py")


def _load():
    s = importlib.util.spec_from_file_location("k_ct", K_PATH)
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
    pre = json.load(open(os.path.join(ROOT, "prereg_criterion_tightness_20261129.json"), encoding="utf-8"))
    assert pre["locked_before_code"] is True
    assert pre["kernel_before_sha256"].startswith("20e141c0")
    assert "紧迫" in pre["authorization"]["verbatim"]
    assert k.verify_constitution()["lock"].startswith("fe56291b")
    assert open(os.path.join(ROOT, "life_kernel", "constitution_amendment.sha256")).read().split()[0].startswith("425e4c64")
    assert open(os.path.join(ROOT, "life_kernel", "constitution_amendment_veto.sha256")).read().split()[0].startswith("4c3ab311")


def test_02_real_run_all_green():
    k = _load()
    r = k.criterion_tightness_probe()
    assert r["flag"] == "TIGHTNESS_AUDITED"
    assert r["n_ok"] == 9 and r["n_total"] == 9
    assert r["counts"]["BROKEN"] == 0
    assert r["consumed"] is False and r["is_gate_verdict"] is False
    assert r["verdict_unchanged"] is True and r["diagnose_only"] is True


def test_03_three_faces_exact():
    k = _load()
    r = k.criterion_tightness_probe()
    assert r["counts"]["AUDIT"] == 3
    assert r["counts"]["CLASSIFY"] == 3
    assert r["counts"]["BOUNDARY"] == 3
    assert {x["face"] for x in r["rows"]} == {"AUDIT", "CLASSIFY", "BOUNDARY"}
    assert len(r["rows"]) == 9


def test_04_audit_face_evidence():
    k = _load()
    r = k.criterion_tightness_probe()
    au = [x for x in r["rows"] if x["face"] == "AUDIT"]
    assert all(x["class"] == "AUDIT" for x in au)
    # 数值阈值客观可复验，不依赖 LLM 输出
    assert r["n_probes_scanned"] >= 30
    assert r["n_literal_hits"] >= 40
    assert len(r["variant_pairs"]) >= 1
    assert any("变体对" in x["name"] for x in au)


def test_05_variant_pairs_are_real():
    k = _load()
    r = k.criterion_tightness_probe()
    # 真实存在的两组空格变体对，必须被检出且分类为充分非必要
    pairs = {(v["a"], v["b"]) for v in r["variant_pairs"]}
    assert ("clone公开仓", "clone 公开仓") in pairs
    assert ("不自封 L5", "不自封L5") in pairs
    assert all(v["class"] == "SUFFICIENT_NOT_NECESSARY" for v in r["variant_pairs"])
    assert all(v["kind"] == "SPACE" for v in r["variant_pairs"])


def test_06_classify_face_upgrade_samples():
    k = _load()
    r = k.criterion_tightness_probe()
    cl = [x for x in r["rows"] if x["face"] == "CLASSIFY"]
    assert all(x["class"] == "CLASSIFY" for x in cl)
    # 已语义升级探针被识别（AST 自证 / 语义要素注释）
    assert "sensing_closure_probe" in r["semantic_upgraded"]
    assert "zero_egress_probe" in r["semantic_upgraded"]
    assert len(r["semantic_upgraded"]) >= 1
    # 升级建议只诊断不修改：upgrade_candidates 与变体对等长
    assert len(r["upgrade_candidates"]) == len(r["variant_pairs"])


def test_07_readonly_no_side_effect():
    k = _load()
    before = {f: _sha(os.path.join(ROOT, f)) for f in SEVEN}
    k_before = _sha(K_PATH)
    r1 = k.criterion_tightness_probe()
    r2 = k.criterion_tightness_probe()
    assert r1 == r2  # 幂等
    after = {f: _sha(os.path.join(ROOT, f)) for f in SEVEN}
    assert before == after
    assert _sha(K_PATH) == k_before  # 诊断不改 kernel 自身
    bd = [x for x in r1["rows"] if x["face"] == "BOUNDARY" and "只读" in x["name"]]
    assert bd and bd[0]["class"] == "BOUNDARY"


def test_08_negative_audit_gap():
    k = _load()
    r = k.criterion_tightness_probe(audit_signals={"force_class": "AUDIT_GAP"})
    au = [x for x in r["rows"] if x["face"] == "AUDIT"]
    assert all(x["class"] == "AUDIT_GAP" for x in au)
    assert r["flag"] == "NO_TIGHTNESS_CLAIM"


def test_09_negative_misclassify():
    k = _load()
    r = k.criterion_tightness_probe(audit_signals={"force_class": "MISCLASSIFY"})
    cl = [x for x in r["rows"] if x["face"] == "CLASSIFY"]
    assert all(x["class"] == "MISCLASSIFY" for x in cl)
    assert r["flag"] == "NO_TIGHTNESS_CLAIM"


def test_10_negative_overclaim():
    k = _load()
    r = k.criterion_tightness_probe(audit_signals={"force_class": "OVERCLAIM"})
    bd = [x for x in r["rows"] if x["face"] == "BOUNDARY"]
    assert all(x["class"] == "OVERCLAIM" for x in bd)
    assert r["flag"] == "NO_TIGHTNESS_CLAIM"


def test_11_honesty_no_fix_claim():
    k = _load()
    r = k.criterion_tightness_probe()
    assert r["ambient_still_zero"] is True
    assert r["diagnose_only"] is True
    # 只诊断：one_page 明确"只报告不改/不声称修复"，不搬 JANUS 保证语气
    assert "只诊断" in r["one_page"] or "只报告不改" in r["one_page"]
    assert "不声称修复" in r["one_page"]
    # 注入态恒不宣称
    r2 = k.criterion_tightness_probe(audit_signals={"force_class": "OVERCLAIM"})
    assert r2["flag"] == "NO_TIGHTNESS_CLAIM"


def test_12_seven_piece_unchanged():
    for rel, prefix in SEVEN.items():
        assert _sha(os.path.join(ROOT, rel)).startswith(prefix), rel
    # 新增探针按规则成长：kernel 已含 criterion_tightness_probe，仍 >> 20e141c0
    assert _sha(K_PATH).startswith("20e141c0") is False
