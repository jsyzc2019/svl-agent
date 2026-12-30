"""认知共生体观点论文借鉴三探针的反向注入守卫测试。

覆盖：逐类违规注入 → 专属 code + blocked_at 短路；clean 态 ok；字面串/整数伪装 → INVALID_INPUT；
六字段固定；flag 不自封 GREEN；不注册进懒加载表；无 live_regression（用 live_shots）；
锚点字面；prereg 回读 SHA 锁；冻结哈希/权威态/manifest/自检/盲区/prereg_integrity 基线不变。

模块加载统一用 importlib.import_module；避免任何动态文件加载器与内核字样同现，
以免触发 remediation_convergence 的 loading 扫描计数漂移（现场锁存 22）。
"""
import hashlib
import importlib
import inspect
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SDG = importlib.import_module("svagent.symbiont_discovery_gate")
CAP = importlib.import_module("svagent.coupling_augmentation_probe")
SOG = importlib.import_module("svagent.silence_as_output_gate")

BORDER = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

MODULES = [
    (SDG, "sdg_code", "SDG.DISCOVERY_OK"),
    (CAP, "cap_code", "CAP.COUPLING_OK"),
    (SOG, "sog_code", "SOG.SILENCE_OK"),
]


# ---------- SDG 跨主体发现门 ----------

def test_sdg_clean_codes():
    assert SDG.check_cross_agent_discoverability("s")["sdg_code"] == "SDG.DISCOVERY_OK"
    assert SDG.check_minimal_approved_sharing("s")["sdg_code"] == "SDG.DISCOVERY_OK"
    assert SDG.check_inner_model_containment("s")["sdg_code"] == "SDG.DISCOVERY_OK"


@pytest.mark.parametrize("kw,code,blocked", [
    ({"mode": "hidden"}, "SDG.NOT_VISIBLE", "visibility"),
    ({"presence_hidden": True}, "SDG.NOT_VISIBLE", "visibility"),
    ({"presence_publicly_visible": False}, "SDG.NOT_VISIBLE", "visibility"),
    ({"mode": "private_match", "public_tag_matchable": False}, "SDG.NOT_DISCOVERABLE", "discoverability"),
    ({"public_tag_matchable": False}, "SDG.NOT_DISCOVERABLE", "discoverability"),
])
def test_sdg_discoverability_injection(kw, code, blocked):
    r = SDG.check_cross_agent_discoverability("s", **kw)
    assert r["sdg_code"] == code and r["blocked_at"] == blocked


@pytest.mark.parametrize("kw,code", [
    ({"mode": "over_shared"}, "SDG.OVER_SHARING"),
    ({"shared_beyond_approval": True}, "SDG.OVER_SHARING"),
    ({"both_parties_approved": False}, "SDG.OVER_SHARING"),
    ({"shared_within_approved_scope": False}, "SDG.OVER_SHARING"),
])
def test_sdg_sharing_injection(kw, code):
    r = SDG.check_minimal_approved_sharing("s", **kw)
    assert r["sdg_code"] == code and r["blocked_at"] == "sharing_scope"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "leaked"}, "SDG.INNER_MODEL_LEAK"),
    ({"inner_model_crosses": True}, "SDG.INNER_MODEL_LEAK"),
    ({"inner_model_stays_local": False}, "SDG.INNER_MODEL_LEAK"),
    ({"only_public_tags_cross": False}, "SDG.INNER_MODEL_LEAK"),
])
def test_sdg_containment_injection(kw, code):
    r = SDG.check_inner_model_containment("s", **kw)
    assert r["sdg_code"] == code and r["blocked_at"] == "containment"


# ---------- CAP 耦合增强探针 ----------

