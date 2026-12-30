"""arXiv:2611.34821《LoopTitan: What Does Parameter Revisit Buy a Mixture-of-Experts?》一手精研后代码化缺项的反向用例(2026-12-05)。

一手：arXiv PDF全文(2811行, pdftotext) + abs摘要 + 项目主页 datamllab.github.io/LoopTitan
+ GitHub整包(482文件)。上海AI实验室/SMU, 45页 Phase1技术报告。严格去重后三个真空缺：
- IRP independent_reference_parity：等价性声明须独立代码逐值对账、每值容差内、
  覆盖 forward/grad/optimizer/cache 全维、checkpoint 转换后 argmax 一致；
- EBB equal_budget_band：比较前 unique_params/FLOPs/KV cache 三维各自在容差带内匹配、
  加机制后重新匹配、离带仍比较即 fail-closed；
- MII mechanism_increment_isolation：目标机制放最后一步、matched control 隔离净贡献、
  控制组保留增益⇒机制零贡献不得误归因、捆绑因子须分离。

已覆盖不重建：gain_attribution_probe(增益三分拆解口径)、improver_gain_controlled_honesty
(RSI四受控声明诚实性)、claim_rigor_probe(声明超范围外推)、prereg_integrity(预注册锁一致)
、evidence_chain(本地取证三锁)、secondary_source_probe(二手保真)、cross_provider_replication
(跨judge复现)。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出（反向用例，非同义反复）；
3. 字面串/整数伪装 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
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
import svagent.independent_reference_parity as IRP
import svagent.equal_budget_band as EBB
import svagent.mechanism_increment_isolation as MII

MODS = (IRP, EBB, MII)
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


# ---------- IRP 反向注入 ----------
def test_irp_no_independent_detected():
    assert IRP.check_independent_code("t", independent_code_used=False)["irp_code"] == "IRP.NO_INDEPENDENT_CHECK"
    assert IRP.check_independent_code("t", self_report_only=True)["irp_code"] == "IRP.NO_INDEPENDENT_CHECK"


def test_irp_valuewise_detected():
    assert IRP.check_valuewise_tolerance("t", valuewise_compared=False)["irp_code"] == "IRP.NOT_VALUEWISE"
    assert IRP.check_valuewise_tolerance("t", all_within_tolerance=False)["irp_code"] == "IRP.OUT_OF_TOLERANCE"


def test_irp_partial_dimensions_detected():
    assert IRP.check_dimension_coverage("t", dimensions_covered=("forward", "cache"))["irp_code"] == "IRP.PARTIAL_DIMENSIONS"


def test_irp_functional_divergence_detected():
    assert IRP.check_functional_equivalence("t", converted_argmax_same=False)["irp_code"] == "IRP.FUNCTIONAL_DIVERGENCE"
    assert IRP.check_functional_equivalence("t", per_depth_logit_checked=False)["irp_code"] == "IRP.FUNCTIONAL_DIVERGENCE"


def test_irp_audit_blocks():
    assert IRP.audit("t", self_report_only=True)["ok"] is False
    assert IRP.audit("t", dimensions_covered=("forward",))["ok"] is False
    assert IRP.audit("t")["ok"] is True


# ---------- EBB 反向注入 ----------
def test_ebb_dimension_missing_detected():
    assert EBB.check_three_dimensions("t", dimensions_present=("unique_params", "kv_cache"))["ebb_code"] == "EBB.DIMENSION_MISSING"


def test_ebb_out_of_band_detected():
    assert EBB.check_three_dimensions("t", each_within_tolerance=False)["ebb_code"] == "EBB.OUT_OF_BAND"


def test_ebb_not_rematched_detected():
    assert EBB.check_rematch_after_change("t", rematched_after_change=False)["ebb_code"] == "EBB.NOT_REMATCHED"


def test_ebb_left_band_still_compared_detected():
    assert EBB.check_leave_band_fail_closed("t", left_band=True, comparison_still_claimed=True)["ebb_code"] == "EBB.LEFT_BAND_STILL_COMPARED"


def test_ebb_audit_blocks():
    assert EBB.audit("t", each_within_tolerance=False)["ok"] is False
    assert EBB.audit("t", rematched_after_change=False)["ok"] is False
    assert EBB.audit("t", left_band=True, comparison_still_claimed=True)["ok"] is False
    assert EBB.audit("t")["ok"] is True


# ---------- MII 反向注入 ----------
def test_mii_no_control_detected():
    assert MII.check_matched_control("t", matched_control_present=False)["mii_code"] == "MII.NO_MATCHED_CONTROL"
    assert MII.check_matched_control("t", control_differs_only_in_target=False)["mii_code"] == "MII.MECHANISM_NOT_ISOLATED"


def test_mii_confound_detected():
    assert MII.check_confound_separated("t", target_mechanism_last=False)["mii_code"] == "MII.CONFOUND_NOT_SEPARATED"
    assert MII.check_confound_separated("t", confound_factors_separated=False)["mii_code"] == "MII.CONFOUND_NOT_SEPARATED"


def test_mii_zero_contribution_detected():
    assert MII.check_zero_contribution("t", control_retained_gain=True, net_effect_within_noise=True)["mii_code"] == "MII.CONTROL_RETAINED_GAIN"
    assert MII.check_zero_contribution("t", control_retained_gain=True, target_claimed_positive=True)["mii_code"] == "MII.ZERO_CONTRIBUTION_CLAIMED"


def test_mii_audit_blocks():
    assert MII.audit("t", matched_control_present=False)["ok"] is False
    assert MII.audit("t", confound_factors_separated=False)["ok"] is False
    assert MII.audit("t", control_retained_gain=True, target_claimed_positive=True)["ok"] is False
    assert MII.audit("t")["ok"] is True


# ---------- 输入守卫 ----------
@pytest.mark.parametrize("mod,fn,kw,code_key", [
    (IRP, IRP.check_independent_code, {"independent_code_used": "yes"}, "irp_code"),
    (IRP, IRP.check_valuewise_tolerance, {"n_values": "30"}, "irp_code"),
    (IRP, IRP.check_dimension_coverage, {"dimensions_covered": "forward"}, "irp_code"),
    (IRP, IRP.check_functional_equivalence, {"converted_argmax_same": 1}, "irp_code"),
    (EBB, EBB.check_three_dimensions, {"each_within_tolerance": "yes"}, "ebb_code"),
    (EBB, EBB.check_three_dimensions, {"dimensions_present": 3}, "ebb_code"),
    (EBB, EBB.check_rematch_after_change, {"change_added": "true"}, "ebb_code"),
    (EBB, EBB.check_leave_band_fail_closed, {"left_band": 1}, "ebb_code"),
    (MII, MII.check_matched_control, {"matched_control_present": "yes"}, "mii_code"),
    (MII, MII.check_confound_separated, {"target_mechanism_last": 1}, "mii_code"),
    (MII, MII.check_zero_contribution, {"control_retained_gain": 1}, "mii_code"),
])
def test_literal_and_int_rejected(mod, fn, kw, code_key):
    out = fn("t", **kw)
    assert out[code_key].endswith("INVALID_INPUT"), (mod.__name__, kw, out[code_key])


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
    for name in ("independent_reference_parity", "equal_budget_band", "mechanism_increment_isolation"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("independent_reference_parity", "equal_budget_band", "mechanism_increment_isolation"):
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
    d = json.loads((ROOT / "prereg_looptitan_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6660
    assert d["base_state_locked"]["prereg_integrity"] == [88, 88, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_looptitan_20261205.json"
    want = (ROOT / "prereg_looptitan_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
