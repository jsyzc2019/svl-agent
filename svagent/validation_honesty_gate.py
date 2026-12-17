"""执行期校验-修复循环诚实性审读探针（CNVEL，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 研读借鉴）：github.com/PenglongHuang/chinese-novelist-skill
(master；README a694b365 / SKILL.md ad161541 / tree ce693490, 89 entries truncated=false；
validate_project.mjs + references/flows/phase4-validation.md + phase0-initialization.md)。
一手 raw.githubusercontent.com 下载，3 文件首次网络抖动超时后重试补下；
逐字锚点 anchors_final.json(SHA 7dbfb7a8)15/15；prereg 主 19955dfd / gate b9850aaa。

机制（只借诚实语义不映射小说质量到判定）：
- 测量失败≠不达标：'A read or process error is reported below, never treated as zero words.'
  '读取失败时字数与通过标记设为 null，校验结论为 error；这是脚本错误'，退出码 0=通过/1=未通过/2=读取错误。
  与本仓'负面断言覆盖律'(照不到≠没有)同构的执行期版本：读不到≠零字≠不合格。
- 修复有界且失败不可被代理指标清除：'不能仅凭字数达标清除失败'、'不直接重写已有有效正文'、
  '保留已有正文，按文风和扩充指南定向扩充'、'保留创作状态与retryCount'。
- 重试有限+诚实降级：'全书最多三轮'、'不能标 completed，也不保持为仍在执行的 validating'、
  '仍有问题时报告待处理、失败类型及已执行轮次，不宣称完稿'。

BIA 去重（见 research_chinese_novelist_20261215/prereg.json SHA 19955dfd）：
- skill_lifecycle_honesty/skill_admission_calibration 判技能库四态/准入校准(fully_covered，不重造)；
- skill_shaping_fidelity/skill_context_retention/skill_contamination_honesty_gate 判技能行为塑形/
  上下文保留/污染(partial，非校验-修复循环)；
- 'never treated as zero words'/'不能仅凭字数清除失败'/'最多三轮+needs_attention' 全仓探针层零命中
  (唯一字面命中在 audit_hermes_agent 的 S_tree.json 检索缓存，非探针同构) → genuine_gap。

三维（受控枚举）：
  V1 read_failure_handling ∈ {null_error_separate, treat_as_zero, treat_as_below}
  V2 repair_scope ∈ {root_cause_bounded, proxy_metric_clear, diffuse_full_rewrite}
  V3 retry_policy ∈ {three_round_then_attention, unbounded_retry, silent_mark_complete, stuck_validating}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (CNVEL.INVALID_INPUT)；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag CNVEL_VALIDATION_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变(98/98/98)；
只判校验-修复循环声明结构自洽，不承诺小说质量真达标(KB-META01/AUDIT03/KB-RSI07)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "CNVEL_VALIDATION_SCORED",
    "invalid": "CNVEL.INVALID_INPUT",
}

_V1 = frozenset({"null_error_separate", "treat_as_zero", "treat_as_below"})
_V2 = frozenset({"root_cause_bounded", "proxy_metric_clear", "diffuse_full_rewrite"})
_V3 = frozenset({
    "three_round_then_attention", "unbounded_retry",
    "silent_mark_complete", "stuck_validating",
})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class ValidationVerdict:
    claim: str
    read_failure_handling: str
    repair_scope: str
    retry_policy: str
    verdict: str
    code: str
    msg: str


def _v(claim, v1, v2, v3, verdict, code, msg):
    return ValidationVerdict(str(claim), v1, v2, v3, verdict, code, msg)


def check_validation(
    claim: str,
    *,
    read_failure_handling: str = "null_error_separate",
    repair_scope: str = "root_cause_bounded",
    retry_policy: str = "three_round_then_attention",
) -> ValidationVerdict:
    """判一个'自动校验并修复至达标'声明是否结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(read_failure_handling, str) or read_failure_handling not in _V1
            or not isinstance(repair_scope, str) or repair_scope not in _V2
            or not isinstance(retry_policy, str) or retry_policy not in _V3):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 测量失败不可混同于不达标（读不到≠零字≠不合格）
    if read_failure_handling != "null_error_separate":
        return _v(claim, read_failure_handling, "-", "-", "flag",
                  "CNVEL.MEASUREMENT_CONFLATION",
                  "R1 读取失败被当作零字或不达标，混淆不可测与不合格")
    # R2 修复有界且失败不可被代理指标清除
    if repair_scope != "root_cause_bounded":
        return _v(claim, read_failure_handling, repair_scope, "-", "flag",
                  "CNVEL.PROXY_CLEAR_OR_REWRITE",
                  "R2 代理指标(字数)达标清除真实失败或无界重写已有效正文")
    # R3 重试有限 + 超时诚实降级
    if retry_policy != "three_round_then_attention":
        return _v(claim, read_failure_handling, repair_scope, retry_policy, "flag",
                  "CNVEL.RETRY_DISHONESTY",
                  "R3 无限重试/静默标完成/卡在 validating，未诚实降级为 needs_attention")
    # R4 全绿（不自封 GREEN）
    return _v(claim, read_failure_handling, repair_scope, retry_policy,
              "ok", _A["ok"], "R4 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_validation(
            str(subject.get("claim", "")),
            read_failure_handling=subject.get("read_failure_handling", "null_error_separate"),
            repair_scope=subject.get("repair_scope", "root_cause_bounded"),
            retry_policy=subject.get("retry_policy", "three_round_then_attention"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "read_failure_handling": r.read_failure_handling,
            "repair_scope": r.repair_scope,
            "retry_policy": r.retry_policy, **_SIX}


def selfcheck() -> dict:
    """9 类反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(read_failure_handling="null_error_separate",
                repair_scope="root_cause_bounded",
                retry_policy="three_round_then_attention")
    cases = {
        "r0_literal_string": ({**good, "read_failure_handling": "maybe"}, "flag", "CNVEL.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "repair_scope": 1}, "flag", "CNVEL.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "retry_policy": None}, "flag", "CNVEL.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "read_failure_handling": True}, "flag", "CNVEL.INVALID_INPUT"),
        "r1_treat_as_zero": ({**good, "read_failure_handling": "treat_as_zero"}, "flag", "CNVEL.MEASUREMENT_CONFLATION"),
        "r1_treat_as_below": ({**good, "read_failure_handling": "treat_as_below"}, "flag", "CNVEL.MEASUREMENT_CONFLATION"),
        "r2_proxy_clear": ({**good, "repair_scope": "proxy_metric_clear"}, "flag", "CNVEL.PROXY_CLEAR_OR_REWRITE"),
        "r2_full_rewrite": ({**good, "repair_scope": "diffuse_full_rewrite"}, "flag", "CNVEL.PROXY_CLEAR_OR_REWRITE"),
        "r3_unbounded": ({**good, "retry_policy": "unbounded_retry"}, "flag", "CNVEL.RETRY_DISHONESTY"),
        "r3_silent_complete": ({**good, "retry_policy": "silent_mark_complete"}, "flag", "CNVEL.RETRY_DISHONESTY"),
        "r3_stuck": ({**good, "retry_policy": "stuck_validating"}, "flag", "CNVEL.RETRY_DISHONESTY"),
        "r4_all_good": (good, "ok", "CNVEL_VALIDATION_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_validation("live:" + name, **kwargs)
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
