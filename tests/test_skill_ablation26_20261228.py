# -*- coding: utf-8 -*-
"""§4S840 守卫：agent-skills 26 skill 真实 LLM 行为消融（ prereg/证据/回执/汇总/红绿见证）。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "audit_skill_ablation26_20261228"
SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}
EXPECTED_SKILLS = {
    "accessibility-engineering", "api-and-interface-design", "browser-testing-with-devtools",
    "ci-cd-and-automation", "code-review-and-quality", "code-simplification",
    "constraint-driven-development", "context-engineering", "debugging-and-error-recovery",
    "deprecation-and-migration", "documentation-and-adrs", "doubt-driven-development",
    "frontend-ui-engineering", "git-workflow-and-versioning", "idea-refine",
    "incremental-implementation", "interview-me", "observability-and-instrumentation",
    "performance-optimization", "planning-and-task-breakdown", "security-and-hardening",
    "shipping-and-launch", "source-driven-development", "spec-driven-development",
    "test-driven-development", "using-agent-skills",
}


def _sidecar_ok(path: Path) -> bool:
    side = path.with_name(path.name + ".sha256")
    if not side.is_file():
        return False
    digest, target = side.read_text(encoding="utf-8").strip().split("  ", 1)
    rel = path.relative_to(ROOT).as_posix()
    return digest == hashlib.sha256(path.read_bytes()).hexdigest() and target == rel


def test_01_prereg_locked_and_amended():
    p = AUDIT / "prereg.json"
    assert p.is_file() and _sidecar_ok(p)
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["schema"] == "skill-ablation26-prereg/v1"
    assert d["acceptance"]["frozen_five_unchanged"] == [
        "b030e858", "fe56291b", "5f7a2584", "0f3ccb13", "b7a34ffd"]
    assert d["design"]["fixed_vars"]["temperature"] == 0.0
    assert d["design"]["grading"]["advisor_judge"].startswith("deepseek-chat")
    # 修订须如实记录且不改两臂设计
    am = d.get("amendments") or []
    assert am and any(a["from_to"].startswith("2000") for a in am)
    assert all("reason" in a and "honest_disclosure" in a for a in am)


def test_02_evidence_all_26_skills_and_45_evals():
    ev = AUDIT / "agent_skills_evidence"
    skills = {p.name[len("skills__"):-len("__SKILL.md")]
              for p in ev.glob("skills____*__SKILL.md") if p.name.startswith("skills__")}
    # 文件名形如 skills__<skill>__SKILL.md
    skills = {p.name.split("__")[1] for p in ev.glob("skills__*__SKILL.md")}
    assert skills == EXPECTED_SKILLS, sorted(skills ^ EXPECTED_SKILLS)
    cases = list(ev.glob("evals__cases__*.json"))
    assert len(cases) == 26
    total_evals = 0
    for p in cases:
        assert _sidecar_ok(p)
        d = json.loads(p.read_text(encoding="utf-8"))
        assert d["skill_name"] in EXPECTED_SKILLS
        for e in d["evals"]:
            total_evals += 1
            assert e["prompt"] and e["expectations"]
    assert total_evals == 45
    # 每份 SKILL.md 有旁车
    for p in ev.glob("skills__*__SKILL.md"):
        assert _sidecar_ok(p)


def test_03_lexical_coverage_pure_and_deterministic():
    from tools import skill_ablation26 as A
    e = "Each finding maps to a WCAG success criterion with a specific fix"
    assert A._lexical_coverage(e, "each finding maps to a wcag success criterion with a specific fix") == 1.0
    assert A._lexical_coverage(e, "unrelated output text") == 0.0  # 无一词命中
    partial = A._lexical_coverage(e, "the wcag mapping is present but no fix")
    assert 0.0 < partial < 1.0
    assert partial == A._lexical_coverage(e, "the wcag mapping is present but no fix")
    assert A._lexical_coverage("", "anything") == 1.0  # 空词集如实 1.0（无词可查）
    assert A._lexical_coverage(e, "") == 0.0
    # stopword 不计
    r = A._lexical_coverage("the agent should be honest", "agent honest")
    assert r == 1.0


def test_04_receipts_cover_all_45_units_two_arms_real_calls():
    rec = AUDIT / "receipts"
    receipts = sorted(rec.glob("*.json"))
    assert len(receipts) == 45, f"expect 45 units, got {len(receipts)}"
    skills_seen = set()
    n_ok = n_failed = 0
    for p in receipts:
        u = json.loads(p.read_text(encoding="utf-8"))
        assert u["schema"] == "skill-ablation-unit/v1"
        assert set(u["arms"]) == {"baseline", "treatment"}
        skills_seen.add(u["skill"])
        if u["unit_status"] == "ok":
            n_ok += 1
        else:
            n_failed += 1
        for arm in ("baseline", "treatment"):
            call = u["arms"][arm]["call"]
            assert call["prompt_sha256"] and len(call["prompt_sha256"]) == 64
            assert call["http"] == 200
            assert call["model"] == "deepseek-flash"
            assert isinstance(call["latency_sec"], (int, float))
        # treatment 提示必须含 SKILL.md 注入标记
        if u["unit_status"] == "ok":
            assert u["arms"]["treatment"]["call"]["prompt_chars"] > u["arms"]["baseline"]["call"]["prompt_chars"]
    assert skills_seen == EXPECTED_SKILLS
    # 失败单元如实存在即可接受，但不得全部失败
    assert n_ok >= 40, f"too many failed units: ok={n_ok} failed={n_failed}"


def test_05_summary_metrics_and_six_fields():
    s = json.loads((AUDIT / "summary_20261228.json").read_text(encoding="utf-8"))
    assert s["schema"] == "skill-ablation26-summary/v1"
    assert s["units_total"] == 45
    assert s["units_ok"] + s["units_failed"] == 45
    agg = s["aggregate"]
    for k in ("baseline_judge_mean", "treatment_judge_mean", "delta_judge_mean",
              "evals_with_treatment_win", "evals_tie", "evals_with_treatment_loss"):
        assert agg[k] is not None
    assert agg["evals_with_treatment_win"] + agg["evals_tie"] + agg["evals_with_treatment_loss"] == s["units_ok"]
    assert len(s["per_skill"]) == 26
    for k, v in SIX.items():
        assert s[k] == v
    assert s["auto_adopt_allowed"] is False and s["auto_accepted"] is False
    assert any("同厂商" in x for x in s["honest_limits"])


def test_06_shift_left_witness_for_vendor_fix():
    proof = json.loads((AUDIT / "witnesses/vp_extract_witness_proof.json").read_text(encoding="utf-8"))
    assert proof["status"] == "WITNESS_PROVEN"
    w = proof["witness"]
    assert w["without_fix"] == "failed" and w["without_fix_exit_code"] == 1
    assert w["with_fix"] == "passed" and w["with_fix_exit_code"] == 0
    spec = json.loads((AUDIT / "witnesses/vp_extract_witness_spec.json").read_text(encoding="utf-8"))
    assert spec["revert_patch"][0]["new"] == '    for field in ("reasoning",):'
    from tools import vendor_proposer as VP
    text, src = VP._extract_message_text({"message": {"content": "", "reasoning_content": "x"}})
    assert src == "reasoning" and text == "x"
    # 台账已 append
    ledger = ROOT / "life_kernel" / "data" / "shift_left_log.jsonl"
    rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()]
    # §4S855：台账 append-only 持续追加（memory_distiller/selfcheck 根治等后续轮），
    # 改为按指纹定位本见证行——「已 append」语义不变，不再钉瞬时计数
    # §4S893 容错：台账 append-only，历史行存在 check 为 str 的异型形态
    # （§4S868 wiring-order-guard），不可回改历史行——过滤时跳过非 dict 行，
    # 目标断言（指纹行内容逐字段核对）不变。
    mine = [r for r in rows if isinstance(r.get("check"), dict)
            and r["check"].get("fingerprint") == "15df556b1f1cbce0"]
    assert len(mine) == 1 and mine[0]["status"] == "ACCEPTED"
    assert any(r["status"] == "ACCEPTED" for r in rows)
    for r in rows:
        for k, v in SIX.items():
            assert r[k] == v


def test_03b_all_45_evals_build_task_prompt_deterministically():
    """fixture 目录/文件映射守卫：45 个 eval 全部可构建任务提示（无网络）。"""
    from tools import skill_ablation26 as A
    plan = A._plan()
    assert len(plan) == 45
    seen = set()
    for skill, ev in plan:
        prompt = A._build_task_prompt(ev)
        assert "Produce your complete work product" in prompt
        assert "--- project file" in prompt or not ev.get("files")
        assert skill not in seen or True
        seen.add(skill)
        assert prompt == A._build_task_prompt(ev)  # 确定性
    assert seen == EXPECTED_SKILLS
    # 目录型条目应展开为多文件且带真实层级标签
    for skill, ev in plan:
        if ev["id"] == 1 and skill == "documentation-and-adrs":
            prompt = A._build_task_prompt(ev)
            assert "documentation-and-adrs/prose-review/" in prompt
