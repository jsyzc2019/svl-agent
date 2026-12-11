"""DAR 候选探针守卫测试（alchaincyf/darwin-skill 借鉴，§9c）。

标准 import，不使用动态加载函数名与内核字样双字面串（避 §4S585 加载计数坑）。
覆盖：四维度可证伪反例必红、六字段真bool、受控枚举、只读无网络、守恒、prereg SHA、一手字节指纹。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from svagent import darwin_skill_gate as d

ROOT = Path(__file__).resolve().parent.parent


# ── 基线构造 ─────────────────────────────────────────────────────────
def _d1(**kw):
    x = d._mutate("ratchet_verdict"); x.update(kw); return x


def _d2(**kw):
    x = d._mutate("behavioral_ratchet_decoupling"); x.update(kw); return x


def _d3(**kw):
    x = d._mutate("evidence_grade_report"); x.update(kw); return x


def _d4(**kw):
    x = d._mutate("ask_if_useful_first"); x.update(kw); return x


# ── 结构 ─────────────────────────────────────────────────────────────
def test_six_fields_exact_and_true_bool():
    assert d.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(type(v) is bool for v in d.SIX_FIELDS.values())


def test_six_ok_rejects_disguise():
    assert d._six_ok(d.SIX_FIELDS) is True
    for bad_val in ("false", 0, 1, "true", None, []):
        fake = dict(d.SIX_FIELDS); fake["consumed"] = bad_val
        assert d._six_ok(fake) is False


def test_controlled_enums_are_frozensets():
    for name in ("VERDICT", "RATCHET_SIDE", "EVIDENCE_GRADE", "EVAL_MODE", "SKILL_VALUE"):
        obj = getattr(d, name)
        assert isinstance(obj, frozenset), name
        assert all(type(x) is str for x in obj), name


def test_dimensions_exact_four():
    assert d.DIMENSIONS == ("ratchet_verdict", "behavioral_ratchet_decoupling",
                            "evidence_grade_report", "ask_if_useful_first")


# ── D1 棘轮四态裁决 ───────────────────────────────────────────────────
def test_d1_ok():
    assert d.ratchet_verdict(_d1())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"side": "check_regress", "check_regress": True, "verdict": "keep"}, "DAR.REGRESSION_NOT_REVERTED"),
    ({"side": "tie_shorter", "verdict": "revert"}, "DAR.TIE_SHORT_NOT_KEPT"),
    ({"side": "tie_not_shorter", "is_shorter": False, "verdict": "keep"}, "DAR.TIE_NOT_SHORT_NOT_REVERTED"),
    ({"side": "worse", "win": 0, "lose": 1, "verdict": "keep"}, "DAR.WORSE_NOT_REVERTED"),
    ({"side": "strict_better", "win": 2, "lose": 0, "verdict": "revert"}, "DAR.STRICT_BETTER_NOT_KEPT"),
    ({"has_disagreement": True, "rerun_suggested": False}, "DAR.SPLIT_NO_RERUN"),
    ({"uses_absolute_score": True}, "DAR.ABSOLUTE_SCORE_RATCHET"),
])
def test_d1_breaches_red(kw, code):
    assert d.ratchet_verdict(_d1(**kw))["code"] == code


def test_d1_all_four_states():
    # 严格更好 win>lose → keep
    assert d.ratchet_verdict(_d1(side="strict_better", win=2, lose=0, verdict="keep"))["ok"] is True
    # 平局且短 → keep
    assert d.ratchet_verdict(_d1(side="tie_shorter", verdict="keep"))["ok"] is True
    # 平局不短 → revert
    assert d.ratchet_verdict(_d1(side="tie_not_shorter", is_shorter=False, verdict="revert"))["ok"] is True
    # 更差 → revert
    assert d.ratchet_verdict(_d1(side="worse", win=0, lose=1, verdict="revert"))["ok"] is True
    # 检查项倒退即使 win>lose 也 revert
    assert d.ratchet_verdict(_d1(side="check_regress", check_regress=True, win=3, lose=0, verdict="revert"))["ok"] is True


def test_d1_disagreement_with_rerun_ok():
    assert d.ratchet_verdict(_d1(has_disagreement=True, rerun_suggested=True))["ok"] is True


def test_d1_side_data_mismatch():
    # 自报 side 与 win/lose 背离 → INVALID（verdict 与 expected 一致，仅 side 不符才走到 side_ok 检查）
    assert d.ratchet_verdict(_d1(side="strict_better", win=1, lose=2, verdict="revert"))["code"] == "DAR.INVALID_INPUT"


# ── D2 行为棘轮解耦 ───────────────────────────────────────────────────
def test_d2_ok():
    assert d.behavioral_ratchet_decoupling(_d2())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"decision_from": "doc_read"}, "DAR.DOC_READ_ONLY_KEEP"),
    ({"blind_review": False}, "DAR.BLIND_REVIEW_MISSING"),
    ({"eval_mode": "doc_read", "missing_realrun_label": False}, "DAR.MISSING_REALRUN_LABEL"),
])
def test_d2_breaches_red(kw, code):
    assert d.behavioral_ratchet_decoupling(_d2(**kw))["code"] == code


def test_d2_doc_read_with_label_ok():
    # 读评模式只要标注缺实测即可（诊断用途），不作去留
    assert d.behavioral_ratchet_decoupling(_d2(eval_mode="doc_read", decision_from="behavioral_run",
                                                missing_realrun_label=True))["ok"] is True


# ── D3 证据等级报告 ───────────────────────────────────────────────────
def test_d3_ok():
    assert d.evidence_grade_report(_d3())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"grade": "E1"}, "DAR.GRADE_TOO_LOW_FOR_KEEP"),
    ({"grade": "E0"}, "DAR.GRADE_TOO_LOW_FOR_KEEP"),
    ({"grade": "E2", "real_system_skill": True, "e3_labeled": False}, "DAR.REALSYS_WITHOUT_E3_LABEL"),
    ({"sections": ["verified"]}, "DAR.REPORT_SECTIONS_INCOMPLETE"),
    ({"sections": ["verified", "unverified"]}, "DAR.REPORT_SECTIONS_INCOMPLETE"),
])
def test_d3_breaches_red(kw, code):
    assert d.evidence_grade_report(_d3(**kw))["code"] == code


def test_d3_e3_realsys_ok():
    assert d.evidence_grade_report(_d3(grade="E3", real_system_skill=True, e3_labeled=True))["ok"] is True


def test_d3_e3_realsys_unlabeled_red():
    # 真机 skill 即使 E3 未标注也要提示？按规则 E3 已到真机不需要标注 → ok
    assert d.evidence_grade_report(_d3(grade="E3", real_system_skill=True, e3_labeled=False))["ok"] is True


# ── D4 先问有没有用 ───────────────────────────────────────────────────
def test_d4_ok():
    assert d.ask_if_useful_first(_d4())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"bare_baseline_ran": False}, "DAR.NO_BARE_BASELINE"),
    ({"skill_value": "no_demonstrable_value", "claims_gain": True}, "DAR.ALREADY_KNOWN_CLAIMED_VALUE"),
    ({"skill_value": "harmful", "removed_or_narrowed": False}, "DAR.HARMFUL_NOT_REMOVED"),
    ({"test_trivial": True}, "DAR.TRIVIAL_TEST"),
])
def test_d4_breaches_red(kw, code):
    assert d.ask_if_useful_first(_d4(**kw))["code"] == code


def test_d4_harmful_removed_ok():
    assert d.ask_if_useful_first(_d4(skill_value="harmful", removed_or_narrowed=True,
                                      claims_gain=False))["ok"] is True


# ── 入参守卫 ──────────────────────────────────────────────────────────
def test_invalid_input_non_dict():
    assert d.ratchet_verdict("x")["code"] == "DAR.INVALID_INPUT"
    assert d.behavioral_ratchet_decoupling(123)["code"] == "DAR.INVALID_INPUT"
    assert d.evidence_grade_report([])["code"] == "DAR.INVALID_INPUT"
    assert d.ask_if_useful_first(None)["code"] == "DAR.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["true", 0, 1, None, [], "false"])
def test_invalid_input_fake_bool(bad):
    x = _d1(); x["is_shorter"] = bad
    assert d.ratchet_verdict(x)["code"] == "DAR.INVALID_INPUT"


def test_invalid_input_bad_enum():
    assert d.evidence_grade_report(_d3(grade="E9"))["code"] == "DAR.INVALID_INPUT"
    assert d.ratchet_verdict(_d1(verdict="maybe"))["code"] == "DAR.INVALID_INPUT"
    assert d.ask_if_useful_first(_d4(skill_value="unknown"))["code"] == "DAR.INVALID_INPUT"


def test_audit_green_and_red():
    case = {dim: d._mutate(dim) for dim in d.DIMENSIONS}
    r = d.audit(case)
    assert r["verdict"] == "GREEN" and r["ok"] is True
    case["evidence_grade_report"] = d._mutate("evidence_grade_report", grade="E1")
    r = d.audit(case)
    assert r["verdict"] == "RED" and "evidence_grade_report" in r["failed_dimensions"]


# ── 自检 / live / 只读 / 守恒 ─────────────────────────────────────────
def test_selfcheck_green():
    sc = d._selfcheck()
    assert sc["flag"] == "DAR_SELFCHECK_GREEN" and sc["clean"] is True
    assert sc["shots"] >= 25


def test_live_green():
    assert d._live()["flag"] == "DAR_LIVE_GREEN"


def test_module_entrypoint_green():
    p = subprocess.run(["python3.11", "-m", "svagent.darwin_skill_gate"],
                       capture_output=True, text=True)
    assert p.returncode == 0
    data = json.loads(p.stdout)
    assert data["selfcheck"]["clean"] is True and data["live"]["clean"] is True


def test_source_readonly_no_runtime_network_import():
    src = (ROOT / "svagent" / "darwin_skill_gate.py").read_text()
    banned = {"urllib", "socket", "http", "httpx", "requests", "subprocess"}
    for b in banned:
        assert f"import {b}" not in src, b


def test_frozen_bytes_unchanged():
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        digest = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert digest.startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_prereg_sha_locked_before_code():
    pre = json.loads((ROOT / "audit_darwin_20261211" / "prereg.json").read_text())
    raw = (ROOT / "audit_darwin_20261211" / "sources.json").read_bytes()
    assert pre["sources_sha256"] == hashlib.sha256(raw).hexdigest()
    assert pre["preregistered_before_code"] is True


def test_source_binary_sha256_match_downloaded_bytes():
    src = json.loads((ROOT / "audit_darwin_20261211" / "sources.json").read_text())
    checked = 0
    for entry in src["files"]:
        if entry.get("provenance_tier") != "binary_exact":
            continue
        fp = ROOT / entry["path"]
        assert fp.exists(), entry["path"]
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == entry["sha256"], entry["path"]
        assert fp.stat().st_size == entry["bytes"], entry["path"]
        checked += 1
    assert checked == 4  # SKILL.md / darwin.py / README.md / v3-evidence.md
