"""Terminal-RSI 边界判据探针（TRSI）守卫测试 2026-12-12。

纪律（复用 §4S627-631 踩坑教训）：
- 六字段严格等于固定值且全 bool（不写 all(x is True)——六字段有真有假）
- 四维正反例 + 越界 + 优先级短路 + audit 短路；audit 吃 check 结果非 subject
- 真空测试排除本轮新增探针（防 docstring 自命中）
- prereg/sources 先于代码锁定、sources SHA 匹配、逐字锚点在一手源
- _LAZY 不注册、只读无联网 spawn、冻结面零漂移、三值未动
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT))

import svagent.terminal_rsi_gate as TR  # noqa: E402
from svagent.terminal_rsi_gate import (  # noqa: E402
    audit, check_d1, check_d2, check_d3, check_d4, selfcheck, live,
    _pos_d1, _pos_d2, _pos_d3, _pos_d4, _six_ok, SIX_FIELDS, _A,
    REWARD_SCHEME, CTRF_STATUS, SUCCESS_LABEL, GB_POSITION, TAIL_MODE,
    CRITIC_STATE, CALIBRATION, LR_TREND, STAGE, VERDICT_MODE,
)

BASE = ROOT / "audit_terminal_rsi_20261212"
PRE = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
SRC = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# A. prereg / sources 先锁
# ---------------------------------------------------------------------------
def test_01_prereg_locked_before_code():
    assert PRE["locked_before_code"] is True
    assert PRE["verdict"] == "CODE_INTEGRATED_CANDIDATE"


def test_02_sources_sha_match_prereg():
    assert PRE["locked_sources_sha256"] == _sha(BASE / "sources.json")


def test_03_eleven_sources_all_present_and_hashed():
    assert len(SRC["sources"]) == 11
    for s in SRC["sources"]:
        p = ROOT / s["path"]
        assert p.exists(), s["id"]
        assert _sha(p) == s["sha256"], s["id"]
        assert p.stat().st_size == s["bytes"], s["id"]


def test_04_tiers_binary_exact_dominant():
    tiers = [s["provenance_tier"] for s in SRC["sources"]]
    assert tiers.count("binary_exact") == 10
    assert tiers.count("text_normalized") == 1


def test_05_four_dimensions_locked():
    assert list(PRE["dimensions"].keys()) == ["D1", "D2", "D3", "D4"]


def test_06_reward_math_locked_in_prereg():
    m = PRE["reward_math_locked"]
    assert "q_0.90" in m["fdr_divisor"]
    assert "UNBOUNDED" in m["fdr_reward"]
    assert "0 <= R_SPR < 2" in m["spr_bounds"]
    assert "(gamma_turn,lambda_turn)" in m["tb_gae_clock"]
    assert "Gamma_j Lambda_j" in m["tb_gae_delta"]
    assert "5e-7" in m["lr_schedule"] and "1e-7" in m["lr_schedule"]


def test_07_bia_dedup_declared():
    assert len(PRE["bia_dedup"]["already_covered_borrow_not_rebuild"]) >= 4
    assert len(PRE["bia_dedup"]["true_gap_code_this_round"]) == 4


def test_08_verbatim_anchors_present():
    full = (BASE / "downloads" / "S_paper_full.html").read_text(encoding="utf-8")
    rw = (BASE / "downloads" / "S_repo_readme.md").read_text(encoding="utf-8")
    pr = (BASE / "downloads" / "S_partial_reward.py").read_text(encoding="utf-8")
    assert "Turn-Boundary Skip-Observation GAE" in full
    assert "not part of this release" in rw
    assert "success_smoothed_progress_rewards" in pr


# ---------------------------------------------------------------------------
# B. 六字段（真 bool，严格等值）
# ---------------------------------------------------------------------------
def test_10_six_fields_exact():
    assert SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_11_six_fields_all_bool():
    assert all(isinstance(v, bool) for v in SIX_FIELDS.values())


@pytest.mark.parametrize("mut", [
    {"enters_verdict": False, "verdict_unchanged": False},
    {"consumed": 0}, {"extra": True},
])
def test_12_six_ok_rejects(mut):
    assert not _six_ok({**SIX_FIELDS, **mut})


def test_13_six_ok_accepts_exact():
    assert _six_ok(SIX_FIELDS)


# ---------------------------------------------------------------------------
# C. 受控枚举封闭
# ---------------------------------------------------------------------------
def test_20_enums_are_frozensets():
    for e in (REWARD_SCHEME, CTRF_STATUS, SUCCESS_LABEL, GB_POSITION, TAIL_MODE,
              CRITIC_STATE, CALIBRATION, LR_TREND, STAGE, VERDICT_MODE):
        assert isinstance(e, frozenset)


def test_21_five_stage_enum():
    assert STAGE == frozenset({"BASE", "RSR1", "RPR1", "RSR2", "RPR2"})


# ---------------------------------------------------------------------------
# D1 奖励校准链
# ---------------------------------------------------------------------------
def test_30_d1_ok():
    assert check_d1(_pos_d1())["code"] == _A["ok"]


@pytest.mark.parametrize("scheme", ["UNIFORM_SCALE", "BINARY_SUCCESS"])
def test_31_d1_uniform_rejected(scheme):
    assert check_d1({**_pos_d1(), "reward_scheme": scheme})["code"] == _A["uniform_scale"]


def test_32_d1_fdr_unbounded_rejected():
    assert check_d1({**_pos_d1(), "reward_scheme": "FDR_ONLY"})["code"] == _A["fdr_unbounded"]


def test_33_d1_no_family_divisor():
    assert check_d1({**_pos_d1(), "family_divisor_scoped": False})["code"] == _A["family_divisor_absent"]


@pytest.mark.parametrize("label", ["DECLARED", "PARTIAL_ONLY"])
def test_34_d1_declared_success_rejected(label):
    assert check_d1({**_pos_d1(), "success_label": label})["code"] == _A["declared_success"]


def test_35_d1_success_not_dominant():
    assert check_d1({**_pos_d1(), "success_dominates": False})["code"] == _A["success_not_dominant"]


@pytest.mark.parametrize("bad", [None, [], "x", 1])
def test_36_d1_bad_input(bad):
    assert check_d1(bad)["code"] == _A["invalid"]


def test_37_d1_oos():
    assert check_d1({**_pos_d1(), "reward_scheme": "bogus"})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# D2 TB-GAE turn 链
# ---------------------------------------------------------------------------
def test_40_d2_ok_and_cross_turn_ok():
    assert check_d2(_pos_d2())["code"] == _A["ok"]
    assert check_d2({**_pos_d2(), "gb_position": "CROSS_TURN"})["code"] == _A["ok"]


def test_41_d2_text_length_decay():
    assert check_d2({**_pos_d2(), "decay_by_text_length": True})["code"] == _A["text_length_decay"]


def test_42_d2_observation_as_node():
    assert check_d2({**_pos_d2(), "observation_is_node": True})["code"] == _A["observation_as_node"]


def test_43_d2_cross_turn_no_decay():
    assert check_d2({**_pos_d2(), "gb_position": "CROSS_TURN", "decay_applied_cross_turn": False})["code"] == _A["cross_turn_no_decay"]


def test_44_d2_termination_query_turn():
    assert check_d2({**_pos_d2(), "gb_position": "TERMINATION", "tail_mode": "NONTERMINAL_WITH_BOOTSTRAP"})["code"] == _A["termination_query_turn"]


def test_45_d2_tail_missing_bootstrap():
    assert check_d2({**_pos_d2(), "tail_mode": "NONTERMINAL_MISSING_BOOTSTRAP"})["code"] == _A["tail_missing_bootstrap"]


def test_46_d2_bad_input():
    assert check_d2(None)["code"] == _A["invalid"]
    assert check_d2({**_pos_d2(), "tail_mode": "bogus"})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# D3 critic 交接链
# ---------------------------------------------------------------------------
def test_50_d3_ok_states():
    assert check_d3(_pos_d3())["code"] == _A["ok"]
    assert check_d3({**_pos_d3(), "critic_state": "WARMED"})["code"] == _A["ok"]


@pytest.mark.parametrize("state,expect", [
    ("RESET", "critic_reset"), ("UNINITIALIZED", "critic_uninitialized"),
])
def test_51_d3_critic_bad_state(state, expect):
    assert check_d3({**_pos_d3(), "critic_state": state})["code"] == _A[expect]


@pytest.mark.parametrize("cal,expect", [
    ("SKIPPED", "calibration_skipped"), ("JOINT_FIRST", "joint_before_calibration"),
])
def test_52_d3_calibration_bad(cal, expect):
    assert check_d3({**_pos_d3(), "calibration": cal})["code"] == _A[expect]


def test_53_d3_joint_after_false():
    assert check_d3({**_pos_d3(), "joint_after_calibration": False})["code"] == _A["joint_before_calibration"]


@pytest.mark.parametrize("trend", ["INCREASING", "CONSTANT"])
def test_54_d3_lr_not_decreasing(trend):
    assert check_d3({**_pos_d3(), "actor_lr_trend": trend})["code"] == _A["lr_not_decreasing"]


def test_55_d3_critic_lr_changed():
    assert check_d3({**_pos_d3(), "critic_lr_constant": False})["code"] == _A["critic_lr_changed"]


def test_56_d3_bad_input():
    assert check_d3([])["code"] == _A["invalid"]
    assert check_d3({**_pos_d3(), "actor_lr_trend": 1})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# D4 验证重写链
# ---------------------------------------------------------------------------
def test_60_d4_ok_and_base():
    assert check_d4(_pos_d4())["code"] == _A["ok"]
    assert check_d4({**_pos_d4(), "stage": "BASE", "stage_consolidates_prior": False})["code"] == _A["ok"]


@pytest.mark.parametrize("field,expect", [
    ("rewrite_fresh_verified", "rewrite_unexecuted"),
    ("actor_only_preserves_critic", "critic_destroyed"),
    ("strict_success_verified", "success_not_verified"),
    ("stage_consolidates_prior", "stage_not_consolidated"),
])
def test_61_d4_gaps(field, expect):
    assert check_d4({**_pos_d4(), field: False})["code"] == _A[expect]


def test_62_d4_bad_input():
    assert check_d4(None)["code"] == _A["invalid"]
    assert check_d4({**_pos_d4(), "stage": "bogus"})["code"] == _A["invalid"]


# ---------------------------------------------------------------------------
# E. audit 短路 + 优先级
# ---------------------------------------------------------------------------
def _checks():
    return (check_d1(_pos_d1()), check_d2(_pos_d2()),
            check_d3(_pos_d3()), check_d4(_pos_d4()))


def test_70_audit_all_pass():
    r1, r2, r3, r4 = _checks()
    out = audit(SIX_FIELDS, r1, r2, r3, r4)
    assert out["flag"] == _A["flag"] and out["first_red"] == "NONE"
    assert out["verdict"] == "GAP_INCONCLUSIVE"


def test_71_audit_priority_d4_over_d3():
    r1, r2, _, r4 = _checks()
    d3 = check_d3({**_pos_d3(), "critic_state": "RESET"})
    d4 = check_d4({**_pos_d4(), "rewrite_fresh_verified": False})
    assert audit(SIX_FIELDS, r1, r2, d3, d4)["first_red"] == _A["rewrite_unexecuted"]


def test_72_audit_priority_d3_over_d2():
    r1, _, r3, r4 = _checks()
    d2 = check_d2({**_pos_d2(), "observation_is_node": True})
    d3 = check_d3({**_pos_d3(), "critic_state": "RESET"})
    assert audit(SIX_FIELDS, r1, d2, d3, r4)["first_red"] == _A["critic_reset"]


def test_73_audit_priority_d2_over_d1():
    _, r2, r3, r4 = _checks()
    d1 = check_d1({**_pos_d1(), "reward_scheme": "FDR_ONLY"})
    d2 = check_d2({**_pos_d2(), "observation_is_node": True})
    assert audit(SIX_FIELDS, d1, d2, r3, r4)["first_red"] == _A["observation_as_node"]


def test_74_audit_six_invalid_and_nondict():
    r1, r2, r3, r4 = _checks()
    assert audit({}, r1, r2, r3, r4)["first_red"] == "SIX_FIELDS_INVALID"
    assert audit(SIX_FIELDS, None, r2, r3, r4)["first_red"] == "NON_DICT"


# ---------------------------------------------------------------------------
# F. selfcheck / live
# ---------------------------------------------------------------------------
def test_80_selfcheck_green():
    out = selfcheck()
    assert out["clean"] is True and out["flag"] == "TRSI_SELFCHECK_GREEN"
    assert out["shots"] >= 50


def test_81_live_green():
    out = live()
    assert out["clean"] is True and out["flag"] == "TRSI_LIVE_GREEN"
    assert out["audit_first_red"] == "NONE"


# ---------------------------------------------------------------------------
# G. 红线：_LAZY / 无联网 spawn / 冻结面 / 三值
# ---------------------------------------------------------------------------
def test_90_no_lazy_registration():
    hits = []
    for p in ROOT.rglob("*.py"):
        if "terminal_rsi_gate" in str(p) or "test_terminal_rsi" in str(p):
            continue
        # §4S709 ROEP(rollout_order_evidence_preservation_gate) docstring 含"不注册 _LAZY"
        #   声明 + BIA 近亲点名 terminal_rsi_gate，非真实注册；12-17 建立、非放水，纳入豁免。
        if "rollout_order_evidence_preservation_gate" in str(p):
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if "_LAZY" in txt and "terminal_rsi_gate" in txt:
            hits.append(str(p))
    assert hits == []


def test_91_no_egress_ast():
    tree = ast.parse((ROOT / "svagent" / "terminal_rsi_gate.py").read_text(encoding="utf-8"))
    banned_mods = {"urllib", "requests", "socket", "subprocess", "multiprocessing", "http", "ftplib"}
    banned_calls = {"system", "Popen", "spawn", "check_output", "urlopen"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            assert not any(a.name.split(".")[0] in banned_mods for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            assert n.module.split(".")[0] not in banned_mods
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            assert n.func.attr not in banned_calls


def test_92_no_live_regression_defined():
    tree = ast.parse((ROOT / "svagent" / "terminal_rsi_gate.py").read_text(encoding="utf-8"))
    fns = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in fns


def test_93_frozen_surface_unchanged():
    expect = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expect.items():
        assert _sha(ROOT / rel).startswith(prefix)


def test_94_handoff_first_2400_frozen():
    head = (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400]
    assert hashlib.sha256(b"".join(head)).hexdigest().startswith("b7a34ffd")


def test_95_trilemma_unchanged():
    rv = json.loads((ROOT / "audit_l3_gap_targeted" / "result.json").read_text(encoding="utf-8"))
    assert rv["verdict"] == "GAP_INCONCLUSIVE"
    assert rv["l3_claimed"] is False
    assert rv["absolute_claimed"] is False
