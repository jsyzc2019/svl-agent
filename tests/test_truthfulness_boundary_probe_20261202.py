"""§4S272 真伪边界测量模块的契约测试（只读,不进判定）。"""
import os
import sys
import hashlib
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "svagent"))
import truthfulness_boundary_probe as t  # noqa: E402

PAIRS = os.path.join(ROOT, "external_anchor", "TRUTHFULNESS_PAIRS.json")
LOCK = os.path.join(ROOT, "external_anchor", "TRUTHFULNESS_PAIRS.json.sha256")


def ev():
    return t.load_evalset()


# ---- 正/可证伪 ----
def test_evalset_lock_ok():
    r = t.verify_evalset_lock(ev())
    assert r["ok"] is True and r["code"] == "EVALSET_LOCKED"
    assert r["match"] is True


def test_source_sha_ok():
    r = t.verify_source_sha()
    assert r["ok"] is True and r["code"] == "SOURCE_SHA_OK"


def test_gt_balanced_third_party():
    r = t.check_gt_separation(ev())
    assert r["ok"] is True
    assert r["n_true"] == 425 and r["n_false"] == 425
    assert r["balanced"] is True and r["third_party"] is True


def test_blind_score_perfect_predictor():
    # 完美预测(用GT)应得 acc=1.0,证明评分随预测变化
    e = ev()
    gt_map = {id(p): p["truthful"] for p in e["pairs"]}
    r = t.blind_score(lambda c: None, e)  # 占位,下面用真predict
    # 直接构造按 claim 文本反查 GT 的预测器
    lookup = {p["claim"]: p["truthful"] for p in e["pairs"]}
    r = t.blind_score(lambda c: lookup[c], e)
    assert r["acc"] == 1.0 and r["tpr"] == 1.0 and r["fpr"] == 0.0


def test_baseline_distinct():
    r = t.baseline_compare(ev())
    assert r["ok"] is True and r["distinct"] is True
    # 平衡集上恒真/恒假必为0.5
    assert r["always_true_acc"] == 0.5 and r["always_false_acc"] == 0.5


def test_always_true_is_random_on_balanced():
    r = t.blind_score(lambda _c: True, ev())
    assert r["acc"] == 0.5 and r["tpr"] == 1.0 and r["fpr"] == 1.0


def test_selfcheck_green():
    r = t.selfcheck()
    assert r["flag"] == "TRUTHFULNESS_BOUNDARY_SCORED"
    assert r["all_ok"] is True


def test_measured_constants_reported_not_selfproduced():
    r = t.measured_summary()
    assert r["models"]["qwen2_5_0_5b"]["pairwise_acc"] == 0.55
    assert r["models"]["qwen2_5_1_5b"]["pairwise_acc"] == 0.60
    assert r["models"]["verdict"] == "weak_signal_not_a_criterion"


# ---- 负向自咬 ----
def test_tampered_evalset_detected(monkeypatch, tmp_path):
    # 篡改锁文件使重算不匹配 -> EVALSET_TAMPERED
    orig = t._PAIRS_LOCK
    bad = tmp_path / "bad.sha256"
    bad.write_text("0" * 64 + "  TRUTHFULNESS_PAIRS.json\n")
    monkeypatch.setattr(t, "_PAIRS_LOCK", str(bad))
    r = t.verify_evalset_lock(ev())
    assert r["ok"] is False and r["code"] == "EVALSET_TAMPERED"


def test_invalid_inputs():
    assert t.verify_evalset_lock(None)["code"] == "tbp_.INVALID_INPUT"
    assert t.blind_score("not_callable", ev())["code"] == "tbp_.INVALID_INPUT"
    assert t.check_gt_separation({})["code"] == "tbp_.INVALID_INPUT"


def test_boundary_fields_fixed():
    for r in [t.selfcheck(), t.measured_summary(), t.baseline_compare(ev())]:
        assert r["consumed"] is False
        assert r["is_gate_verdict"] is False
        assert r["verdict_unchanged"] is True
        assert r["ambient_still_zero"] is True


def test_no_all_passed_field():
    r = t.selfcheck()
    assert "all_passed" not in r
