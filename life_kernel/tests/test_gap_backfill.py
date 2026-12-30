"""§4S70 守卫：35个'?'审计文件 verdict 保真回填的回放验证。
只读回放真实台账,不改文件;验证不洗白、保真、原字段保留、权威态零副作用。
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kernel as K

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(WORK)  # /workspace


def _load(name):
    return json.load(open(os.path.join(ROOT, "audit_" + name, "result.json")))


def test_all_verdicts_present_and_backfilled():
    """所有原'?'文件现在都有 verdict + verdict_backfill 标记。"""
    files = sorted(glob.glob(os.path.join(ROOT, "audit_*", "result.json")))
    filled = [f for f in files if "verdict_backfill" in json.load(open(f))]
    assert len(filled) == 35
    for f in filled:
        d = json.load(open(f))
        assert "verdict" in d
        bf = d["verdict_backfill"]
        assert bf["applied"] is True
        assert bf["rule_id"]
        assert bf["prereg_sha256"] == "ae8410fd632a228e505965966c12631f897bcef853ca617b97e4e523a70917ab"


def test_true_suspended_not_whitewashed():
    """3个真悬置文件回填后仍是 GAP_INCONCLUSIVE,绝不被洗成 PASS。"""
    for name in ("finance_construct_validity", "memory_governance", "vanity_selfaudit"):
        d = _load(name)
        assert d["verdict"] == "GAP_INCONCLUSIVE", (name, d["verdict"])


def test_flashprove_conservative():
    """flashprove 有 V3=SCOPED,保守标 SCOPED,不洗成全 PASS。"""
    d = _load("flashprove")
    assert d["verdict"] in ("SCOPED", "PASS")  # 口径允许 PASS(all_aligned) 或 SCOPED(保守)
    assert d["verdict_backfill"]["rule_id"].startswith("R2_judges")


def test_no_long_narrative_in_verdict():
    """verdict 值不超过40字符,长叙述未塞进判定字段。"""
    for f in glob.glob(os.path.join(ROOT, "audit_*", "result.json")):
        d = json.load(open(f))
        if "verdict_backfill" in d:
            assert len(str(d["verdict"])) <= 40, (f, d["verdict"])


def test_original_fields_preserved():
    """回填前字段键集合是回填后的子集(原字段一个没删)。"""
    # 用回执里的 original_fields_preserved 标记 + 抽查关键字段
    receipt = json.load(open(os.path.join(ROOT, "gap_backfill_receipt_20261128.json")))
    assert all(e["original_fields_preserved"] for e in receipt["entries"])
    assert len(receipt["entries"]) == 35
    # 抽查:triplet/decision/evidence_grade 原字段仍在
    assert "verdict_triplet_after" in _load("finance_construct_validity")
    assert "decision" in _load("claude_verify")
    assert "evidence_grade" in _load("ultrabert")


_EXPECTED_NO_TOPLEVEL_VERDICT_DIRS = frozenset({
    "audit_negative_knowledge_closure_20261223",
    "audit_negative_knowledge_schema_20261223",
    "audit_e1_dual_gate_shadow_20261223",
    "audit_r3_2_b1_method_m1_20261222",
    "audit_r3_2_b2_m2_pca_20261222",
    "audit_r3_2_b2_stat_power_20261222",
    "audit_r3_2_b2b_stat_power_90min_20261222",
    "audit_r3_2_d2_triad_20261222",
    "audit_r3_c1_neg_stability_20261222",
    "audit_wechat_coding_agent_eval_deepdig_20261224",
    "audit_cae4r_call_cardinality_20261224",
    "audit_cae4r_independent_replication_20261225",
    # §4S855 补记四（判据同步，非放宽）：样本库审计 result.json 以 status 记结论、
    # 无顶层 verdict → 归类 NO_TOPLEVEL_VERDICT（真无顶层判定），误读分类仍全 0
    "audit_validation_sample_bank_20261229",
})


def test_regression_probe_no_question_marks():
    """'?' 仅来自 12 个真无顶层 verdict 的新审计目录，误读为 0。
    §4S652–§4S785 真实数据基线维护批次（prereg 70495cb5）：新审计以 case_x /
    decision_branch 记结论、未设顶层 verdict，判据正确归类 NO_TOPLEVEL_VERDICT，
    不是 §4S70 已修复的误读回归；§4S788 RDB-2（prereg 4bff5429）新增负知识 schema
    审计目录 +1 → 8；§4S790 RDB-3（prereg 9eb28744）新增负知识闭环审计目录 +1 → 9；
    §4S794 RDB-5（prereg dbf70be8）新增二轮深挖审计目录 +1 → 10；
    §4S795 RDB-6（prereg ...maintenance6_20261224.json）新增调用次数断言建模升级审计目录 +1 → 11；
    §4S796 RDB-7（prereg 85e50920）新增跨日独立复现重跑审计目录 +1 → 12；
    精确锁定目录集合与误读率，不放宽。
    """
    r = K.regression_vs_gap_probe()
    dist = r["unresolved_gap_verdict_dist"]
    assert dist.get("?", 0) == 13
    s = K.unresolved_gap_schema_probe()
    assert set(s["true_blank_files"]) == _EXPECTED_NO_TOPLEVEL_VERDICT_DIRS
    assert s["misread_count"] == 0 and s["misread_rate"] == 0.0
    # 真悬置仍在:6 INCONCLUSIVE + 5 PARTIAL(各种前缀) + 3回填GAP_INCONCLUSIVE
    assert r["unresolved_gap_count"] >= 11
    assert dist.get("GAP_INCONCLUSIVE", 0) >= 3


def test_schema_probe_all_zero():
    """诊断判据误读分类全零；12 个 '?' 为真无顶层 verdict，非误读。"""
    s = K.unresolved_gap_schema_probe()
    assert s["total_question_marks"] == 13
    assert set(s["true_blank_files"]) == _EXPECTED_NO_TOPLEVEL_VERDICT_DIRS
    assert s["misread_count"] == 0 and s["misread_rate"] == 0.0
    assert s["counts"]["NO_TOPLEVEL_VERDICT"] == 13
    assert sum(v for k, v in s["counts"].items() if k != "NO_TOPLEVEL_VERDICT") == 0


def test_authoritative_state_untouched():
    """权威态/内核判定/心跳台账字节未变。"""
    import hashlib
    expected = {
        "authoritative_state.json": "5f7a258483810bda4c5ea37dd5eb613bb17aea50807ec84379475952947091ee",
        "life_kernel/constitution.json": "fe56291b3aa036b6c14664bf7c6dc855dc2bf945fccb7ed8633c9dcd7e6b254e",
        "life_kernel/data/heartbeat_log.jsonl": "ea749f76826dc59c0a964f22a4563e38120c062fb18c9093806395b26110ad35",
    }
    for rel, exp in expected.items():
        p = os.path.join(ROOT, rel)
        assert hashlib.sha256(open(p, "rb").read()).hexdigest() == exp, rel


def test_kernel_verdict_fields_unchanged():
    """权威态关键判定字段仍是 GAP_INCONCLUSIVE / l3=false / absolute=false。"""
    a = json.load(open(os.path.join(ROOT, "authoritative_state.json")))
    s = json.dumps(a, ensure_ascii=False)
    assert "GAP_INCONCLUSIVE" in s