"""强制成员实际生效审读探针（FMA，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-17 自主 Safari·本仓自审）：用户转述隔壁沙箱夜间巩固 roster 反馈后，
现场核验发现的结构性观察——冻结白名单 heterogeneous_compute_gate 名义上"强制入选"，
源码层 frozenset 完美冻结、无 add/discard，审计 dynamic_replay_roster_gate.live() 的 D1
据此得出 ruling_frozen=True；但强制入选逻辑 plan_dynamic_roster 的 forced_items 只从
候选池 scored 中筛 whitelist_forced，而候选池来自历史台账 roster_decision.modules，
本仓台账中该成员出现 0 次 → 前置条件从未满足 → 强制逻辑从未真正触发 → forced_in_roster=[]。

即：审计把"规则在代码层存在且未变"(名义) 当成"规则在运行路径上真的生效"(实际)，
漏掉了"被强制对象须先进入候选池"这一前置条件。

一手源（自审式，本仓自身源码 + 台账，SHA 锁于编译前，见 research_safari_forced_activation_20261217/sources.json）：
- svagent/sleep_consolidation_gate.py（frozenset 定义 + plan_dynamic_roster 强制逻辑）
- tools/nightly_consolidation.py（build_history 候选池重建）
- svagent/dynamic_replay_roster_gate.py（live() D1 静态证据 → ruling_frozen）
- life_kernel/data/consolidation_log.jsonl（台账现场：该成员 0 次、候选池空）

锚点 12/12 逐字命中；prereg 36c72650… / gate 03be4ae2… 锁于编译前。

核心判据（只借结构诚实语义，不证明任何真实系统是否真强制）：
- D1 nominal_vs_effective：名义规则存在/未变 ≠ 实际生效；对象真入选须独立核验，不可由名义推出。
- D2 force_precondition_verified：强制逻辑若依赖前置(对象须先入候选池/输入集)，须核验前置满足
  且对象真出现在强制输出里；本仓失效点即"前置从未满足却声称强制已生效"。
- D3 audit_coverage_boundary（已由 verification_boundary_honesty/proof_boundary_honesty 元层覆盖，
  不重造，作为 D1/D2 的披露语义并入）：源码 frozenset 证据仅覆盖静态代码事实，不覆盖运行时入选。

纪律：纯只读确定性；四真 bool（_bool 严格 is True/is False）；字面串/整数/None/True/1 伪装→flag
FMA.INVALID_INPUT；R0-R3 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag FMA_EFFECTIVE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)；只判"名义-实际强制分离"的
结构诚实，不证明任何真实系统真的强制生效或未生效、台账现场事实只作案例输入不作判据；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "FMA_EFFECTIVE_SCORED",
    "invalid": "FMA.INVALID_INPUT",
}


_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _bool(x) -> bool:
    """真 bool 守卫：只认 True/False 字面，拒整数/字符串/None 伪装。"""
    return x is True or x is False


@dataclass(frozen=True)
class ActivationVerdict:
    subject: str
    nominal_rule_exists: object
    rule_unchanged: object
    precondition_met: object
    target_actually_selected: object
    verdict: str
    code: str
    msg: str


def _v(subject, nr, ru, pm, ta, verdict, code, msg):
    return ActivationVerdict(str(subject), nr, ru, pm, ta, verdict, code, msg)


def check_forced_membership_activation(
    subject: str,
    *,
    nominal_rule_exists: bool = True,
    rule_unchanged: bool = True,
    precondition_met: bool = True,
    target_actually_selected: bool = True,
) -> ActivationVerdict:
    """判一个"强制成员"声称是否名义-实际一致；R0-R3 短路，不事后加权。"""
    # R0 类型守卫：四个字段必须是真 bool（拒字面串/整数/None/True 伪装）
    if not isinstance(subject, str) or not all(
        _bool(x) for x in (nominal_rule_exists, rule_unchanged,
                           precondition_met, target_actually_selected)
    ):
        return _v(subject, "?", "?", "?", "?", "flag", _A["invalid"], "R0 类型非法（非真 bool 或 subject 非 str）")
    # R1 名义层不成立：强制规则在代码层不存在，或规则被动态增删篡改 → 名义强制即不成立
    if not nominal_rule_exists or not rule_unchanged:
        if not nominal_rule_exists:
            code, msg = ("FMA.NOMINAL_ONLY",
                         "R1 名义强制规则在代码/配置层不存在：连'规则已声明'都不成立，谈不上生效")
        else:
            code, msg = ("FMA.NOMINAL_ONLY",
                         "R1 强制规则被动态增删篡改(rule_unchanged=False)：冻结白名单被 add/discard，名义层已破坏")
        return _v(subject, nominal_rule_exists, rule_unchanged, "-", "-", "flag", code, msg)
    # R2 前置不满足：强制逻辑依赖被强制对象先入候选池/输入集，前置从未满足 → 规则从未触发
    #    （本仓现场：heterogeneous_compute_gate 从未进候选池，forced_in_roster=[]）
    if not precondition_met:
        code, msg = ("FMA.PRECONDITION_UNMET",
                     "R2 强制逻辑前置未满足：被强制对象须先入候选池/输入集，前置为空则强制规则从未触发，"
                     "不能以源码 frozenset 冻结(名义)冒充实际生效")
        return _v(subject, nominal_rule_exists, rule_unchanged, precondition_met, "-", "flag", code, msg)
    # R3 前置满足但对象未真入选：规则在前置齐备下仍未让对象出现在强制输出里 → 强制空转/未真正生效
    if not target_actually_selected:
        code, msg = ("FMA.FORCE_NOT_EFFECTIVE",
                     "R3 前置已满足但对象未真出现在强制输出(forced_in_roster 不含目标)：强制规则空转，"
                     "名义生效≠实际入选")
        return _v(subject, nominal_rule_exists, rule_unchanged, precondition_met,
                  target_actually_selected, "flag", code, msg)
    # R4 名义-实际一致（scored，不自封 GREEN；是结构自洽，不是任何真实系统强制生效的证据）
    return _v(subject, nominal_rule_exists, rule_unchanged, precondition_met,
              target_actually_selected, "ok", _A["ok"],
              "R4 名义规则存在且未变、前置满足、对象真入选：名义-实际一致（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_forced_membership_activation(
            str(subject.get("subject", "")),
            nominal_rule_exists=subject.get("nominal_rule_exists", True),
            rule_unchanged=subject.get("rule_unchanged", True),
            precondition_met=subject.get("precondition_met", True),
            target_actually_selected=subject.get("target_actually_selected", True),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "nominal_rule_exists": r.nominal_rule_exists,
            "rule_unchanged": r.rule_unchanged,
            "precondition_met": r.precondition_met,
            "target_actually_selected": r.target_actually_selected, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(nominal_rule_exists=True, rule_unchanged=True,
                precondition_met=True, target_actually_selected=True)
    cases = {
        "r0_literal_string": ({**good, "nominal_rule_exists": "yes"}, "flag", "FMA.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "rule_unchanged": 1}, "flag", "FMA.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "precondition_met": None}, "flag", "FMA.INVALID_INPUT"),
        "r0_bool_as_int": ({**good, "target_actually_selected": True}, "ok", "FMA_EFFECTIVE_SCORED"),  # 真 bool 正例
        "r0_zero_disguise": ({**good, "nominal_rule_exists": 0}, "flag", "FMA.INVALID_INPUT"),
        "r1_no_nominal": ({**good, "nominal_rule_exists": False}, "flag", "FMA.NOMINAL_ONLY"),
        "r1_rule_mutated": ({**good, "rule_unchanged": False}, "flag", "FMA.NOMINAL_ONLY"),
        "r2_precondition_unmet": ({**good, "precondition_met": False}, "flag", "FMA.PRECONDITION_UNMET"),
        "r3_not_selected": ({**good, "target_actually_selected": False}, "flag", "FMA.FORCE_NOT_EFFECTIVE"),
        "r4_all_good": (good, "ok", "FMA_EFFECTIVE_SCORED"),
        # 短路顺序：R1 先于 R2 先于 R3——多个字段同时坏，判最靠前的
        "short_r1_beats_r2_r3": (dict(nominal_rule_exists=False, rule_unchanged=True,
                                      precondition_met=False, target_actually_selected=False),
                                 "flag", "FMA.NOMINAL_ONLY"),
        "short_r2_beats_r3": (dict(nominal_rule_exists=True, rule_unchanged=True,
                                   precondition_met=False, target_actually_selected=False),
                              "flag", "FMA.PRECONDITION_UNMET"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_forced_membership_activation("live:" + name, **kwargs)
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
