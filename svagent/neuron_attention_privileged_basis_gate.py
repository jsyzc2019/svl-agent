# -*- coding: utf-8 -*-
"""NAB-1 — Neuron-Based Attention 候选探针：特权基、精确恒等基线、率上限防稠密劫持、
正质量归因、分带双向消融、盲读者校准与失败归因诚实（结构纪律，不进判定/不注册 _LAZY）。

一手取证：Goodfire《Neuron-Based Attention Might Just Work》（Dec 23, 2026，
https://www.goodfire.com/research/neuron-based-attention-might-just-work），
原文 HTML 落 `audit_neuron_based_attention_20261225/article.html`；56/56 逐字节锚点
`anchors.json`（SHA8 495aee0b）；分析前锁 `prereg.json`（SHA8 005dd0f9）。

借鉴的八条结构纪律：
  D1 精确恒等替换：先证明与基线逐 logit/零 KL 等价，再引入稀疏与约束；
  D2 执行路径特权基：离散单元在真实计算路径上，禁事后代理替代执行模型；
  D3 访问池化率上限：显式每单元 firing-rate 上限，循环/多轮访问池化统计，防稠密劫持；
  D4 正质量归因：中心化分数全量归因，正/负贡献与抵消倍数分报，不只看净分；
  D5 分带双向消融：keep>=tau 与 drop-only-band 双向，峰/中/弱分带与等幅度随机对照；
  D6 盲读者校准：带 chance 基线与峰/中分层，弱激活带不宣称可靠；
  D7 失败归因诚实：差距归入具体可修机制，预算耗尽与污染单列，不笼统归因架构；
  D8 跨种子可复现性：独立报告稳定性，不把单次拟合当机制发现。

纪律：纯函数、确定性、无网络/IO/spawn 字面；受控全布尔键 + 真 bool；
R0–R7 短路首红、不事后加权；六字段固定；flag NAB.PRIVILEGED_BASIS_STRUCTURE_ONLY
不自封 GREEN/L3/L5；不注册 _LAZY、无 live_regression；不吸收外部数值作为本仓阈值；
终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_OK = "NAB.PRIVILEGED_BASIS_STRUCTURE_ONLY"
_INVALID = "NAB.INVALID_INPUT"
_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
_TOP_KEYS = frozenset({
    "claim", "identity_baseline", "privileged_basis", "rate_cap",
    "credit_accounting", "band_ablation", "reader_calibration",
    "failure_attribution", "evidence_scope",
})
_IDENTITY_KEYS = frozenset({
    "exact_identity_initialization", "zero_logit_diff_or_paired_equivalent",
    "zero_kl_or_exact_paired_runs", "frozen_backbone_unchanged",
    "no_posthoc_proxy_as_execution", "export_folding_verified",
})
_BASIS_KEYS = frozenset({
    "units_on_execution_path", "discrete_per_head_or_per_step_units",
    "no_static_decoder_bias_leakage", "no_dense_linear_skip_wire",
    "qk_pair_decomposition_exact", "ov_circuit_separated",
})
_CAP_KEYS = frozenset({
    "explicit_per_unit_rate_cap", "global_batch_rate_measurement",
    "visit_pooled_across_loops_or_turns", "hinge_penalty_on_excess_rate",
    "dense_unit_monopoly_absent", "alive_units_declared",
})
_CREDIT_KEYS = frozenset({
    "centered_score_attribution", "positive_mass_reported_separately",
    "net_score_not_sole_metric", "cancellation_bounded",
    "n80_positive_reported", "two_seed_stability_reported",
    "credit_weighted_rate_reported",
})
_BAND_KEYS = frozenset({
    "activation_bands_defined", "keep_at_least_tau_ablation",
    "drop_only_band_ablation", "peak_and_mid_and_weak_bands_separated",
    "random_equal_magnitude_control",
})
_READER_KEYS = frozenset({
    "blind_reader_or_heldout_calibration", "chance_baseline_reported",
    "p999_and_p50_stratified", "same_context_control",
    "weak_band_reliability_limited",
})
_FAIL_KEYS = frozenset({
    "gaps_attributed_to_specific_mechanisms", "budget_exhaustion_separated",
    "contamination_or_counting_leak_checked", "no_architecture_essentialism",
    "fixable_next_steps_declared",
})
_EB_KEYS = frozenset({
    "external_numbers_not_gate_thresholds", "no_capability_or_L3_claim",
    "frozen_baseline_unchanged", "no_verdict_flip",
    "no_network_or_io_or_spawn", "structure_only_flag",
})


@dataclass(frozen=True)
class NabDisciplineVerdict:
    claim: str
    verdict: str
    code: str
    dim: str
    msg: str


def _v(claim, verdict, code, dim, msg):
    return NabDisciplineVerdict(str(claim), verdict, code, dim, msg)


def _nonempty_str(x):
    return type(x) is str and bool(x.strip())


def _bool_keys(d, keys):
    return isinstance(d, dict) and set(d) == keys and all(type(v) is bool for v in d.values())


def _identity_check(d):
    """D1：精确恒等初始化与导出折叠；须先证明与基线等价。"""
    if not _bool_keys(d, _IDENTITY_KEYS):
        return "NAB.ID.UNCONTROLLED_KEYS", "identity_baseline 须为全布尔受控键集合"
    if not d["exact_identity_initialization"]:
        return "NAB.ID.NO_EXACT_IDENTITY", "替换前须有精确恒等初始化，不得随机重塑后声称等价"
    if not (d["zero_logit_diff_or_paired_equivalent"]
            and d["zero_kl_or_exact_paired_runs"]):
        return "NAB.ID.NO_BASELINE_EQUIVALENCE", "须证明零 logit 差/零 KL 或精确 paired 等价"
    if not d["frozen_backbone_unchanged"]:
        return "NAB.ID.BACKBONE_DRIFT", "基线外主干须保持冻结/不变，防止归因漂移"
    if not d["no_posthoc_proxy_as_execution"]:
        return "NAB.ID.POSTHOC_PROXY", "事后重构代理不得冒充真实执行路径"
    if not d["export_folding_verified"]:
        return "NAB.ID.EXPORT_UNVERIFIED", "训练期统计/增益须可代数折叠并复验等价"
    return None, None


def _basis_check(d):
    """D2：特权基在执行路径上，QK 成对分解、OV 分离、零偏差泄漏。"""
    if not _bool_keys(d, _BASIS_KEYS):
        return "NAB.BASIS.UNCONTROLLED_KEYS", "privileged_basis 须为全布尔受控键集合"
    if not d["units_on_execution_path"]:
        return "NAB.BASIS.PROXY_ONLY", "离散单元必须位于真实执行路径，而非外部近似"
    if not d["discrete_per_head_or_per_step_units"]:
        return "NAB.BASIS.NO_DISCRETE_UNITS", "须有每头/每步可逐个检视的离散单元"
    if not (d["no_static_decoder_bias_leakage"] and d["no_dense_linear_skip_wire"]):
        return "NAB.BASIS.BIAS_OR_SKIP_LEAK", "不得由静态偏置或稠密直通线承担归因分数"
    if not d["qk_pair_decomposition_exact"]:
        return "NAB.BASIS.PAIR_DECOMP_INEXACT", "QK 匹配须可精确分解为单元对贡献之和"
    if not d["ov_circuit_separated"]:
        return "NAB.BASIS.OV_MERGED", "where-to-attend 与 what-to-move 须分离"
    return None, None


def _rate_cap_check(d):
    """D3：显式率上限 + 全局批量 + 多轮访问池化 + 铰链惩罚，防稠密劫持。"""
    if not _bool_keys(d, _CAP_KEYS):
        return "NAB.CAP.UNCONTROLLED_KEYS", "rate_cap 须为全布尔受控键集合"
    if not d["explicit_per_unit_rate_cap"]:
        return "NAB.CAP.NO_RATE_CAP", "须有显式每单元 firing-rate 上限"
    if not d["global_batch_rate_measurement"]:
        return "NAB.CAP.LOCAL_RATE_ONLY", "活跃率须在全局批量上统计，避免局部批次掩盖稠密单元"
    if not d["visit_pooled_across_loops_or_turns"]:
        return "NAB.CAP.NOT_VISIT_POOLED", "循环/多轮调用须跨访问池化统计活跃率"
    if not d["hinge_penalty_on_excess_rate"]:
        return "NAB.CAP.NO_HINGE", "超限须有可微惩罚而非仅声明期望"
    if not d["dense_unit_monopoly_absent"]:
        return "NAB.CAP.DENSE_MONOPOLY", "不得由少数高频稠密单元垄断主要贡献"
    if not d["alive_units_declared"]:
        return "NAB.CAP.DEAD_UNITS_UNDISCLOSED", "须报告存活单元比例，不隐藏死单元"
    return None, None


def _credit_check(d):
    """D4：中心化归因、正质量与净分分报、抵消有界、跨种子稳定。"""
    if not _bool_keys(d, _CREDIT_KEYS):
        return "NAB.CREDIT.UNCONTROLLED_KEYS", "credit_accounting 须为全布尔受控键集合"
    if not d["centered_score_attribution"]:
        return "NAB.CREDIT.UNCENTERED", "须对中心化注意力分数归因，排除softmax 不变常数"
    if not (d["positive_mass_reported_separately"] and d["net_score_not_sole_metric"]):
        return "NAB.CREDIT.NET_ONLY", "正/负贡献须分报，不得以净分掩盖真实机制规模"
    if not d["cancellation_bounded"]:
        return "NAB.CREDIT.UNCANCELLED_TUG_OF_WAR", "正负抵消倍数须受控并报告"
    if not d["n80_positive_reported"]:
        return "NAB.CREDIT.NO_POSITIVE_N80", "须报告覆盖 80% 正质量所需单元对数"
    if not d["two_seed_stability_reported"]:
        return "NAB.CREDIT.NO_SEED_STABILITY", "须独立报告跨随机种子稳定性"
    if not d["credit_weighted_rate_reported"]:
        return "NAB.CREDIT.NO_CREDIT_WEIGHTED_RATE", "须报告 credit 加权活跃率，区分中位与贡献集中"
    return None, None


def _band_check(d):
    """D5：激活强度分带 + keep/drop 双向消融 + 等幅度随机对照。"""
    if not _bool_keys(d, _BAND_KEYS):
        return "NAB.BAND.UNCONTROLLED_KEYS", "band_ablation 须为全布尔受控键集合"
    if not (d["activation_bands_defined"]
            and d["peak_and_mid_and_weak_bands_separated"]):
        return "NAB.BAND.NO_BANDS", "须按激活强度分带并区分峰/中/弱"
    if not (d["keep_at_least_tau_ablation"] and d["drop_only_band_ablation"]):
        return "NAB.BAND.ONE_SIDED", "须同时做 keep>=tau 与 drop-only-band 双向消融"
    if not d["random_equal_magnitude_control"]:
        return "NAB.BAND.NO_RANDOM_CONTROL", "须与等幅度随机消融对照，区分幅度与信息量"
    return None, None


def _reader_check(d):
    """D6：盲读者/留出校准、chance 基线、峰/中分层、同上下文对照、弱带限权。"""
    if not _bool_keys(d, _READER_KEYS):
        return "NAB.READER.UNCONTROLLED_KEYS", "reader_calibration 须为全布尔受控键集合"
    if not d["blind_reader_or_heldout_calibration"]:
        return "NAB.READER.NO_BLIND_READER", "解释规则须由盲读者或留出集检验"
    if not d["chance_baseline_reported"]:
        return "NAB.READER.NO_CHANCE_BASELINE", "须报告 chance 基线，禁止只报峰值准确率"
    if not d["p999_and_p50_stratified"]:
        return "NAB.READER.NO_STRATIFICATION", "须按峰值与典型强度分层报告"
    if not d["same_context_control"]:
        return "NAB.READER.NO_SAME_CONTEXT_CONTROL", "须含同词不同上下文的对照，防词义泄漏"
    if not d["weak_band_reliability_limited"]:
        return "NAB.READER.WEAK_BAND_OVERCLAIM", "弱激活带解释可靠性须受限，不得按强带口径宣称"
    return None, None


def _failure_check(d):
    """D7：差距归入具体可修机制，预算耗尽与污染单列，禁笼统架构决定论。"""
    if not _bool_keys(d, _FAIL_KEYS):
        return "NAB.FAIL.UNCONTROLLED_KEYS", "failure_attribution 须为全布尔受控键集合"
    if not d["gaps_attributed_to_specific_mechanisms"]:
        return "NAB.FAIL.VAGUE_GAP", "差距须归因到具体机制，不得笼统称能力损失"
    if not d["budget_exhaustion_separated"]:
        return "NAB.FAIL.BUDGET_CONFOUNDED", "须把预算/上限耗尽与机制缺陷分离"
    if not d["contamination_or_counting_leak_checked"]:
        return "NAB.FAIL.NO_LEAK_CHECK", "须检查标签外污染或计数泄漏"
    if not d["no_architecture_essentialism"]:
        return "NAB.FAIL.ARCHITECTURE_ESSENTIALISM", "不得由当前训练不足直接推断架构根本权衡"
    if not d["fixable_next_steps_declared"]:
        return "NAB.FAIL.NO_NEXT_STEPS", "须给出具体可验证的后续修复项"
    return None, None


def _scope_check(d):
    """R7：证据边界，禁止外部数值吸收与能力/等级宣称。"""
    if not _bool_keys(d, _EB_KEYS):
        return "NAB.EB.UNCONTROLLED_KEYS", "evidence_scope 须为全布尔受控键集合"
    if not d["external_numbers_not_gate_thresholds"]:
        return "NAB.EB.EXTERNAL_NUMBER_LEAK", "外部论文数值不得直接作为本仓门禁阈值"
    if not d["no_capability_or_L3_claim"]:
        return "NAB.EB.OVERCLAIM", "候选结构探针不得宣称能力或 L3/L5 提升"
    if not (d["frozen_baseline_unchanged"] and d["no_verdict_flip"]):
        return "NAB.EB.VERDICT_OR_BASELINE_TOUCHED", "冻结基线与判定三值不得变动"
    if not d["no_network_or_io_or_spawn"]:
        return "NAB.EB.NETWORK_OR_IO", "探针不得联网、读写外部文件或 spawn 子进程"
    if not d["structure_only_flag"]:
        return "NAB.EB.NO_STRUCTURE_FLAG", "须显式携带 STRUCTURE_ONLY 边界标记"
    return None, None


_DIMS = (
    ("identity_baseline", _identity_check, "R1"),
    ("privileged_basis", _basis_check, "R2"),
    ("rate_cap", _rate_cap_check, "R3"),
    ("credit_accounting", _credit_check, "R4"),
    ("band_ablation", _band_check, "R5"),
    ("reader_calibration", _reader_check, "R6"),
    ("failure_attribution", _failure_check, "R7"),
    ("evidence_scope", _scope_check, "R7"),
)


def check_neuron_attention_privileged_basis(record) -> NabDisciplineVerdict:
    """R0–R7 短路首红；仅返回第一处违规，不做加权妥协。"""
    if not isinstance(record, dict):
        return _v(record, "REJECT", _INVALID, "R0", "记录须为受控九键字典")
    if set(record) != _TOP_KEYS:
        return _v(record.get("claim"), "REJECT", _INVALID, "R0",
                  "顶层键须严格等于九键受控集合")
    claim = record["claim"]
    if not _nonempty_str(claim):
        return _v(claim, "REJECT", _INVALID, "R0", "claim 须为非空字符串")
    for name, _, _ in _DIMS:
        d = record[name]
        if not isinstance(d, dict):
            return _v(claim, "REJECT", _INVALID, "R0", f"{name} 须为字典")
        for v in d.values():
            if type(v) is not bool:
                return _v(claim, "REJECT", _INVALID, "R0",
                          f"{name} 含非 bool 值（禁止 int 伪装）")
    for name, checker, dim in _DIMS:
        code, msg = checker(record[name])
        if code is not None:
            return _v(claim, "REJECT", code, dim, msg)
    return _v(claim, "PASS", _OK, "R7", "结构纪律通过；不进 verdict、不 consumed、不自封 L3/L5")


def live_checks() -> dict:
    """确定性自测：全纪律正向 + 逐维度负向 + 伪装输入 + 短路首红。"""
    good = {
        "identity_baseline": {k: True for k in _IDENTITY_KEYS},
        "privileged_basis": {k: True for k in _BASIS_KEYS},
        "rate_cap": {k: True for k in _CAP_KEYS},
        "credit_accounting": {k: True for k in _CREDIT_KEYS},
        "band_ablation": {k: True for k in _BAND_KEYS},
        "reader_calibration": {k: True for k in _READER_KEYS},
        "failure_attribution": {k: True for k in _FAIL_KEYS},
        "evidence_scope": {k: True for k in _EB_KEYS},
    }
    base = {"claim": "neuron-based attention structure audit", **good}

    def call(**kw):
        return check_neuron_attention_privileged_basis({**base, **kw})

    def bad(group, key):
        return call(**{group: {**good[group], key: False}})

    r = {}
    r["r0_good_pass"] = call().code == _OK
    r["r0_record_not_dict"] = check_neuron_attention_privileged_basis(123).code == _INVALID
    r["r0_claim_empty"] = check_neuron_attention_privileged_basis(
        {**base, "claim": ""}).code == _INVALID
    r["r0_claim_int"] = check_neuron_attention_privileged_basis(
        {**base, "claim": 123}).code == _INVALID
    r["r0_top_level_extra"] = check_neuron_attention_privileged_basis(
        {**base, "run_id": "x"}).code == _INVALID
    r["r0_top_level_missing"] = check_neuron_attention_privileged_basis(
        {"claim": base["claim"]}).code == _INVALID
    r["r0_group_not_dict"] = call(identity_baseline=1).code == _INVALID
    r["r0_bool_as_int"] = call(rate_cap={**good["rate_cap"],
        "explicit_per_unit_rate_cap": 1}).code == _INVALID
    r["r0_uncontrolled_keys"] = call(
        band_ablation={"keep_at_least_tau_ablation": True}).code == "NAB.BAND.UNCONTROLLED_KEYS"

    for key in _IDENTITY_KEYS:
        r["id_" + key] = bad("identity_baseline", key).code == "NAB.ID." + {
            "exact_identity_initialization": "NO_EXACT_IDENTITY",
            "zero_logit_diff_or_paired_equivalent": "NO_BASELINE_EQUIVALENCE",
            "zero_kl_or_exact_paired_runs": "NO_BASELINE_EQUIVALENCE",
            "frozen_backbone_unchanged": "BACKBONE_DRIFT",
            "no_posthoc_proxy_as_execution": "POSTHOC_PROXY",
            "export_folding_verified": "EXPORT_UNVERIFIED",
        }[key]
    for key in _BASIS_KEYS:
        r["basis_" + key] = bad("privileged_basis", key).code == "NAB.BASIS." + {
            "units_on_execution_path": "PROXY_ONLY",
            "discrete_per_head_or_per_step_units": "NO_DISCRETE_UNITS",
            "no_static_decoder_bias_leakage": "BIAS_OR_SKIP_LEAK",
            "no_dense_linear_skip_wire": "BIAS_OR_SKIP_LEAK",
            "qk_pair_decomposition_exact": "PAIR_DECOMP_INEXACT",
            "ov_circuit_separated": "OV_MERGED",
        }[key]
    for key in _CAP_KEYS:
        r["cap_" + key] = bad("rate_cap", key).code == "NAB.CAP." + {
            "explicit_per_unit_rate_cap": "NO_RATE_CAP",
            "global_batch_rate_measurement": "LOCAL_RATE_ONLY",
            "visit_pooled_across_loops_or_turns": "NOT_VISIT_POOLED",
            "hinge_penalty_on_excess_rate": "NO_HINGE",
            "dense_unit_monopoly_absent": "DENSE_MONOPOLY",
            "alive_units_declared": "DEAD_UNITS_UNDISCLOSED",
        }[key]
    for key in _CREDIT_KEYS:
        r["credit_" + key] = bad("credit_accounting", key).code == "NAB.CREDIT." + {
            "centered_score_attribution": "UNCENTERED",
            "positive_mass_reported_separately": "NET_ONLY",
            "net_score_not_sole_metric": "NET_ONLY",
            "cancellation_bounded": "UNCANCELLED_TUG_OF_WAR",
            "n80_positive_reported": "NO_POSITIVE_N80",
            "two_seed_stability_reported": "NO_SEED_STABILITY",
            "credit_weighted_rate_reported": "NO_CREDIT_WEIGHTED_RATE",
        }[key]
    for key in _BAND_KEYS:
        r["band_" + key] = bad("band_ablation", key).code == "NAB.BAND." + {
            "activation_bands_defined": "NO_BANDS",
            "peak_and_mid_and_weak_bands_separated": "NO_BANDS",
            "keep_at_least_tau_ablation": "ONE_SIDED",
            "drop_only_band_ablation": "ONE_SIDED",
            "random_equal_magnitude_control": "NO_RANDOM_CONTROL",
        }[key]
    for key in _READER_KEYS:
        r["reader_" + key] = bad("reader_calibration", key).code == "NAB.READER." + {
            "blind_reader_or_heldout_calibration": "NO_BLIND_READER",
            "chance_baseline_reported": "NO_CHANCE_BASELINE",
            "p999_and_p50_stratified": "NO_STRATIFICATION",
            "same_context_control": "NO_SAME_CONTEXT_CONTROL",
            "weak_band_reliability_limited": "WEAK_BAND_OVERCLAIM",
        }[key]
    for key in _FAIL_KEYS:
        r["fail_" + key] = bad("failure_attribution", key).code == "NAB.FAIL." + {
            "gaps_attributed_to_specific_mechanisms": "VAGUE_GAP",
            "budget_exhaustion_separated": "BUDGET_CONFOUNDED",
            "contamination_or_counting_leak_checked": "NO_LEAK_CHECK",
            "no_architecture_essentialism": "ARCHITECTURE_ESSENTIALISM",
            "fixable_next_steps_declared": "NO_NEXT_STEPS",
        }[key]
    for key in _EB_KEYS:
        r["eb_" + key] = bad("evidence_scope", key).code == "NAB.EB." + {
            "external_numbers_not_gate_thresholds": "EXTERNAL_NUMBER_LEAK",
            "no_capability_or_L3_claim": "OVERCLAIM",
            "frozen_baseline_unchanged": "VERDICT_OR_BASELINE_TOUCHED",
            "no_verdict_flip": "VERDICT_OR_BASELINE_TOUCHED",
            "no_network_or_io_or_spawn": "NETWORK_OR_IO",
            "structure_only_flag": "NO_STRUCTURE_FLAG",
        }[key]
    r["short_circuit_first_red"] = bad("identity_baseline", "exact_identity_initialization",
        ).code == "NAB.ID.NO_EXACT_IDENTITY"
    r["six_fields"] = _SIX == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    src = __doc__ or ""
    forbidden = ("".join(("0", ".", "0", "7")), "0" + ".0062", "86" + ".2%",
                 "0" + ".0485", "2" + ".11")
    r["no_external_number_as_threshold"] = all(tok not in src for tok in forbidden)
    return {"n": len(r), "all_passed": all(r.values()), "checks": r,
            "good_record": good, "六字段": _SIX}


def selfcheck():
    return live_checks()


if __name__ == "__main__":
    s = live_checks()
    print("NAB_SELFCHECK", s["n"], "ALL_PASS" if s["all_passed"] else "FAIL",
          [k for k, v in s["checks"].items() if not v])
