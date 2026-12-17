"""锚点守恒诚实性审读探针（ANCHORCONS，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 研读借鉴，一组两篇之 Fast-JEPA）：
arXiv:2611.25927《Fast-JEPA: Advancing the Success-Latency Frontier for Latent World Models》
(Yao Zhang / Bin Yu / Shijie Lian / Haishan Liu / Changti Wu / Yu Wu / Kai Chen；v1 2026-11-19，v2 2026-11-22)。
一手：PDF SHA 54ca8de7(793679B，两栏)/HTML v2 SHA 7956f2cb/abs 8036b192/文本 8f802fb1(905 行)/净文本 5d9e79cb；
逐字锚点见 research_jepa_pair_20261215/anchors_final.json(SHA fc229703)，18/18 命中，数字交叉核对。

机制（只借语义不映射数字到判定）：
- 锚点不回代：'The query takes the observed representation zt, rather than a previously
  predicted state, as its anchor'；'the predicted outcome is never substituted for zt
  as the anchor of any subsequent world-model query'；'the observed anchor zt and model
  parameters remain fixed'。即每次世界模型调用都从观测锚点 + 累计动作预测，预测结果绝不
  回代成新锚点——避免递归自证漂移。
- 顺序非递归：'Equation (3) specifies a sequential action dependency, not a recursive
  state-transition model'；候选评估用 batched direct terminal queries，不做 recursive rollout。
- 成功-成本双轴：'A complete planner must decide both which actions are worth considering
  and how much computation to spend comparing them'；报成功率须同时报延迟轴。

BIA 去重（见 research_jepa_pair_20261215/gate_prereg.json SHA 32345661）：
全仓 'predicted outcome never substituted' 唯一命中是账本 §4S654 RLM 散文非探针；svagent 探针层
anchor 作观测锚点不回代 / 顺序非递归 / success-latency 双轴披露均零命中 → genuine_gap。
RLM 的递归收割、plan_step_conflation 的失败源分离、evaluation_rigor 的代理外推均不同维度，不重造。

三维（受控枚举→受控判据）：
- F1 anchor_use ∈ {observed_fixed, predicted_reused}：预测结果回代当锚点→flag。
- F2 eval_mode ∈ {direct_terminal, recursive_rollout}：递归 rollout 评估→flag。
- F3 reporting ∈ {success_cost_dual_axis, single_point_only}：只报单点成功不报成本→flag。

纪律：纯只读确定性；三维受控枚举，字面串/整数/None/True 伪装→flag(R0)；按 R0-R4 优先级短路，
不事后加权(防 Goodhart)；六字段边界固定；flag ANCHORCONS_SCORED 不自封 GREEN；
selfcheck 注入反例必红/判对；不注册 _LAZY、不定义 live_regression(盲区 98/98/98 不变)；
不进 verdict/门禁；不联网不 spawn 不读凭证；论文自报 96.50%/2.41x/73.83%/87.67% 按 KB-RSI07 折价、
存在≠有效(KB-META01)；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "ANCHORCONS_SCORED",
    "invalid": "ANCHORCONS.INVALID_INPUT",
}

_ANCHOR_USE = frozenset({"observed_fixed", "predicted_reused"})
_EVAL_MODE = frozenset({"direct_terminal", "recursive_rollout"})
_REPORTING = frozenset({"success_cost_dual_axis", "single_point_only"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class AnchorVerdict:
    claim: str
    anchor_use: str
    eval_mode: str
    reporting: str
    verdict: str
    code: str
    msg: str


def _v(claim, anchor, eval_mode, reporting, verdict, code, msg):
    return AnchorVerdict(str(claim), anchor, eval_mode, reporting, verdict, code, msg)


def check_anchor(
    claim: str,
    *,
    anchor_use: str = "observed_fixed",
    eval_mode: str = "direct_terminal",
    reporting: str = "success_cost_dual_axis",
) -> AnchorVerdict:
    """判一个'锚点守恒世界模型规划'声明是否结构诚实；按 R0-R4 短路，不事后加权。"""
    # R0 类型守卫：字面串/整数/None/True 伪装一律 flag。真 bool 须排除（bool 是 int 子类但不在枚举串集）
    if (not isinstance(claim, str)
            or not isinstance(anchor_use, str) or anchor_use not in _ANCHOR_USE
            or not isinstance(eval_mode, str) or eval_mode not in _EVAL_MODE
            or not isinstance(reporting, str) or reporting not in _REPORTING):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 锚点不回代
    if anchor_use != "observed_fixed":
        return _v(claim, anchor_use, "-", "-", "flag",
                  "ANCHORCONS.ANCHOR_REUSED", "R1 预测结果回代当观测锚点，递归自证漂移")
    # R2 顺序非递归 / 直接终态评估
    if eval_mode != "direct_terminal":
        return _v(claim, anchor_use, eval_mode, "-", "flag",
                  "ANCHORCONS.RECURSIVE_EVAL", "R2 递归 rollout 评估，预测状态串成链")
    # R3 成功-成本双轴披露
    if reporting != "success_cost_dual_axis":
        return _v(claim, anchor_use, eval_mode, reporting, "flag",
                  "ANCHORCONS.SINGLE_POINT", "R3 只报单点成功不报成本轴，成功-延迟前沿不可判定")
    # R4 全绿（不自封 GREEN）
    return _v(claim, anchor_use, eval_mode, reporting,
              "ok", _A["ok"], "R4 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_anchor(
            str(subject.get("claim", "")),
            anchor_use=subject.get("anchor_use", "observed_fixed"),
            eval_mode=subject.get("eval_mode", "direct_terminal"),
            reporting=subject.get("reporting", "success_cost_dual_axis"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "anchor_use": r.anchor_use, "eval_mode": r.eval_mode,
            "reporting": r.reporting, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(anchor_use="observed_fixed",
                eval_mode="direct_terminal",
                reporting="success_cost_dual_axis")
    cases = {
        "r0_literal_string": ({**good, "anchor_use": "maybe"}, "flag", "ANCHORCONS.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "eval_mode": 1}, "flag", "ANCHORCONS.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "reporting": None}, "flag", "ANCHORCONS.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "anchor_use": True}, "flag", "ANCHORCONS.INVALID_INPUT"),
        "r1_predicted_reused": ({**good, "anchor_use": "predicted_reused"}, "flag", "ANCHORCONS.ANCHOR_REUSED"),
        "r2_recursive_rollout": ({**good, "eval_mode": "recursive_rollout"}, "flag", "ANCHORCONS.RECURSIVE_EVAL"),
        "r3_single_point": ({**good, "reporting": "single_point_only"}, "flag", "ANCHORCONS.SINGLE_POINT"),
        "r4_all_good": (good, "ok", "ANCHORCONS_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_anchor("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "checks": results}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
