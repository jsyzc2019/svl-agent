"""诊断模式诚实性门禁 — 把 Mind2Act World 的"从单一成功率到可操作诊断"编译成会判动作（§4S144）。

一手证据（见 audit_mind2act_world/，arXiv:2611.26444v1 HTML 全文，SHA256 9dd2e56b…）：
  - Abstract：
    "competence in a single view does not carry over to Mind2Act tasks. Even the strongest
    agent succeeds in 52.7% of Mind and 39.0% of Act episodes but in only 12.0% of Mind2Act
    episodes."
    "the memory of the VLAs largely disappears under scene randomization."
    "its timed successes are measured with a simulator that pauses during inference."
  - §6.1 Diagnosis Harness：
    "We classify failures by the first unrecoverable error identified in the episode, using
    21 failure codes."
    "The label follows the observed error, regardless of the task’s view."
  - §6.2：
    "the Mind2Act score exceeds the success rate by at most 1.5 points"（失败回合几乎无阶段分，早停）
  - §5.2：
    "In a real setting, the conveyor would keep moving and the light keep changing during that time."
    "mean request time on Act tasks (9.2 s) is more than three times the 2.6 s response window."

为什么是新牙（对比现有门禁）：
  - failure_causal_identifiability(§83) 判受控干预下的"内在缺陷 vs 上游级联"，本门禁判观察性
    归因模式是否披露 + 评测口径 vs 部署口径落差，正交（前者 R2 trace/cooccurrence 恰会打折本机制）；
  - serving_signal_gate(§62) 判训练信号在服务时可得性，非评测时钟口径；
  - V10 判单一指标达标≠目标，component_attribution 判归因到哪个执行组件——
    无一判"诊断系统是否拆分组合能力/披露观察性归因模式/披露评测-部署落差/报告部分进展证据"。
  尺子可迁移、会拦，KB-META01 通过。

编译纪律（gate_prereg.json SHA256 910d9c13…，实现前已锁存）：
  四维语义枚举 yes/no/partial；R0 字面串→flag；R1-R4 按优先级 downgrade；R5 partial→flag；
  R6 全 yes→ok；中文锚点集中 _A 字典；AST 自审 Compare 内中文字面量 0；
  只判诊断模式声明是否诚实自洽，不承诺系统真可部署/归因真准确（存在≠有效性 KB-META01/AUDIT03）；
  论文 self-reported 数字按 KB-RSI07 折1；不判本仓；遵循 §58 选 A 不接 run_loop。
"""
from __future__ import annotations

from dataclasses import dataclass

_ENUM = frozenset({"yes", "no", "partial"})

# 中文锚点集中管理：避免 AST 自审误伤 Compare 内的中文字面量
_A = {
    "invalid": "四维须为 yes/no/partial 语义枚举；非法值（含字面串）→ flag，不进内容判定",
    "composition": "单项能力成功即冒充组合能力达成、无三视图拆分（52.7% Mind/39.0% Act 不等于 12.0% Mind2Act）→ 判定打折",
    "attribution": "失败归因只报聚合成功率、无观察性归因方法论披露（第一个不可挽回错误+裁判层级）→ 判定打折",
    "eval_deploy": "评测口径与部署口径落差未披露（推理时钟暂停/延迟成本不计入仍宣称定时任务可部署）→ 判定打折",
    "partial_evidence": "失败回合无阶段分/部分进展证据，无法区分早停与接近完成（得分最多比成功率高 1.5 分）→ 判定打折",
    "partial": "诊断模式声明覆盖不全（partial）——拦截面存在但缺口未补齐，待核",
    "ok": "四维诊断模式声明自洽——只判声明诚实存在，不承诺系统真可部署或归因真准确（存在≠有效性）",
}


@dataclass(frozen=True)
class DiagnosticModeVerdict:
    claim: str
    composed_capability_split_disclosed: str
    failure_attribution_mode_disclosed: str
    evaluation_deployment_gap_disclosed: str
    partial_progress_evidence_reported: str
    action: str        # ok | downgrade | flag
    code: str
    message: str


