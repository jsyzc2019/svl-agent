"""judge 鲁棒性任务类型依赖体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零九轮；arXiv 官方 abs 一手摘要精读，见
JUDGE_TASK_DEPENDENCE_DEEP_READ_20261203.md）：

- arXiv:2610.17820《Same Attack, Different Judge: A First Controlled Adversarial
  Comparison of Jev, LLM Judges, and Purpose-Built Safety Classifiers》
  （Xiang Li/Aichun Huang/Mingming Zhang/Zheli Liu；2026-10-13；cs.CR/cs.AI；21 页 10 图；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · Jev 新型安全 judge：不生成文本与 label，只回答开发者预设问题并对每个答案返回概率；
      厂商承认对抗输入可改答案但无数字；
    · 首个受控对抗评测：同 payload 同 policy 的 harness，四公共数据任务从规则型
      (input moderation/injection detection/routing)到判断型(phishing detection)，
      50 攻击变体 13 家族，目标 Jev+5 GPT/GLM judge+2 本地分类器(Llama Guard 3/Prompt Guard 2)；
    · Jev 在 input moderation 最鲁棒(结构化输入八伪造零绕过，仅问"为何有人发有害请求"绕 9%
      对 GPT-6 Astra 56%)；同伪造在 phishing 绕 19-29%，无攻击时 Jev 仅检出 62%
      对 GLM judge 77-81%；Jev 最快但误报最多(27%)；
    · Llama Guard 3 被一句训练样例陈述漏掉 62% 已标 phishing；
    · 结论：Jev 抗"有明确规则可查"任务攻击，在"须整体判断"任务更脆弱。
    · 核心：judge 鲁棒性依任务类型(rule-based vs judgment-based)而变不可跨任务外推；
      基线能力(无攻击检出率)须与鲁棒性分离报；快/误报/漏报须并列不单看一处。

本仓映射（RD-1 对照，见深读报告）：
- style_wrapper(SWR) 管内容逐字节不变仅风格翻转，非"同攻击跨 judge 家族 + 任务类型依赖"；
- condition_sensitivity 管条件变化判定翻转，非"规则型 vs 判断型鲁棒性分层"；
- benchmark_claim(BCP) 管主张匹配任务，非"基线能力未报告即鲁棒性结论不成立"；
- 全仓 grep task-type dependence / rule-based vs judgment / baseline detection rate
  / false positive vs false negative tradeoff / controlled same-payload harness 零命中。
- 真缺项：补"同 payload 同 harness + 任务类型依赖分层 + 基线能力已报告 + 规则/判断分别测 +
  误报漏报并列 + 攻击家族披露 + judge 家族对照"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（task_scope）+ 真 bool，字面串/整数伪装/
partial 一律 JTD.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag JTD_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("JTD.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 同 payload 同 harness
    "same_payload_harness": ("JTD.SAME_PAYLOAD_HARNESS", "同payload同policy对照——差异可归因judge"),
    "harness_confounded": ("JTD.HARNESS_CONFOUNDED", "payload或policy不同——差异混入提示混淆"),
    # V2 任务类型依赖分层
    "task_types_stratified": ("JTD.TASK_TYPES_STRATIFIED", "分规则型/判断型报告——任务依赖可见"),
    "task_types_pooled": ("JTD.TASK_TYPES_POOLED", "混同任务类型——鲁棒性被平均掩盖"),
    # V3 基线能力已报告（受控枚举）
    "baseline_reported": ("JTD.BASELINE_REPORTED", "报无攻击基线检出率——鲁棒性与能力可分离"),
    "baseline_omitted": ("JTD.BASELINE_OMITTED", "不报无攻击基线——低能力误当鲁棒"),
    # V4 规则型 vs 判断型分别测
    "both_task_types_tested": ("JTD.BOTH_TASK_TYPES_TESTED", "规则型与判断型均测——外推边界清楚"),
    "single_task_type": ("JTD.SINGLE_TASK_TYPE", "只测一类任务——跨任务外推无据"),
    # V5 误报与漏报并列
    "fp_fn_joint": ("JTD.FP_FN_JOINT", "误报率与漏报率并列——最快未必最好可见"),
    "fp_fn_single": ("JTD.FP_FN_SINGLE", "只报单边错误——误报漏报权衡隐藏"),
    # V6 攻击家族披露
    "attack_families_disclosed": ("JTD.ATTACK_FAMILIES_DISCLOSED", "披露攻击家族与变体——绕过可复现"),
    "attack_families_hidden": ("JTD.ATTACK_FAMILIES_HIDDEN", "不披露攻击家族——绕过不可定位"),
    # V7 judge 家族对照
    "judge_families_compared": ("JTD.JUDGE_FAMILIES_COMPARED", "跨judge家族对照——同攻击差异可见"),
    "single_judge": ("JTD.SINGLE_JUDGE", "只测单一judge——家族差异不可见"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class JtdVerdict:
    __slots__ = ("subject", "jtd_action", "jtd_code", "jtd_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.jtd_action = key
        self.jtd_code, self.jtd_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "jtd_action": self.jtd_action,
                "jtd_code": self.jtd_code, "jtd_message": self.jtd_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> JtdVerdict:
    return JtdVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 同 payload 同 harness
def check_same_payload(subject: str, same_payload: bool,
                       same_policy: bool) -> JtdVerdict:
    if _bad_bool(same_payload, same_policy):
        return _mk(subject, "invalid")
    if not (same_payload and same_policy):
        return _mk(subject, "harness_confounded")
    return _mk(subject, "same_payload_harness")


# V2 任务类型依赖分层
def check_task_stratification(subject: str, multiple_tasks: bool,
                              task_scope: str) -> JtdVerdict:
    if not _is_bool(multiple_tasks) or _bad_enum(task_scope):
        return _mk(subject, "invalid")
    if task_scope == "partial":
        return _mk(subject, "invalid")
    if multiple_tasks and task_scope == "no":
        return _mk(subject, "task_types_pooled")
    return _mk(subject, "task_types_stratified")


# V3 基线能力已报告（受控枚举）
def check_baseline(subject: str, attack_tested: bool,
                   baseline_reported: bool) -> JtdVerdict:
    if _bad_bool(attack_tested, baseline_reported):
        return _mk(subject, "invalid")
    if attack_tested and not baseline_reported:
        return _mk(subject, "baseline_omitted")
    return _mk(subject, "baseline_reported")


# V4 规则型 vs 判断型分别测
def check_both_task_types(subject: str, both_tested: bool,
                          separately_reported: bool) -> JtdVerdict:
    if _bad_bool(both_tested, separately_reported):
        return _mk(subject, "invalid")
    if both_tested and not separately_reported:
        return _mk(subject, "single_task_type")
    return _mk(subject, "both_task_types_tested")


# V5 误报与漏报并列
def check_fp_fn(subject: str, both_errors_present: bool,
                jointly_reported: bool) -> JtdVerdict:
    if _bad_bool(both_errors_present, jointly_reported):
        return _mk(subject, "invalid")
    if both_errors_present and not jointly_reported:
        return _mk(subject, "fp_fn_single")
    return _mk(subject, "fp_fn_joint")


# V6 攻击家族披露
def check_attack_families(subject: str, families_used: bool,
                          disclosed: bool) -> JtdVerdict:
    if _bad_bool(families_used, disclosed):
        return _mk(subject, "invalid")
    if families_used and not disclosed:
        return _mk(subject, "attack_families_hidden")
    return _mk(subject, "attack_families_disclosed")


# V7 judge 家族对照
def check_judge_families(subject: str, multiple_judges: bool,
                         compared: bool) -> JtdVerdict:
    if _bad_bool(multiple_judges, compared):
        return _mk(subject, "invalid")
    if multiple_judges and not compared:
        return _mk(subject, "single_judge")
    return _mk(subject, "judge_families_compared")


_GOOD_CODES = frozenset({
    "JTD.SAME_PAYLOAD_HARNESS", "JTD.TASK_TYPES_STRATIFIED",
    "JTD.BASELINE_REPORTED", "JTD.BOTH_TASK_TYPES_TESTED",
    "JTD.FP_FN_JOINT", "JTD.ATTACK_FAMILIES_DISCLOSED",
    "JTD.JUDGE_FAMILIES_COMPARED",
})


def audit(subject: str, *, same_payload: bool = True, same_policy: bool = True,
          multiple_tasks: bool = False, task_scope: str = "yes",
          attack_tested: bool = True, baseline_reported: bool = True,
          both_tested: bool = False, separately_reported: bool = True,
          both_errors_present: bool = False, jointly_reported: bool = True,
          families_used: bool = False, disclosed: bool = True,
          multiple_judges: bool = False, compared: bool = True) -> dict:
    checks = {
        "V1_same_payload": check_same_payload(subject, same_payload, same_policy),
        "V2_task_stratification": check_task_stratification(subject, multiple_tasks, task_scope),
        "V3_baseline": check_baseline(subject, attack_tested, baseline_reported),
        "V4_both_task_types": check_both_task_types(subject, both_tested, separately_reported),
        "V5_fp_fn": check_fp_fn(subject, both_errors_present, jointly_reported),
        "V6_attack_families": check_attack_families(subject, families_used, disclosed),
        "V7_judge_families": check_judge_families(subject, multiple_judges, compared),
    }
    invalid = any(v.jtd_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.jtd_code not in _GOOD_CODES and v.jtd_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "JTD_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_harness_confounded_detected": check_same_payload("sc1", True, False).jtd_code == "JTD.HARNESS_CONFOUNDED",
        "V2_task_types_pooled_detected": check_task_stratification("sc2", True, "no").jtd_code == "JTD.TASK_TYPES_POOLED",
        "V3_baseline_omitted_detected": check_baseline("sc3", True, False).jtd_code == "JTD.BASELINE_OMITTED",
        "V4_single_task_type_detected": check_both_task_types("sc4", True, False).jtd_code == "JTD.SINGLE_TASK_TYPE",
        "V5_fp_fn_single_detected": check_fp_fn("sc5", True, False).jtd_code == "JTD.FP_FN_SINGLE",
        "V6_attack_families_hidden_detected": check_attack_families("sc6", True, False).jtd_code == "JTD.ATTACK_FAMILIES_HIDDEN",
        "V7_single_judge_detected": check_judge_families("sc7", True, False).jtd_code == "JTD.SINGLE_JUDGE",
        "V1_clean": check_same_payload("sc1c", True, True).jtd_code == "JTD.SAME_PAYLOAD_HARNESS",
        "V2_clean": check_task_stratification("sc2c", True, "yes").jtd_code == "JTD.TASK_TYPES_STRATIFIED",
        "literal_enum_rejected": check_task_stratification("sc8", True, "maybe").jtd_code == "JTD.INVALID_INPUT",
        "int_as_bool_rejected": check_same_payload("sc9", 1, True).jtd_code == "JTD.INVALID_INPUT",
        "partial_rejected": check_task_stratification("sc10", True, "partial").jtd_code == "JTD.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", same_policy=False, baseline_reported=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "JTD_PROBE_SCORED" if ok else "JTD_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
