#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""验证样本库测试（prereg V1-V7；红→绿见证桥接 §8）。tmp 隔离，不碰真仓库文件。"""
import json
import os
import shutil

import pytest

from tools import validation_sample_bank as V


@pytest.fixture()
def tmp_repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    (root / "life_kernel" / "data").mkdir(parents=True)
    # 合成一个研究目录：带 result.json（verdict A 级）与 samples.json（2 条）
    d = root / "audit_demo_x" / "downloads"
    d.mkdir(parents=True)
    (root / "audit_demo_x" / "result.json").write_text(
        json.dumps({"verdict": "CROSS_SET_PARTIAL"}, ensure_ascii=False))
    (d / "samples_blind.json").write_text(json.dumps(
        [{"claim": "a", "judge": True}, {"claim": "b", "judge": False}],
        ensure_ascii=False))
    # 空样本文件与坏 JSON 各一（验证 SKIP 诚实路径）
    d2 = root / "audit_demo_y"
    d2.mkdir()
    (d2 / "samples.json").write_text(json.dumps([]))
    (d2 / "samples_bad.json").write_text("{broken")
    return str(root)


def _harvest(root, write=False, auth=""):
    return V.harvest(root=root, write=write, authorization_ref=auth)


def test_v1_deterministic_same_digest(tmp_repo):
    a, b = _harvest(tmp_repo), _harvest(tmp_repo)
    assert a["digest"] == b["digest"]
    assert [c["sample_id"] for c in a["candidates"]] == \
           [c["sample_id"] for c in b["candidates"]]


def test_v2_honest_provenance_and_verdict_grade(tmp_repo):
    out = _harvest(tmp_repo)
    assert out["candidates"], "合成样本应被回收"
    for c in out["candidates"]:
        assert c["source_dir"] and c["source_file"] and c["source_sha8"]
    assert all(c["verdict_grade"] == "CROSS_SET_PARTIAL"
               for c in out["candidates"])


def test_v2_verdict_unreadable_is_honest_unverified(tmp_path):
    root = tmp_path / "r2"
    root.mkdir()
    (root / "life_kernel" / "data").mkdir(parents=True)
    d = root / "audit_noverdict"
    d.mkdir()
    (d / "samples.json").write_text(json.dumps([{"x": 1}]))
    out = V.harvest(root=str(root))
    assert out["candidates"][0]["verdict_grade"] == V.VERDICT_UNKNOWN


def test_v3_criterion_mechanical_mapping_no_fabrication(tmp_repo):
    out = _harvest(tmp_repo)
    kinds = {c["criterion_kind"] for c in out["candidates"]}
    assert kinds <= set(V.CRITERION_MAP.values()) | {"generic",
                                                     "claim_judging", "pair_control"}


def test_v4_write_requires_authorization(tmp_repo):
    with pytest.raises(SystemExit):
        _harvest(tmp_repo, write=True, auth="")
    with pytest.raises(SystemExit):
        _harvest(tmp_repo, write=True, auth="不算裁定")


def test_v4_idempotent_replay_all_skip(tmp_repo):
    auth = "user-裁定-2026-12-29-十天闭环通道自由执行授权"
    r1 = _harvest(tmp_repo, write=True, auth=auth)
    assert r1["written"] is True
    bank = os.path.join(tmp_repo, V.BANK_REL)
    n1 = len(open(bank, encoding="utf-8").read().splitlines())
    r2 = _harvest(tmp_repo, write=True, auth=auth)
    n2 = len(open(bank, encoding="utf-8").read().splitlines())
    assert n1 == n2, "幂等重放不得重复写入"
    assert all(s["reason"] == "SKIP_DUPLICATE" for s in r2["skipped"]
               if "sample_id" in s)


def test_v6_red_witness_no_idempotence_produces_duplicates(tmp_repo, monkeypatch):
    """红臂见证：幂等守卫禁用必须真实重复写入——守卫必要性机械证明。"""
    auth = "user-裁定-2026-12-29-十天闭环通道自由执行授权"
    _harvest(tmp_repo, write=True, auth=auth)
    # 禁用幂等守卫：清空 existing_ids 的来源（绕过 bank 读取）
    monkeypatch.setattr(V, "_load_bank", lambda path: [])
    r2 = V.harvest(root=tmp_repo, write=True,
                   authorization_ref=auth)
    assert r2["written"] is True and len(r2["candidates"]) > 0
    bank = os.path.join(tmp_repo, V.BANK_REL)
    ids = [json.loads(l)["sample_id"] for l in open(bank, encoding="utf-8")]
    assert len(ids) != len(set(ids)), "守卫禁用版必须产出重复 sample_id"


def test_v5_query_returns_retrievable_samples(tmp_repo):
    auth = "user-裁定-2026-12-29-十天闭环通道自由执行授权"
    _harvest(tmp_repo, write=True, auth=auth)
    st = V.stats(root=tmp_repo)
    assert st["total"] > 0
    kind = next(iter(st["by_criterion_kind"]))
    q = V.query(kind, root=tmp_repo)
    assert q["hit_count"] == st["total"]
    assert "prereg" in q["note"]  # 复用须使用方 prereg 声明（V5）


def test_v7_never_touches_frozen_or_kernel(tmp_repo):
    """写库只写声明的 bank/log 两文件，不触碰内核与冻结面。"""
    before = {}
    for rel in ("life_kernel/kernel.py", "life_kernel/constitution.json"):
        before[rel] = open(os.path.join(tmp_repo, rel), "rb").read() \
            if os.path.exists(os.path.join(tmp_repo, rel)) else None
    auth = "user-裁定-2026-12-29-十天闭环通道自由执行授权"
    _harvest(tmp_repo, write=True, auth=auth)
    for rel, b in before.items():
        p = os.path.join(tmp_repo, rel)
        if b is None:
            assert not os.path.exists(p)
        else:
            assert open(p, "rb").read() == b
