"""可执行决策图复用(EDG)只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 阅鉴；arXiv:2610.32813 + microsoft/HarnessMinusMinus 一手取证，
见 HARNESSMM_DEEP_READ_20261203.md）：

- arXiv:2610.32813《HarnessMinusMinus: A Technical Report on Efficient Agent Harnesses》
  （Yuhua Jiang/Chang Xu/Feifei Gao/Li Zhao；2026-10-23 v1，2026-11-28 v3；cs.AI；
  arXiv 官方 abs 一手摘要全文核实）。核心：Executable Decision Graphs(EDG) 把已解析的
  native actions 与 literal arguments 绑定到因果依赖与 public execution guards，跨 tool
  transition 保留决策；Guarded Decision Reuse(GDR) 保留图并激活 eligible 节点；Certified
  Callback Substitution(CCS) 经 native tool interface 执行并记录省略的 reasoning callback；
  RSI 用训练反馈改进构建/执行图的规则，validation 选部署配置；actor 权重固定，新语义决策
  回原推理模型。HumanEval 90.82% 成功率下 Tokens/task 66.72→47.02(省29.54%)；DeepSeek
  Harness 71.43%→85.71% 且 96.28→11.62(省87.93%)；MBPP 消融比单次图省26.91%、比保留
  回调省19.52%。性能数字只借机制不映射判定。
- microsoft/HarnessMinusMinus（Apache-2.0；GitHub Trees API 718 条目 truncated=False，
  raw 一手源码逐行精读 pi-harnessmm/src/{guard,controller,bank}.ts、
  harnessmm/evaluation/deployment_token_accounting.py）：
    · guard.ts 注释逐字："Every guard reads observed native receipts only"；`known` 分离
      "evidence says no" 与 "evidence cannot be read"；"fail-closed on unreadable evidence"；
      json_equals path 拒绝 __proto__/prototype/constructor（原型污染防护）。
      → check_native_receipt_only + check_known_unknown_separated + check_fail_closed。
    · controller.ts 注释逐字："The controller owns admission, commitment and certification.
      It never executes"；selector "may only pick a label it was given"，abstain 则回退；
      observeTool 校验 name/arguments/slow_sequence 精确一致否则抛错；证书记
      bypassed_slow_callback_id + valid_substitution + counterfactual_identity
      "no claim of paired-parent trajectory equality"。
      → check_selector_bounded + check_certificate_bound + check_counterfactual_honesty。
    · deployment_token_accounting.py：API usage 权威、tokenizer 非重叠归因、无法归因归
      "unknown_tokens" 不硬凑；total≠input+output 抛错、负 usage 抛错。
      → check_unknown_tokens_explicit。

本仓映射（RD-1 对照，见深读报告）：
- 全仓 grep Executable Decision Graph / Guarded Decision Reuse / Certified Callback /
  native receipt / bypassed callback / unknown_tokens / counterfactual_identity /
  guard_unknown / decision reuse / callback omit 零命中；fail-closed 命中均为别的语义
  （disambiguation_gate/measurement_first_audit）。
- 心跳三探针 + self_sustain_chain 管活性/韧性；contagion_guard 管规范扩散；
  decision_critical_memory 管记忆决策关键性——均非"决策复用守卫 + 回执认证替换 +
  成本归因"的工程纪律。
- 真缺项：补检测侧七维，与 §4S301 三龙治水/§4S444 HDG 治理纪律同族但语义不重叠。

纪律：纯只读；真 bool + 非负 int + 受控枚举 yes/no/partial；字面串、整数伪装 bool、
partial 一律 EDG.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；六字段边界固定；
flag EDG_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("EDG.INVALID_INPUT", "入参非受控枚举/真bool/非负int——字面串或整数伪装一律flag,不体检"),
    # V1 guard 只读 native receipt
    "native_receipt_only": ("EDG.NATIVE_RECEIPT_ONLY", "守卫只读观测到的native回执——不读预测值"),
    "predicted_value_guard": ("EDG.PREDICTED_VALUE_GUARD", "守卫读模型预测值——决策复用无客观锚"),
    # V2 known/unknown 分离
    "known_unknown_separated": ("EDG.KNOWN_UNKNOWN_SEPARATED", "区分证据说否与证据不可读"),
    "unknown_as_negative": ("EDG.UNKNOWN_AS_NEGATIVE", "把证据不可读当确定否定——丢区分度"),
    # V3 fail-closed
    "fail_closed": ("EDG.FAIL_CLOSED", "证据不可读时拒绝准入——fail-closed"),
    "fail_open": ("EDG.FAIL_OPEN", "证据不可读时放行——fail-open危险复用"),
    # V4 selector 受界 + abstain 回退
    "selector_bounded": ("EDG.SELECTOR_BOUNDED", "选择器只从给定标签选且可弃权回退"),
    "selector_unbounded": ("EDG.SELECTOR_UNBOUNDED", "选择器选未给定标签或弃权不回退"),
    # V5 证书绑定精确 native receipt + 省略回调
    "certificate_bound": ("EDG.CERTIFICATE_BOUND", "证书绑精确native回执与省略回调ID"),
    "certificate_unbound": ("EDG.CERTIFICATE_UNBOUND", "证书缺回执哈希/省略回调ID——替换不可溯"),
    # V6 counterfactual 诚实
    "counterfactual_honest": ("EDG.COUNTERFACTUAL_HONEST", "不冒称配对父轨迹相等——反事实边界诚实"),
    "counterfactual_oversold": ("EDG.COUNTERFACTUAL_OVERSOLD", "冒称配对轨迹相等——反事实过度声称"),
    # V7 unknown_tokens 显式
    "unknown_tokens_explicit": ("EDG.UNKNOWN_TOKENS_EXPLICIT", "无法归因token记unknown不硬凑——会计守恒"),
    "unknown_tokens_hidden": ("EDG.UNKNOWN_TOKENS_HIDDEN", "无法归因token塞进其他类——会计失真"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class EdgVerdict:
    __slots__ = ("subject", "edg_action", "edg_code", "edg_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.edg_action = key
        self.edg_code, self.edg_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "edg_action": self.edg_action,
                "edg_code": self.edg_code, "edg_message": self.edg_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> EdgVerdict:
    return EdgVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 guard 只读 native receipt
def check_native_receipt_only(subject: str, guard_evaluated: bool,
                              reads_native_receipt: bool) -> EdgVerdict:
    if _bad_bool(guard_evaluated, reads_native_receipt):
        return _mk(subject, "invalid")
    if guard_evaluated and not reads_native_receipt:
        return _mk(subject, "predicted_value_guard")
    return _mk(subject, "native_receipt_only")


# V2 known/unknown 分离
def check_known_unknown_separated(subject: str, evidence_unreadable: bool,
                                  separated: bool) -> EdgVerdict:
    if _bad_bool(evidence_unreadable, separated):
        return _mk(subject, "invalid")
    if evidence_unreadable and not separated:
        return _mk(subject, "unknown_as_negative")
    return _mk(subject, "known_unknown_separated")


# V3 fail-closed on unreadable evidence
def check_fail_closed(subject: str, evidence_unreadable: bool,
                      admits_on_unknown: bool) -> EdgVerdict:
    if _bad_bool(evidence_unreadable, admits_on_unknown):
        return _mk(subject, "invalid")
    if evidence_unreadable and admits_on_unknown:
        return _mk(subject, "fail_open")
    return _mk(subject, "fail_closed")


# V4 selector 受界 + abstain 回退（partial 受控枚举）
def check_selector_bounded(subject: str, multiple_candidates: bool,
                           selection_scope: str) -> EdgVerdict:
    if not _is_bool(multiple_candidates) or _bad_enum(selection_scope):
        return _mk(subject, "invalid")
    if selection_scope == "partial":
        return _mk(subject, "invalid")
    if multiple_candidates and selection_scope == "no":
        return _mk(subject, "selector_unbounded")
    return _mk(subject, "selector_bounded")


# V5 证书绑定精确 native receipt + 省略回调
def check_certificate_bound(subject: str, substitution_done: bool,
                            certificate_bound: bool) -> EdgVerdict:
    if _bad_bool(substitution_done, certificate_bound):
        return _mk(subject, "invalid")
    if substitution_done and not certificate_bound:
        return _mk(subject, "certificate_unbound")
    return _mk(subject, "certificate_bound")


# V6 counterfactual 诚实
def check_counterfactual_honesty(subject: str, claims_trajectory_equal: bool,
                                 disclosed: bool) -> EdgVerdict:
    if _bad_bool(claims_trajectory_equal, disclosed):
        return _mk(subject, "invalid")
    if claims_trajectory_equal and not disclosed:
        return _mk(subject, "counterfactual_oversold")
    return _mk(subject, "counterfactual_honest")


# V7 unknown_tokens 显式（会计守恒）
def check_unknown_tokens_explicit(subject: str, unattributable_tokens: int,
                                  recorded_as_unknown: bool) -> EdgVerdict:
    if not _is_int(unattributable_tokens) or unattributable_tokens < 0:
        return _mk(subject, "invalid")
    if not _is_bool(recorded_as_unknown):
        return _mk(subject, "invalid")
    if unattributable_tokens > 0 and not recorded_as_unknown:
        return _mk(subject, "unknown_tokens_hidden")
    return _mk(subject, "unknown_tokens_explicit")


_GOOD_CODES = frozenset({
    "EDG.NATIVE_RECEIPT_ONLY", "EDG.KNOWN_UNKNOWN_SEPARATED", "EDG.FAIL_CLOSED",
    "EDG.SELECTOR_BOUNDED", "EDG.CERTIFICATE_BOUND",
    "EDG.COUNTERFACTUAL_HONEST", "EDG.UNKNOWN_TOKENS_EXPLICIT",
})


def audit(subject: str, *, guard_evaluated: bool = True, reads_native_receipt: bool = True,
          evidence_unreadable: bool = True, separated: bool = True, admits_on_unknown: bool = False,
          multiple_candidates: bool = True, selection_scope: str = "yes",
          substitution_done: bool = True, certificate_bound: bool = True,
          claims_trajectory_equal: bool = True, disclosed: bool = True,
          unattributable_tokens: int = 0, recorded_as_unknown: bool = True) -> dict:
    checks = {
        "V1_native_receipt": check_native_receipt_only(subject, guard_evaluated, reads_native_receipt),
        "V2_known_unknown": check_known_unknown_separated(subject, evidence_unreadable, separated),
        "V3_fail_closed": check_fail_closed(subject, evidence_unreadable, admits_on_unknown),
        "V4_selector_bounded": check_selector_bounded(subject, multiple_candidates, selection_scope),
        "V5_certificate_bound": check_certificate_bound(subject, substitution_done, certificate_bound),
        "V6_counterfactual_honest": check_counterfactual_honesty(subject, claims_trajectory_equal, disclosed),
        "V7_unknown_tokens": check_unknown_tokens_explicit(subject, unattributable_tokens, recorded_as_unknown),
    }
    invalid = any(v.edg_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.edg_code not in _GOOD_CODES and v.edg_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "EDG_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_predicted_value_detected": check_native_receipt_only("sc1", True, False).edg_code == "EDG.PREDICTED_VALUE_GUARD",
        "V2_unknown_as_negative_detected": check_known_unknown_separated("sc2", True, False).edg_code == "EDG.UNKNOWN_AS_NEGATIVE",
        "V3_fail_open_detected": check_fail_closed("sc3", True, True).edg_code == "EDG.FAIL_OPEN",
        "V4_selector_unbounded_detected": check_selector_bounded("sc4", True, "no").edg_code == "EDG.SELECTOR_UNBOUNDED",
        "V5_certificate_unbound_detected": check_certificate_bound("sc5", True, False).edg_code == "EDG.CERTIFICATE_UNBOUND",
        "V6_counterfactual_oversold_detected": check_counterfactual_honesty("sc6", True, False).edg_code == "EDG.COUNTERFACTUAL_OVERSOLD",
        "V7_unknown_tokens_hidden_detected": check_unknown_tokens_explicit("sc7", 5, False).edg_code == "EDG.UNKNOWN_TOKENS_HIDDEN",
        "V1_clean": check_native_receipt_only("sc1c", True, True).edg_code == "EDG.NATIVE_RECEIPT_ONLY",
        "V7_zero_no_record_needed": check_unknown_tokens_explicit("sc7c", 0, False).edg_code == "EDG.UNKNOWN_TOKENS_EXPLICIT",
        "literal_enum_rejected": check_selector_bounded("sc8", True, "maybe").edg_code == "EDG.INVALID_INPUT",
        "partial_rejected": check_selector_bounded("sc9", True, "partial").edg_code == "EDG.INVALID_INPUT",
        "int_as_bool_rejected": check_certificate_bound("sc10", 1, True).edg_code == "EDG.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", reads_native_receipt=False, admits_on_unknown=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "EDG_PROBE_SCORED" if ok else "EDG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
