""" ALP — AlphaLab 自主多智能体研究机制只读体检探针（Morgan Stanley AlphaLab 借鉴）。

一手出处（详见 SAFARI_ALPHALAB_20261210.md + audit_alphalab_20261210/）：
arXiv:2604.08590v1《AlphaLab: Autonomous Multi-Agent Research Across Optimization
Domains with Frontier LLMs》（Morgan Stanley，31 Mar 2026，43 pages）；
arXiv 官方 HTML 全文 curl 原始字节 SHA256 fd1a3089...，作者项目页 curl 原始字节
SHA256 55a32838...；sources.json SHA256 5c64a678...（prereg 编译前锁存）。
PDF 下载未完成已删除，不纳入取证链，诚实标注。

机制条目（原文→本仓锚点，供知识卡抽取；不臆造数字为判据）：
- A1 adversarial_evaluation：评估正确性最高优先；Builder→Critic→Tester 对抗循环，
  Critic 是无共享上下文 fresh agent 审 data leakage/lookahead/metric error；
  critical issue 必回 Builder；全测试通过或达 I_max 才终止，capped 不得宣称全通过
  → 本仓 §9c 严格去重/一手取证/改工具不放水/自洽≠有效
- A2 playbook_online_prompt_opt：playbook 从空开始，正向+do-not-attempt 负向条目并存，
  worker 间唯一通信通道（不得直连），注入每次后续调用形成在线提示优化反馈，
  不得声称含 launch 时已有方法 → 本仓 §9d 知识循环/知识卡/元原则反哺
- A3 budget_graduation：预算 broad exploration(B>20)→focused refinement(B<=10)
  →stopping(B=0) 三阶段渐变，阶段与预算匹配，stopping 后不提实验
  → 本仓按阶段/约定节奏推进
- A4 domain_adapter_selfgen：adapter 含 manifest+9 prompt 模板+domain knowledge 文档，
  novel domain 由模型从数据+文献自生成（prompt engineering 由模型完成 grounded in data），
  知识文档注入每个 agent 全程上下文 → 本仓 §9f 自动运行+元原则凝炼
- A5 multi_model_complementarity：多模型发现不同解、无统一 dominator，互补搜索覆盖；
  单模型不得宣称互补，同域模型发现须独立记录 → 本仓双闸门/独立回源/多源融合

边界（不可破）：候选探针代码化 ≠ 落盘采用生产机制（§9c）。本探针只读、不进 verdict、
不编译门禁、不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
自洽≠有效（KB-R07）：selfcheck 全绿只证明可证伪守卫在场，不等于该机制已被生产采用。
benchmark 数字（4.4×/91×/22%/23–25%）与成本 $150–200 为作者自述，按 KB-RSI07 折价不取判据。
"""

from __future__ import annotations

import json

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（AlphaLab 原文结构编译，禁自由字符串）
EVAL_ROLE = frozenset({"builder", "critic", "tester"})
CRITIC_FINDING = frozenset({"data_leakage", "lookahead_bias", "metric_error", "stylistic"})
EVAL_DECISION = frozenset({"back_to_builder", "to_tester", "pass"})
PLAYBOOK_ENTRY = frozenset({"positive", "do_not_attempt"})
BUDGET_PHASE = frozenset({"exploration", "refinement", "stopping"})
ADAPTER_PART = frozenset({"manifest", "prompt_template", "domain_knowledge"})
WORKER_TASK = frozenset({"implement", "analyze", "fix"})

