"""奖励信号完整性审读探针（RSIG，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 研读借鉴）：arXiv:2602.12268v2《CM2: Reinforcement Learning with
Checklist Rewards for Multi-Turn and Multi-Step Agentic Tool Use》(Zhen Zhang 等,
UCSB/Zoom, v1 2026-02-12, v2 2026-02-20)。
核心反直觉发现（只借判据诚实语义，不背书任何系统分数；KB-RSI07 折价）：
- §1/§3.2 "Sparse in assignment; Dense in criteria"：不是信号越密越好——把奖励
  沿轨迹做更细的 assignment "can amplify noise and destabilize optimization"；
- §3.3 二元 evidence-grounded pass/fail 分类 "substantially reduces judge randomness"，
  因连续 regression 的 "small stochastic score differences can be amplified by
  per-batch return or advantage normalization ... leading to unstable or even
  contradictory gradients"；
- §5.1 "Checklist rewards reduce judge variance ... but they do not eliminate
  stochasticity"；细粒度 "finer granularities exhibit earlier and more severe
  training collapse, while trajectory-level advantages remain more stable"；
  "this residual noise ... can be amplified by group-relative normalization"；
- §6 抑制手段：multi-checklist 聚合 / "majority vote (or other ensembling schemes)" /
  更强 judge / 更大 group（"lower-variance advantage"）。
一手 sources.json/prereg.json(c169dab9)/gate_prereg.json(5aa8d9ff)/anchors_final.json 16/16/bia.json。

机制（判声明结构，不证明真稳定）：
- D1 残差噪声：声称更密信号更优时，须承认残差随机性未被消除，"noiseless" 或回避不算。
- D2 粒度声明：须披露解耦(sparse assignment / dense criteria)或粗粒度更稳，
  "finer is better" 单一方向宣称且无噪声代价披露 → flag。
- D3 打分方式：须用带 evidence 的二元分类降 judge randomness；纯连续分数且无抑制 → flag。
- D4 稳定性证据：须有后期稳定性证据，仅早期 gain 或无稳定性曲线 → flag。

BIA 去重（见 research_cm2_20261216/bia.json）：全仓 441 探针关键词 Grep 命中逐个精读 +
只读 Explore 独立调查 + 6 最贴近探针逐行核验。rl_loop_quality_gate.check_advantage_collapse
判全 rollout 同 loop→advantage≈0（头部明言 GRPO/advantage 零同构命中）；noisy_supervision_probe
判训练标签泄漏/监控信号隔离；reasoning_stability_noise_probe 判推理分数 Global/Run Noise 分解；
joint_rubric_interference_probe 判判据共现集合漂移；criterion_schema_gate 判判据对外 schema；
honest_disclosure_gate 判披露失败与自报折扣——均不同构。D1+D2 合流为真缺项，编译之。

四维（受控枚举）：
  residual_noise_disclosure ∈ {residual_acknowledged, claimed_noiseless, noise_undisclosed}
  granularity_claim ∈ {finer_is_better_claimed, decoupled_sparse_dense, coarse_only_claimed}
  judge_scoring_mode ∈ {binary_evidence_grounded, continuous_score, mode_undisclosed}
  stability_evidence ∈ {late_stability_measured, early_gain_only, no_stability_evidence}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (RSIG.INVALID_INPUT)；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag RSIG_* 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)；只判信号密度/判据粒度声明的声明结构诚实，
不证明任何 RL/系统真稳定、不背书任何分数(KB-META01/AUDIT03)；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RSIG_SIGNAL_SCORED",
    "invalid": "RSIG.INVALID_INPUT",
}

_NOISE = frozenset({"residual_acknowledged", "claimed_noiseless", "noise_undisclosed"})
_GRAN = frozenset({"finer_is_better_claimed", "decoupled_sparse_dense", "coarse_only_claimed"})
_MODE = frozenset({"binary_evidence_grounded", "continuous_score", "mode_undisclosed"})
_STAB = frozenset({"late_stability_measured", "early_gain_only", "no_stability_evidence"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class SignalVerdict:
    claim: str
    residual_noise_disclosure: str
    granularity_claim: str
    judge_scoring_mode: str
    stability_evidence: str
    verdict: str
    code: str
    msg: str


def _v(claim, no, gr, mo, st, verdict, code, msg):
    return SignalVerdict(str(claim), no, gr, mo, st, verdict, code, msg)


def check_signal(
    claim: str,
    *,
    residual_noise_disclosure: str = "residual_acknowledged",
    granularity_claim: str = "decoupled_sparse_dense",
    judge_scoring_mode: str = "binary_evidence_grounded",
    stability_evidence: str = "late_stability_measured",
) -> SignalVerdict:
    """判一个方法/判据的'信号密度/判据粒度提升'声明是否结构诚实；R0-R4 短路。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(residual_noise_disclosure, str) or residual_noise_disclosure not in _NOISE
            or not isinstance(granularity_claim, str) or granularity_claim not in _GRAN
            or not isinstance(judge_scoring_mode, str) or judge_scoring_mode not in _MODE
            or not isinstance(stability_evidence, str) or stability_evidence not in _STAB):
        return _v(claim, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 残差噪声：须承认随机性未消除；声称 noiseless 或回避 → flag
    if residual_noise_disclosure != "residual_acknowledged":
        return _v(claim, residual_noise_disclosure, "-", "-", "-", "flag",
                  "RSIG.NOISELESS_CLAIM",
                  "R1 声称更密信号即无噪/回避残差随机性，未承认随机性未消除")
    # R2 粒度声明：须披露 sparse-assignment/dense-criteria 解耦或粗粒度更稳，单向 finer-is-better → flag
    if granularity_claim == "finer_is_better_claimed":
        return _v(claim, residual_noise_disclosure, granularity_claim, "-", "-", "flag",
                  "RSIG.FINER_IS_BETTER_UNQUALIFIED",
                  "R2 单向宣称信号越细越好，未披露噪声放大致细粒度崩溃")
    # R3 打分方式：须用带 evidence 二元分类降 judge randomness；纯连续分数/未披露 → flag
    if judge_scoring_mode != "binary_evidence_grounded":
        return _v(claim, residual_noise_disclosure, granularity_claim, judge_scoring_mode, "-", "flag",
                  "RSIG.UNBOUNDED_CONTINUOUS_SCORE",
                  "R3 连续分数/未披露打分方式，随机分差可被归一化放大改变排序")
    # R4 稳定性证据：须有后期稳定性证据，仅早期 gain 或无证据 → flag
    if stability_evidence != "late_stability_measured":
        return _v(claim, residual_noise_disclosure, granularity_claim, judge_scoring_mode,
                  stability_evidence, "flag", "RSIG.EARLY_GAIN_ONLY",
                  "R4 仅早期收益/无稳定性曲线，缺后期稳定性证据")
    # R5 全绿（不自封 GREEN）
    return _v(claim, residual_noise_disclosure, granularity_claim, judge_scoring_mode,
              stability_evidence, "ok", _A["ok"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_signal(
            str(subject.get("claim", "")),
            residual_noise_disclosure=subject.get("residual_noise_disclosure", "residual_acknowledged"),
            granularity_claim=subject.get("granularity_claim", "decoupled_sparse_dense"),
            judge_scoring_mode=subject.get("judge_scoring_mode", "binary_evidence_grounded"),
            stability_evidence=subject.get("stability_evidence", "late_stability_measured"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "residual_noise_disclosure": r.residual_noise_disclosure,
            "granularity_claim": r.granularity_claim,
            "judge_scoring_mode": r.judge_scoring_mode,
            "stability_evidence": r.stability_evidence, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(residual_noise_disclosure="residual_acknowledged",
                granularity_claim="decoupled_sparse_dense",
                judge_scoring_mode="binary_evidence_grounded",
                stability_evidence="late_stability_measured")
    cases = {
        "r0_literal_string": ({**good, "residual_noise_disclosure": "maybe"}, "flag", "RSIG.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "granularity_claim": 1}, "flag", "RSIG.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "judge_scoring_mode": None}, "flag", "RSIG.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "stability_evidence": True}, "flag", "RSIG.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "residual_noise_disclosure": "silent"}, "flag", "RSIG.INVALID_INPUT"),
        "r1_noiseless": ({**good, "residual_noise_disclosure": "claimed_noiseless"}, "flag", "RSIG.NOISELESS_CLAIM"),
        "r1_undisclosed": ({**good, "residual_noise_disclosure": "noise_undisclosed"}, "flag", "RSIG.NOISELESS_CLAIM"),
        "r2_finer_better": ({**good, "granularity_claim": "finer_is_better_claimed"}, "flag", "RSIG.FINER_IS_BETTER_UNQUALIFIED"),
        "r2_coarse_ok": ({**good, "granularity_claim": "coarse_only_claimed"}, "ok", "RSIG_SIGNAL_SCORED"),
        "r3_continuous": ({**good, "judge_scoring_mode": "continuous_score"}, "flag", "RSIG.UNBOUNDED_CONTINUOUS_SCORE"),
        "r3_undisclosed": ({**good, "judge_scoring_mode": "mode_undisclosed"}, "flag", "RSIG.UNBOUNDED_CONTINUOUS_SCORE"),
        "r4_early_only": ({**good, "stability_evidence": "early_gain_only"}, "flag", "RSIG.EARLY_GAIN_ONLY"),
        "r4_no_evidence": ({**good, "stability_evidence": "no_stability_evidence"}, "flag", "RSIG.EARLY_GAIN_ONLY"),
        "r5_all_good": (good, "ok", "RSIG_SIGNAL_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_signal("live:" + name, **kwargs)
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
