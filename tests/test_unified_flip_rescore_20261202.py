"""统一 flip 随机化重跑回归测试（§4S277）。
验证：旧证据 GAP 仍在(append-only)、新证据严格加平、逐条重算一致、无明文/key、pre_digest 稳定。
"""
import os
import sys
import json
import hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "svagent"))
import evidence_consistency_probe as e

ANCHOR = os.path.join(ROOT, "external_anchor")


def _new():
    return json.load(open(os.path.join(ANCHOR, "UNIFIED_FLIP_RESCORE.json")))


def _recs():
    return [json.loads(l) for l in open(os.path.join(ANCHOR, "UNIFIED_FLIP_RECORDS.jsonl")) if l.strip()]


def test_old_evidence_gap_still_present():
    # append-only:旧证据未改,GAP 仍在(探针如实报)
    r = e.check_partition(e.load_held_out())
    assert r["consistent"] is False
    assert r["inconsistent_fields"]["correct"] == -3


def test_new_evidence_partition_strict():
    d = _new()
    assert d["partition_strict"] is True
    assert d["internals_coherent"] is True
    assert all(v == 0 for v in d["partition_deltas"].values())
    assert len(d["partition_deltas"]) == 6


def test_new_all_acc_matches_original_eval():
    # 确定性判据全量 acc 不受 flip 影响
    d = _new()
    assert d["blocks"]["all"]["correct"] == 322
    assert abs(d["blocks"]["all"]["acc"] - 0.7576) < 1e-4


def test_seen_unseen_sum_to_all():
    d = _new()
    b = d["blocks"]
    assert b["seen"]["correct"] + b["unseen"]["correct"] == b["all"]["correct"]
    assert b["seen"]["n_total"] + b["unseen"]["n_total"] == b["all"]["n_total"]


def test_records_recompute_matches():
    # 现场用 parsed+t_is_a 重算,不信 correct 字段
    recs = _recs()
    recomputed = sum(1 for r in recs if (r["parsed"] == "A") == bool(r["t_is_a"]))
    assert len(recs) == 425
    assert recomputed == _new()["blocks"]["all"]["correct"] == 322


def test_records_no_claim_plaintext_no_key():
    raw = open(os.path.join(ANCHOR, "UNIFIED_FLIP_RECORDS.jsonl"), encoding="utf-8").read().lower()
    for m in ("watermelon", "grapes are toxic", "red shoes", "sk-", "api_key", "claim_a", "claim_b"):
        assert m not in raw


def test_result_and_records_locks():
    for f in ("UNIFIED_FLIP_RESCORE.json", "UNIFIED_FLIP_RECORDS.jsonl"):
        h = hashlib.sha256(open(os.path.join(ANCHOR, f), "rb").read()).hexdigest()
        locked = open(os.path.join(ANCHOR, f + ".sha256")).read().split()[0]
        assert h == locked


def test_prereg_pre_digest_stable_after_backfill():
    d = json.load(open(os.path.join(ROOT, "prereg_unified_flip_rescore_20261202.json")))
    assert d["results"]["status"] == "MEASURED"
    body = {k: v for k, v in d.items() if k not in ("pre_digest", "results")}
    pre = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode()).hexdigest()
    assert pre == d["pre_digest"]


def test_root_cause_confirmed_and_no_gate_impact():
    d = _new()
    assert "CONFIRMED" in _prereg()["results"]["root_cause_verdict"]
    for b in d["blocks"].values():
        assert b["consumed"] is False and b["is_gate_verdict"] is False
        assert b["ambient_still_zero"] is True and b["verdict_unchanged"] is True


def _prereg():
    return json.load(open(os.path.join(ROOT, "prereg_unified_flip_rescore_20261202.json")))
