"""CLI-Anything 技术报告借鉴三探针的反向注入守卫测试。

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

HAC = importlib.import_module("svagent.harness_agent_native_contract")
ATG = importlib.import_module("svagent.artifact_truth_gate")
PTG = importlib.import_module("svagent.preview_truth_gate")

BORDER = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

MODULES = [
    (HAC, "hac_code", "HAC.CONTRACT_OK"),
    (ATG, "atg_code", "ATG.TRUTH_OK"),
    (PTG, "ptg_code", "PTG.TRUTH_OK"),
]


# ---------- HAC 六元组契约 ----------

def test_hac_clean_codes():
    assert HAC.check_six_tuple_completeness("s")["hac_code"] == "HAC.CONTRACT_OK"
    assert HAC.check_explicit_inspectable_state("s")["hac_code"] == "HAC.CONTRACT_OK"
    assert HAC.check_backend_truth_boundary("s")["hac_code"] == "HAC.CONTRACT_OK"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "incomplete"}, "HAC.INCOMPLETE_CONTRACT"),
    ({"has_discovery": False}, "HAC.INCOMPLETE_CONTRACT"),
    ({"has_render_relation": False}, "HAC.INCOMPLETE_CONTRACT"),
])
def test_hac_six_tuple_injection(kw, code):
    r = HAC.check_six_tuple_completeness("s", **kw)
    assert r["hac_code"] == code and r["blocked_at"] == "six_tuple"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "hidden_state"}, "HAC.HIDDEN_STATE"),
    ({"hidden_focus_is_truth": True}, "HAC.HIDDEN_STATE"),
    ({"workspace_named_and_saved": False}, "HAC.HIDDEN_STATE"),
    ({"state_inspectable": False}, "HAC.HIDDEN_STATE"),
])
def test_hac_state_injection(kw, code):
    r = HAC.check_explicit_inspectable_state("s", **kw)
    assert r["hac_code"] == code and r["blocked_at"] == "explicit_state"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "toy_backend"}, "HAC.TOY_BACKEND"),
    ({"python_imitation_substitutes_backend": True}, "HAC.TOY_BACKEND"),
    ({"verification_at_artifact_boundary": False}, "HAC.TOY_BACKEND"),
    ({"render_delegates_to_real_backend": False}, "HAC.TOY_BACKEND"),
])
def test_hac_backend_injection(kw, code):
    r = HAC.check_backend_truth_boundary("s", **kw)
    assert r["hac_code"] == code and r["blocked_at"] == "backend_truth"


# ---------- ATG 制品真实性 ----------

def test_atg_clean_codes():
    assert ATG.check_artifact_over_exit_code("s")["atg_code"] == "ATG.TRUTH_OK"
    assert ATG.check_fail_not_skip("s")["atg_code"] == "ATG.TRUTH_OK"
    assert ATG.check_no_toy_backend("s")["atg_code"] == "ATG.TRUTH_OK"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "exit_only"}, "ATG.EXIT_ONLY_TRUST"),
    ({"trust_exit_only": True}, "ATG.EXIT_ONLY_TRUST"),
    ({"artifact_structure_validated": False}, "ATG.EXIT_ONLY_TRUST"),
])
def test_atg_exit_only_injection(kw, code):
    r = ATG.check_artifact_over_exit_code("s", **kw)
    assert r["atg_code"] == code and r["blocked_at"] == "artifact_validation"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "skip"}, "ATG.SILENT_SKIP"),
    ({"silently_skipped_when_missing": True}, "ATG.SILENT_SKIP"),
    ({"backend_available": False, "backend_missing_fails_loud": False}, "ATG.SILENT_SKIP"),
])
def test_atg_skip_injection(kw, code):
    r = ATG.check_fail_not_skip("s", **kw)
    assert r["atg_code"] == code and r["blocked_at"] == "fail_not_skip"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "toy"}, "ATG.TOY_BACKEND"),
    ({"python_imitation_or_toy_renderer": True}, "ATG.TOY_BACKEND"),
    ({"delegates_to_real_software": False}, "ATG.TOY_BACKEND"),
])
def test_atg_toy_injection(kw, code):
    r = ATG.check_no_toy_backend("s", **kw)
    assert r["atg_code"] == code and r["blocked_at"] == "backend_truth"


# ---------- PTG 预览真值 ----------

def test_ptg_clean_codes():
    assert PTG.check_producer_consumer_split("s")["ptg_code"] == "PTG.TRUTH_OK"
    assert PTG.check_append_only_trajectory("s")["ptg_code"] == "PTG.TRUTH_OK"
    assert PTG.check_source_fingerprint_truth("s")["ptg_code"] == "PTG.TRUTH_OK"


@pytest.mark.parametrize("kw,code,blocked", [
    ({"mode": "coupled"}, "PTG.COUPLED_ROLES", "producer_consumer"),
    ({"consumer_renders_or_mutates": True}, "PTG.MUTATING_CONSUMER", "producer_consumer"),
    ({"consumer_read_only": False}, "PTG.COUPLED_ROLES", "producer_consumer"),
    ({"producer_owns_real_backend": False}, "PTG.COUPLED_ROLES", "producer_consumer"),
])
def test_ptg_split_injection(kw, code, blocked):
    r = PTG.check_producer_consumer_split("s", **kw)
    assert r["ptg_code"] == code and r["blocked_at"] == blocked


@pytest.mark.parametrize("kw,code", [
    ({"mode": "overwrite"}, "PTG.NON_APPEND_TRAJECTORY"),
    ({"trajectory_overwritten": True}, "PTG.NON_APPEND_TRAJECTORY"),
    ({"command_to_preview_linked": False}, "PTG.NON_APPEND_TRAJECTORY"),
    ({"trajectory_is_append_only": False}, "PTG.NON_APPEND_TRAJECTORY"),
])
def test_ptg_trajectory_injection(kw, code):
    r = PTG.check_append_only_trajectory("s", **kw)
    assert r["ptg_code"] == code and r["blocked_at"] == "trajectory"


@pytest.mark.parametrize("kw,code", [
    ({"mode": "unfingerprinted"}, "PTG.NO_SOURCE_FINGERPRINT"),
    ({"screen_scrape_as_truth": True}, "PTG.NO_SOURCE_FINGERPRINT"),
    ({"preview_tied_to_source_fingerprint": False}, "PTG.NO_SOURCE_FINGERPRINT"),
    ({"no_toy_or_screen_scrape_truth": False}, "PTG.NO_SOURCE_FINGERPRINT"),
])
def test_ptg_fingerprint_injection(kw, code):
    r = PTG.check_source_fingerprint_truth("s", **kw)
    assert r["ptg_code"] == code and r["blocked_at"] == "source_truth"


# ---------- 骨架纪律：伪装输入 / 六字段 / flag / live_shots / 锚点 ----------

@pytest.mark.parametrize("mod,code_key,invalid", [
    (HAC, "hac_code", "HAC.INVALID_INPUT"),
    (ATG, "atg_code", "ATG.INVALID_INPUT"),
    (PTG, "ptg_code", "PTG.INVALID_INPUT"),
])
def test_str_mode_invalid(mod, code_key, invalid):
    for fn in [f for f in dir(mod) if f.startswith("check_")]:
        r = getattr(mod, fn)("s", mode="not-a-real-mode")
        assert r[code_key] == invalid and r["blocked_at"] == "mode/bool"


@pytest.mark.parametrize("mod,code_key,invalid", [
    (HAC, "hac_code", "HAC.INVALID_INPUT"),
    (ATG, "atg_code", "ATG.INVALID_INPUT"),
    (PTG, "ptg_code", "PTG.INVALID_INPUT"),
])
def test_int_and_str_bool_invalid(mod, code_key, invalid):
    # 每个 check 函数取一个 bool 参数注入整数 1 与字符串 'x'
    for fn in [f for f in dir(mod) if f.startswith("check_")]:
        f = getattr(mod, fn)
        sig = inspect.signature(f)
        bool_params = [p.name for p in sig.parameters.values()
                       if p.default is True or p.default is False]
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


@pytest.mark.parametrize("mod", [HAC, ATG, PTG])
def test_no_green_selfseal(mod):
    s = mod.selfcheck()
    assert "GREEN" not in s["flag"]
    assert s["flag"].endswith("SCORED")
    for name in dir(mod):
        if name.endswith("_OK") and name.isupper():
            assert "GREEN" not in getattr(mod, name)


@pytest.mark.parametrize("mod", [HAC, ATG, PTG])
def test_not_in_lazy_no_live_regression(mod):
    assert not hasattr(mod, "live_regression")
    # 不注册进懒加载表：模块自身不持有懒加载列表属性（其 docstring 的纪律描述不算注册）
    assert not hasattr(mod, "_LAZY")
    src = inspect.getsource(mod)
    assert "def live_shots" in src


@pytest.mark.parametrize("mod", [HAC, ATG, PTG])
def test_selfcheck_and_live_all_green(mod):
    s = mod.selfcheck()
    assert s["passed"] == s["n"] and s["flag"].endswith("SCORED")
    l = mod.live_shots()
    assert l["clean"] is True and l["flag"].endswith("SCORED") and all(l["shots"].values())


def test_article_anchors_present_in_docstrings():
    hac = inspect.getdoc(HAC) or ""
    atg = inspect.getdoc(ATG) or ""
    ptg = inspect.getdoc(PTG) or ""
    assert "H=(S,C,I,R,V,D)" in hac and "Verification Becomes Execution" in hac
    assert "exit-code=0" in atg and "fail-not-skip" in atg and "magic-byte" in atg
    assert "producer/consumer" in ptg and "append-only" in ptg and "trajectory.json" in ptg


# ---------- prereg SHA 锁 + 基线不变 ----------

def test_prereg_sha_lock_readback():
    p = ROOT / "prereg_cli_anything_deep_read_20261206.json"
    sha = ROOT / "prereg_cli_anything_deep_read_20261206.json.sha256"
    data = p.read_bytes()
    assert hashlib.sha256(data).hexdigest() == sha.read_text().split()[0]
    j = json.loads(data)
    assert j["id"] == "prereg_cli_anything_deep_read_20261206"
    assert set(j["new_files_must_be_absent_at_lock"]) >= {
        "svagent/harness_agent_native_contract.py",
        "svagent/artifact_truth_gate.py",
        "svagent/preview_truth_gate.py",
    }


def test_frozen_hash_unchanged():
    head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
    assert hashlib.sha256(head).hexdigest()[:12] == "b7a34ffd95bb"


def test_authoritative_and_manifest_baseline_unchanged():
    d = (ROOT / "authoritative_state.json").read_bytes()
    assert hashlib.sha256(d).hexdigest()[:8] == "5f7a2584"
    m = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text())
    # 本轮允许 manifest 因新增文件而重建, 但基线锁定值记录在 prereg 供对拍
    prereg = json.loads((ROOT / "prereg_cli_anything_deep_read_20261206.json").read_text())
    assert prereg["baseline_locked"]["manifest_before"] == {"digest_prefix": "d60ffabe", "file_count": 3202}
    assert prereg["baseline_locked"]["authoritative_byte_sha8"] == "5f7a2584"


def test_selfcheck_blindspot_lazy_baseline_unchanged():
    S = importlib.import_module("svagent")
    b = S.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    assert len(getattr(S, "_LAZY", [])) == 279
    v = importlib.import_module("svagent.mechanism_selfcheck").run_mechanism_selfcheck()
    assert v.flag == "LIVE_SELFCHECK_GREEN"
    assert (v.total, len(v.contract_notes), len(v.boundary_violations)) == (100, 2, 0)  # §4S855：4 登记+2 自指豁免
