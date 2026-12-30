#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""记忆蒸馏器测试（prereg aa7a2937 判据 D1/D2/D3/D4/D5；红→绿见证桥接 §8）。

tmp 隔离：所有写入只发生在 tmp_path 合成仓，绝不触碰真仓 KB。
红臂（--no-dedup 守卫禁用）必须真实产出重复条目 = 守卫必要性机械见证。
"""
import json
import os
import shutil

import pytest

from tools import memory_distiller as md

DECLARED_DIRS = sorted(s["dir"] for s in md.DECLARED_SOURCES)


@pytest.fixture()
def tmp_repo(tmp_path):
    """合成仓：复制真实 result.json 到 tmp（保持判据真实），KB 从空仓开始。"""
    root = tmp_path / "repo"
    root.mkdir()
    (root / "life_kernel" / "data").mkdir(parents=True)
    (root / KB_REL_NAME).write_text(json.dumps({"items": []}, ensure_ascii=False))
    for d in DECLARED_DIRS:
        src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           d, "result.json")
        dst = root / d
        dst.mkdir()
        shutil.copy(src, dst / "result.json")
    return str(root)


KB_REL_NAME = "knowledge_base_store.json"


def _run_distill(root):
    return md.distill(root)


def test_d1_deterministic_same_digest(tmp_repo):
    a, b = _run_distill(tmp_repo), _run_distill(tmp_repo)
    assert a["digest"] == b["digest"]
    assert a["candidates"] == b["candidates"]


def test_d2_candidates_schema_v1_complete(tmp_repo):
    out = _run_distill(tmp_repo)
    assert out["candidates"], "至少应有一条候选（真实记忆审计结论可蒸馏）"
    for c in out["candidates"]:
        assert md.schema_check(c) == [], f"{c['item_id']} 缺键 {md.schema_check(c)}"


def test_d5_verdict_mismatch_honest_skip(tmp_repo):
    # 篡改一个源的 verdict 字段 → 必须如实 SKIP，不得编造条目
    d = DECLARED_DIRS[0]
    r = json.load(open(os.path.join(tmp_repo, d, "result.json")))
    if isinstance(r.get("verdict"), dict):
        r["verdict"]["code"] = "TAMPERED"
    else:
        r["verdict"] = "TAMPERED"
    json.dump(r, open(os.path.join(tmp_repo, d, "result.json"), "w"),
              ensure_ascii=False)
    out = md.distill(tmp_repo)
    assert any(s.get("reason") == "SKIPPED_VERDICT_MISMATCH" and s["dir"] == d
               for s in out["skipped"])


def test_d3_dedup_guard_green_skips_duplicate(tmp_repo):
    out = md.distill(tmp_repo)
    dup = dict(out["candidates"][0])
    kb = json.load(open(os.path.join(tmp_repo, md.KB_REL)))
    kb["items"].append({**dup, "item_id": "KB-EXISTING"})
    json.dump(kb, open(os.path.join(tmp_repo, md.KB_REL), "w"), ensure_ascii=False)
    cpath = tmp_repo + "/cands.json"
    json.dump({"candidates": out["candidates"]}, open(cpath, "w"), ensure_ascii=False)
    r = md.ingest(json.load(open(cpath)), write=True,
                  authorization_ref=AUTH, root=tmp_repo, trust_root_ack=md.TRUST_ROOT_ACK)
    assert any(s["reason"] == "SKIP_DUPLICATE" for s in r["skipped"])
    assert not any(a["mechanism"] == dup["mechanism"] and a["item_id"] != "KB-EXISTING"
                   for a in r["added"])


def test_d3_red_witness_no_dedup_produces_duplicate(tmp_repo):
    """红臂见证：守卫禁用（--no-dedup）必须真实产出重复条目——
    即守卫是必要的；绿臂（上一测试）守卫生效跳过。红→绿成对。"""
    out = md.distill(tmp_repo)
    dup = dict(out["candidates"][0])
    kb = json.load(open(os.path.join(tmp_repo, md.KB_REL)))
    kb["items"].append({**dup, "item_id": "KB-EXISTING"})
    json.dump(kb, open(os.path.join(tmp_repo, md.KB_REL), "w"), ensure_ascii=False)
    cpath = tmp_repo + "/cands.json"
    json.dump({"candidates": [dup]}, open(cpath, "w"), ensure_ascii=False)
    r = md.ingest(json.load(open(cpath)), write=True, authorization_ref=AUTH,
                  root=tmp_repo, no_dedup=True, trust_root_ack=md.TRUST_ROOT_ACK)
    added_mechs = [md.normalize_mechanism(a["mechanism"]) for a in r["added"]]
    assert md.normalize_mechanism(dup["mechanism"]) in added_mechs, \
        "守卫禁用版必须放行重复——否则守卫无见证意义"


def test_d4_write_gate_requires_authorization(tmp_repo):
    out = md.distill(tmp_repo)
    cpath = tmp_repo + "/cands.json"
    json.dump(out, open(cpath, "w"), ensure_ascii=False)
    with pytest.raises(SystemExit):
        md.ingest(json.load(open(cpath)), write=True, authorization_ref="", root=tmp_repo)
    with pytest.raises(SystemExit):
        md.ingest(json.load(open(cpath)), write=True,
                  authorization_ref="随便一句话不算裁定", root=tmp_repo)


def test_d4_ingest_end_to_end_writes_kb_and_log(tmp_repo):
    out = md.distill(tmp_repo)
    cpath = tmp_repo + "/cands.json"
    json.dump(out, open(cpath, "w"), ensure_ascii=False)
    auth = "user-裁定-2026-12-29-十天闭环通道自由执行授权"
    r = md.ingest(json.load(open(cpath)), write=True, authorization_ref=auth,
                  root=tmp_repo, trust_root_ack=md.TRUST_ROOT_ACK)
    assert r["written"] is True
    kb = json.load(open(os.path.join(tmp_repo, md.KB_REL)))
    ids = {i["item_id"] for i in kb["items"]}
    assert {a["item_id"] for a in r["added"]} <= ids
    log = os.path.join(tmp_repo, "life_kernel", "data", "distillation_log.jsonl")
    recs = [json.loads(l) for l in open(log, encoding="utf-8") if l.strip()]
    rec = recs[-1]
    assert rec["authorization_ref"] == auth
    assert rec["kb_sha256_before"] == r["kb_sha256_before"]
    assert rec["kb_sha256_before"] != rec["kb_sha256_after"]
    for k in ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
              "enters_verdict", "never_self_declare_L5", "auto_adopt_allowed"):
        assert rec[k] == {"verdict_unchanged": True, "consumed": False,
                          "is_gate_verdict": False, "ambient_still_zero": True,
                          "enters_verdict": False, "never_self_declare_L5": True,
                          "auto_adopt_allowed": False}[k]
    # 幂等：同候选重放 → 全部 SKIP_DUPLICATE，KB 不再增长
    r2 = md.ingest(json.load(open(cpath)), write=True, authorization_ref=auth,
                   root=tmp_repo, trust_root_ack=md.TRUST_ROOT_ACK)
    assert r2["added"] == [] and all(
        s["reason"] == "SKIP_DUPLICATE" for s in r2["skipped"])


def test_d2_validate_kb_reports_drift_without_repair(tmp_repo):
    kb = json.load(open(os.path.join(tmp_repo, md.KB_REL)))
    kb["items"].append({"item_id": "KB-BROKEN", "kind": "reasoning_lesson"})  # 缺 9 键
    json.dump(kb, open(os.path.join(tmp_repo, md.KB_REL), "w"), ensure_ascii=False)
    rep = md.validate_kb(tmp_repo)
    assert rep["schema_drift"] == 1 and rep["drift_sample"][0]["item_id"] == "KB-BROKEN"
    # 只报告不回改
    kb2 = json.load(open(os.path.join(tmp_repo, md.KB_REL)))
    assert any(i["item_id"] == "KB-BROKEN" for i in kb2["items"])


AUTH = "user-裁定-2026-12-29-十天闭环通道自由执行授权"


def test_r2_trust_root_guard_blocks_write_without_ack(tmp_repo):
    """shift-left unit_guard：写回必须显式确认 R2（七件套 KB 信任根不可逆）。"""
    out = md.distill(tmp_repo)
    cpath = tmp_repo + "/cands.json"
    json.dump(out, open(cpath, "w"), ensure_ascii=False)
    with pytest.raises(SystemExit):
        md.ingest(json.load(open(cpath)), write=True, authorization_ref=AUTH,
                  root=tmp_repo)  # 缺 trust_root_ack → 拒写
    with pytest.raises(SystemExit):
        md.ingest(json.load(open(cpath)), write=True, authorization_ref=AUTH,
                  root=tmp_repo, trust_root_ack="随便一句不算确认")


def test_r2_red_witness_ack_guard_removed_write_proceeds(tmp_repo, monkeypatch):
    """红臂见证：R2 确认守卫被禁用时写回必须静默放行——证明守卫必要（红→绿成对）。"""
    monkeypatch.setattr(md, "TRUST_ROOT_ACK", "")
    out = md.distill(tmp_repo)
    cpath = tmp_repo + "/cands.json"
    json.dump(out, open(cpath, "w"), ensure_ascii=False)
    r = md.ingest(json.load(open(cpath)), write=True, authorization_ref=AUTH,
                  root=tmp_repo, trust_root_ack="")
    assert r["written"] is True  # 守卫禁用 → 写回放行（缺陷复现）
