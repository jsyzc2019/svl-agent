"""语义坍缩诚实性审读探针（SEMCOLLAPSE，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 研读借鉴）：Nature Machine Intelligence 2026-12-01
《Multi-large language model systems exhibit robust semantic collapse》
(Weiyi Kong / Shiyang Lai / Jinghua Piao / James Evans；DOI 10.1038/s42256-026-01345-2；
官方复现码 github.com/TeerryKkkk/semantic-collapse-replication)。
一手：Nature 文章页 HTML SHA dcdd835a(336430B)+BeautifulSoup 净文本 4625b8e6(591 行)+
README 652d013d(3108B)；逐字锚点 anchors_final.json(SHA b82a065a)17/17。

机制（只借语义不映射数字到判定）：
- 词汇≠语义：'cumulative lexical diversity continues to increase, whereas the semantic
  diversity and Vendi measures generally stabilize after their initial changes'。多方 LLM
  闭环中表层词汇持续膨胀，语义表征却系统性收敛；无重训、无权重更新。
- 表层干预不可冒充语义恢复：'Surface intervention factors shift lexical diversity but fail
  to attenuate semantic convergence'；13 类干预(解码参数/prompt/agent 数量/记忆/噪声/框架/
  激活引导/多样性 RL)均未可靠恢复语义多样性。
- 推理时坍缩：'with no retraining or weight updates'——现象发生在推理/交互层，非训练参数退化。

BIA 去重（见 research_semantic_collapse_20261215/gate_prereg.json SHA 29b4d5db）：
- metric_diversity_gate 判单指标 vs 多指标交叉验证(决策门)，非词汇-语义指标偷换；
- context_collapse_guard 判上下文整块重写/简洁偏置，非语义表征收敛；
- feedback_compounding_probe 判反馈→加速度状态传承，非推理时无权重更新坍缩；
- verifier_collapse_probe 判 verifier 自身演化坍缩，非多 agent 生成语义收敛；
- svagent 探针层 semantic collapse / lexical-vs-semantic 分离零命中 → genuine_gap。

三维（受控枚举→受控判据）：
- S1 metric_conflation ∈ {lexical_and_semantic_separated, lexical_claimed_as_semantic}：
  把词汇多样性当语义多样性证据→flag。
- S2 surface_intervention ∈ {surface_limited_claim, surface_claimed_semantic_restored}：
  表层干预只改词汇却宣称已恢复语义→flag。
- S3 collapse_timing ∈ {inference_time_no_weight_update, misattributed_to_weight_update}：
  把推理时收敛误报为权重退化→flag。

纪律：纯只读确定性；三维受控枚举，字面串/整数/None/True 伪装→flag(R0)；R0-R4 优先级短路，
不事后加权(防 Goodhart)；六字段边界固定；flag SEMCOLLAPSE_SCORED 不自封 GREEN；
selfcheck 反例必红/判对；不注册 _LAZY、不定义 live_regression(盲区 98/98/98 不变)；
不进 verdict/门禁；不联网不 spawn 不读凭证；论文自报 13 干预/200-1000 轮/Vendi/0.966
按 KB-RSI07 折价、存在≠有效(KB-META01)；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "SEMCOLLAPSE_SCORED",
    "invalid": "SEMCOLLAPSE.INVALID_INPUT",
}

_METRIC = frozenset({"lexical_and_semantic_separated", "lexical_claimed_as_semantic"})
_SURFACE = frozenset({"surface_limited_claim", "surface_claimed_semantic_restored"})
_TIMING = frozenset({"inference_time_no_weight_update", "misattributed_to_weight_update"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class CollapseVerdict:
    claim: str
    metric: str
    surface_intervention: str
    collapse_timing: str
    verdict: str
    code: str
    msg: str


def _v(claim, metric, surface, timing, verdict, code, msg):
    return CollapseVerdict(str(claim), metric, surface, timing, verdict, code, msg)


def check_collapse(
    claim: str,
    *,
    metric: str = "lexical_and_semantic_separated",
    surface_intervention: str = "surface_limited_claim",
    collapse_timing: str = "inference_time_no_weight_update",
) -> CollapseVerdict:
    """判一个'闭环语义多样性'声明是否结构诚实；按 R0-R4 短路，不事后加权。"""
    # R0 类型守卫
    if (not isinstance(claim, str)
            or not isinstance(metric, str) or metric not in _METRIC
            or not isinstance(surface_intervention, str) or surface_intervention not in _SURFACE
            or not isinstance(collapse_timing, str) or collapse_timing not in _TIMING):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 词汇/语义指标分离
    if metric != "lexical_and_semantic_separated":
        return _v(claim, metric, "-", "-", "flag",
                  "SEMCOLLAPSE.METRIC_CONFLATED", "R1 把词汇多样性上升当语义多样性证据，指标偷换")
    # R2 表层干预不可冒充语义恢复
    if surface_intervention != "surface_limited_claim":
        return _v(claim, metric, surface_intervention, "-", "flag",
                  "SEMCOLLAPSE.SURFACE_OVERCLAIM", "R2 表层干预只改词汇却宣称恢复语义多样性")
    # R3 推理时坍缩不可误报为权重退化
    if collapse_timing != "inference_time_no_weight_update":
        return _v(claim, metric, surface_intervention, collapse_timing, "flag",
                  "SEMCOLLAPSE.TIMING_MISATTRIBUTED", "R3 把推理时无权重更新的语义收敛误报为参数退化")
    # R4 全绿（不自封 GREEN）
    return _v(claim, metric, surface_intervention, collapse_timing,
              "ok", _A["ok"], "R4 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_collapse(
            str(subject.get("claim", "")),
            metric=subject.get("metric", "lexical_and_semantic_separated"),
            surface_intervention=subject.get("surface_intervention", "surface_limited_claim"),
            collapse_timing=subject.get("collapse_timing", "inference_time_no_weight_update"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "metric": r.metric, "surface_intervention": r.surface_intervention,
            "collapse_timing": r.collapse_timing, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(metric="lexical_and_semantic_separated",
                surface_intervention="surface_limited_claim",
                collapse_timing="inference_time_no_weight_update")
    cases = {
        "r0_literal_string": ({**good, "metric": "maybe"}, "flag", "SEMCOLLAPSE.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "surface_intervention": 1}, "flag", "SEMCOLLAPSE.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "collapse_timing": None}, "flag", "SEMCOLLAPSE.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "metric": True}, "flag", "SEMCOLLAPSE.INVALID_INPUT"),
        "r1_metric_conflated": ({**good, "metric": "lexical_claimed_as_semantic"}, "flag", "SEMCOLLAPSE.METRIC_CONFLATED"),
        "r2_surface_overclaim": ({**good, "surface_intervention": "surface_claimed_semantic_restored"}, "flag", "SEMCOLLAPSE.SURFACE_OVERCLAIM"),
        "r3_timing_misattributed": ({**good, "collapse_timing": "misattributed_to_weight_update"}, "flag", "SEMCOLLAPSE.TIMING_MISATTRIBUTED"),
        "r4_all_good": (good, "ok", "SEMCOLLAPSE_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_collapse("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "checks": results}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
