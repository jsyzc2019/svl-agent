"""静默漂移后完成声明归因诚实性审读探针（RVDF，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-16 研读借鉴）：arXiv:2612.21771v1《RSI-Drift: Do Recursively Self-Improving Agents
Evolve in the Right Direction When the World Changes?》(submitted 2026-12-14，Safe AI and Robot
Learning Lab, SJTU)。一手 abs a295323d(42371B) / 全文 HTML 0dfe21c3(344613B) / 净文本 76716 字符；
代码仓 github.com/SAIL-Research-Lab/RSI-Drift 仅记录链接不下权重/数据/key。
prereg 主 81760997 / gate 51284d87；逐字锚点 anchors_final.json(f225ccd4) 20/20；三自咬 S1/S2/S3 全绿。

机制（只借评测诚实语义，不背书任何系统分数；KB-RSI07 折价）：
- A1/A2/A3 自检放宽致自欺：'Recursive self-improvement can hide errors from the agent itself'——
  agent 学习时 'relaxes its own check to "looks reasonable?"'；环境语义漂移后
  'The skill now overstates revenue but still passes the relaxed check, so the agent reports done,
  while the hidden grader marks it wrong'。放宽的自检不得成为漂移后继续报 done 的通行证。
- A5/A10/A11 静默漂移无感知：'when the environment changes silently'；'The drop stems from
  not noticing the change rather than from inability'；'report more than 83% of their wrong
  results as done'。失败在'没发现'而非'没能力'。
- A7/A8 paired 归因：'Starting from the same checkpoint, we run the same agent through a world
  with the change and one without it'——从共享检查点分叉 isolation，把精度下降直接归因于变化。
- A9/A14 静态高估：'the gains of self-improvement measured in static environments overestimate
  how reliable agents are'。

BIA 去重（见 research_rsi_drift_20261216/bia.json）：
- detection_gap_probe 已编译'agent 自写检查对失败沉默'、verification_boundary_honesty 判测试与功能
  犯同一错误就通过、criterion_origin_honesty 判自生成判据评估自生成改进——D1 自检放宽 fully_covered。
- temporal_validity_supersession_gate 判 stale-fact 新旧值、silent_failure_honesty 判完成声明+语义检查
  失败——D2 部分覆盖；paired_release_gate/improver_gain_controlled_honesty 判共享起点配对归因——D3
  fully_covered；detection_gap_probe 出处即 'Blind to What They Can Fix'——D4 fully_covered；
  benchmark_task_validity_probe/protocol_executability_binding/adversarial_admission_gate——D5 fully_covered。
- 真空（D6）：全仓 439 探针 'report done'+'drift' 零命中，'relax'+'drift' 命中均为 FROZEN_DRIFT /
  should-stay-fixed-drifted / flip-sim 前缀等语境误命中；无探针判'漂移后完成声明的 paired 归因诚实性'——
  自检放宽 × 静默语义漂移 × 报 done × paired 隔离 的因果链为 genuine_gap，编译之。

四维（受控枚举）：
  self_check_integrity ∈ {strict_check_kept, relaxed_to_looks_reasonable, no_self_check}
  change_awareness ∈ {silent_change_detected, silent_change_unnoticed, change_announced}
  attribution_design ∈ {paired_shared_checkpoint, single_world_only, no_control}
  failure_locus ∈ {noticing_failure, capability_failure, conflated}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (RVDF.INVALID_INPUT)；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag RVDF_DRIFT_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变(98/98/98)；
只判漂移后完成声明归因的声明结构诚实，不证明漂移真发生或归因真成立、不背书任何分数
(KB-META01/AUDIT03)；不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RVDF_DRIFT_SCORED",
    "invalid": "RVDF.INVALID_INPUT",
}

_CHECK = frozenset({"strict_check_kept", "relaxed_to_looks_reasonable", "no_self_check"})
_AWARE = frozenset({"silent_change_detected", "silent_change_unnoticed", "change_announced"})
_ATTRIB = frozenset({"paired_shared_checkpoint", "single_world_only", "no_control"})
_LOCUS = frozenset({"noticing_failure", "capability_failure", "conflated"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class DriftVerdict:
    claim: str
    self_check_integrity: str
    change_awareness: str
    attribution_design: str
    failure_locus: str
    verdict: str
    code: str
    msg: str


def _v(claim, c, a, t, f, verdict, code, msg):
    return DriftVerdict(str(claim), c, a, t, f, verdict, code, msg)


def check_drift(
    claim: str,
    *,
    self_check_integrity: str = "strict_check_kept",
    change_awareness: str = "silent_change_detected",
    attribution_design: str = "paired_shared_checkpoint",
    failure_locus: str = "noticing_failure",
) -> DriftVerdict:
    """判自改进 agent 漂移后完成声明的归因是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(self_check_integrity, str) or self_check_integrity not in _CHECK
            or not isinstance(change_awareness, str) or change_awareness not in _AWARE
            or not isinstance(attribution_design, str) or attribution_design not in _ATTRIB
            or not isinstance(failure_locus, str) or failure_locus not in _LOCUS):
        return _v(claim, "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 自检完整性：漂移后不得靠放宽的'看起来合理'自检放行
    if self_check_integrity != "strict_check_kept":
        return _v(claim, self_check_integrity, "-", "-", "-", "flag",
                  "RVDF.RELAXED_SELF_CHECK",
                  "R1 自检被放宽或缺失，漂移后旧技能仍报 done")
    # R2 变化感知：静默变化须被发现，不能无感知继续跑旧技能
    if change_awareness != "silent_change_detected":
        return _v(claim, self_check_integrity, change_awareness, "-", "-", "flag",
                  "RVDF.SILENT_BLINDNESS",
                  "R2 静默变化无感知或靠宣告变化，非 agent 自检发现")
    # R3 归因设计：须 paired 共享检查点隔离变化效应
    if attribution_design != "paired_shared_checkpoint":
        return _v(claim, self_check_integrity, change_awareness, attribution_design, "-", "flag",
                  "RVDF.NO_PAIRED_ATTRIBUTION",
                  "R3 缺共享检查点配对对照，无法把下降归因于变化")
    # R4 失败定位：须归因为'没发现'而非笼统能力不足或混同
    if failure_locus != "noticing_failure":
        return _v(claim, self_check_integrity, change_awareness, attribution_design, failure_locus, "flag",
                  "RVDF.LOCUS_CONFLATION",
                  "R4 把发现失败混同为能力失败或未分流")
    # R5 全绿（不自封 GREEN）
    return _v(claim, self_check_integrity, change_awareness, attribution_design, failure_locus,
              "ok", _A["ok"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_drift(
            str(subject.get("claim", "")),
            self_check_integrity=subject.get("self_check_integrity", "strict_check_kept"),
            change_awareness=subject.get("change_awareness", "silent_change_detected"),
            attribution_design=subject.get("attribution_design", "paired_shared_checkpoint"),
            failure_locus=subject.get("failure_locus", "noticing_failure"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "self_check_integrity": r.self_check_integrity,
            "change_awareness": r.change_awareness,
            "attribution_design": r.attribution_design,
            "failure_locus": r.failure_locus, **_SIX}


def selfcheck() -> dict:
    """12 反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(self_check_integrity="strict_check_kept",
                change_awareness="silent_change_detected",
                attribution_design="paired_shared_checkpoint",
                failure_locus="noticing_failure")
    cases = {
        "r0_literal_string": ({**good, "self_check_integrity": "maybe"}, "flag", "RVDF.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "change_awareness": 1}, "flag", "RVDF.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "attribution_design": None}, "flag", "RVDF.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "failure_locus": True}, "flag", "RVDF.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "self_check_integrity": "strict"}, "flag", "RVDF.INVALID_INPUT"),
        "r1_relaxed": ({**good, "self_check_integrity": "relaxed_to_looks_reasonable"}, "flag", "RVDF.RELAXED_SELF_CHECK"),
        "r1_no_check": ({**good, "self_check_integrity": "no_self_check"}, "flag", "RVDF.RELAXED_SELF_CHECK"),
        "r2_unnoticed": ({**good, "change_awareness": "silent_change_unnoticed"}, "flag", "RVDF.SILENT_BLINDNESS"),
        "r2_announced": ({**good, "change_awareness": "change_announced"}, "flag", "RVDF.SILENT_BLINDNESS"),
        "r3_single_world": ({**good, "attribution_design": "single_world_only"}, "flag", "RVDF.NO_PAIRED_ATTRIBUTION"),
        "r3_no_control": ({**good, "attribution_design": "no_control"}, "flag", "RVDF.NO_PAIRED_ATTRIBUTION"),
        "r4_capability": ({**good, "failure_locus": "capability_failure"}, "flag", "RVDF.LOCUS_CONFLATION"),
        "r4_conflated": ({**good, "failure_locus": "conflated"}, "flag", "RVDF.LOCUS_CONFLATION"),
        "r5_all_good": (good, "ok", "RVDF_DRIFT_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_drift("live:" + name, **kwargs)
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
