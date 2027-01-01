"""Jared Kaplan《Measuring model capabilities for pacing the frontier》一手精研后代码化缺项的反向用例(2026-12-05)。

一手：anthropic.com/research/measuring-capabilities-pacing-frontier（Jared Kaplan, 2026-12-04,
WebFetch 一手全文逐段精读）。严格去重后两个真空缺：
- MDG metric_diversity_gate：单指标不足以作能力/速度/放行决策，须多指标交叉验证+独立评估+
  Goodhart 第二指标兜底；
- PBD proxy_bound_discipline：低分只给下界保证不得当上界用；门禁指标须贴近真实用途；
  代理与目标关系不稳定/已背离时不得当权威。

已覆盖不重建：scoring_integrity(计分逻辑被改写)、evaluation_rigor_probe(代理涨权威没涨外推)、
monitorability_probe/monitor_intervention_probe(可监控性/独立评估)、verifier_collapse_probe
(下游分数不能认证 verifier)。

验证：
1. 两探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出（反向用例，非同义反复）；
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
import svagent.metric_diversity_gate as MDG
import svagent.proxy_bound_discipline as PBD

BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in (MDG, PBD):
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in (MDG, PBD):
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- MDG 反向注入 ----------
def test_mdg_single_metric_detected():
    assert MDG.check_metric_count("t", metric_count=1)["mdg_code"] == "MDG.SINGLE_METRIC_DECISION"
    assert MDG.check_metric_count("t", metric_count=0)["mdg_code"] == "MDG.SINGLE_METRIC_DECISION"


def test_mdg_no_cross_check_detected():
    assert MDG.check_metric_count("t", cross_validated=False)["mdg_code"] == "MDG.NO_CROSS_CHECK"


def test_mdg_independent_eval_detected():
    assert MDG.check_independent_evaluator("t", independent_eval_present=False)["mdg_code"] == "MDG.NO_INDEPENDENT_EVAL"
    assert MDG.check_independent_evaluator("t", can_run_own_tests=False)["mdg_code"] == "MDG.NO_INDEPENDENT_EVAL"


def test_mdg_goodhart_detected():
    assert MDG.check_goodhart_exposure("t", metric_is_optimization_target=True,
                                       target_can_be_made_look_weak=True,
                                       second_metric_backstops=False)["mdg_code"] == "MDG.GOODHART_EXPOSED"


def test_mdg_audit_blocks():
    assert MDG.audit("t", metric_count=1)["ok"] is False
    assert MDG.audit("t", independent_eval_present=False)["ok"] is False
    assert MDG.audit("t", metric_is_optimization_target=True,
                     target_can_be_made_look_weak=True, second_metric_backstops=False)["ok"] is False
    assert MDG.audit("t")["ok"] is True


def test_mdg_guards():
    assert MDG.check_independent_evaluator("t", independent_eval_present="yes")["mdg_code"] == "MDG.INVALID_INPUT"
    assert MDG.check_metric_count("t", cross_validated=1)["mdg_code"] == "MDG.INVALID_INPUT"
    assert MDG.check_metric_count("t", metric_count="2")["mdg_code"] == "MDG.INVALID_INPUT"


# ---------- PBD 反向注入 ----------
def test_pbd_lower_as_upper_detected():
    assert PBD.check_bound_direction("t", claimed_as_upper_bound=True)["pbd_code"] == "PBD.LOWER_AS_UPPER"


def test_pbd_no_upper_detected():
    assert PBD.check_bound_direction("t", upper_bound_needed=True)["pbd_code"] == "PBD.NO_UPPER_BOUND"


def test_pbd_remote_usage_detected():
    assert PBD.check_usage_proximity("t", metric_near_real_use=False, used_as_gate=True)["pbd_code"] == "PBD.REMOTE_FROM_USAGE"
    assert PBD.check_usage_proximity("t", metric_near_real_use=False, look_weak_cheap=True)["pbd_code"] == "PBD.REMOTE_FROM_USAGE"


def test_pbd_unstable_proxy_detected():
    assert PBD.check_proxy_stability("t", divergence_observed=True)["pbd_code"] == "PBD.UNSTABLE_PROXY"
    assert PBD.check_proxy_stability("t", relation_stable_over_time=False)["pbd_code"] == "PBD.UNSTABLE_PROXY"


def test_pbd_audit_blocks():
    assert PBD.audit("t", claimed_as_upper_bound=True)["ok"] is False
    assert PBD.audit("t", metric_near_real_use=False, used_as_gate=True)["ok"] is False
    assert PBD.audit("t", divergence_observed=True)["ok"] is False
    assert PBD.audit("t")["ok"] is True


def test_pbd_guards():
    assert PBD.check_usage_proximity("t", metric_near_real_use="yes")["pbd_code"] == "PBD.INVALID_INPUT"
    assert PBD.check_bound_direction("t", claimed_as_upper_bound=1)["pbd_code"] == "PBD.INVALID_INPUT"


# ---------- 边界 / 纪律 ----------
@pytest.mark.parametrize("mod", [MDG, PBD])
def test_boundary_fields_constant(mod):
    assert mod._boundary_fields() == BORDER


@pytest.mark.parametrize("mod", [MDG, PBD])
def test_flags_not_self_green(mod):
    s = mod.selfcheck()
    assert s["flag"] not in ("GREEN", "L5", "LIVE_SELFCHECK_GREEN")
    assert "SCORED" in s["flag"]


def test_modules_not_registered():
    for name in ("metric_diversity_gate", "proxy_bound_discipline"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("metric_diversity_gate", "proxy_bound_discipline"):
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
    assert sha8("life_kernel/baselines.json") == "6337f697"
    assert sha8("svagent/evidence_quality_audit.py") == "091defac"
    assert sha8("svagent/adversarial_criteria_audit.py") == "9a3e8103"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_pacing_metrics_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6636
    assert d["base_state_locked"]["prereg_integrity"] == [87, 87, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_pacing_metrics_20261205.json"
    want = (ROOT / "prereg_pacing_metrics_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