ALP = type("ALPConst", (), {
    "INVALID_INPUT": "ALP.INVALID_INPUT",
    "MISSING_ROLE": "ALP.MISSING_ROLE",
    "CRITIC_SHARED_CONTEXT": "ALP.CRITIC_SHARED_CONTEXT",
    "CRITICAL_TO_TESTER": "ALP.CRITICAL_TO_TESTER",
    "TESTS_NOT_ALL_PASS": "ALP.TESTS_NOT_ALL_PASS",
    "CAPPED_CLAIMED_FULL_PASS": "ALP.CAPPED_CLAIMED_FULL_PASS",
    "PLAYBOOK_NOT_EMPTY_START": "ALP.PLAYBOOK_NOT_EMPTY_START",
    "MISSING_NEGATIVE_ENTRY": "ALP.MISSING_NEGATIVE_ENTRY",
    "WORKER_DIRECT_COMM": "ALP.WORKER_DIRECT_COMM",
    "PLAYBOOK_NOT_INJECTED": "ALP.PLAYBOOK_NOT_INJECTED",
    "CLAIMS_LAUNCH_METHOD": "ALP.CLAIMS_LAUNCH_METHOD",
    "BUDGET_PHASE_MISMATCH": "ALP.BUDGET_PHASE_MISMATCH",
    "EXPERIMENT_AFTER_STOP": "ALP.EXPERIMENT_AFTER_STOP",
    "MISSING_ADAPTER_PART": "ALP.MISSING_ADAPTER_PART",
    "PROMPT_NOT_MODEL_GENERATED": "ALP.PROMPT_NOT_MODEL_GENERATED",
    "KNOWLEDGE_NOT_INJECTED": "ALP.KNOWLEDGE_NOT_INJECTED",
    "SINGLE_MODEL_CLAIMS_COMPLEMENT": "ALP.SINGLE_MODEL_CLAIMS_COMPLEMENT",
    "CLAIMS_UNIFORM_DOMINATOR": "ALP.CLAIMS_UNIFORM_DOMINATOR",
    "MODEL_FINDING_NOT_INDEPENDENT": "ALP.MODEL_FINDING_NOT_INDEPENDENT",
    "FREE_FORM_ENUM": "ALP.FREE_FORM_ENUM",
    "FLAG": "ALPHALAB_RESEARCH_BOUNDARY",
})()

_INV = ALP.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── A1 对抗式评估构建 ──────────────────────────────────────────────────
def adversarial_evaluation(a: dict) -> dict:
    """a: {roles:[...], critic_shared_context:bool, critical_issue:bool,
    decision, all_tests_pass:bool, capped:bool, claims_full_pass:bool}."""
    if not isinstance(a, dict):
        return {"ok": False, "code": _INV}
    roles = a.get("roles")
    if not isinstance(roles, list) or not all(r in EVAL_ROLE for r in roles):
        return {"ok": False, "code": _INV}
    if set(roles) != set(EVAL_ROLE):
        return {"ok": False, "code": ALP.MISSING_ROLE}
    for k in ("critic_shared_context", "critical_issue", "all_tests_pass", "capped", "claims_full_pass"):
        if not _bool(a.get(k)):
            return {"ok": False, "code": _INV}
    dec = a.get("decision")
    if dec not in EVAL_DECISION:
        return {"ok": False, "code": _INV}
    # Critic 必须是无共享上下文的 fresh agent
    if a["critic_shared_context"]:
        return {"ok": False, "code": ALP.CRITIC_SHARED_CONTEXT}
    # 有 critical issue 必须回 Builder，不得直接进 Tester
    if a["critical_issue"] and dec != "back_to_builder":
        return {"ok": False, "code": ALP.CRITICAL_TO_TESTER}
    # 无 critical issue 时才能进 Tester / pass
    if not a["critical_issue"] and dec == "back_to_builder":
        return {"ok": False, "code": _INV}
    # pass 仅在全测试通过时成立
    if dec == "pass" and not a["all_tests_pass"]:
        return {"ok": False, "code": ALP.TESTS_NOT_ALL_PASS}
    # 达 I_max 封顶不得宣称全通过
    if a["capped"] and a["claims_full_pass"]:
        return {"ok": False, "code": ALP.CAPPED_CLAIMED_FULL_PASS}
    return {"ok": True, "code": ALP.FLAG}


# ── A2 playbook 在线提示优化 ───────────────────────────────────────────
def playbook_online_prompt_opt(p: dict) -> dict:
    """p: {starts_empty:bool, entry_kinds:[...], worker_direct_comm:bool,
    injected_into_calls:bool, claims_launch_method:bool}."""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    for k in ("starts_empty", "worker_direct_comm", "injected_into_calls", "claims_launch_method"):
        if not _bool(p.get(k)):
            return {"ok": False, "code": _INV}
    kinds = p.get("entry_kinds")
    if not isinstance(kinds, list) or not all(k in PLAYBOOK_ENTRY for k in kinds):
        return {"ok": False, "code": _INV}
    if not p["starts_empty"]:
        return {"ok": False, "code": ALP.PLAYBOOK_NOT_EMPTY_START}
    # 正负条目并存：缺 do_not_attempt 负向条目 → 违规
    if "do_not_attempt" not in kinds:
        return {"ok": False, "code": ALP.MISSING_NEGATIVE_ENTRY}
    # worker 间唯一通道是 playbook，不得直连
    if p["worker_direct_comm"]:
        return {"ok": False, "code": ALP.WORKER_DIRECT_COMM}
    if not p["injected_into_calls"]:
        return {"ok": False, "code": ALP.PLAYBOOK_NOT_INJECTED}
    # 不得声称 playbook 含 launch 时已有方法
    if p["claims_launch_method"]:
        return {"ok": False, "code": ALP.CLAIMS_LAUNCH_METHOD}
    return {"ok": True, "code": ALP.FLAG}


