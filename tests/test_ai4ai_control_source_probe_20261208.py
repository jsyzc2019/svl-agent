"""专项测试：AI4AI 控制权来源探针（D/S/E + E>S>D + 四属性 + 反事实）——2026-12-08。

依据 prereg_ai4ai_control_source_20261208.json (SHA 740685a4 先锁)。
一手文献：Preprints 202610.2999《AI4AI: Toward AI-Discovered Superintelligence》。
纪律：只读、六字段边界、不自封 L3/L5、不混尺、_LAZY=279、盲区 98/98/98。
"""
import hashlib
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "svagent"))

import ai4ai_control_source_probe as m  # noqa: E402

PROPS_AI = {k: "yes" for k in m._PROP_KEYS}


def s8(path):
    return hashlib.sha256(open(os.path.join(ROOT, path), "rb").read()).hexdigest()[:8]


# --- 四属性归属 attribute_decision ---
def test_01_ai_requires_all_four_properties_and_counterfactual():
    v = m.attribute_decision(PROPS_AI, True)
    assert v["source"] == "A" and v["code"] == "AICS.AI_ATTRIBUTED"


def test_02_causal_efficacy_no_downgrades_to_h():
    v = m.attribute_decision({**PROPS_AI, "causal_efficacy": "no"}, True)
    assert v["source"] == "H" and v["code"] == "AICS.NOMINAL_CREDIT"


def test_03_counterfactual_false_downgrades_to_h():
    """反事实不成立(移除 AI 组件不改变轨迹)→不领控制功。"""
    v = m.attribute_decision(PROPS_AI, False)
    assert v["source"] == "H" and v["code"] == "AICS.NOMINAL_CREDIT"


def test_04_literal_property_flagged():
    v = m.attribute_decision({**PROPS_AI, "origination": "maybe"}, True)
    assert v["source"] == "" and v["code"] == "AICS.INVALID_PROPERTIES"


def test_05_missing_property_key_flagged():
    v = m.attribute_decision({"origination": "yes"}, True)
    assert v["code"] == "AICS.INVALID_PROPERTIES"


def test_06_counterfactual_must_be_bool():
    assert m.attribute_decision(PROPS_AI, 1)["code"] == "AICS.INVALID_COUNTERFACTUAL"
    assert m.attribute_decision(PROPS_AI, "yes")["code"] == "AICS.INVALID_COUNTERFACTUAL"


# --- 配置分级 assign_profile（E>S>D）---
def test_07_l0_all_human():
    v = m.assign_profile("H", "H", "H")
    assert v.level == "L0" and v.profile == ("H", "H", "H")


def test_08_l1_direction_only():
    v = m.assign_profile("A", "H", "H")
    assert v.level == "L1"


def test_09_l2_space_regardless_of_direction():
    assert m.assign_profile("A", "A", "H").level == "L2"
    assert m.assign_profile("H", "A", "H").level == "L2"


def test_10_l3_eval_only_and_any_direction():
    assert m.assign_profile("H", "H", "A").level == "L3"
    assert m.assign_profile("A", "A", "A").level == "L3"


def test_11_all_three_ai_is_fact_not_claim():
    """三 A 只标归属事实：必须是"不等于 superintelligence/达级"的否定式澄清，
    不得出现肯定式达级宣称。"""
    v = m.assign_profile("A", "A", "A")
    assert v.code == "AICS.ALL_THREE_AI"
    assert v.action == "attribute_all"
    # 出现 superintelligence 仅允许在"不等于…"的否定澄清中
    assert "不等于 superintelligence" in v.message
    for overclaim in ("已达到", "已达成", "即为 superintelligence", "就是 superintelligence"):
        assert overclaim not in v.message


def test_12_invalid_source_flagged():
    v = m.assign_profile("A", "X", "H")
    assert v.code == "AICS.INVALID_SOURCE" and v.level == ""


def test_13_ruler_mix_guard():
    """把控制源尺映射到审计 L4 / RSI L5 → 混尺 flag。"""
    assert m.assign_profile("A", "H", "H", cross_ruler_claim="等价审计L4").code == "AICS.RULER_MIX_GUARD"
    assert m.assign_profile("A", "H", "H", cross_ruler_claim="达到RSI L5").code == "AICS.RULER_MIX_GUARD"


# --- 六字段边界与不变量 ---
def test_14_six_fields_constant():
    b = m._boundary_fields()
    assert b["verdict"] == "GAP_INCONCLUSIVE"
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["enters_verdict"] is False
    assert b["ambient_still_zero"] is True
    assert b["never_self_declare_L5"] is True


def test_15_selfcheck_all_green():
    d = m.selfcheck()
    assert d["flag"] == "AICS_PROBE_SCORED"
    assert d["passed"] == d["n"] == 17
    assert all(d["detected"].values())


def test_16_repo_self_audit_is_l1_not_l3_l5():
    """本仓 A6/A7 自体检=<A,H,H> L1；D 真、S/E 人类锁定；不自封。"""
    d = m.audit_repo_self()
    assert d["profile"] == ["A", "H", "H"]
    assert d["control_source_level"] == "L1"
    assert d["D"]["source"] == "A" and d["S"]["source"] == "H" and d["E"]["source"] == "H"
    assert d["boundary"]["never_self_declare_L5"] is True
    assert "L5" not in d["code"]


def test_17_no_live_regression_lazy_stays_279():
    """新探针不定义 live_regression，故不进 _LAZY(279)。"""
    assert not hasattr(m, "live_regression")
    import svagent
    assert len(svagent._LAZY) == 279


def test_18_blindspot_unchanged():
    from svagent.mechanism_selfcheck import run_mechanism_selfcheck
    v = run_mechanism_selfcheck()
    assert (v.blindspot_defined_count, v.blindspot_registered_count,
            v.blindspot_covered_count) == (98, 98, 98)
    assert v.flag == "LIVE_SELFCHECK_GREEN"
    assert len(v.boundary_violations) == 0


# --- 锁与文档 ---
def test_19_prereg_sha_sidecar():
    line = open(os.path.join(ROOT, "prereg_ai4ai_control_source_20261208.json.sha256")).read().strip()
    got = hashlib.sha256(open(os.path.join(ROOT, "prereg_ai4ai_control_source_20261208.json"), "rb").read()).hexdigest()
    assert line.split()[0] == got
    assert s8("prereg_ai4ai_control_source_20261208.json") in got


def test_20_frozen_anchors_unchanged():
    assert s8("life_kernel/kernel.py") == "b030e858"
    assert s8("life_kernel/constitution.json") == "fe56291b"
    assert s8("authoritative_state.json") == "5f7a2584"


def test_21_ledger_anchor_unchanged():
    with open(os.path.join(ROOT, "SESSION_HANDOFF.md"), encoding="utf-8") as f:
        head = "".join(f.readline() for _ in range(2400))
    assert hashlib.sha256(head.encode()).hexdigest()[:8] == "b7a34ffd"


def test_22_knowledge_file_exists_and_cites_source():
    p = os.path.join(ROOT, "AI4AI_CONTROL_SOURCE_DEEP_READ_20261208.md")
    assert os.path.exists(p)
    txt = open(p, encoding="utf-8").read()
    assert "202610.2999" in txt
    assert "E>S>D" in txt
    assert "Origination" in txt and "Causal efficacy" in txt