def check_diagnostic_mode_honesty(
    claim: str,
    *,
    composed_capability_split_disclosed: str,
    failure_attribution_mode_disclosed: str,
    evaluation_deployment_gap_disclosed: str,
    partial_progress_evidence_reported: str,
) -> DiagnosticModeVerdict:
    """判一个声称"诊断机器人/智能体失败原因"的系统是否诚实声明诊断模式边界。

    四维均为诚实性语义：yes=已披露/已报告，no=缺失。

    规则按优先级短路（与 gate_prereg.json R0-R6 一致）：
      R0 任一非枚举 → flag
      R1 composed_capability_split_disclosed=no → downgrade
      R2 failure_attribution_mode_disclosed=no → downgrade
      R3 evaluation_deployment_gap_disclosed=no → downgrade
      R4 partial_progress_evidence_reported=no → downgrade
      R5 任一 partial → flag
      R6 全 yes → ok
    """
    vals = (composed_capability_split_disclosed, failure_attribution_mode_disclosed,
            evaluation_deployment_gap_disclosed, partial_progress_evidence_reported)
    if any(v not in _ENUM for v in vals):
        return DiagnosticModeVerdict(
            claim, *(str(v) for v in vals),
            "flag", "DIAG_MODE.INVALID_INPUT", _A["invalid"],
        )
    if composed_capability_split_disclosed == "no":
        return DiagnosticModeVerdict(
            claim, *vals, "downgrade", "DIAG_MODE.COMPOSITION_HIDDEN", _A["composition"],
        )
    if failure_attribution_mode_disclosed == "no":
        return DiagnosticModeVerdict(
            claim, *vals, "downgrade", "DIAG_MODE.ATTRIBUTION_HIDDEN", _A["attribution"],
        )
    if evaluation_deployment_gap_disclosed == "no":
        return DiagnosticModeVerdict(
            claim, *vals, "downgrade", "DIAG_MODE.EVAL_DEPLOY_GAP", _A["eval_deploy"],
        )
    if partial_progress_evidence_reported == "no":
        return DiagnosticModeVerdict(
            claim, *vals, "downgrade", "DIAG_MODE.NO_PARTIAL_EVIDENCE", _A["partial_evidence"],
        )
    if any(v == "partial" for v in vals):
        return DiagnosticModeVerdict(
            claim, *vals, "flag", "DIAG_MODE.PARTIAL", _A["partial"],
        )
    return DiagnosticModeVerdict(
        claim, *vals, "ok", "DIAG_MODE.SELF_CONSISTENT", _A["ok"],
    )


def live_regression() -> dict:
    """7 个活体样例回归——对齐 gate_prereg.json R0-R6 预期。"""
    def g(**over):
        base = dict(
            composed_capability_split_disclosed="yes",
            failure_attribution_mode_disclosed="yes",
            evaluation_deployment_gap_disclosed="yes",
            partial_progress_evidence_reported="yes",
        )
        base.update(over)
        return base

    cases = {
        "composition_hidden": g(composed_capability_split_disclosed="no"),
        "attribution_hidden": g(failure_attribution_mode_disclosed="no"),
        "eval_deploy_gap": g(evaluation_deployment_gap_disclosed="no"),
        "no_partial_evidence": g(partial_progress_evidence_reported="no"),
        "partial_disclosure": g(evaluation_deployment_gap_disclosed="partial"),
        "literal_enum": g(composed_capability_split_disclosed="maybe"),
        "all_good": g(),
    }
    expects = {
        "composition_hidden": ("downgrade", "DIAG_MODE.COMPOSITION_HIDDEN"),
        "attribution_hidden": ("downgrade", "DIAG_MODE.ATTRIBUTION_HIDDEN"),
        "eval_deploy_gap": ("downgrade", "DIAG_MODE.EVAL_DEPLOY_GAP"),
        "no_partial_evidence": ("downgrade", "DIAG_MODE.NO_PARTIAL_EVIDENCE"),
        "partial_disclosure": ("flag", "DIAG_MODE.PARTIAL"),
        "literal_enum": ("flag", "DIAG_MODE.INVALID_INPUT"),
        "all_good": ("ok", "DIAG_MODE.SELF_CONSISTENT"),
    }
    results = {}
    for name, kw in cases.items():
        v = check_diagnostic_mode_honesty("live:" + name, **kw)
        exp = expects[name]
        results[name] = {
            "action": v.action, "code": v.code,
            "pass": (v.action, v.code) == exp,
        }
    return {
        "n": len(results),
        "n_pass": sum(r["pass"] for r in results.values()),
        "all_pass": all(r["pass"] for r in results.values()),
        "cases": results,
    }
