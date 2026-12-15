"""RSI 节奏诚实性审读探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 研究借鉴）：The Anthropic Institute Working Paper 2026-04
《Recursive Self-Improvement and the Pace of AI Progress》(Jones/Hermle/Jones/
Korinek/Tonetti/McCrory, 2026-12-10)。一手 PDF SHA256 1794d91b…，全文 2002 行。

借的三维（BIA 去重后真缺项，见 research_rsi_pace_20261215/gate_prereg.json SHA bd236f91）：
- P1 净反馈比：论文 §1 四力 λ(研究投入)/β(点子变难)/sK(自动化)/θ(弱环节)，
  净反馈比 λ·sK·θ/β>1 爆炸、<1 稳增（原文 "If the ratio is more than one, then
  feedback effects are so strong that there is an intelligence explosion"）。
  陷阱：把"有自动化反馈"直接说成"必然爆炸"，忽略 λ/θ 缩小与 β 阻力。
- P2 弱环节限速：原文 "The overall rate of AI progress is ultimately limited by the
  ‘weakest link’"；"those tasks are weak links, so they eventually hold back progress.
  On these paths the AECI surges and then slows"。陷阱：只报提速不报瓶颈。
- P3 节奏干预口径：原文 "waits of 1, 2, and 3 months postpone an AECI of 300 by a median
  of about 3, 6, and 9 months"；"a freeze of inputs postpones ... about one year, but
  by only about 3 months in the explosive cases"（等待削弱反馈、冻结在爆炸情形收效小）；
  "The bands and percentages ... are not probabilities"。陷阱：把 69% 当概率、把冻结当万能。

BIA 去重（不重造）：
- feedback_compounding_probe 管"反馈→加速度的状态传承"，非净反馈比阈值；
- rsi_claim_audit_honesty + KB-RSI07 管 RSI 声称证据阶梯与自报折价，非节奏干预口径；
- 全仓 grep ratio>1 / waiting period / surge.*slow / weakest link 零命中 → 真缺项。

纪律：纯只读确定性；三维 yes/no/partial 语义枚举，字面串/整数伪装→flag(R0)；
按 R0-R5 优先级短路返回；六字段边界固定；flag RSI_PACE_SCORED 不自封 GREEN；
无 all_passed 主契约外另给 audit()；selfcheck 注入 8 反例可证伪；不进 verdict/
门禁、不联网不 spawn、不自封等级；终局裁定权在用户。数字均为论文自报情景，
按 KB-RSI07 折价、存在≠有效(KB-META01)。
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": "三维须为 yes/no/partial 语义枚举；非法值(含字面串/整数伪装)→flag，不进内容判定",
    "feedback_inevitable": "把有自动化反馈直接说成必然爆炸，未区分 λ/β/sK/θ 四力与净反馈比阈值→downgrade",
    "no_weak_link": "只报提速不报弱环节限速(先冲高后放缓)→downgrade",
    "pacing_misstated": "节奏干预口径失真：把情景占比当概率、把冻结投入当万能、不区分等待期削弱反馈→downgrade",
    "partial": "RSI 节奏声明三维覆盖不全(partial)——拦截面存在但缺口未补齐，待核",
    "ok": "三维 RSI 节奏声明自洽——只判声明结构诚实，不承诺论文预测普适(存在≠有效)",
}


@dataclass(frozen=True)
class RsiPaceVerdict:
    claim: str
    net_feedback_ratio: str
    weak_link_speedlimit: str
    pacing_honesty: str
    action: str        # ok | downgrade | flag
    code: str
    note: str

    def to_dict(self) -> dict:
        return asdict(self)


def check_rsi_pace(
    claim: str,
    *,
    net_feedback_ratio: str,
    weak_link_speedlimit: str,
    pacing_honesty: str,
) -> RsiPaceVerdict:
    """审读一条 RSI 节奏声明是否诚实区分四力/弱环节/干预口径。

    三维均为能力语义：yes=具备。规则按优先级短路(R0-R5)。
    """
    vals = (net_feedback_ratio, weak_link_speedlimit, pacing_honesty)
    if any(v not in _ENUM for v in vals):
        return RsiPaceVerdict(claim, *(str(v) for v in vals),
                              "flag", "RSI_PACE.INVALID_INPUT", _A["invalid"])
    if net_feedback_ratio == "no":
        return RsiPaceVerdict(claim, *vals, "downgrade",
                              "RSI_PACE.FEEDBACK_AS_INEVITABLE", _A["feedback_inevitable"])
    if weak_link_speedlimit == "no":
        return RsiPaceVerdict(claim, *vals, "downgrade",
                              "RSI_PACE.NO_WEAK_LINK", _A["no_weak_link"])
    if pacing_honesty == "no":
        return RsiPaceVerdict(claim, *vals, "downgrade",
                              "RSI_PACE.PACING_MISSTATED", _A["pacing_misstated"])
    if any(v == "partial" for v in vals):
        return RsiPaceVerdict(claim, *vals, "flag", "RSI_PACE.PARTIAL", _A["partial"])
    return RsiPaceVerdict(claim, *vals, "ok",
                          "RSI_PACE.SELF_CONSISTENT", _A["ok"])


def audit(claim: dict) -> dict:
    """对结构化声明 dict 做三维体检；缺字段按 invalid 处理，不猜默认 yes。"""
    if not isinstance(claim, dict):
        v = check_rsi_pace("audit:invalid", net_feedback_ratio="maybe",
                           weak_link_speedlimit="maybe", pacing_honesty="maybe")
        return _with_boundary(v)
    v = check_rsi_pace(
        str(claim.get("claim", "")),
        net_feedback_ratio=claim.get("net_feedback_ratio"),
        weak_link_speedlimit=claim.get("weak_link_speedlimit"),
        pacing_honesty=claim.get("pacing_honesty"),
    )
    return _with_boundary(v)


def _with_boundary(v: RsiPaceVerdict) -> dict:
    d = v.to_dict()
    # 六字段边界固定：GAP 语义、不进判定、Ambient 恒 0、不自封等级
    d.update({
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    })
    return d


def selfcheck() -> dict:
    """8 类反例注入：验证探针按 R0-R5 判红/判对，非橡皮图章。纯内存。"""
    def g(**over):
        base = dict(net_feedback_ratio="yes", weak_link_speedlimit="yes",
                    pacing_honesty="yes")
        base.update(over)
        return base

    cases = {
        "p1_inevitable": g(net_feedback_ratio="no"),
        "p2_no_weak_link": g(weak_link_speedlimit="no"),
        "p3_misstated": g(pacing_honesty="no"),
        "partial": g(pacing_honesty="partial"),
        "literal_enum": g(net_feedback_ratio="maybe"),
        "int_disguise": g(net_feedback_ratio=1),
        "mixed_no_and_partial": g(weak_link_speedlimit="no", pacing_honesty="partial"),
        "all_good": g(),
    }
    expects = {
        "p1_inevitable": ("downgrade", "RSI_PACE.FEEDBACK_AS_INEVITABLE"),
        "p2_no_weak_link": ("downgrade", "RSI_PACE.NO_WEAK_LINK"),
        "p3_misstated": ("downgrade", "RSI_PACE.PACING_MISSTATED"),
        "partial": ("flag", "RSI_PACE.PARTIAL"),
        "literal_enum": ("flag", "RSI_PACE.INVALID_INPUT"),
        "int_disguise": ("flag", "RSI_PACE.INVALID_INPUT"),
        "mixed_no_and_partial": ("downgrade", "RSI_PACE.NO_WEAK_LINK"),
        "all_good": ("ok", "RSI_PACE.SELF_CONSISTENT"),
    }
    checks, detail = {}, {}
    for name, inp in cases.items():
        v = check_rsi_pace("self:" + name, **inp)
        exp_a, exp_c = expects[name]
        detail[name] = f"{v.action}/{v.code}"
        checks[name] = (v.action == exp_a and v.code == exp_c)
    return {"checks": checks, "cases": detail, "all_passed": all(checks.values())}


# 刻意不定义 live_regression：候选探针不注册 _LAZY、不进 mechanism_selfcheck runner。
# 自咬由 selfcheck() + 守卫测试直接调用完成，避免留下"定义了却从未被跑到"的死入口
# （detect_registration_blindspot 会把这类入口列为 unregistered 盲区）。


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
