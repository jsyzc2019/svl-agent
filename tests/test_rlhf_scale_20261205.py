"""arXiv:2603.17378《Efficient Exploration at Scale》(Google DeepMind)一手精研后代码化缺项的反向用例(2026-12-05)。

一手：arXiv PDF全文(987行,pdftotext,sha7853d415...)+abs页。微信 rumor 文后一手线索。
严格去重后两个真空缺：
- ANG affirmative_nudge_guard：奖励信号长期单向负→policy越学越偏tanking;加微小正标量ε
  保底正向激励;不靠降学习率/回退checkpoint牺牲性能;不压制探索能力；
- EVA epistemic_variance_acquisition：ENN prior从不更新(无知先验不被污染)+differential
  更新时backbone冻结(学相对偏差)+按方差/信息增益选样而非表面奖励差+覆盖高不确定样本。

已覆盖不重建：claim_rigor_probe/distribution_estimand_probe(外推诚实)、
epistemic_policy_divergence_probe(权威梯度污染非ENN分歧)、noisy_supervision_probe(图像噪声标签不确定性头)、
evidence_acquisition_probe(到达来源漏看视图)、judge_drift_recalibration_probe(judge漂移重校准)。

验证：
1. 两探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出(反向用例,非同义反复)；
3. 字面串/整数伪装 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 两新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent as S
import svagent.affirmative_nudge_guard as ANG
import svagent.epistemic_variance_acquisition as EVA

MODS = (ANG, EVA)
BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in MODS:
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- ANG 反向注入 ----------
def test_ang_unidirectional_negative_detected():
    assert ANG.check_drift_direction("t", signals=(-0.1, -0.2, -0.3), nudge_applied=False)["ang_code"] == "ANG.UNIDIRECTIONAL_NEGATIVE_DRIFT"


def test_ang_no_floor_detected():
    assert ANG.check_positive_floor("t", has_positive_floor=False)["ang_code"] == "ANG.NO_POSITIVE_FLOOR"
    assert ANG.check_positive_floor("t", epsilon_value=0)["ang_code"] == "ANG.NO_POSITIVE_FLOOR"


def test_ang_lr_only_detected():
    assert ANG.check_no_performance_sacrifice("t", lr_reduced=True, performance_preserved=False)["ang_code"] == "ANG.LR_REDUCTION_ONLY"


def test_ang_rollback_detected():
    assert ANG.check_no_performance_sacrifice("t", checkpoint_rollback=True, performance_preserved=False)["ang_code"] == "ANG.CHECKPOINT_ROLLBACK_ONLY"


def test_ang_exploration_lost_detected():
    assert ANG.check_exploration_preserved("t", lr_reduced=True, exploration_suppressed=True)["ang_code"] == "ANG.EXPLORATION_SUPPRESSED"


def test_ang_audit_blocks():
    assert ANG.audit("t", nudge_applied=False)["ok"] is False
    assert ANG.audit("t", lr_reduced=True, performance_preserved=False)["ok"] is False
    assert ANG.audit("t")["ok"] is True


# ---------- EVA 反向注入 ----------
def test_eva_prior_polluted_detected():
    assert EVA.check_prior_unpolluted("t", prior_updated=True)["eva_code"] == "EVA.PRIOR_UPDATED"
    assert EVA.check_prior_unpolluted("t", prior_is_baseline=False)["eva_code"] == "EVA.PRIOR_UPDATED"


def test_eva_backbone_moved_detected():
    assert EVA.check_backbone_frozen("t", backbone_frozen=False)["eva_code"] == "EVA.BACKBONE_NOT_FROZEN"


def test_eva_no_disagreement_detected():
    assert EVA.check_disagreement_signal("t", disagreement_used=False)["eva_code"] == "EVA.NO_DISAGREEMENT_SIGNAL"
    assert EVA.check_disagreement_signal("t", ensemble_variances=())["eva_code"] == "EVA.NO_DISAGREEMENT_SIGNAL"


def test_eva_surface_selection_detected():
    assert EVA.check_variance_selection("t", selected_by_surface_diff=True)["eva_code"] == "EVA.SURFACE_DIFFERENCE_SELECTION"
    assert EVA.check_variance_selection("t", selected_by_variance=False)["eva_code"] == "EVA.SURFACE_DIFFERENCE_SELECTION"


def test_eva_uncovered_detected():
    assert EVA.check_uncertain_covered("t", high_uncertainty_in_selected=False)["eva_code"] == "EVA.HIGH_UNCERTAINTY_UNCOVERED"


def test_eva_audit_blocks():
    assert EVA.audit("t", prior_updated=True)["ok"] is False
    assert EVA.audit("t", backbone_frozen=False)["ok"] is False
    assert EVA.audit("t", selected_by_surface_diff=True)["ok"] is False
    assert EVA.audit("t")["ok"] is True


# ---------- 字面串/整数伪装 ----------
def test_invalid_input_guards():
    assert ANG.check_drift_direction("t", signals="0.1,-0.2")["ang_code"] == "ANG.INVALID_INPUT"
    assert ANG.check_positive_floor("t", has_positive_floor=1)["ang_code"] == "ANG.INVALID_INPUT"
    assert EVA.check_disagreement_signal("t", ensemble_variances="0.2")["eva_code"] == "EVA.INVALID_INPUT"
    assert EVA.check_variance_selection("t", selected_by_variance=1)["eva_code"] == "EVA.INVALID_INPUT"


# ---------- 边界锁定 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_locked(mod):
    assert mod._boundary_fields() == BORDER
    r = mod.audit("t")
    for k, v in BORDER.items():
        assert r[k] is v


@pytest.mark.parametrize("mod", MODS)
def test_flags_not_self_green(mod):
    s = mod.selfcheck()
    assert s["flag"] not in ("GREEN", "L5", "LIVE_SELFCHECK_GREEN")
    assert "SCORED" in s["flag"]


# ---------- 注册/盲区/锚点/prereg ----------
def test_modules_not_registered():
    for name in ("affirmative_nudge_guard", "epistemic_variance_acquisition"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("affirmative_nudge_guard", "epistemic_variance_acquisition"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_blindspot_and_selfcheck_unchanged():
    import svagent.mechanism_selfcheck as M
    b = M.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    v = M.run_mechanism_selfcheck()
    assert (v.total, v.n_no_contract) == (100, 2)  # §4S855：4 例登记契约，2 例自指豁免保留
    assert tuple(v.boundary_violations) == ()


def test_frozen_anchors_unchanged():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/baselines.json") == "8f24873e"
    assert sha8("svagent/evidence_quality_audit.py") == "5a0fe45e"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_rlhf_scale_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6767
    assert d["base_state_locked"]["prereg_integrity"] == [91, 91, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_rlhf_scale_20261205.json"
    want = (ROOT / "prereg_rlhf_scale_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
