"""ALP 候选探针守卫测试（Morgan Stanley AlphaLab 借鉴，§9c）。

标准 import，不使用动态加载函数名与内核字样双字面串（避 §4S585 加载计数坑）。
覆盖：五维度可证伪反例必红、六字段真bool、受控枚举、只读无网络、守恒、prereg SHA、一手字节指纹。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from svagent import alphalab_research_gate as a

ROOT = Path(__file__).resolve().parent.parent


# ── 基线构造 ─────────────────────────────────────────────────────────
def _a1(**kw):
    d = a._mutate("adversarial_evaluation")
    d.update(kw)
    return d


def _a2(**kw):
    d = a._mutate("playbook_online_prompt_opt")
    d.update(kw)
    return d


def _a3(**kw):
    d = a._mutate("budget_graduation")
    d.update(kw)
    return d


def _a4(**kw):
    d = a._mutate("domain_adapter_selfgen")
    d.update(kw)
    return d


def _a5(**kw):
    d = a._mutate("multi_model_complementarity")
    d.update(kw)
    return d


# ── 结构 ─────────────────────────────────────────────────────────────
def test_six_fields_exact_and_true_bool():
    assert a.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(type(v) is bool for v in a.SIX_FIELDS.values())


def test_six_ok_rejects_disguise():
    assert a._six_ok(a.SIX_FIELDS) is True
    for bad_val in ("false", 0, 1, "true", None, []):
        fake = dict(a.SIX_FIELDS)
        fake["consumed"] = bad_val
        assert a._six_ok(fake) is False


def test_controlled_enums_are_frozensets():
    for name in ("EVAL_ROLE", "CRITIC_FINDING", "EVAL_DECISION", "PLAYBOOK_ENTRY",
                 "BUDGET_PHASE", "ADAPTER_PART", "WORKER_TASK"):
        obj = getattr(a, name)
        assert isinstance(obj, frozenset), name
        assert all(type(x) is str for x in obj), name


def test_dimensions_exact_five():
    assert a.DIMENSIONS == ("adversarial_evaluation", "playbook_online_prompt_opt",
                            "budget_graduation", "domain_adapter_selfgen",
                            "multi_model_complementarity")


# ── A1 对抗式评估 ─────────────────────────────────────────────────────
def test_a1_ok():
    assert a.adversarial_evaluation(_a1())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"critic_shared_context": True}, "ALP.CRITIC_SHARED_CONTEXT"),
    ({"critical_issue": True, "decision": "to_tester"}, "ALP.CRITICAL_TO_TESTER"),
    ({"critical_issue": True, "decision": "pass"}, "ALP.CRITICAL_TO_TESTER"),
    ({"all_tests_pass": False}, "ALP.TESTS_NOT_ALL_PASS"),
    ({"capped": True, "claims_full_pass": True}, "ALP.CAPPED_CLAIMED_FULL_PASS"),
])
def test_a1_breaches_red(kw, code):
    assert a.adversarial_evaluation(_a1(**kw))["code"] == code


def test_a1_back_to_builder_ok():
    assert a.adversarial_evaluation(_a1(critical_issue=True, decision="back_to_builder"))["ok"] is True


def test_a1_missing_role():
    assert a.adversarial_evaluation(_a1(roles=["builder", "critic"]))["code"] == "ALP.MISSING_ROLE"


# ── A2 playbook ───────────────────────────────────────────────────────
def test_a2_ok():
    assert a.playbook_online_prompt_opt(_a2())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"starts_empty": False}, "ALP.PLAYBOOK_NOT_EMPTY_START"),
    ({"entry_kinds": ["positive"]}, "ALP.MISSING_NEGATIVE_ENTRY"),
    ({"worker_direct_comm": True}, "ALP.WORKER_DIRECT_COMM"),
    ({"injected_into_calls": False}, "ALP.PLAYBOOK_NOT_INJECTED"),
    ({"claims_launch_method": True}, "ALP.CLAIMS_LAUNCH_METHOD"),
])
def test_a2_breaches_red(kw, code):
    assert a.playbook_online_prompt_opt(_a2(**kw))["code"] == code


def test_a2_positive_only_not_enough():
    # 只有 do_not_attempt 而无 positive 也合法（纪律只要求负向条目存在）
    assert a.playbook_online_prompt_opt(_a2(entry_kinds=["do_not_attempt"]))["ok"] is True


# ── A3 预算渐变 ───────────────────────────────────────────────────────
def test_a3_ok():
    assert a.budget_graduation(_a3())["ok"] is True


@pytest.mark.parametrize("budget,phase", [
    (5, "exploration"), (5, "stopping"),
    (15, "stopping"), (25, "refinement"), (25, "stopping"),
    (0, "exploration"), (0, "refinement"),
])
def test_a3_phase_mismatch(budget, phase):
    assert a.budget_graduation(_a3(budget=budget, phase=phase))["code"] == "ALP.BUDGET_PHASE_MISMATCH"


def test_a3_experiment_after_stop():
    assert a.budget_graduation(_a3(budget=0, phase="stopping", proposes_experiment=True))["code"] == "ALP.EXPERIMENT_AFTER_STOP"


def test_a3_transition_band_flexible():
    # 11..20 为过渡区间，exploration/refinement 均可，不强制
    assert a.budget_graduation(_a3(budget=15, phase="exploration"))["ok"] is True
    assert a.budget_graduation(_a3(budget=15, phase="refinement"))["ok"] is True


def test_a3_stopping_no_experiment_ok():
    assert a.budget_graduation(_a3(budget=0, phase="stopping", proposes_experiment=False))["ok"] is True


# ── A4 adapter 自生成 ─────────────────────────────────────────────────
def test_a4_ok():
    assert a.domain_adapter_selfgen(_a4())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"parts": ["manifest", "prompt_template"]}, "ALP.MISSING_ADAPTER_PART"),
    ({"prompt_model_generated": False}, "ALP.PROMPT_NOT_MODEL_GENERATED"),
    ({"prompt_grounded_in_data": False}, "ALP.PROMPT_NOT_MODEL_GENERATED"),
    ({"knowledge_injected": False}, "ALP.KNOWLEDGE_NOT_INJECTED"),
])
def test_a4_breaches_red(kw, code):
    assert a.domain_adapter_selfgen(_a4(**kw))["code"] == code


def test_a4_known_domain_manual_prompt_ok():
    # 非 novel domain 不强制模型自生成 prompt
    assert a.domain_adapter_selfgen(_a4(novel_domain=False, prompt_model_generated=False,
                                        prompt_grounded_in_data=False))["ok"] is True


# ── A5 多模型互补 ─────────────────────────────────────────────────────
def test_a5_ok():
    assert a.multi_model_complementarity(_a5())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"models": ["gpt"]}, "ALP.SINGLE_MODEL_CLAIMS_COMPLEMENT"),
    ({"claims_uniform_dominator": True}, "ALP.CLAIMS_UNIFORM_DOMINATOR"),
    ({"findings_independent": False}, "ALP.MODEL_FINDING_NOT_INDEPENDENT"),
])
def test_a5_breaches_red(kw, code):
    assert a.multi_model_complementarity(_a5(**kw))["code"] == code


def test_a5_single_model_no_claim_ok():
    assert a.multi_model_complementarity(_a5(models=["gpt"], claims_complement=False,
                                             distinct_findings=False))["ok"] is True


# ── 入参守卫 ──────────────────────────────────────────────────────────
def test_invalid_input_non_dict():
    assert a.adversarial_evaluation("x")["code"] == "ALP.INVALID_INPUT"
    assert a.playbook_online_prompt_opt(123)["code"] == "ALP.INVALID_INPUT"
    assert a.budget_graduation([])["code"] == "ALP.INVALID_INPUT"
    assert a.domain_adapter_selfgen(None)["code"] == "ALP.INVALID_INPUT"
    assert a.multi_model_complementarity("x")["code"] == "ALP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["true", 0, 1, None, [], "false"])
def test_invalid_input_fake_bool(bad):
    fake = _a1()
    fake["all_tests_pass"] = bad
    assert a.adversarial_evaluation(fake)["code"] == "ALP.INVALID_INPUT"


def test_invalid_input_bad_enum():
    assert a.budget_graduation(_a3(phase="unknown"))["code"] == "ALP.INVALID_INPUT"
    assert a.adversarial_evaluation(_a1(roles=["builder", "hacker"]))["code"] == "ALP.INVALID_INPUT"
    assert a.playbook_online_prompt_opt(_a2(entry_kinds=["positive", "mystery"]))["code"] == "ALP.INVALID_INPUT"


def test_audit_green_and_red():
    case = {d: a._mutate(d) for d in a.DIMENSIONS}
    r = a.audit(case)
    assert r["verdict"] == "GREEN" and r["ok"] is True
    case["budget_graduation"] = a._mutate("budget_graduation", budget=5, phase="exploration")
    r = a.audit(case)
    assert r["verdict"] == "RED" and "budget_graduation" in r["failed_dimensions"]


# ── 自检 / live / 只读 / 守恒 ─────────────────────────────────────────
def test_selfcheck_green():
    sc = a._selfcheck()
    assert sc["flag"] == "ALP_SELFCHECK_GREEN" and sc["clean"] is True
    assert sc["shots"] >= 25


def test_live_green():
    assert a._live()["flag"] == "ALP_LIVE_GREEN"


def test_module_entrypoint_green():
    p = subprocess.run(["python3.11", "-m", "svagent.alphalab_research_gate"],
                       capture_output=True, text=True)
    assert p.returncode == 0
    d = json.loads(p.stdout)
    assert d["selfcheck"]["clean"] is True and d["live"]["clean"] is True


def test_source_readonly_no_runtime_network_import():
    src = (ROOT / "svagent" / "alphalab_research_gate.py").read_text()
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
    pre = json.loads((ROOT / "audit_alphalab_20261210" / "prereg.json").read_text())
    raw = (ROOT / "audit_alphalab_20261210" / "sources.json").read_bytes()
    assert pre["sources_sha256"] == hashlib.sha256(raw).hexdigest()
    assert pre["preregistered_before_code"] is True


def test_source_binary_sha256_match_downloaded_bytes():
    src = json.loads((ROOT / "audit_alphalab_20261210" / "sources.json").read_text())
    checked = 0
    for entry in src["files"]:
        if entry.get("provenance_tier") != "binary_exact":
            continue  # WebFetch 正文锚点无本地字节文件，诚实跳过
        fp = ROOT / entry["path"]
        assert fp.exists(), entry["path"]
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == entry["sha256"], entry["path"]
        assert fp.stat().st_size == entry["bytes"], entry["path"]
        checked += 1
    assert checked == 2  # S1 HTML 全文 + S2 项目页
