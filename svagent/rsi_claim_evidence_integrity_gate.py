"""RSI 声称-证据完整性审读探针（RSIC，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 自主 Safari 研读借鉴）两篇一手文献：
- P1 arXiv:2610.27610v1《Auditing the Product, Not the Recursion》(Chen/Zhu/Zheng)，abs
  44125B/SHA 28f7c374… + HTML 全文 874154B/SHA d77885ad…；
- P2 arXiv:2612.21080v1《Onus: Guilty Until Proven Better》(Radwan et al.)，abs
  43304B/SHA f6bc4cd6… + HTML 全文 679300B/SHA 94bf8681…。
两篇均含 </html> 结尾无截断；实验数字(self-reported)按 KB-RSI07 折价，只借结构诚实语义，
不背书产品断言、不声称复现。

关键自咬：P1 的 claim-indexed 主体四维(product/process 分离、循环可重复、improver gain
隔离、未选择任务评估)早在 §91 已编译为 rsi_claim_audit_honesty.py，本探针不重复；只取其
未被编译的 Prop1/Prop2/Prop3 三条负向识别判据 + P2 Onus 保留门合取。

核心可借鉴机制（只借结构诚实语义）：
- D1 null_loop_calibration：P1 §4 Prop1 Null-loop benchmark——若所有候选 u(c)=u(s0) 无真实
  改进，纯开发噪声 + "dev 分数超过 incumbent 即接受"规则在 N=25 预期接受约 2.9 个、
  报告开发增益非负；须用 null control / 噪声感知 promotion + matched-budget comparator 校准，
  否则把选择偏差虚假增益当真实进步。P2 实测 naive keep-best 接受纯噪声 30%(单候选)/58%(8中最佳)，
  Onus 0.07%/0.81%。
- D2 negative_identification：P1 §4 Prop2 Coupled audits——审计残差与系统状态耦合时审计增益
  系统性高估真实增益，须 audit grader 与 development judge 独立并报告关系/一致性；Prop3
  Diagonal non-identification——improver 是 solver 状态确定函数 I_t=φ(S_t) 时，run 再多也无法
  识别其贡献(同 observables 的不同 kernel)，须 swap test(同起点同预算 early/late improver + successor 审计)。
- D3 retention_gate_conjunction：P2——不可验证 reward(judge jury)只提议、永不决定保留(有罪直到
  证明更好)；保留须合取 test fail→pass + CI green + 多厂商 review 批准 + 预注册 paired
  evaluation(bootstrap 界+置换检验，在从 finding staged 且当前包必失败的 fail-first cases 上显著)
  + matched negative controls 全过；六要素(cases/阴性对照/重复数/主指标/接受标准/成本上限)须在
  配对运行前预注册固定。D4 提议裁决分离(proposer≠sole evaluator)已在 aei_verification 覆盖，
  作为本维 proposer 前置项复用不重造；Property(i) 是程序分离非正确性保证。

一手 sources.json / prereg.json(b27dd18b46ce3daa…) / gate_prereg.json(483ab726affe0a79…)
/ anchors_final.json 19/19 / bia.json。

BIA 去重（见 research_safari_rsi_claims_20261216/bia.json）：
- D1 全仓 Grep 无 null-loop/空循环/选择偏差校准；winners_curse(选择集复用虚高)、
  drift_attribution.A9(静态高估)、rsi_claim_audit.selection_unused_gap(未选择任务评估)均不同构；
- D2 evaluator_independence 判 judge 独立性/确定性门不可覆盖，不判审计残差耦合致高估；
  improver_gain_controlled.shared_start_artifacts 判 swap test 正向对照，不判对角不可识别定理；
- D3 aei_verification.check_proposal_approval_separated 已判提议裁决分离(此子维度 fully covered
  降级复用)、paired_release_gate 判 paired 双向门+阈值 prereg，不判 bootstrap/置换/阴性对照/fail-first 合取；
- D4(提议裁决分离)、D5(无 held-out 声明)fully_covered 如实降级不重造。
- 全仓 448 探针关键词 Grep + 两路 Explore 只读调查 + 最贴近探针逐行核验（负面断言覆盖律）。

三维（受控枚举）：
  null_loop_calibration ∈ {null_controlled, uncalibrated_accept, no_budget_comparator, noise_as_gain}
  negative_identification ∈ {swap_test_isolated, coupled_audit_overstates, diagonal_nonidentifiable}
  retention_gate_conjunction ∈ {full_conjunction, judge_decides, no_negative_control, no_prereg, no_fail_first}

纪律：纯只读确定性；受控枚举+真 bool；字面串/整数/None/True 伪装→flag R0(RSIC.INVALID_INPUT)；
R0-R3 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag RSIC_CLAIM_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)；只判 RSI 声称-证据的结构诚实，不证明改进
真实有效、不背书产品断言(self-reported 折价，KB-R07 存在≠有效)；不判本仓、不进 verdict/门禁、
不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RSIC_CLAIM_SCORED",
    "invalid": "RSIC.INVALID_INPUT",
}

_NULL = frozenset({"null_controlled", "uncalibrated_accept", "no_budget_comparator", "noise_as_gain"})
_NEG = frozenset({"swap_test_isolated", "coupled_audit_overstates", "diagonal_nonidentifiable"})
_RET = frozenset({"full_conjunction", "judge_decides", "no_negative_control", "no_prereg", "no_fail_first"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class ClaimVerdict:
    claim: str
    null_loop_calibration: str
    negative_identification: str
    retention_gate_conjunction: str
    verdict: str
    code: str
    msg: str


def _v(claim, nl, ni, rg, verdict, code, msg):
    return ClaimVerdict(str(claim), nl, ni, rg, verdict, code, msg)


def check_rsi_claim_evidence(
    claim: str,
    *,
    null_loop_calibration: str = "null_controlled",
    negative_identification: str = "swap_test_isolated",
    retention_gate_conjunction: str = "full_conjunction",
) -> ClaimVerdict:
    """判一个 RSI 声称-证据是否结构诚实；R0-R3 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(null_loop_calibration, str) or null_loop_calibration not in _NULL
            or not isinstance(negative_identification, str) or negative_identification not in _NEG
            or not isinstance(retention_gate_conjunction, str) or retention_gate_conjunction not in _RET):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 null-loop 校准：须 null control/噪声感知 promotion + matched-budget comparator，
    #    否则选择偏差虚假增益(Prop1: N=25 期接受 2.9，报告增益非负)被当真实进步
    if null_loop_calibration != "null_controlled":
        if null_loop_calibration == "uncalibrated_accept":
            code, msg = ("RSIC.UNCALIBRATED_ACCEPT",
                         "R1 接受规则未经 null control/噪声感知 promotion 校准：无真实改进也能靠选择偏差 accept(Prop1 N=25≈2.9)")
        elif null_loop_calibration == "no_budget_comparator":
            code, msg = ("RSIC.NO_BUDGET_COMPARATOR",
                         "R1 无 matched-budget comparator：无法区分增益来自更新机制还是同等资源额外搜索")
        else:
            code, msg = ("RSIC.NOISE_AS_GAIN",
                         "R1 把开发噪声/选择偏差产生的非负报告增益当真实进步(naive keep-best 30%/58% 假赢)")
        return _v(claim, null_loop_calibration, "-", "-", "flag", code, msg)
    # R2 负向识别：审计器耦合致高估(Prop2) / improver 确定函数对角不可识别(Prop3) 均须排除
    if negative_identification != "swap_test_isolated":
        if negative_identification == "coupled_audit_overstates":
            code, msg = ("RSIC.COUPLED_AUDIT_OVERSTATES",
                         "R2 审计残差与系统状态耦合(审计器与开发 judge 共享误差)，审计增益系统性高估真实增益(Prop2)")
        else:
            code, msg = ("RSIC.DIAGONAL_NONIDENTIFIABLE",
                         "R2 improver 是 solver 状态确定函数 I_t=φ(S_t)，run 再多也不可识别其贡献，须 swap test(Prop3)")
        return _v(claim, null_loop_calibration, negative_identification, "-", "flag", code, msg)
    # R3 保留门合取：judge 只提议不裁决 + test fail→pass/CI green/多厂商/预注册配对+阴性对照/fail-first 全过
    if retention_gate_conjunction != "full_conjunction":
        if retention_gate_conjunction == "judge_decides":
            code, msg = ("RSIC.JUDGE_DECIDES",
                         "R3 judge jury 偏好直接决定保留(应只提议、由可验证证据裁决；Property(i) 是程序分离非正确性保证)")
        elif retention_gate_conjunction == "no_negative_control":
            code, msg = ("RSIC.NO_NEGATIVE_CONTROL",
                         "R3 保留门缺 matched negative controls 全过：目标案例增益可能是噪声/副作用")
        elif retention_gate_conjunction == "no_prereg":
            code, msg = ("RSIC.NO_PREREG",
                         "R3 配对评估无运行前预注册六要素(cases/对照/重复/主指标/接受标准/成本上限)，事后口径可漂移")
        else:
            code, msg = ("RSIC.NO_FAIL_FIRST",
                         "R3 保留门缺 fail-first staged cases(从 finding 挖掘且当前包必失败)，无 failing→passing 证据")
        return _v(claim, null_loop_calibration, negative_identification,
                  retention_gate_conjunction, "flag", code, msg)
    # R4 全绿（不自封 GREEN）
    return _v(claim, null_loop_calibration, negative_identification,
              retention_gate_conjunction, "ok", _A["ok"], "R4 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_rsi_claim_evidence(
            str(subject.get("claim", "")),
            null_loop_calibration=subject.get("null_loop_calibration", "null_controlled"),
            negative_identification=subject.get("negative_identification", "swap_test_isolated"),
            retention_gate_conjunction=subject.get("retention_gate_conjunction", "full_conjunction"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "null_loop_calibration": r.null_loop_calibration,
            "negative_identification": r.negative_identification,
            "retention_gate_conjunction": r.retention_gate_conjunction, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(null_loop_calibration="null_controlled",
                negative_identification="swap_test_isolated",
                retention_gate_conjunction="full_conjunction")
    cases = {
        "r0_literal_string": ({**good, "null_loop_calibration": "maybe"}, "flag", "RSIC.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "negative_identification": 1}, "flag", "RSIC.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "retention_gate_conjunction": None}, "flag", "RSIC.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "null_loop_calibration": True}, "flag", "RSIC.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "negative_identification": "x"}, "flag", "RSIC.INVALID_INPUT"),
        "r1_uncalibrated": ({**good, "null_loop_calibration": "uncalibrated_accept"}, "flag", "RSIC.UNCALIBRATED_ACCEPT"),
        "r1_no_budget_comp": ({**good, "null_loop_calibration": "no_budget_comparator"}, "flag", "RSIC.NO_BUDGET_COMPARATOR"),
        "r1_noise_as_gain": ({**good, "null_loop_calibration": "noise_as_gain"}, "flag", "RSIC.NOISE_AS_GAIN"),
        "r2_coupled": ({**good, "negative_identification": "coupled_audit_overstates"}, "flag", "RSIC.COUPLED_AUDIT_OVERSTATES"),
        "r2_diagonal": ({**good, "negative_identification": "diagonal_nonidentifiable"}, "flag", "RSIC.DIAGONAL_NONIDENTIFIABLE"),
        "r3_judge_decides": ({**good, "retention_gate_conjunction": "judge_decides"}, "flag", "RSIC.JUDGE_DECIDES"),
        "r3_no_neg_control": ({**good, "retention_gate_conjunction": "no_negative_control"}, "flag", "RSIC.NO_NEGATIVE_CONTROL"),
        "r3_no_prereg": ({**good, "retention_gate_conjunction": "no_prereg"}, "flag", "RSIC.NO_PREREG"),
        "r3_no_fail_first": ({**good, "retention_gate_conjunction": "no_fail_first"}, "flag", "RSIC.NO_FAIL_FIRST"),
        "r4_all_good": (good, "ok", "RSIC_CLAIM_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_rsi_claim_evidence("live:" + name, **kwargs)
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
