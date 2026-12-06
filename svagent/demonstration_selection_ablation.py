""" DSA — Demonstration-Selection Ablation 只读体检探针（AutoMaster 借鉴）。

一手出处（详见 AUTOMASTER_SKILL_FT_DEEP_READ_20261206.md）：
- arxiv.org/html/2611.26510 §3 两层 nested loops: inner（轨迹分析→skill 设计→
  pilot rollouts→refine→batch rollouts→选轨迹）+ outer（SFT→无 skill 评估→反馈）；
- §4.3: 'Removing either component lowers mean performance in all six settings'
  （skill guidance 与 agent-directed data selection 互补）；
- §5.3: 'continued experimentation identifies higher-performing candidates... The
  highest mean scores occur in rounds two through four... individual rounds need not
  improve monotonically'。

为什么是新牙（严格去重）：
- evolution_closure(KB→PDCA)、loop_closure_probe(大环拆小环)、feedback_compounding、
  self_improvement_governance(Flat-UCB 可回溯)是通用闭环，无 inner/outer 结构判据；
- rsi_claim_audit_honesty.selection_unused_eval + mechanism_increment_isolation +
  equal_budget_band 是通用消融/matched-control，无'gen 与 select 互补去任一下降'编码；
- self_evolving.py 强制单调（不能弄丢已学能力），与'候选保留不必单调'方向不同，
  层次不同如实记录，不混同。
- 只判声明自洽，不承诺真有自主研究系统在跑（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 DSA.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag DSA_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"full", "no_guidance", "no_selection", "nonmonotonic"})

_A = {
    "invalid": "DSA.INVALID_INPUT",
    "inner_incomplete": "DSA.INNER_INCOMPLETE",
    "outer_incomplete": "DSA.OUTER_INCOMPLETE",
    "not_complementary": "DSA.NOT_COMPLEMENTARY",
    "monotonic_forced": "DSA.MONOTONIC_FORCED",
    "ablation_ok": "DSA.ABLATION_OK",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "dsa_code": code, **_boundary_fields()}


def check_inner_loop(subject, *, mode: str = "full",
                     pilot_refine_batch_select: bool = True,
                     select_by_outcome_and_behavior: bool = True) -> dict:
    """inner loop 须含 pilot→refine→batch→select，且按结果+行为选轨迹。"""
    if mode not in _MODE or _bad_bool(pilot_refine_batch_select, select_by_outcome_and_behavior):
        return _mk(subject, _A["invalid"])
    if mode == "full" and (not pilot_refine_batch_select or not select_by_outcome_and_behavior):
        return _mk(subject, _A["inner_incomplete"])
    return _mk(subject, _A["ablation_ok"])


def check_outer_loop(subject, *, mode: str = "full",
                     sft_feedback_rerun: bool = True,
                     eval_without_skill: bool = True) -> dict:
    """outer loop 须 SFT→评估→反馈驱动下一轮，评估不给 skill。"""
    if mode not in _MODE or _bad_bool(sft_feedback_rerun, eval_without_skill):
        return _mk(subject, _A["invalid"])
    if mode == "full" and (not sft_feedback_rerun or not eval_without_skill):
        return _mk(subject, _A["outer_incomplete"])
    return _mk(subject, _A["ablation_ok"])


def check_generation_selection_complementary(subject, *, mode: str = "full",
                                             guidance_and_selection_both_help: bool = True,
                                             removing_either_lowers: bool = True) -> dict:
    """skill guidance 与 data selection 互补，去任一个都下降。"""
    if mode not in _MODE or _bad_bool(guidance_and_selection_both_help, removing_either_lowers):
        return _mk(subject, _A["invalid"])
    # 只在完整方法(full)下要求两者互补；消融模式(no_guidance/no_selection)豁免，
    # 因为消融本就是去掉其中一方的对照，不应再要求"去任一下降"
    if mode == "full" and (not guidance_and_selection_both_help or not removing_either_lowers):
        return _mk(subject, _A["not_complementary"])
    return _mk(subject, _A["ablation_ok"])


def check_nonmonotonic_candidates(subject, *, mode: str = "full",
                                  candidates_kept_across_rounds: bool = True,
                                  monotonic_required: bool = False) -> dict:
    """候选跨轮保留，单个轮次不必单调提升。"""
    if mode not in _MODE or _bad_bool(candidates_kept_across_rounds, monotonic_required):
        return _mk(subject, _A["invalid"])
    # 只在完整方法(full)下要求候选保留且非单调；nonmonotonic 是对照模式，
    # 显式豁免以便验证"强制单调"确被判据抓住
    if mode == "full" and (not candidates_kept_across_rounds or monotonic_required):
        return _mk(subject, _A["monotonic_forced"])
    return _mk(subject, _A["ablation_ok"])


def audit(subject, *, mode: str = "full", pilot_refine_batch_select: bool = True,
          select_by_outcome_and_behavior: bool = True, sft_feedback_rerun: bool = True,
          eval_without_skill: bool = True, guidance_and_selection_both_help: bool = True,
          removing_either_lowers: bool = True, candidates_kept_across_rounds: bool = True,
          monotonic_required: bool = False) -> dict:
    """双闭环+互补+非单调全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_inner_loop(subject, mode=mode, pilot_refine_batch_select=pilot_refine_batch_select,
                         select_by_outcome_and_behavior=select_by_outcome_and_behavior),
        check_outer_loop(subject, mode=mode, sft_feedback_rerun=sft_feedback_rerun,
                         eval_without_skill=eval_without_skill),
        check_generation_selection_complementary(
            subject, mode=mode, guidance_and_selection_both_help=guidance_and_selection_both_help,
            removing_either_lowers=removing_either_lowers),
        check_nonmonotonic_candidates(subject, mode=mode,
                                      candidates_kept_across_rounds=candidates_kept_across_rounds,
                                      monotonic_required=monotonic_required),
    ]
    for s in steps:
        if s["dsa_code"] != _A["ablation_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["dsa_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_inner_incomplete": check_inner_loop("c1", pilot_refine_batch_select=False)["dsa_code"] == _A["inner_incomplete"],
        "C1_outcome_only": check_inner_loop("c1b", select_by_outcome_and_behavior=False)["dsa_code"] == _A["inner_incomplete"],
        "C1_no_guidance_ok": check_inner_loop("c1c", mode="no_guidance", pilot_refine_batch_select=False,
                                              select_by_outcome_and_behavior=False)["dsa_code"] == _A["ablation_ok"],
        "C1_clean": check_inner_loop("c1d")["dsa_code"] == _A["ablation_ok"],
        "C2_outer_no_feedback": check_outer_loop("c2", sft_feedback_rerun=False)["dsa_code"] == _A["outer_incomplete"],
        "C2_skill_in_eval": check_outer_loop("c2b", eval_without_skill=False)["dsa_code"] == _A["outer_incomplete"],
        "C2_clean": check_outer_loop("c2c")["dsa_code"] == _A["ablation_ok"],
        "C3_not_complementary": check_generation_selection_complementary("c3", removing_either_lowers=False)["dsa_code"] == _A["not_complementary"],
        "C3_no_both": check_generation_selection_complementary("c3b", guidance_and_selection_both_help=False)["dsa_code"] == _A["not_complementary"],
        "C3_no_selection_ok": check_generation_selection_complementary("c3c", mode="no_selection",
                                                                       guidance_and_selection_both_help=False,
                                                                       removing_either_lowers=False)["dsa_code"] == _A["ablation_ok"],
        "C3_clean": check_generation_selection_complementary("c3d")["dsa_code"] == _A["ablation_ok"],
        "C4_monotonic_forced": check_nonmonotonic_candidates("c4", monotonic_required=True)["dsa_code"] == _A["monotonic_forced"],
        "C4_no_kept": check_nonmonotonic_candidates("c4b", candidates_kept_across_rounds=False)["dsa_code"] == _A["monotonic_forced"],
        "C4_nonmono_ok": check_nonmonotonic_candidates("c4c", mode="nonmonotonic", monotonic_required=True,
                                                      candidates_kept_across_rounds=False)["dsa_code"] == _A["ablation_ok"],
        "C4_clean": check_nonmonotonic_candidates("c4d")["dsa_code"] == _A["ablation_ok"],
        "enum_guard": check_inner_loop("c5", mode="maybe")["dsa_code"] == _A["invalid"],
        "bool_guard": check_outer_loop("c6", eval_without_skill="yes")["dsa_code"] == _A["invalid"],
        "audit_inner": audit("c7", pilot_refine_batch_select=False)["ok"] is False,
        "audit_outer": audit("c8", sft_feedback_rerun=False)["ok"] is False,
        "audit_not_complementary": audit("c9", removing_either_lowers=False)["ok"] is False,
        "audit_monotonic": audit("c10", monotonic_required=True)["ok"] is False,
        "audit_no_guidance_ok": audit("c11", mode="no_guidance", pilot_refine_batch_select=False,
                                      select_by_outcome_and_behavior=False,
                                      guidance_and_selection_both_help=False,
                                      removing_either_lowers=False)["ok"] is True,
        "audit_clean": audit("c12")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "DSA_PROBE_SCORED" if ok else "DSA_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "inner_incomplete": audit("live_c1", pilot_refine_batch_select=False)["ok"] is False,
        "outer_incomplete": audit("live_c2", sft_feedback_rerun=False)["ok"] is False,
        "not_complementary": audit("live_c3", removing_either_lowers=False)["ok"] is False,
        "monotonic_forced": audit("live_c4", monotonic_required=True)["ok"] is False,
        "no_guidance_ok": audit("live_c5", mode="no_guidance", pilot_refine_batch_select=False,
                                select_by_outcome_and_behavior=False,
                                guidance_and_selection_both_help=False,
                                removing_either_lowers=False)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "DSA_LIVE_GREEN" if ok else "DSA_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
