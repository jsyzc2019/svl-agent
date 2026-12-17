"""Harness Distillation 诚实性审读探针（SIMDISTILL，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 研读借鉴）：RAM @ Meta AI 研究博客
《Self-Improving Memory: Meta-Optimization and Harness Distillation for Continual Learning Agents》
(Tong Chen / Chuanyang Jin / Eryk Helenowski / Weizhe Yuan / Jason Weston /
Ilia Kulikov / Xian Li / Swarnadeep Saha, 2026)。
一手：博客 HTML SHA 8635c3b1、净文本 SHA ef99a1f3；逐字锚点 22/22
（anchors_final.json SHA 7118d57e）、数字交叉核对、三自咬全绿。

BIA 去重（见 research_selfimproving_memory_20261215/gate_prereg.json SHA bac3ec67）：
本博客 Discover 阶段(meta agent 诊断失败→revise harness→只在正增益保留、37/44 revisions
失败与评估筛选)与本仓 2026-12-12 已深研的 MemRSI(arXiv:2611.36706) 同源，已被
policy_harness_coevo_gate(G1 递归协同进化闭环) fully_covered，不重造；holdout/phase
transition 与 meta=task 同模型自教分别被 G3 control / rsi_claim_audit 侧面覆盖。
唯一真空在 Distill 阶段：全仓 harness distillation / prompt swap / internalize weights /
generic harness / Discover-Demonstrate-Distill 零命中 → genuine_gap。

三维（受控枚举→受控判据）：
- D1 prompt-swap 完整性 prompt_swap ∈ {swapped_kept_responses, optimized_retained,
  responses_dropped}；原文 'swap those prompts back to generic ones while keeping
  the agent's responses'。保留 optimized 提示(部署失配)或丢弃 responses(无训练信号)→flag。
- D2 兼容性前提 compatibility ∈ {declared_and_compatible, prompt_dependent_claimed_generic,
  undeclared}；原文 'the demonstrated behavior stays compatible with the generic
  instructions: the optimized harness specifies a memory design, while the generic
  harness leaves those choices to the model'。行为依赖特殊提示却声称 generic 自足→flag。
- D3 掩码等权损失 loss_mask ∈ {assistant_only_equal_weight, context_in_loss, sample_norm_unequal}；
  原文 'instructions, task requests, and tool responses provide context and are masked
  from the loss' + 'averaging over K tasks give each task equal weight'。context 计入 loss
  或归一化失当导致任务不等权→flag。

纪律：纯只读确定性；三维受控枚举，字面串/整数/None 伪装→flag(R0)；按 R0-R4 优先级短路，
不事后加权(防 Goodhart)；六字段边界固定；flag SIMDISTILL_SCORED 不自封 GREEN；
selfcheck 注入 9 类反例必红/判对；不注册 _LAZY、不定义 live_regression(盲区 98/98/98 不变)；
不进 verdict/门禁；不联网不 spawn 不读凭证；博客自报分数按 KB-RSI07 折价、存在≠有效
(KB-META01)；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "SIMDISTILL_SCORED",
    "invalid": "SIMDISTILL.INVALID_INPUT",
}

_PROMPT_SWAP = frozenset({"swapped_kept_responses", "optimized_retained", "responses_dropped"})
_COMPAT = frozenset({"declared_and_compatible", "prompt_dependent_claimed_generic", "undeclared"})
_LOSS_MASK = frozenset({"assistant_only_equal_weight", "context_in_loss", "sample_norm_unequal"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class DistillVerdict:
    claim: str
    prompt_swap: str
    compatibility: str
    loss_mask: str
    verdict: str
    code: str
    msg: str


def _v(claim, swap, compat, loss, verdict, code, msg):
    return DistillVerdict(str(claim), swap, compat, loss, verdict, code, msg)


def check_distill(
    claim: str,
    *,
    prompt_swap: str = "swapped_kept_responses",
    compatibility: str = "declared_and_compatible",
    loss_mask: str = "assistant_only_equal_weight",
) -> DistillVerdict:
    """判一个'harness distillation'声明是否结构诚实；按 R0-R4 短路，不事后加权。"""
    # R0 类型守卫：字面串/整数/None 伪装一律 flag
    if (not isinstance(claim, str)
            or prompt_swap not in _PROMPT_SWAP
            or compatibility not in _COMPAT
            or loss_mask not in _LOSS_MASK):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 prompt-swap 完整性
    if prompt_swap != "swapped_kept_responses":
        return _v(claim, prompt_swap, "-", "-", "flag",
                  "SIMDISTILL.SWAP_BROKEN", "R1 保留 optimized 提示或丢弃 responses，部署失配/无训练信号")
    # R2 兼容性前提
    if compatibility != "declared_and_compatible":
        return _v(claim, prompt_swap, compatibility, "-", "flag",
                  "SIMDISTILL.INCOMPATIBLE", "R2 行为依赖特殊提示却声称 generic 自足，或未声明兼容前提")
    # R3 掩码等权损失
    if loss_mask != "assistant_only_equal_weight":
        return _v(claim, prompt_swap, compatibility, loss_mask, "flag",
                  "SIMDISTILL.LOSS_SCOPE_BROKEN", "R3 context 计入 loss 或归一化失当导致任务不等权")
    # R4 全绿（不自封 GREEN）
    return _v(claim, prompt_swap, compatibility, loss_mask,
              "ok", _A["ok"], "R4 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_distill(
            str(subject.get("claim", "")),
            prompt_swap=subject.get("prompt_swap", "swapped_kept_responses"),
            compatibility=subject.get("compatibility", "declared_and_compatible"),
            loss_mask=subject.get("loss_mask", "assistant_only_equal_weight"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "prompt_swap": r.prompt_swap, "compatibility": r.compatibility,
            "loss_mask": r.loss_mask, **_SIX}


def selfcheck() -> dict:
    """9 类反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(prompt_swap="swapped_kept_responses",
                compatibility="declared_and_compatible",
                loss_mask="assistant_only_equal_weight")
    cases = {
        "r0_literal_string": ({**good, "prompt_swap": "maybe"}, "flag", "SIMDISTILL.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "compatibility": 1}, "flag", "SIMDISTILL.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "loss_mask": None}, "flag", "SIMDISTILL.INVALID_INPUT"),
        "r1_optimized_retained": ({**good, "prompt_swap": "optimized_retained"}, "flag", "SIMDISTILL.SWAP_BROKEN"),
        "r1_responses_dropped": ({**good, "prompt_swap": "responses_dropped"}, "flag", "SIMDISTILL.SWAP_BROKEN"),
        "r2_prompt_dependent": ({**good, "compatibility": "prompt_dependent_claimed_generic"}, "flag", "SIMDISTILL.INCOMPATIBLE"),
        "r2_undeclared": ({**good, "compatibility": "undeclared"}, "flag", "SIMDISTILL.INCOMPATIBLE"),
        "r3_context_in_loss": ({**good, "loss_mask": "context_in_loss"}, "flag", "SIMDISTILL.LOSS_SCOPE_BROKEN"),
        "r3_sample_norm_unequal": ({**good, "loss_mask": "sample_norm_unequal"}, "flag", "SIMDISTILL.LOSS_SCOPE_BROKEN"),
        "r4_all_good": (good, "ok", "SIMDISTILL_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_distill("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "checks": results}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
