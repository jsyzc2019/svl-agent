"""不变量只读探针回归测试（跨文献高价值机制代码化）。

覆盖：控制信号注入检出、版本元组复用门禁、读时重算、反馈/来源分离、
边界四值、无网络无 key、selfcheck 可证伪。不改任何被检对象、不进判定。
"""
import sys
import os
import json

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "svagent"))
import invariant_probe as iv


CLEAN = [
    {"suf": "0000", "t_is_a": True, "parsed": "A", "correct": True},
    {"suf": "0001", "t_is_a": False, "parsed": "B", "correct": True},
]


def test_control_signal_clean_passes():
    r = iv.check_control_signal_integrity(CLEAN)
    assert r["ok"] is True and r["clean"] is True and r["n_hits"] == 0


@pytest.mark.parametrize("token", ["</think>", "｜dsml｜", "<｜user｜>", "<|im_start|>"])
def test_control_token_literal_detected(token):
    recs = json.loads(json.dumps(CLEAN))
    recs[0]["parsed"] = token + " A"
    r = iv.check_control_signal_integrity(recs)
    assert r["ok"] is False and any(h["kind"] == "control_token" for h in r["hits"])


def test_secret_literal_detected():
    r = iv.check_control_signal_integrity([{"suf": "x", "note": "sk-abcdefghijklmnop"}])
    assert r["ok"] is False and any(h["kind"] == "secret_literal" for h in r["hits"])


def test_non_dict_record_flagged():
    r = iv.check_control_signal_integrity([CLEAN[0], "bad"])
    assert r["ok"] is False and any(h["kind"] == "non_dict" for h in r["hits"])


def test_version_tuple_canonical():
    v = iv.version_tuple("aaa111", "bbb222", "chatbot")
    assert v["canonical"] == "aaa111|bbb222|chatbot"


def test_version_same_allows_reuse():
    v = iv.version_tuple("a", "b", "g")
    assert iv.check_version_tuple_reuse(v, dict(v))["ok"] is True


@pytest.mark.parametrize("field", ["config_sha", "model_sha", "group"])
def test_version_any_field_change_blocks_reuse(field):
    v = iv.version_tuple("a", "b", "g")
    cur = dict(v)
    cur[field] = "changed"
    r = iv.check_version_tuple_reuse(cur, v)
    assert r["ok"] is False and field in r["differing_fields"]


def test_version_missing_field_rejected():
    r = iv.check_version_tuple_reuse({"config_sha": "a"}, {"config_sha": "a"})
    assert r["code"] == iv._A["invalid"]


def test_recompute_verified():
    assert iv.verify_recompute(CLEAN, 2)["ok"] is True


def test_recompute_gap_detected():
    r = iv.verify_recompute(CLEAN, 1)
    assert r["ok"] is False and r["recomputed_correct"] == 2


def test_recompute_ignores_self_reported_correct():
    recs = json.loads(json.dumps(CLEAN))
    recs[0]["correct"] = False  # 篡改 records 自带字段
    r = iv.verify_recompute(recs, 2)  # 现场重算仍为 2（用 parsed+t_is_a）
    assert r["ok"] is True and r["recomputed_correct"] == 2


def test_clean_revision_passes():
    r = iv.check_feedback_source_separation(
        {"source_sha": "s1", "feedback_for": "s1", "leaked_source_fields": []})
    assert r["ok"] is True


def test_feedback_leak_detected():
    r = iv.check_feedback_source_separation(
        {"source_sha": "s1", "feedback_for": "s1", "leaked_source_fields": ["current_result"]})
    assert r["ok"] is False and "FEEDBACK_SOURCE_LEAK" in r["reasons"]


def test_unsourced_fact_detected():
    r = iv.check_feedback_source_separation({"leaked_source_fields": []})
    assert r["ok"] is False and "UNSOURCED_FACT" in r["reasons"]


def test_revision_without_target_detected():
    r = iv.check_feedback_source_separation(
        {"source_sha": "s1", "feedback_for": "", "leaked_source_fields": []})
    assert r["ok"] is False and "REVISION_WITHOUT_TARGET" in r["reasons"]


def test_audit_runs_on_real_records():
    a = iv.audit()
    assert a["probe_done"] is True and a["gap_detected"] is False
    assert a["checks"]["control_signal"]["ok"] is True
    assert a["checks"]["recompute_at_read"]["ok"] is True


def test_audit_detects_injected_gap():
    recs = json.loads(json.dumps(CLEAN))
    recs[0]["parsed"] = "</think> A"
    a = iv.audit(recs, reported_correct=2)
    assert a["gap_detected"] is True


def test_all_boundary_fields_fixed():
    r = iv.check_control_signal_integrity(CLEAN)
    assert r["verdict_unchanged"] is True
    assert r["consumed"] is False
    assert r["is_gate_verdict"] is False
    assert r["ambient_still_zero"] is True


def test_invalid_inputs_rejected():
    assert iv.check_control_signal_integrity("bad")["code"] == iv._A["invalid"]
    assert iv.verify_recompute("bad", 1)["code"] == iv._A["invalid"]
    assert iv.check_feedback_source_separation(None)["code"] == iv._A["invalid"]


def test_selfcheck_falsifiable():
    sc = iv.selfcheck()
    assert sc["all_ok"] is True and sc["flag"] == iv._A["selfcheck_ok"]
    assert sc["n_checks"] == 12
    names = [c["name"] for c in sc["checks"]]
    assert "control_token_injection_detected" in names
    assert "feedback_leak_detected" in names


def test_no_network_no_key_no_write():
    """模块不得 import 网络/key 库，也不得写外部文件。"""
    src = open(iv.__file__, encoding="utf-8").read()
    for forbidden in ("requests", "urllib", "socket", "openai", "httpx"):
        assert forbidden not in src
    assert "open(" not in src.replace("with open(_RECORDS_PATH", "").replace("open(_RECORDS_PATH", "")