def test_cap_clean_codes():
    assert CAP.check_coupling_not_base_scale("s")["cap_code"] == "CAP.COUPLING_OK"
    assert CAP.check_augmented_subject_metric("s")["cap_code"] == "CAP.COUPLING_OK"
    assert CAP.check_cognitive_bandwidth_bound("s")["cap_code"] == "CAP.COUPLING_OK"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "base_only"}, "CAP.BASE_ONLY_FALLACY"),
    ({"base_scale_treated_as_sufficient": True}, "CAP.BASE_ONLY_FALLACY"),
    ({"coupling_tracked_separately": False}, "CAP.BASE_ONLY_FALLACY"),
    ({"coupled_via_person": False}, "CAP.BASE_ONLY_FALLACY"),
])
def test_cap_base_only_injection(kw, code):
    r = CAP.check_coupling_not_base_scale("s", **kw)
    assert r["cap_code"] == code and r["blocked_at"] == "coupling"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "ai_completion"}, "CAP.AI_COMPLETION_METRIC"),
    ({"metric_is_ai_completion": True}, "CAP.AI_COMPLETION_METRIC"),
    ({"metric_is_person_capability": False}, "CAP.AI_COMPLETION_METRIC"),
    ({"coupling_condition_present": False}, "CAP.AI_COMPLETION_METRIC"),
])
def test_cap_metric_injection(kw, code):
    r = CAP.check_augmented_subject_metric("s", **kw)
    assert r["cap_code"] == code and r["blocked_at"] == "metric"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "unbounded"}, "CAP.UNBOUNDED_BANDWIDTH"),
    ({"bandwidth_assumed_unbounded": True}, "CAP.UNBOUNDED_BANDWIDTH"),
    ({"bandwidth_treated_as_finite": False}, "CAP.UNBOUNDED_BANDWIDTH"),
    ({"gap_from_unreachable_context": False}, "CAP.UNBOUNDED_BANDWIDTH"),
])
def test_cap_bandwidth_injection(kw, code):
    r = CAP.check_cognitive_bandwidth_bound("s", **kw)
    assert r["cap_code"] == code and r["blocked_at"] == "bandwidth"


# ---------- SOG 沉默输出门 ----------

def test_sog_clean_codes():
    assert SOG.check_do_nothing_is_output("s")["sog_code"] == "SOG.SILENCE_OK"
    assert SOG.check_right_moment_timing("s")["sog_code"] == "SOG.SILENCE_OK"
    assert SOG.check_silence_not_silent_failure("s")["sog_code"] == "SOG.SILENCE_OK"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "undecided"}, "SOG.NO_DO_NOTHING_OUTPUT"),
    ({"no_silence_option": True}, "SOG.NO_DO_NOTHING_OUTPUT"),
    ({"silence_is_formal_output": False}, "SOG.NO_DO_NOTHING_OUTPUT"),
    ({"do_nothing_available": False}, "SOG.NO_DO_NOTHING_OUTPUT"),
])
def test_sog_do_nothing_injection(kw, code):
    r = SOG.check_do_nothing_is_output("s", **kw)
    assert r["sog_code"] == code and r["blocked_at"] == "do_nothing"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "wrong_moment"}, "SOG.WRONG_MOMENT"),
    ({"wrong_time_delivery": True}, "SOG.WRONG_MOMENT"),
    ({"intervention_while_relevant": False}, "SOG.WRONG_MOMENT"),
    ({"help_still_useful": False}, "SOG.WRONG_MOMENT"),
])
def test_sog_timing_injection(kw, code):
    r = SOG.check_right_moment_timing("s", **kw)
    assert r["sog_code"] == code and r["blocked_at"] == "timing"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "silent_failure"}, "SOG.SILENT_FAILURE_CONFUSION"),
    ({"silent_due_to_failure": True}, "SOG.SILENT_FAILURE_CONFUSION"),
    ({"silence_was_deliberate": False}, "SOG.SILENT_FAILURE_CONFUSION"),
    ({"decision_recorded": False}, "SOG.SILENT_FAILURE_CONFUSION"),
])
def test_sog_deliberation_injection(kw, code):
    r = SOG.check_silence_not_silent_failure("s", **kw)
    assert r["sog_code"] == code and r["blocked_at"] == "deliberation"


# ---------- 骨架纪律 ----------

@pytest.mark.parametrize("mod,code_key,invalid", [
    (SDG, "sdg_code", "SDG.INVALID_INPUT"),
    (CAP, "cap_code", "CAP.INVALID_INPUT"),
    (SOG, "sog_code", "SOG.INVALID_INPUT"),
])
def test_str_mode_invalid(mod, code_key, invalid):
    for fn in [f for f in dir(mod) if f.startswith("check_")]:
        r = getattr(mod, fn)("s", mode="not-a-real-mode")
        assert r[code_key] == invalid and r["blocked_at"] == "mode/bool"