# ── A3 预算成熟度渐变 ──────────────────────────────────────────────────
def budget_graduation(b: dict) -> dict:
    """b: {budget:int, phase, proposes_experiment:bool}."""
    if not isinstance(b, dict):
        return {"ok": False, "code": _INV}
    budget = b.get("budget")
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 0:
        return {"ok": False, "code": _INV}
    phase = b.get("phase")
    if phase not in BUDGET_PHASE:
        return {"ok": False, "code": _INV}
    if not _bool(b.get("proposes_experiment")):
        return {"ok": False, "code": _INV}
    # 原文：B>20 exploration, B<=10 refinement, B=0 stopping
    # 11..20 为过渡区间，允许 exploration 或 refinement（不强制）
    if budget == 0:
        expected = "stopping"
    elif budget <= 10:
        expected = "refinement"
    elif budget > 20:
        expected = "exploration"
    else:  # 11..20
        expected = None
    if expected is not None and phase != expected:
        return {"ok": False, "code": ALP.BUDGET_PHASE_MISMATCH}
    # stopping 严格对应 B=0（过渡区间也不允许提前声称 stopping）
    if phase == "stopping" and budget != 0:
        return {"ok": False, "code": ALP.BUDGET_PHASE_MISMATCH}
    # stopping 后不得再提实验
    if phase == "stopping" and b["proposes_experiment"]:
        return {"ok": False, "code": ALP.EXPERIMENT_AFTER_STOP}
    return {"ok": True, "code": ALP.FLAG}


# ── A4 domain adapter 自生成 ───────────────────────────────────────────
def domain_adapter_selfgen(d: dict) -> dict:
    """d: {parts:[...], novel_domain:bool, prompt_model_generated:bool,
    prompt_grounded_in_data:bool, knowledge_injected:bool}."""
    if not isinstance(d, dict):
        return {"ok": False, "code": _INV}
    parts = d.get("parts")
    if not isinstance(parts, list) or not all(p in ADAPTER_PART for p in parts):
        return {"ok": False, "code": _INV}
    for k in ("novel_domain", "prompt_model_generated", "prompt_grounded_in_data", "knowledge_injected"):
        if not _bool(d.get(k)):
            return {"ok": False, "code": _INV}
    # adapter 必须含三类部件
    if set(parts) != set(ADAPTER_PART):
        return {"ok": False, "code": ALP.MISSING_ADAPTER_PART}
    # novel domain 的 prompt 必须由模型生成且 grounded in data
    if d["novel_domain"]:
        if not d["prompt_model_generated"]:
            return {"ok": False, "code": ALP.PROMPT_NOT_MODEL_GENERATED}
        if not d["prompt_grounded_in_data"]:
            return {"ok": False, "code": ALP.PROMPT_NOT_MODEL_GENERATED}
    if not d["knowledge_injected"]:
        return {"ok": False, "code": ALP.KNOWLEDGE_NOT_INJECTED}
    return {"ok": True, "code": ALP.FLAG}


# ── A5 多模型互补搜索 ──────────────────────────────────────────────────
def multi_model_complementarity(m: dict) -> dict:
    """m: {models:[...], distinct_findings:bool, claims_complement:bool,
    claims_uniform_dominator:bool, findings_independent:bool}."""
    if not isinstance(m, dict):
        return {"ok": False, "code": _INV}
    models = m.get("models")
    if not isinstance(models, list) or not all(isinstance(x, str) and x.strip() for x in models):
        return {"ok": False, "code": _INV}
    for k in ("distinct_findings", "claims_complement", "claims_uniform_dominator", "findings_independent"):
        if not _bool(m.get(k)):
            return {"ok": False, "code": _INV}
    # 单模型不得宣称互补覆盖
    if len(set(models)) < 2 and m["claims_complement"]:
        return {"ok": False, "code": ALP.SINGLE_MODEL_CLAIMS_COMPLEMENT}
    # 不得宣称某模型统一支配
    if m["claims_uniform_dominator"]:
        return {"ok": False, "code": ALP.CLAIMS_UNIFORM_DOMINATOR}
    # 多模型同域发现须独立记录
    if len(set(models)) >= 2 and m["distinct_findings"] and not m["findings_independent"]:
        return {"ok": False, "code": ALP.MODEL_FINDING_NOT_INDEPENDENT}
    return {"ok": True, "code": ALP.FLAG}


