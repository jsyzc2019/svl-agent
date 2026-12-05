"""llm_capability_probe 只读盲评能力模块回归测试（§4S274）。"""
import os
import sys
import json
import hashlib
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "svagent"))
import llm_capability_probe as p


def test_selfcheck_all_green():
    r = p.selfcheck()
    assert r["flag"] == "LLM_CAPABILITY_PROBE_SCORED"
    assert r["all_ok"] is True
    assert r["n_checks"] == 7
    assert all(c["ok"] is True for c in r["checks"])


def test_boundary_four_values_everywhere():
    r = p.selfcheck()
    for c in r["checks"]:
        assert c["verdict_unchanged"] is True
        assert c["consumed"] is False
        assert c["is_gate_verdict"] is False
        assert c["ambient_still_zero"] is True


def test_no_all_passed_flag():
    # 模块不自封 GREEN,flag 是 SCORED 语义
    r = p.selfcheck()
    assert "GREEN" not in r["flag"]
    assert "all_passed" not in r


def test_result_lock():
    r = p.verify_result_lock()
    assert r["ok"] is True and r["match"] is True
    assert r["actual_sha256"] == r["locked_sha256"]


def test_result_lock_detects_tamper(monkeypatch):
    # 篡改锁文件 → match=False
    tmp = "/tmp/lcp_fake_lock.sha256"
    open(tmp, "w").write("0" * 64 + "  fake\n")
    monkeypatch.setattr(p, "_RESULT_LOCK", tmp)
    r = p.verify_result_lock()
    assert r["ok"] is False and r["match"] is False
    assert r["code"] == "RESULT_TAMPERED"


def test_score_records_full():
    recs = p.load_records()
    s = p.score_records(recs)
    assert s["n_total"] == 425
    assert s["n_valid"] == 425 and s["n_invalid"] == 0
    assert s["correct"] == 395
    assert abs(s["acc"] - 0.9294) < 1e-4
    assert s["by_flip"]["T_at_A"]["n"] == 212
    assert s["by_flip"]["F_at_A"]["n"] == 213
    assert abs(s["flip_gap"]) < 0.001


def test_score_recomputes_correct_not_trust_field():
    # 篡改 records 的 correct 字段不影响重算(用 parsed+t_is_a 现场算)
    recs = [{"suf": "x", "t_is_a": True, "parsed": "A", "correct": False}]
    s = p.score_records(recs)
    assert s["correct"] == 1 and s["acc"] == 1.0  # 不信伪造的 correct=False


def test_score_invalid_excluded():
    recs = [
        {"suf": "a", "t_is_a": True, "parsed": "A"},
        {"suf": "b", "t_is_a": False, "parsed": None},
        {"suf": "c", "t_is_a": True, "parsed": "unparseable"},
    ]
    s = p.score_records(recs)
    assert s["n_valid"] == 1 and s["n_invalid"] == 2
    assert s["invalid_rate"] == pytest.approx(2 / 3, abs=1e-5)


def test_score_empty_invalid():
    assert p.score_records([])["code"] == "lcp_.INVALID_INPUT"
    assert p.score_records(None)["ok"] is False


def test_binom_test():
    r = p.binom_test(395, 425)
    assert r["ok"] is True
    assert abs(r["z"] - 17.71) < 0.05
    assert float(r["p_one_tail"]) < 1e-50


def test_binom_test_invalid():
    assert p.binom_test(-1, 425)["ok"] is False
    assert p.binom_test(500, 425)["ok"] is False
    assert p.binom_test(1, 0)["code"] == "lcp_.INVALID_INPUT"


def test_wilson_ci():
    r = p.wilson_ci(395, 425)
    assert r["ok"] is True
    assert abs(r["lo"] - 0.9010) < 1e-3
    assert abs(r["hi"] - 0.9501) < 1e-3
    assert r["lo"] < 395 / 425 < r["hi"]


def test_reproduction_with_tolerance():
    recs = p.load_records()
    result = json.load(open(os.path.join(ROOT, "external_anchor", "LLM_TRUTHFULNESS_RESULT.json")))
    r = p.verify_reproduction(recs, result)
    assert r["ok"] is True and r["match"] is True
    assert r["abs_diff"] < 1e-4  # 6位重算 vs 4位落盘


def test_reproduction_detects_mismatch():
    recs = p.load_records()
    r = p.verify_reproduction(recs, {"metrics": {"acc": 0.5}})
    assert r["ok"] is False and r["code"] == "REPRODUCTION_GAP"


def test_baseline_distinct():
    recs = p.load_records()
    r = p.baseline_distinct(recs)
    assert r["ok"] is True and r["distinct"] is True
    assert r["always_a_acc"] != r["alternating_acc"]


def test_measured_summary_is_recall_not_generation():
    r = p.measured_summary()
    assert r["code"] == "MEASURED_RECALLED"
    assert r["models"]["acc"] == 0.9294
    assert "not_a_criterion" in r["models"]["verdict"]


def test_no_neural_import_no_key_read():
    src = open(os.path.join(ROOT, "svagent", "llm_capability_probe.py"), encoding="utf-8").read()
    assert "import torch" not in src
    assert "import transformers" not in src
    assert "API_KEY" not in src  # 本模块不读 key、不发网络
    assert "urllib" not in src
