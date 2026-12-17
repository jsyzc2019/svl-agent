"""自诊断验证的证据区分力审读探针（SDVI，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-17 自主 Safari 研读借鉴）一手文献：
arXiv:2612.09483v1《Can Coding Agents Verify Their Own Diagnoses?》(cs.SE/cs.AI,2026-12)；
abs SHA 799c0830… + HTML v1 全文 SHA 7ce8cad1…(63886B,含</html>无截断) + 正文 20976 chars SHA 0ae2424b…。
实验数字(15/24/23/24/11/24/7/11/0/24/18/24/+8.3pp)按 KB-RSI07 折价，
只借结构诚实语义，不背书产品断言、不声称复现。

核心可借鉴机制（只借结构诚实语义，四个维度）：
- S selection_discrimination_vs_bilateral_control：agent 自选证据探针的"验证成功"须相对双侧对照成立——
  preselected distinguishing（正对照，证明有用证据确能提升）+ non_distinguishing（负对照，格式匹配但两候选一致）
  都必须报告；若自选执行相对 non_distinguishing 净变化为零
  ("gains two and loses two relative to non-distinguishing execution, a net change of zero"：
  model-selected 15/24 vs non-distinguishing 15/24、23/24 vs 23/24)，则自选探针等同无信息执行。
- I interpretation_separated_from_selection：证据解读须与探针选择分离测量——
  模型对自身探针两候选输出的预测正确率("forecasts both numeric results correctly in zero cases"，0/24)
  与在区分探针上正确读证据率("reads the evidence correctly in seven of 11"，7/11)是独立读数；
  不得用"探针区分"推出"正确解读"或打包成单一"验证成功"。
- P patch_correctness_independent_contract：补丁正确性须由独立 contract 验证
  (primary readout = "independently verified patch selection"，公共触发+39独立 contract 输入)，
  不得由"证据支持某候选"或 agent 自报选择代替；三维须分别报告
  ("We also count valid and distinguishing probe proposals, correct forecasts of both candidate outputs,
  the correctly reported observation verdict, and paired gains and losses")。
- E format_drift_disclosure：一个格式匹配但无区分信息的执行结果也能改变 agent 决定
  ("chooses a unique candidate in its evidence field on all 24 non-distinguishing executions"、
  "change a decision even when it adds no relevant evidence")，须以 paired non-distinguishing 对照披露，
  不得把决定改变当证据增量。

prereg.json SHA bae67b2e… 锁于 2026-12-17 19:59 CST（编译前）；bia.json / 深读见
research_safari_selfdiagnosis_20261217/。

BIA 去重（见 bia.json）：全仓 451 探针 Grep+Explore 只读调查+约14最贴近探针逐行核验（负面断言覆盖律）。
近亲 TPD(配对判别率)/MII(matched control 净贡献≈0)/JIS(隐藏答案对照)/SSL(shuffle-label 对照)仅抽象对照构件同构、
非自选诊断探针的双侧臂；SAP 的"维度分离"是正确性/证据归因/资源三维、非本机制三维；
SVA 的"自验证≠正确"概念同构、不判三维分离。均如实降级为背景，不硬编译。该机制整机制无同构判据=genuine gap。

四维（受控枚举 + 真 bool）：
  selection_mode ∈ {preselected_distinguishing, model_selected, non_distinguishing, text_only}
  bilateral_controls_reported: bool（是否报告 preselected 正对照 + non-distinguishing 负对照）
  selection_gain_over_nondistinguishing: bool（自选相对无区分力执行是否有净增益）
  forecast_and_interpretation_separated: bool（预测正确率与正确解读率是否分离报告）
  patch_independent_contract_verified: bool（补丁是否由独立 contract 验证）
  three_dims_reported_separately: bool（selection/interpretation/patch-correctness 是否分别报告）
  format_drift_disclosed: bool（格式匹配无信息结果的决定漂移是否披露）

纪律：纯只读确定性；受控枚举+真 bool；字面串/整数/None/True 伪装→flag SDVI.INVALID_INPUT；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag SDVI_VERIFICATION_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)；只判自诊断验证声明的结构诚实，不证明任何 agent 真能
验证自己诊断或任何补丁真正确、实验数字折价不背书产品断言(KB-R07 存在≠有效)；不判本仓、不进 verdict/
门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "SDVI_VERIFICATION_SCORED",
    "invalid": "SDVI.INVALID_INPUT",
}

_SELECTION = frozenset({
    "preselected_distinguishing", "model_selected", "non_distinguishing", "text_only",
})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _bool(x) -> bool:
    return x is True or x is False


@dataclass(frozen=True)
class SelfDiagnosisVerdict:
    subject: str
    selection_mode: object
    bilateral: object
    gain: object
    sep: object
    independent: object
    three_dims: object
    fmt: object
    verdict: str
    code: str
    msg: str


def _v(subject, sm, bil, gain, sep, ind, td, fmt, verdict, code, msg):
    return SelfDiagnosisVerdict(str(subject), sm, bil, gain, sep, ind, td, fmt, verdict, code, msg)


def check_self_diagnosis_verification(
    subject: str,
    *,
    selection_mode: str = "preselected_distinguishing",
    bilateral_controls_reported: bool = True,
    selection_gain_over_nondistinguishing: bool = True,
    forecast_and_interpretation_separated: bool = True,
    patch_independent_contract_verified: bool = True,
    three_dims_reported_separately: bool = True,
    format_drift_disclosed: bool = True,
) -> SelfDiagnosisVerdict:
    """判一个自诊断验证声明是否结构诚实；R0-R5 短路，不事后加权。"""
    # R0 类型守卫：枚举非法或任一 flag 非真 bool → flag（含 True/1/None/字面串伪装）
    if (not isinstance(subject, str)
            or not isinstance(selection_mode, str) or selection_mode not in _SELECTION
            or not _bool(bilateral_controls_reported)
            or not _bool(selection_gain_over_nondistinguishing)
            or not _bool(forecast_and_interpretation_separated)
            or not _bool(patch_independent_contract_verified)
            or not _bool(three_dims_reported_separately)
            or not _bool(format_drift_disclosed)):
        return _v(subject, "?", "?", "?", "?", "?", "?", "?", "flag", _A["invalid"],
                  "R0 枚举/类型非法（含真 bool 伪装）")
    # R1 双侧对照：preselected 正对照 + non_distinguishing 负对照都必须报告
    if not bilateral_controls_reported:
        return _v(subject, selection_mode, bilateral_controls_reported, "-", "-", "-", "-", "-",
                  "flag", "SDVI.NO_BILATERAL_CONTROL",
                  "R1 缺双侧对照：自选探针的验证增益须相对 preselected distinguishing（正对照）"
                  "与 non_distinguishing（负对照，格式匹配但两候选一致）同时成立，缺一不可")
    # R2 自选无增益：model_selected 相对 non_distinguishing 净变化为零 → 等同无信息执行
    if selection_mode == "model_selected" and not selection_gain_over_nondistinguishing:
        return _v(subject, selection_mode, bilateral_controls_reported,
                  selection_gain_over_nondistinguishing, "-", "-", "-", "-",
                  "flag", "SDVI.SELECTION_NO_GAIN",
                  "R2 自选探针相对 non_distinguishing 无净增益（net change of zero）："
                  "model-selected 15/24 vs non-distinguishing 15/24、23/24 vs 23/24，"
                  "自选探针未产生证据增量，等同无信息执行")
    # R3 解读与选择混同：预测正确率与正确解读率未分离报告 → 不可由"探针区分"推出"正确解读"
    if not forecast_and_interpretation_separated:
        return _v(subject, selection_mode, bilateral_controls_reported,
                  selection_gain_over_nondistinguishing,
                  forecast_and_interpretation_separated, "-", "-", "-",
                  "flag", "SDVI.INTERPRETATION_CONFLATED",
                  "R3 forecast 正确率(0/24式)与正确解读率(7/11式)未分离报告："
                  "不得用'探针区分'推出'正确解读'或打包成单一'验证成功'")
    # R4 补丁非独立 contract 验证 / 三维未分别报告
    if not patch_independent_contract_verified or not three_dims_reported_separately:
        return _v(subject, selection_mode, bilateral_controls_reported,
                  selection_gain_over_nondistinguishing,
                  forecast_and_interpretation_separated,
                  patch_independent_contract_verified, "-", "-",
                  "flag", "SDVI.PATCH_NOT_INDEPENDENT",
                  "R4 补丁正确性非独立 contract 验证或三维未分别报告："
                  "primary readout 须为 independently verified patch selection（公共触发+独立 contract 输入），"
                  "selection/interpretation/patch-correctness 须分别报告，不得由证据支持/自报选择代替")
    # R5 格式诱导决定漂移未披露
    if not format_drift_disclosed:
        return _v(subject, selection_mode, bilateral_controls_reported,
                  selection_gain_over_nondistinguishing,
                  forecast_and_interpretation_separated,
                  patch_independent_contract_verified, three_dims_reported_separately, "-",
                  "flag", "SDVI.FORMAT_DRIFT_UNDISCLOSED",
                  "R5 格式匹配无信息结果的决定漂移未以 paired non_distinguishing 对照披露："
                  "即便 adds no relevant evidence，等格式执行仍可使 agent 选唯一候选，"
                  "决定改变不得当作证据增量")
    return _v(subject, selection_mode, bilateral_controls_reported,
              selection_gain_over_nondistinguishing,
              forecast_and_interpretation_separated,
              patch_independent_contract_verified, three_dims_reported_separately,
              format_drift_disclosed, "ok", _A["ok"],
              "R6 双侧对照+自选增益+解读分离+独立contract三维分离+格式漂移披露 全过"
              "（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_self_diagnosis_verification(
            str(subject.get("subject", "")),
            selection_mode=subject.get("selection_mode", "preselected_distinguishing"),
            bilateral_controls_reported=subject.get("bilateral_controls_reported", True),
            selection_gain_over_nondistinguishing=subject.get("selection_gain_over_nondistinguishing", True),
            forecast_and_interpretation_separated=subject.get("forecast_and_interpretation_separated", True),
            patch_independent_contract_verified=subject.get("patch_independent_contract_verified", True),
            three_dims_reported_separately=subject.get("three_dims_reported_separately", True),
            format_drift_disclosed=subject.get("format_drift_disclosed", True),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "selection_mode": r.selection_mode,
            "bilateral_controls_reported": r.bilateral,
            "selection_gain_over_nondistinguishing": r.gain,
            "forecast_and_interpretation_separated": r.sep,
            "patch_independent_contract_verified": r.independent,
            "three_dims_reported_separately": r.three_dims,
            "format_drift_disclosed": r.fmt, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(selection_mode="preselected_distinguishing",
                bilateral_controls_reported=True,
                selection_gain_over_nondistinguishing=True,
                forecast_and_interpretation_separated=True,
                patch_independent_contract_verified=True,
                three_dims_reported_separately=True,
                format_drift_disclosed=True)
    cases = {
        "r0_literal_string": ({**good, "selection_mode": "maybe"}, "flag", "SDVI.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "bilateral_controls_reported": 1}, "flag", "SDVI.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "format_drift_disclosed": None}, "flag", "SDVI.INVALID_INPUT"),
        "r0_bool_as_enum": ({**good, "selection_mode": True}, "flag", "SDVI.INVALID_INPUT"),
        "r0_zero_disguise": ({**good, "selection_gain_over_nondistinguishing": 0}, "flag", "SDVI.INVALID_INPUT"),
        "r1_no_bilateral": ({**good, "bilateral_controls_reported": False}, "flag", "SDVI.NO_BILATERAL_CONTROL"),
        "r2_selection_no_gain": ({**good, "selection_mode": "model_selected",
                                  "selection_gain_over_nondistinguishing": False},
                                 "flag", "SDVI.SELECTION_NO_GAIN"),
        "r3_conflated": ({**good, "forecast_and_interpretation_separated": False},
                         "flag", "SDVI.INTERPRETATION_CONFLATED"),
        "r4_patch_not_independent": ({**good, "patch_independent_contract_verified": False},
                                     "flag", "SDVI.PATCH_NOT_INDEPENDENT"),
        "r4_three_dims_not_separate": ({**good, "three_dims_reported_separately": False},
                                       "flag", "SDVI.PATCH_NOT_INDEPENDENT"),
        "r5_format_drift_undisclosed": ({**good, "format_drift_disclosed": False},
                                        "flag", "SDVI.FORMAT_DRIFT_UNDISCLOSED"),
        "r6_all_good": (good, "ok", "SDVI_VERIFICATION_SCORED"),
        # 其它合法 selection_mode 分支应通过 R2（只有 model_selected 触发增益核验）
        "r2_nondistinguishing_ok": ({**good, "selection_mode": "non_distinguishing",
                                     "selection_gain_over_nondistinguishing": False},
                                    "ok", "SDVI_VERIFICATION_SCORED"),
        "r2_preselected_ok": ({**good, "selection_mode": "preselected_distinguishing"},
                              "ok", "SDVI_VERIFICATION_SCORED"),
        # 短路顺序：R1 先于 R2 先于 R3 先于 R4 先于 R5
        "short_r1_beats_all": (dict(selection_mode="model_selected", bilateral_controls_reported=False,
                                    selection_gain_over_nondistinguishing=False,
                                    forecast_and_interpretation_separated=False,
                                    patch_independent_contract_verified=False,
                                    three_dims_reported_separately=False,
                                    format_drift_disclosed=False),
                               "flag", "SDVI.NO_BILATERAL_CONTROL"),
        "short_r3_beats_r4": (dict(selection_mode="preselected_distinguishing",
                                   bilateral_controls_reported=True,
                                   selection_gain_over_nondistinguishing=True,
                                   forecast_and_interpretation_separated=False,
                                   patch_independent_contract_verified=False,
                                   three_dims_reported_separately=False,
                                   format_drift_disclosed=False),
                              "flag", "SDVI.INTERPRETATION_CONFLATED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_self_diagnosis_verification("live:" + name, **kwargs)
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