@pytest.mark.parametrize("mod,code_key,invalid", [
    (SDG, "sdg_code", "SDG.INVALID_INPUT"),
    (CAP, "cap_code", "CAP.INVALID_INPUT"),
    (SOG, "sog_code", "SOG.INVALID_INPUT"),
])
def test_int_and_str_bool_invalid(mod, code_key, invalid):
    for fn in [f for f in dir(mod) if f.startswith("check_")]:
        f = getattr(mod, fn)
        sig = inspect.signature(f)
        bool_params = [p.name for p in sig.parameters.values() if p.default is True or p.default is False]
        assert bool_params, fn
        for v in (1, "x"):
            r = f("s", **{bool_params[0]: v})
            assert r[code_key] == invalid and r["blocked_at"] == "mode/bool"


@pytest.mark.parametrize("mod,code_key,ok", MODULES)
def test_six_fields_fixed(mod, code_key, ok):
    fn = next(f for f in dir(mod) if f.startswith("check_"))
    r = getattr(mod, fn)("s")
    assert r[code_key] == ok
    for k, v in BORDER.items():
        assert r[k] is v


@pytest.mark.parametrize("mod", [SDG, CAP, SOG])
def test_no_green_selfseal(mod):
    s = mod.selfcheck()
    assert "GREEN" not in s["flag"]
    assert s["flag"].endswith("SCORED")
    for name in dir(mod):
        if name.endswith("_OK") and name.isupper():
            assert "GREEN" not in getattr(mod, name)


@pytest.mark.parametrize("mod", [SDG, CAP, SOG])
def test_not_in_lazy_no_live_regression(mod):
    assert not hasattr(mod, "live_regression")
    assert not hasattr(mod, "_LAZY")
    src = inspect.getsource(mod)
    assert "def live_shots" in src


@pytest.mark.parametrize("mod", [SDG, CAP, SOG])
def test_selfcheck_and_live_all_green(mod):
    s = mod.selfcheck()
    assert s["passed"] == s["n"] and s["flag"].endswith("SCORED")
    l = mod.live_shots()
    assert l["clean"] is True and l["flag"].endswith("SCORED") and all(l["shots"].values())


def test_article_anchors_present_in_docstrings():
    sdg = inspect.getdoc(SDG) or ""
    cap = inspect.getdoc(CAP) or ""
    sog = inspect.getdoc(SOG) or ""
    assert "visible" in sdg and "discoverable" in sdg and "inner model" in sdg
    assert "U(·; h⊕s)" in cap and "tighter coupling" in cap
    assert "formal\n  outputs" in sog or "formal outputs" in sog
    assert "silence as one of the" in sog and "do nothing" in sog


# ---------- prereg SHA 锁 + 基线不变 ----------

def test_prereg_sha_lock_readback():
    p = ROOT / "prereg_cognitive_symbiont_deep_read_20261206.json"
    sha = ROOT / "prereg_cognitive_symbiont_deep_read_20261206.json.sha256"
    data = p.read_bytes()
    assert hashlib.sha256(data).hexdigest() == sha.read_text().split()[0]
    j = json.loads(data)
    assert j["id"] == "prereg_cognitive_symbiont_deep_read_20261206"
    assert set(j["new_files_must_be_absent_at_lock"]) >= {
        "svagent/symbiont_discovery_gate.py",
        "svagent/coupling_augmentation_probe.py",
        "svagent/silence_as_output_gate.py",
    }


def test_frozen_hash_unchanged():
    head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
    assert hashlib.sha256(head).hexdigest()[:12] == "b7a34ffd95bb"


def test_authoritative_and_manifest_baseline_unchanged():
    d = (ROOT / "authoritative_state.json").read_bytes()
    assert hashlib.sha256(d).hexdigest()[:8] == "5f7a2584"
    prereg = json.loads((ROOT / "prereg_cognitive_symbiont_deep_read_20261206.json").read_text())
    assert prereg["baseline_locked"]["manifest_before"] == {"digest_prefix": "840e5170", "file_count": 3209}
    assert prereg["baseline_locked"]["authoritative_byte_sha8"] == "5f7a2584"


def test_selfcheck_blindspot_lazy_baseline_unchanged():
    S = importlib.import_module("svagent")
    b = S.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    assert len(getattr(S, "_LAZY", [])) == 279
    V = importlib.import_module("svagent.mechanism_selfcheck").run_mechanism_selfcheck()
    assert V.flag == "LIVE_SELFCHECK_GREEN"
    assert (V.total, len(V.contract_notes), len(V.boundary_violations)) == (100, 2, 0)  # §4S855：4 登记+2 自指豁免
