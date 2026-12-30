"""arXiv:2605.17467《VerifyMAS: Hypothesis Verification for Failure Attribution》一手精研后代码化缺项的反向用例(2026-12-05)。

一手：arXiv PDF全文(1646行,pdftotext)+abs摘要+GitHub mala-lab/VerifyMAS整包(665文件)
+baselines/prompt.txt一手prompt。NeurIPS2026。严格去重后三个真空缺：
- TWV three_way_verification：失败假设对完整轨迹的entail/neutral/contradict三路验证,
  neutral真用于证据不足,模糊证据不强判正/负,只有entail才触发下游；
- EFA error_first_attribution：先轨迹级验证错误存在再定位agent(Do NOT judge agents
  independently first),跨步/协调/长程错误须看完整轨迹非局部日志,未验证不归因；
- TGH taxonomy_grounded_hypothesis：假设基于预定义错误taxonomy(FM-1.x/2.x/3.x)生成,
  用固定错误码,agent从当前轨迹候选集选非固定全局词表。

已覆盖不重建：verifier_collapse_probe(verifier自身abstain三值/坍缩)、candidate_set_probe
(listwise排序judge候选敏感性)、component_attribution(归到执行组件)、
failure_causal_identifiability(内在缺陷vs上游级联干预)、gain_attribution_probe(增益三分)。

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
import svagent.three_way_verification as TWV
import svagent.error_first_attribution as EFA
import svagent.taxonomy_grounded_hypothesis as TGH

MODS = (TWV, EFA, TGH)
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


# ---------- TWV 反向注入 ----------
def test_twv_forced_binary_detected():
    assert TWV.check_three_way_label_space("t", binary_only=True)["twv_code"] == "TWV.FORCED_BINARY"
    assert TWV.check_three_way_label_space("t", label_space=("entail", "contradict"))["twv_code"] == "TWV.FORCED_BINARY"


def test_twv_neutral_unused_detected():
    assert TWV.check_neutral_used("t", neutral_used_for_ambiguous=False)["twv_code"] == "TWV.NEUTRAL_UNUSED"


def test_twv_ambiguous_forced_detected():
    assert TWV.check_ambiguous_not_forced("t", evidence_ambiguous=True, forced_positive=True)["twv_code"] == "TWV.AMBIGUOUS_FORCED_POSITIVE"


def test_twv_non_entail_promoted_detected():
    assert TWV.check_entail_gate("t", downstream_triggered=True, label_is_entail=False)["twv_code"] == "TWV.NON_ENTAIL_PROMOTED"


def test_twv_audit_blocks():
    assert TWV.audit("t", binary_only=True)["ok"] is False
    assert TWV.audit("t", neutral_used_for_ambiguous=False)["ok"] is False
    assert TWV.audit("t", downstream_triggered=True, label_is_entail=False)["ok"] is False
    assert TWV.audit("t")["ok"] is True


# ---------- EFA 反向注入 ----------
def test_efa_agent_first_detected():
    assert EFA.check_error_before_agent("t", agent_judged_independently_first=True)["efa_code"] == "EFA.AGENT_FIRST_ATTRIBUTION"
    assert EFA.check_error_before_agent("t", trajectory_error_validated_first=False)["efa_code"] == "EFA.AGENT_FIRST_ATTRIBUTION"


def test_efa_local_only_and_global_missed_detected():
    assert EFA.check_full_trajectory_scope("t", local_log_only=True)["efa_code"] == "EFA.LOCAL_LOG_ONLY"
    assert EFA.check_full_trajectory_scope("t", full_trajectory_considered=False)["efa_code"] == "EFA.GLOBAL_FAILURE_MISSED"


def test_efa_unvalidated_attributed_detected():
    assert EFA.check_validated_then_localize("t", error_validated=False, agent_attributed=True)["efa_code"] == "EFA.UNVALIDATED_ERROR_ATTRIBUTED"


def test_efa_audit_blocks():
    assert EFA.audit("t", agent_judged_independently_first=True)["ok"] is False
    assert EFA.audit("t", local_log_only=True)["ok"] is False
    assert EFA.audit("t", error_validated=False, agent_attributed=True)["ok"] is False
    assert EFA.audit("t")["ok"] is True


# ---------- TGH 反向注入 ----------
def test_tgh_freeform_detected():
    assert TGH.check_taxonomy_grounded("t", freeform_hypothesis=True)["tgh_code"] == "TGH.FREEFORM_HYPOTHESIS"
    assert TGH.check_taxonomy_grounded("t", taxonomy_defined=False)["tgh_code"] == "TGH.FREEFORM_HYPOTHESIS"


def test_tgh_nonfixed_codes_detected():
    assert TGH.check_fixed_error_codes("t", codes_from_fixed_set=False)["tgh_code"] == "TGH.NONFIXED_ERROR_CODES"


def test_tgh_candidate_scope_detected():
    assert TGH.check_candidate_set_bounded("t", use_fixed_global_vocab=True)["tgh_code"] == "TGH.FIXED_GLOBAL_VOCAB"
    assert TGH.check_candidate_set_bounded("t", attributed_from_current_candidates=False)["tgh_code"] == "TGH.CANDIDATE_OUT_OF_SCOPE"


def test_tgh_audit_blocks():
    assert TGH.audit("t", freeform_hypothesis=True)["ok"] is False
    assert TGH.audit("t", use_fixed_global_vocab=True)["ok"] is False
    assert TGH.audit("t", attributed_from_current_candidates=False)["ok"] is False
    assert TGH.audit("t")["ok"] is True


# ---------- 输入守卫 ----------
@pytest.mark.parametrize("fn,kw,code_key", [
    (TWV.check_three_way_label_space, {"label_space": "entail"}, "twv_code"),
    (TWV.check_neutral_used, {"neutral_available": 1}, "twv_code"),
    (TWV.check_ambiguous_not_forced, {"evidence_ambiguous": "yes"}, "twv_code"),
    (TWV.check_entail_gate, {"label_is_entail": 1}, "twv_code"),
    (EFA.check_error_before_agent, {"trajectory_error_validated_first": 1}, "efa_code"),
    (EFA.check_full_trajectory_scope, {"global_mode": "bogus"}, "efa_code"),
    (EFA.check_validated_then_localize, {"error_validated": "yes"}, "efa_code"),
    (TGH.check_taxonomy_grounded, {"taxonomy_defined": "yes"}, "tgh_code"),
    (TGH.check_fixed_error_codes, {"exact_codes_required": 1}, "tgh_code"),
    (TGH.check_candidate_set_bounded, {"use_fixed_global_vocab": "no"}, "tgh_code"),
])
def test_literal_and_int_rejected(fn, kw, code_key):
    out = fn("t", **kw)
    assert out[code_key].endswith("INVALID_INPUT"), (kw, out[code_key])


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
    for name in ("three_way_verification", "error_first_attribution", "taxonomy_grounded_hypothesis"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("three_way_verification", "error_first_attribution", "taxonomy_grounded_hypothesis"):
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
    d = json.loads((ROOT / "prereg_verifymas_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6699
    assert d["base_state_locked"]["prereg_integrity"] == [89, 89, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_verifymas_20261205.json"
    want = (ROOT / "prereg_verifymas_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