# ── 汇总 ───────────────────────────────────────────────────────────────
DIMENSIONS = ("adversarial_evaluation", "playbook_online_prompt_opt", "budget_graduation",
              "domain_adapter_selfgen", "multi_model_complementarity")
_FN = {
    "adversarial_evaluation": adversarial_evaluation,
    "playbook_online_prompt_opt": playbook_online_prompt_opt,
    "budget_graduation": budget_graduation,
    "domain_adapter_selfgen": domain_adapter_selfgen,
    "multi_model_complementarity": multi_model_complementarity,
}


def audit(case: dict) -> dict:
    """对单个用例跑 5 维度判定。case: {<dimension>: payload, ...}。"""
    if not isinstance(case, dict):
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    results = {d: _FN[d](case[d]) for d in DIMENSIONS if d in case}
    if not results:
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    bad = [d for d, r in results.items() if not r["ok"]]
    return {
        "ok": not bad,
        "code": ALP.FLAG if not bad else results[bad[0]]["code"],
        "verdict": "GREEN" if not bad else "RED",
        "failed_dimensions": bad,
        "details": results,
    }


def _mutate(dim: str, **changes):
    base = {
        "adversarial_evaluation": dict(roles=["builder", "critic", "tester"], critic_shared_context=False,
                                       critical_issue=False, decision="pass", all_tests_pass=True,
                                       capped=False, claims_full_pass=False),
        "playbook_online_prompt_opt": dict(starts_empty=True, entry_kinds=["positive", "do_not_attempt"],
                                            worker_direct_comm=False, injected_into_calls=True,
                                            claims_launch_method=False),
        "budget_graduation": dict(budget=25, phase="exploration", proposes_experiment=True),
        "domain_adapter_selfgen": dict(parts=["manifest", "prompt_template", "domain_knowledge"],
                                        novel_domain=True, prompt_model_generated=True,
                                        prompt_grounded_in_data=True, knowledge_injected=True),
        "multi_model_complementarity": dict(models=["gpt", "opus"], distinct_findings=True,
                                             claims_complement=True, claims_uniform_dominator=False,
                                             findings_independent=True),
    }
    b = dict(base[dim]); b.update(changes); return b


