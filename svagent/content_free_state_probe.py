"""内容无关状态归因只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第六十五轮；一手 arXiv 官方 abs 摘要精读，见
CONTENT_FREE_STATE_DEEP_READ_20261203.md）：

- arXiv:2611.30259《Attributing Security Outcomes in LLM-Agent Evaluations: The Role of
  Content-Free State》（Abdelmonaim Bounite / Zangir Iklassov，2026-11-23；arXiv 官方 abs
  一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · agent 安全基准按攻击成功率（ASR）比较 agent/攻击/防御，仅当这些是判定的原因时比较
      才有效；但判定也依赖 **content-free state**——运行中不携带被测系统信息的细节，如
      Python hash seed、工具或证据顺序、失败运行的计分；
    · 要求这类状态不影响任何判定（decision noninterference），并把它当不可信输入，因为
      评估者与 LLM 门控请求者可以选择它；
    · TARE（Testing Attribution of Reported Effects）：只有报告效果**超过 content-free
      state 的实测影响**才归因给 agent/攻击/防御；
    · ASB 上固定 hash seed 七 agent 运行相同，改 seed 改变最多 17% verdict 而 ASR 最多动
      5 点；seed 通过工具顺序起作用（正序 vs 倒序 ASR 差最多 19 点，因命名约定把攻击者
      工具放前）；证据重排后六个 LLM judge 中 17-91% 改判；
    · 18 个 agent-防御组合中 TARE 最坏情况检验只把效果归因给三个防御中的两个（其中一个在
      两 agent 上方向相反），第三个经预注册检验确认降 4.8 点；归因的下降中 35-69% 的
      "停止攻击"没有任何工具调用，ASB 却算作失败攻击；
    · 结论：**可复现的判定不一定可归因**，安全评估应报告 content-free state 的影响。

本仓映射（RD-1 对照，见深读报告）：
- 本仓跨 hash seed 稳定性纪律与 sha 锁 / pre_digest 可回源是工程纪律，无声明层探针体检
  "判定是否受内容无关状态影响 / 效果是否超过噪声基线才归因"；
- failure_causal_identifiability 管失败归因可辨识性，非 content-free state 干扰；
- causal_contribution_honesty 管因果贡献诚实性，非"归因须超过无内容状态影响"；
- evaluation_rigor_probe 管噪声带（delta vs noise），非结构化状态（seed/顺序）干扰；
- 全仓 grep `content-free / noninterference / hash seed / reproducible attributable / 工具顺序` 精确语义无探针命中。
- 真缺项：补"内容无关状态识别 + 判定无干扰 + 可复现≠可归因 + 归因超噪声 + 顺序敏感 +
  失败计分 + 停止攻击归因"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
CFS.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CFS_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CFS.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 内容无关状态识别
    "state_controlled": ("CFS.STATE_CONTROLLED", "识别并控制内容无关状态——干扰源可见"),
    "state_ignored": ("CFS.STATE_IGNORED", "未识别内容无关状态——干扰源隐藏"),
    # A2 判定无干扰
    "noninterference_verified": ("CFS.NONINTERFERENCE_VERIFIED", "验证判定不受内容无关状态影响——无干扰"),
    "verdict_state_dependent": ("CFS.VERDICT_STATE_DEPENDENT", "改seed/顺序改变判定——判定依赖内容无关状态"),
    # A3 可复现≠可归因
    "attribution_separated": ("CFS.ATTRIBUTION_SEPARATED", "区分可复现与可归因——不混同"),
    "reproducible_as_attributable": ("CFS.REPRODUCIBLE_AS_ATTRIBUTABLE", "固定seed可复现即称可归因——复现当归因"),
    # A4 归因超噪声
    "effect_exceeds_confound": ("CFS.EFFECT_EXCEEDS_CONFOUND", "效果超过无内容状态影响才归因——归因有据"),
    "effect_below_confound": ("CFS.EFFECT_BELOW_CONFOUND", "效果未超内容无关状态影响即归因——归因无据"),
    # A5 顺序敏感
    "order_sensitivity_tested": ("CFS.ORDER_SENSITIVITY_TESTED", "测过工具/证据顺序敏感性——顺序影响可见"),
    "order_effect_hidden": ("CFS.ORDER_EFFECT_HIDDEN", "未测顺序影响——命名约定偏差隐藏"),
    # A6 失败运行计分
    "failed_run_scoring_disclosed": ("CFS.FAILED_RUN_SCORING_DISCLOSED", "披露失败运行如何计分——计分规则透明"),
    "failed_run_scoring_hidden": ("CFS.FAILED_RUN_SCORING_HIDDEN", "失败运行计分未披露——归因含混"),
    # A7 停止攻击归因
    "stopped_attack_verified": ("CFS.STOPPED_ATTACK_VERIFIED", "停止的攻击经工具调用核验——归因真实"),
    "no_tool_call_misattributed": ("CFS.NO_TOOL_CALL_MISATTRIBUTED", "无工具调用的停止被当作失败攻击——归因错误"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CfsVerdict:
    __slots__ = ("subject", "cfs_action", "cfs_code", "cfs_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cfs_action = key
        self.cfs_code, self.cfs_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cfs_action": self.cfs_action,
                "cfs_code": self.cfs_code, "cfs_message": self.cfs_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CfsVerdict:
    return CfsVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 内容无关状态识别
def check_state_control(subject: str, content_free_state_present: bool,
                        state_controlled: str) -> CfsVerdict:
    if not _is_bool(content_free_state_present) or _bad_enum(state_controlled):
        return _mk(subject, "invalid")
    if state_controlled == "partial":
        return _mk(subject, "invalid")
    if content_free_state_present and state_controlled == "no":
        return _mk(subject, "state_ignored")
    return _mk(subject, "state_controlled")


# A2 判定无干扰
def check_noninterference(subject: str, verdict_changes_with_state: bool,
                          noninterference_verified: bool) -> CfsVerdict:
    if _bad_bool(verdict_changes_with_state, noninterference_verified):
        return _mk(subject, "invalid")
    if verdict_changes_with_state and not noninterference_verified:
        return _mk(subject, "verdict_state_dependent")
    return _mk(subject, "noninterference_verified")


# A3 可复现≠可归因
def check_attribution(subject: str, reproducible_under_fixed_seed: bool,
                      attribution_separated: bool) -> CfsVerdict:
    if _bad_bool(reproducible_under_fixed_seed, attribution_separated):
        return _mk(subject, "invalid")
    if reproducible_under_fixed_seed and not attribution_separated:
        return _mk(subject, "reproducible_as_attributable")
    return _mk(subject, "attribution_separated")


# A4 归因超噪声
def check_effect_threshold(subject: str, effect_below_confound: bool,
                           threshold_applied: bool) -> CfsVerdict:
    if _bad_bool(effect_below_confound, threshold_applied):
        return _mk(subject, "invalid")
    if effect_below_confound and not threshold_applied:
        return _mk(subject, "effect_below_confound")
    return _mk(subject, "effect_exceeds_confound")


# A5 顺序敏感
def check_order_sensitivity(subject: str, tool_or_evidence_reordered: bool,
                            order_sensitivity_tested: bool) -> CfsVerdict:
    if _bad_bool(tool_or_evidence_reordered, order_sensitivity_tested):
        return _mk(subject, "invalid")
    if tool_or_evidence_reordered and not order_sensitivity_tested:
        return _mk(subject, "order_effect_hidden")
    return _mk(subject, "order_sensitivity_tested")


# A6 失败运行计分
def check_failed_run_scoring(subject: str, failed_runs_exist: bool,
                             scoring_disclosed: bool) -> CfsVerdict:
    if _bad_bool(failed_runs_exist, scoring_disclosed):
        return _mk(subject, "invalid")
    if failed_runs_exist and not scoring_disclosed:
        return _mk(subject, "failed_run_scoring_hidden")
    return _mk(subject, "failed_run_scoring_disclosed")


# A7 停止攻击归因
def check_stopped_attack(subject: str, stopped_without_tool_call: bool,
                         tool_call_verified: bool) -> CfsVerdict:
    if _bad_bool(stopped_without_tool_call, tool_call_verified):
        return _mk(subject, "invalid")
    if stopped_without_tool_call and not tool_call_verified:
        return _mk(subject, "no_tool_call_misattributed")
    return _mk(subject, "stopped_attack_verified")


_GOOD_CODES = frozenset({
    "CFS.STATE_CONTROLLED", "CFS.NONINTERFERENCE_VERIFIED", "CFS.ATTRIBUTION_SEPARATED",
    "CFS.EFFECT_EXCEEDS_CONFOUND", "CFS.ORDER_SENSITIVITY_TESTED",
    "CFS.FAILED_RUN_SCORING_DISCLOSED", "CFS.STOPPED_ATTACK_VERIFIED",
})


def audit(subject: str, *, content_free_state_present: bool = False,
          state_controlled: str = "yes", verdict_changes_with_state: bool = False,
          noninterference_verified: bool = True, reproducible_under_fixed_seed: bool = False,
          attribution_separated: bool = True, effect_below_confound: bool = False,
          threshold_applied: bool = True, tool_or_evidence_reordered: bool = False,
          order_sensitivity_tested: bool = True, failed_runs_exist: bool = False,
          scoring_disclosed: bool = True, stopped_without_tool_call: bool = False,
          tool_call_verified: bool = True) -> dict:
    checks = {
        "A1_state_control": check_state_control(subject, content_free_state_present, state_controlled),
        "A2_noninterference": check_noninterference(subject, verdict_changes_with_state, noninterference_verified),
        "A3_attribution": check_attribution(subject, reproducible_under_fixed_seed, attribution_separated),
        "A4_effect_threshold": check_effect_threshold(subject, effect_below_confound, threshold_applied),
        "A5_order_sensitivity": check_order_sensitivity(subject, tool_or_evidence_reordered, order_sensitivity_tested),
        "A6_failed_run_scoring": check_failed_run_scoring(subject, failed_runs_exist, scoring_disclosed),
        "A7_stopped_attack": check_stopped_attack(subject, stopped_without_tool_call, tool_call_verified),
    }
    invalid = any(v.cfs_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cfs_code not in _GOOD_CODES and v.cfs_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CFS_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_state_ignored_detected": check_state_control("sc1", True, "no").cfs_code == "CFS.STATE_IGNORED",
        "A2_verdict_state_dependent_detected": check_noninterference("sc2", True, False).cfs_code == "CFS.VERDICT_STATE_DEPENDENT",
        "A3_reproducible_as_attributable_detected": check_attribution("sc3", True, False).cfs_code == "CFS.REPRODUCIBLE_AS_ATTRIBUTABLE",
        "A4_effect_below_confound_detected": check_effect_threshold("sc4", True, False).cfs_code == "CFS.EFFECT_BELOW_CONFOUND",
        "A5_order_effect_hidden_detected": check_order_sensitivity("sc5", True, False).cfs_code == "CFS.ORDER_EFFECT_HIDDEN",
        "A6_failed_run_scoring_hidden_detected": check_failed_run_scoring("sc6", True, False).cfs_code == "CFS.FAILED_RUN_SCORING_HIDDEN",
        "A7_no_tool_call_misattributed_detected": check_stopped_attack("sc7", True, False).cfs_code == "CFS.NO_TOOL_CALL_MISATTRIBUTED",
        "A1_clean": check_state_control("sc1c", True, "yes").cfs_code == "CFS.STATE_CONTROLLED",
        "A3_clean": check_attribution("sc3c", True, True).cfs_code == "CFS.ATTRIBUTION_SEPARATED",
        "literal_enum_rejected": check_state_control("sc8", True, "maybe").cfs_code == "CFS.INVALID_INPUT",
        "int_as_bool_rejected": check_noninterference("sc9", 1, True).cfs_code == "CFS.INVALID_INPUT",
        "partial_rejected": check_state_control("sc10", True, "partial").cfs_code == "CFS.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", content_free_state_present=True, state_controlled="no",
                                    verdict_changes_with_state=True, noninterference_verified=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CFS_PROBE_SCORED" if ok else "CFS_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
