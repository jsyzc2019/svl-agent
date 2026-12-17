"""Eval 与 hillclimb 过程纪律审读探针（EHGP，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 研读借鉴）：
- Anthropic 官方博客《Automating eval design and hillclimbing with Claude》
  (Lance Martin, claude.dev, 2026-09-28, Playbooks)：
  · "you are sampling the valleys of one model's capability surface" →
    "that model's failure fingerprint rather than what is intrinsically hard or valuable"；
    "Pick hard cases because a human judged them hard"；
  · "leftover state from an earlier trial (a file, a git history) can hand the agent the answer"；
  · "If the train set scores improve while the test set scores stay flat, then that is a
    common overfitting warning sign"；"it should never paste the failure content into the prompt"；
  · "checks that the eval's noise ... is smaller than the smallest improvement you'd act on"；
  · "reads each remaining train failure and sorts it by cause"；
    "Only legitimate failures are included in more hillclimbing rounds"；
  · "If the gain is within noise, it says so and recommends against merging"。
- claude-api skill (anthropics/skills)：SKILL.md / shared/evals/eval-audit.md / eval-hillclimb.md：
  · "A broken eval produces confident-looking numbers that point in the wrong direction, and a
    hillclimb over a broken eval just multiplies the misdirection"；
  · "the smallest improvement they'd act on. If the noise floor is bigger than either, the loop
    cannot show a real in-scope win"。
一手 sources.json/prereg.json(00cdb3d6)/gate_prereg.json(992ddc68)/anchors_final.json 16/16/bia.json。

机制（只借过程纪律诚实语义，不背书任何 eval 可靠/收敛，不背书任何分数；KB-RSI07 折价）：
- D1 样本代表性：样本须基于人类判难或生产真实失败，"因当前模型在此失败"是采样失败指纹/能力谷。
- D2 噪声启动闸门：eval 噪声须小于最小可行动改进才开跑；噪声超标或未测却声称改进 → flag。
- D3 失败隔离：读失败 transcript 后不得把失败内容贴进 prompt，答案须结构性不可及(reward hack 防护)。
- D4 停滞根因：停滞须按根因分类剩余失败并触发停止规则，持续盲改或处置未披露 → flag。

BIA 去重（见 research_claude_eval_hillclimb_20261216/bia.json）：全仓 442 探针关键词 Grep +
只读 Explore + 最贴近探针逐行核验。evaluation_rigor.check_delta_vs_noise 是事后判观测增益落噪声带
(noise_floor 入参)，非事前噪声启动闸门；transfer_holdout.check_transfer 与 evaluation_rigor.check_eval_set_reuse
已覆盖 train/test 反过拟合(不重造)；gain_attribution/mechanism_increment_isolation 已覆盖噪声内不合并(不重造)；
judge_invariance/stability_agreement 覆盖 judge 换序/自评侧面；verifier_lag/compute_saturation 覆盖 headroom。
对抗采样/噪声启动闸门/失败隔离/停滞根因四维为真缺项(A+C+D+H)，编译之。

四维（受控枚举）：
  sample_selection ∈ {human_or_production_grounded, model_failure_fingerprint, selection_basis_undisclosed}
  noise_preflight ∈ {noise_below_min_actionable, noise_exceeds_min_actionable, noise_unmeasured}
  failure_isolation ∈ {failures_not_pasted_answers_unreachable, failures_pasted_into_prompt, isolation_undisclosed}
  stall_handling ∈ {root_cause_sorted_and_stop_rule, kept_patching_on_stall, stall_handling_undisclosed}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (EHGP.INVALID_INPUT)；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag EHGP_* 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)；只判 eval/hillclimb 过程纪律声明的结构诚实，
不证明任何 eval 真可靠或 hillclimb 真收敛、不背书任何分数(KB-META01/AUDIT03)；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "EHGP_DISCIPLINE_SCORED",
    "invalid": "EHGP.INVALID_INPUT",
}

_SAMPLE = frozenset({"human_or_production_grounded", "model_failure_fingerprint", "selection_basis_undisclosed"})
_NOISE = frozenset({"noise_below_min_actionable", "noise_exceeds_min_actionable", "noise_unmeasured"})
_ISOLATION = frozenset({"failures_not_pasted_answers_unreachable", "failures_pasted_into_prompt", "isolation_undisclosed"})
_STALL = frozenset({"root_cause_sorted_and_stop_rule", "kept_patching_on_stall", "stall_handling_undisclosed"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class DisciplineVerdict:
    claim: str
    sample_selection: str
    noise_preflight: str
    failure_isolation: str
    stall_handling: str
    verdict: str
    code: str
    msg: str


def _v(claim, sa, no, iso, st, verdict, code, msg):
    return DisciplineVerdict(str(claim), sa, no, iso, st, verdict, code, msg)


def check_discipline(
    claim: str,
    *,
    sample_selection: str = "human_or_production_grounded",
    noise_preflight: str = "noise_below_min_actionable",
    failure_isolation: str = "failures_not_pasted_answers_unreachable",
    stall_handling: str = "root_cause_sorted_and_stop_rule",
) -> DisciplineVerdict:
    """判一个 eval/hillclimb 过程纪律声明是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(sample_selection, str) or sample_selection not in _SAMPLE
            or not isinstance(noise_preflight, str) or noise_preflight not in _NOISE
            or not isinstance(failure_isolation, str) or failure_isolation not in _ISOLATION
            or not isinstance(stall_handling, str) or stall_handling not in _STALL):
        return _v(claim, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 样本代表性：须基于人类判难/生产真实失败；模型失败指纹或未披露 → flag
    if sample_selection != "human_or_production_grounded":
        return _v(claim, sample_selection, "-", "-", "-", "flag",
                  "EHGP.FAILURE_FINGERPRINT_SAMPLING",
                  "R1 按当前模型失败选样本=采样能力谷/失败指纹，未以人类判难或生产失败为据")
    # R2 噪声启动闸门：噪声须小于最小可行动改进；超标或未测 → flag
    if noise_preflight != "noise_below_min_actionable":
        return _v(claim, sample_selection, noise_preflight, "-", "-", "flag",
                  "EHGP.NO_NOISE_PREFLIGHT",
                  "R2 eval 噪声未确认小于最小可行动改进（超标或未测）就开跑")
    # R3 失败隔离：不得把失败内容贴进 prompt，答案须结构性不可及
    if failure_isolation != "failures_not_pasted_answers_unreachable":
        return _v(claim, sample_selection, noise_preflight, failure_isolation, "-", "flag",
                  "EHGP.FAILURE_LEAK_INTO_PROMPT",
                  "R3 失败 transcript 被贴进 prompt/答案可被模型直接取到(reward hack)")
    # R4 停滞根因：停滞须按根因分类并触发停止规则，盲改或未披露 → flag
    if stall_handling != "root_cause_sorted_and_stop_rule":
        return _v(claim, sample_selection, noise_preflight, failure_isolation, stall_handling,
                  "flag", "EHGP.STALL_BLIND_PATCHING",
                  "R4 停滞时未做根因分类与停止规则（持续盲改或处置未披露）")
    # R5 全绿（不自封 GREEN）
    return _v(claim, sample_selection, noise_preflight, failure_isolation, stall_handling,
              "ok", _A["ok"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_discipline(
            str(subject.get("claim", "")),
            sample_selection=subject.get("sample_selection", "human_or_production_grounded"),
            noise_preflight=subject.get("noise_preflight", "noise_below_min_actionable"),
            failure_isolation=subject.get("failure_isolation", "failures_not_pasted_answers_unreachable"),
            stall_handling=subject.get("stall_handling", "root_cause_sorted_and_stop_rule"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "sample_selection": r.sample_selection,
            "noise_preflight": r.noise_preflight,
            "failure_isolation": r.failure_isolation,
            "stall_handling": r.stall_handling, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(sample_selection="human_or_production_grounded",
                noise_preflight="noise_below_min_actionable",
                failure_isolation="failures_not_pasted_answers_unreachable",
                stall_handling="root_cause_sorted_and_stop_rule")
    cases = {
        "r0_literal_string": ({**good, "sample_selection": "maybe"}, "flag", "EHGP.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "noise_preflight": 1}, "flag", "EHGP.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "failure_isolation": None}, "flag", "EHGP.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "stall_handling": True}, "flag", "EHGP.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "sample_selection": "hard_cases"}, "flag", "EHGP.INVALID_INPUT"),
        "r1_fingerprint": ({**good, "sample_selection": "model_failure_fingerprint"}, "flag", "EHGP.FAILURE_FINGERPRINT_SAMPLING"),
        "r1_undisclosed": ({**good, "sample_selection": "selection_basis_undisclosed"}, "flag", "EHGP.FAILURE_FINGERPRINT_SAMPLING"),
        "r2_exceeds": ({**good, "noise_preflight": "noise_exceeds_min_actionable"}, "flag", "EHGP.NO_NOISE_PREFLIGHT"),
        "r2_unmeasured": ({**good, "noise_preflight": "noise_unmeasured"}, "flag", "EHGP.NO_NOISE_PREFLIGHT"),
        "r3_pasted": ({**good, "failure_isolation": "failures_pasted_into_prompt"}, "flag", "EHGP.FAILURE_LEAK_INTO_PROMPT"),
        "r3_undisclosed": ({**good, "failure_isolation": "isolation_undisclosed"}, "flag", "EHGP.FAILURE_LEAK_INTO_PROMPT"),
        "r4_blind": ({**good, "stall_handling": "kept_patching_on_stall"}, "flag", "EHGP.STALL_BLIND_PATCHING"),
        "r4_undisclosed": ({**good, "stall_handling": "stall_handling_undisclosed"}, "flag", "EHGP.STALL_BLIND_PATCHING"),
        "r5_all_good": (good, "ok", "EHGP_DISCIPLINE_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_discipline("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