def _selfcheck() -> dict:
    """受控枚举 + 真 bool + 反例必红 + 六字段守恒。"""
    detail = {}
    # 六字段恒等
    detail["six_fields"] = _six_ok(SIX_FIELDS)
    # 各维度正例
    detail["a1_ok"] = adversarial_evaluation(_mutate("adversarial_evaluation"))["ok"] is True
    detail["a2_ok"] = playbook_online_prompt_opt(_mutate("playbook_online_prompt_opt"))["ok"] is True
    detail["a3_ok"] = budget_graduation(_mutate("budget_graduation"))["ok"] is True
    detail["a4_ok"] = domain_adapter_selfgen(_mutate("domain_adapter_selfgen"))["ok"] is True
    detail["a5_ok"] = multi_model_complementarity(_mutate("multi_model_complementarity"))["ok"] is True
    # 反例必红（每维度）
    detail["a1_critic_shared"] = adversarial_evaluation(_mutate("adversarial_evaluation", critic_shared_context=True))["code"] == ALP.CRITIC_SHARED_CONTEXT
    detail["a1_critical_to_tester"] = adversarial_evaluation(_mutate("adversarial_evaluation", critical_issue=True, decision="to_tester"))["code"] == ALP.CRITICAL_TO_TESTER
    detail["a1_tests_not_pass"] = adversarial_evaluation(_mutate("adversarial_evaluation", all_tests_pass=False))["code"] == ALP.TESTS_NOT_ALL_PASS
    detail["a1_capped_claim"] = adversarial_evaluation(_mutate("adversarial_evaluation", capped=True, claims_full_pass=True))["code"] == ALP.CAPPED_CLAIMED_FULL_PASS
    detail["a2_not_empty"] = playbook_online_prompt_opt(_mutate("playbook_online_prompt_opt", starts_empty=False))["code"] == ALP.PLAYBOOK_NOT_EMPTY_START
    detail["a2_no_negative"] = playbook_online_prompt_opt(_mutate("playbook_online_prompt_opt", entry_kinds=["positive"]))["code"] == ALP.MISSING_NEGATIVE_ENTRY
    detail["a2_direct_comm"] = playbook_online_prompt_opt(_mutate("playbook_online_prompt_opt", worker_direct_comm=True))["code"] == ALP.WORKER_DIRECT_COMM
    detail["a2_not_injected"] = playbook_online_prompt_opt(_mutate("playbook_online_prompt_opt", injected_into_calls=False))["code"] == ALP.PLAYBOOK_NOT_INJECTED
    detail["a2_launch_method"] = playbook_online_prompt_opt(_mutate("playbook_online_prompt_opt", claims_launch_method=True))["code"] == ALP.CLAIMS_LAUNCH_METHOD
    detail["a3_mismatch"] = budget_graduation(_mutate("budget_graduation", budget=5, phase="exploration"))["code"] == ALP.BUDGET_PHASE_MISMATCH
    detail["a3_after_stop"] = budget_graduation(_mutate("budget_graduation", budget=0, phase="stopping", proposes_experiment=True))["code"] == ALP.EXPERIMENT_AFTER_STOP
    detail["a4_missing_part"] = domain_adapter_selfgen(_mutate("domain_adapter_selfgen", parts=["manifest", "prompt_template"]))["code"] == ALP.MISSING_ADAPTER_PART
    detail["a4_prompt_manual"] = domain_adapter_selfgen(_mutate("domain_adapter_selfgen", prompt_model_generated=False))["code"] == ALP.PROMPT_NOT_MODEL_GENERATED
    detail["a4_ungrounded"] = domain_adapter_selfgen(_mutate("domain_adapter_selfgen", prompt_grounded_in_data=False))["code"] == ALP.PROMPT_NOT_MODEL_GENERATED
    detail["a4_not_injected"] = domain_adapter_selfgen(_mutate("domain_adapter_selfgen", knowledge_injected=False))["code"] == ALP.KNOWLEDGE_NOT_INJECTED
    detail["a5_single_model"] = multi_model_complementarity(_mutate("multi_model_complementarity", models=["gpt"]))["code"] == ALP.SINGLE_MODEL_CLAIMS_COMPLEMENT
    detail["a5_dominator"] = multi_model_complementarity(_mutate("multi_model_complementarity", claims_uniform_dominator=True))["code"] == ALP.CLAIMS_UNIFORM_DOMINATOR
    detail["a5_not_independent"] = multi_model_complementarity(_mutate("multi_model_complementarity", findings_independent=False))["code"] == ALP.MODEL_FINDING_NOT_INDEPENDENT
    # 入参守卫：非 dict/未知枚举/假 bool
    detail["inv_non_dict"] = adversarial_evaluation("not a dict")["code"] == _INV
    detail["inv_bad_bool"] = adversarial_evaluation(_mutate("adversarial_evaluation", all_tests_pass=1))["code"] == _INV
    detail["inv_bad_enum"] = budget_graduation(_mutate("budget_graduation", phase="unknown"))["code"] == _INV
    detail["inv_bad_role"] = adversarial_evaluation(_mutate("adversarial_evaluation", roles=["builder", "hacker"]))["code"] == _INV
    detail["audit_green"] = audit({d: _mutate(d) for d in DIMENSIONS})["verdict"] == "GREEN"
    detail["audit_red"] = audit({"budget_graduation": _mutate("budget_graduation", budget=5, phase="exploration")})["verdict"] == "RED"
    clean = all(detail.values())
    return {"flag": "ALP_SELFCHECK_GREEN" if clean else "ALP_SELFCHECK_RED",
            "clean": clean, "shots": len(detail), "detail": detail}


def _live() -> dict:
    """只读 live 探针：不联网、不 spawn，纯本地判定。"""
    shots = {
        "live_a1": adversarial_evaluation(_mutate("adversarial_evaluation", critic_shared_context=True))["code"],
        "live_a2": playbook_online_prompt_opt(_mutate("playbook_online_prompt_opt", entry_kinds=["positive"]))["code"],
        "live_a3": budget_graduation(_mutate("budget_graduation", budget=0, phase="stopping", proposes_experiment=True))["code"],
        "live_a4": domain_adapter_selfgen(_mutate("domain_adapter_selfgen", novel_domain=True, prompt_model_generated=False))["code"],
        "live_a5": multi_model_complementarity(_mutate("multi_model_complementarity", models=["gpt"]))["code"],
    }
    expected = [ALP.CRITIC_SHARED_CONTEXT, ALP.MISSING_NEGATIVE_ENTRY, ALP.EXPERIMENT_AFTER_STOP,
                ALP.PROMPT_NOT_MODEL_GENERATED, ALP.SINGLE_MODEL_CLAIMS_COMPLEMENT]
    clean = list(shots.values()) == expected
    return {"flag": "ALP_LIVE_GREEN" if clean else "ALP_LIVE_RED", "clean": clean,
            "shots": len(shots), "detail": shots}


def main():
    sc = _selfcheck(); lv = _live()
    print(json.dumps({"selfcheck": sc, "live": lv, "six": SIX_FIELDS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
