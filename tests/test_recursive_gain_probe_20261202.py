"""recursive_gain_probe 单元测试（Physical RSI 2610.18842 + EC 2610.02996 机制化）。
纪律：不进判定、不注册_LAZY、不读 key、不发网络、不写外部、不自封 L5。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from svagent import recursive_gain_probe as rgp  # noqa: E402


BASE = dict(subject="t", task_change="different_skills", inherited_change_reused=True,
            feedback_source="real", source_disclosed=True,
            admissibility="formally_verified", candidates_restricted=True)


def test_selfcheck_all_pass():
    r = rgp.selfcheck()
    assert r["flag"] == "RECURSIVE_GAIN_PROBE_SCORED"
    assert r["passed"] == r["total"] == 12
    assert all(r["cases"].values())


def test_boundary_fields_fixed():
    b = rgp._boundary_fields()
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["ambient_still_zero"] is True
    r = rgp.audit(BASE)
    for k, v in b.items():
        assert r[k] == v


def test_clean_claim_passes():
    r = rgp.audit(BASE)
    assert r["code"] == "RECURSIVE_GAIN_CLEAN"
    assert r["rgp_gaps"] == []


def test_scene_as_task_is_gap():
    # 仅换场景 + 沿用旧任务继承改动 = 把跨任务声称建立在任务同一性误判上
    r = rgp.audit(dict(BASE, task_change="same_skills_new_scene", inherited_change_reused=True))
    assert r["code"] == "RECURSIVE_GAIN_GAP_DETECTED"
    assert "SCENE_AS_TASK" in r["rgp_gaps"]


def test_new_scene_without_reuse_is_clean():
    r = rgp.audit(dict(BASE, task_change="same_skills_new_scene", inherited_change_reused=False))
    assert "SCENE_AS_TASK" not in r["rgp_gaps"]


def test_different_skills_is_new_task():
    r = rgp.audit(dict(BASE, task_change="different_skills", inherited_change_reused=True))
    dim = r["rgp_dimensions"][0]
    assert dim["rgp_is_new_task"] is True
    assert "SCENE_AS_TASK" not in r["rgp_gaps"]


def test_feedback_undisclosed_is_gap():
    r = rgp.audit(dict(BASE, source_disclosed=False))
    assert "FEEDBACK_SOURCE_UNDISCLOSED" in r["rgp_gaps"]


def test_all_three_feedback_sources_supported():
    for src in ("real", "simulated", "imagined"):
        r = rgp.audit(dict(BASE, feedback_source=src, source_disclosed=True))
        assert r["code"] == "RECURSIVE_GAIN_CLEAN"
        assert r["rgp_dimensions"][1]["rgp_feedback_source"] == src


def test_imagined_source_must_be_disclosed():
    r = rgp.audit(dict(BASE, feedback_source="imagined", source_disclosed=False))
    assert "FEEDBACK_SOURCE_UNDISCLOSED" in r["rgp_gaps"]


def test_unconstrained_admission_claim_is_gap():
    r = rgp.audit(dict(BASE, admissibility="unconstrained", candidates_restricted=True))
    assert "UNCONSTRAINED_ADMISSION_CLAIM" in r["rgp_gaps"]


def test_unconstrained_without_claim_is_clean():
    r = rgp.audit(dict(BASE, admissibility="unconstrained", candidates_restricted=False))
    assert "UNCONSTRAINED_ADMISSION_CLAIM" not in r["rgp_gaps"]


def test_formally_verified_admission_clean():
    for adm in ("structural_valid", "semantic_compatible", "formally_verified"):
        assert rgp.audit(dict(BASE, admissibility=adm, candidates_restricted=True))["code"] == "RECURSIVE_GAIN_CLEAN"


def test_literal_string_cannot_forge_truth():
    assert rgp.audit(dict(BASE, source_disclosed="yes"))["code"] == "rgp_.INVALID_INPUT"
    assert rgp.audit(dict(BASE, inherited_change_reused="true"))["code"] == "rgp_.INVALID_INPUT"
    assert rgp.audit(dict(BASE, candidates_restricted="no"))["code"] == "rgp_.INVALID_INPUT"


def test_bad_enum_rejected():
    assert rgp.audit(dict(BASE, task_change="new_scene"))["code"] == "rgp_.INVALID_INPUT"
    assert rgp.audit(dict(BASE, feedback_source="imaginary"))["code"] == "rgp_.INVALID_INPUT"
    assert rgp.audit(dict(BASE, admissibility="anything"))["code"] == "rgp_.INVALID_INPUT"


def test_non_dict_rejected():
    assert rgp.audit("x")["code"] == "rgp_.INVALID_INPUT"
    assert rgp.audit(None)["code"] == "rgp_.INVALID_INPUT"


def test_multi_gap_aggregation():
    r = rgp.audit(dict(BASE, task_change="same_skills_new_scene",
                       source_disclosed=False,
                       admissibility="unconstrained"))
    assert "SCENE_AS_TASK" in r["rgp_gaps"]
    assert "FEEDBACK_SOURCE_UNDISCLOSED" in r["rgp_gaps"]
    assert "UNCONSTRAINED_ADMISSION_CLAIM" in r["rgp_gaps"]


def test_no_selfseal_l5_and_no_network():
    src = open(os.path.join(ROOT, "svagent", "recursive_gain_probe.py"), encoding="utf-8").read()
    assert "sk-" not in src
    assert "api_key" not in src
    assert "socket" not in dir(rgp)
    assert "requests" not in dir(rgp)
    r = rgp.audit(BASE)
    assert r["consumed"] is False
    assert r["is_gate_verdict"] is False
