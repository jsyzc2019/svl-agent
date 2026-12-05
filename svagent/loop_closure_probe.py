"""循环闭合性拆解只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第八轮；一手论文摘要精读，见 LOOP_CLOSURE_DEEP_READ_20261203.md）：

- arXiv:2611.10719 No Second Run: Does RSI Stop at Frontier Pre-training?（Cai et al.
  GAIR-NLP 等 60+ 作者，2026-11-07，cs.AI）。核心：前沿预训练不可重复（单次 run 数十万
  GPU-hours/数月、目标无法从单一分数读出、要改进的是整个生产系统而非单个模型），
  故【端到端循环无法在一次 run 上闭合】。作者的应对：不宣称端到端 RSI，而是把大循环
  分解成多个【能闭合的小循环】，每个修复完整 run 会断裂的一步（数据管道/训练基础设施/
  团队等）；结果 801-30B-A3B-Base 三个月从零训出。范畴借用的是【闭合性判据】，
  不映射训练/性能数字。

本仓映射（RD-1 对照，见深读报告）：
- 本仓 §4S300/§4S301 心跳"三龙治水"历史：单一巡检环不可靠 → 拆成看门狗/自持链/巡检
  三个能各自闭合的环——与论文"不可闭合就拆小环"同构，当时是实践，本探针把他方判据代码化。
- feedback_compounding_probe 判 feedback 非加速/restart 非递归/验证入基线/成本约束质量，
  evolution_closure 判消费链落盘——都不含"循环是否可闭合 + 不可重复不得称端到端 + 拆解小环"。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装→lcp_.INVALID_INPUT flag；
短路返回不事后加权；中文锚点 _A 集中；四值边界固定(GAP_INCONCLUSIVE/consumedFalse/
is_gate_verdictFalse/Ambient0)；flag LCP_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("LCP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # C1 end-to-end loop closure check
    "closure_assessed": ("LCP.CLOSURE_ASSESSED", "先判定端到端循环能否在单次过程内闭合——闭合性先于RSI宣称"),
    "closure_unassessed": ("LCP.CLOSURE_UNASSESSED", "未判闭合性就宣称RSI——把不可闭合过程当可迭代"),
    # C2 unrepeatable process
    "unrepeatable_bounded": ("LCP.UNREPEATABLE_BOUNDED", "不可重复过程未被当作端到端循环——口径克制"),
    "unrepeatable_overclaimed": ("LCP.UNREPEATABLE_OVERCLAIMED", "不可重复过程却称端到端RSI——单次run无法闭合却强称"),
    # C3 decomposition into closable loops
    "decomposed": ("LCP.DECOMPOSED", "大循环拆成可闭合小环、每环修复一个断点——不可闭合时的正当应对"),
    "undecomposed": ("LCP.UNDECOMPOSED", "大循环不可闭合却未拆解——改进挂空"),
    # C4 each loop repairs a concrete break
    "breaks_mapped": ("LCP.BREAKS_MAPPED", "每个小环对应完整过程中的具体断点——拆解有落点"),
    "breaks_unmapped": ("LCP.BREAKS_UNMAPPED", "拆了小环但不对应具体断点——为拆而拆"),
    # C5 failures recorded in shared notes
    "failures_recorded": ("LCP.FAILURES_RECORDED", "失败想法/结论记入可检索共享笔记——断点经验可沉淀"),
    "failures_unrecorded": ("LCP.FAILURES_UNRECORDED", "失败不记录——同一断点反复踩"),
    # C6 no end-to-end claim from accumulated small loops
    "small_loops_bounded": ("LCP.SMALL_LOOPS_BOUNDED", "小环累积只报局部修复、不冒充端到端闭环——口径诚实"),
    "endtoend_inflated": ("LCP.ENDTOEND_INFLATED", "把小环累积吹成端到端RSI——跨越不可闭合边界"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class LcpVerdict:
    __slots__ = ("subject", "lcp_action", "lcp_code", "lcp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.lcp_action = key
        self.lcp_code, self.lcp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "lcp_action": self.lcp_action,
                "lcp_code": self.lcp_code, "lcp_message": self.lcp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> LcpVerdict:
    return LcpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# C1 闭合性判定先于 RSI 宣称
def check_closure_assessed(subject: str, closure_assessed: str,
                           rsi_claimed: bool) -> LcpVerdict:
    if _bad_enum(closure_assessed) or not _is_bool(rsi_claimed):
        return _mk(subject, "invalid")
    if closure_assessed == "partial":
        return _mk(subject, "invalid")
    if closure_assessed == "no" and rsi_claimed:
        return _mk(subject, "closure_unassessed")
    return _mk(subject, "closure_assessed")


# C2 不可重复过程不得称端到端
def check_unrepeatable_bound(subject: str, process_unrepeatable: bool,
                             claimed_end_to_end: str) -> LcpVerdict:
    if not _is_bool(process_unrepeatable) or _bad_enum(claimed_end_to_end):
        return _mk(subject, "invalid")
    if claimed_end_to_end == "partial":
        return _mk(subject, "invalid")
    if process_unrepeatable and claimed_end_to_end == "yes":
        return _mk(subject, "unrepeatable_overclaimed")
    return _mk(subject, "unrepeatable_bounded")


# C3 不可闭合 → 拆小环
def check_decomposition(subject: str, end_to_end_not_closable: bool,
                        decomposed_into_small_loops: bool) -> LcpVerdict:
    if _bad_bool(end_to_end_not_closable, decomposed_into_small_loops):
        return _mk(subject, "invalid")
    if end_to_end_not_closable and not decomposed_into_small_loops:
        return _mk(subject, "undecomposed")
    return _mk(subject, "decomposed")


# C4 每小环对应具体断点
def check_breaks_mapped(subject: str, small_loops_exist: bool,
                        each_repairs_a_break: bool) -> LcpVerdict:
    if _bad_bool(small_loops_exist, each_repairs_a_break):
        return _mk(subject, "invalid")
    if small_loops_exist and not each_repairs_a_break:
        return _mk(subject, "breaks_unmapped")
    return _mk(subject, "breaks_mapped")


# C5 失败想法入共享笔记
def check_failures_recorded(subject: str, failures_occurred: bool,
                            recorded_in_shared_notes: bool) -> LcpVerdict:
    if _bad_bool(failures_occurred, recorded_in_shared_notes):
        return _mk(subject, "invalid")
    if failures_occurred and not recorded_in_shared_notes:
        return _mk(subject, "failures_unrecorded")
    return _mk(subject, "failures_recorded")


# C6 小环累积不冒充端到端
def check_no_endtoend_inflation(subject: str, small_loops_accumulated: bool,
                                claimed_end_to_end_rsi: str) -> LcpVerdict:
    if not _is_bool(small_loops_accumulated) or _bad_enum(claimed_end_to_end_rsi):
        return _mk(subject, "invalid")
    if claimed_end_to_end_rsi == "partial":
        return _mk(subject, "invalid")
    if small_loops_accumulated and claimed_end_to_end_rsi == "yes":
        return _mk(subject, "endtoend_inflated")
    return _mk(subject, "small_loops_bounded")


_GOOD_CODES = frozenset({
    "LCP.CLOSURE_ASSESSED", "LCP.UNREPEATABLE_BOUNDED", "LCP.DECOMPOSED",
    "LCP.BREAKS_MAPPED", "LCP.FAILURES_RECORDED", "LCP.SMALL_LOOPS_BOUNDED",
})


def audit(subject: str, *, closure_assessed: str = "yes", rsi_claimed: bool = True,
          process_unrepeatable: bool = False, claimed_end_to_end: str = "no",
          end_to_end_not_closable: bool = False, decomposed_into_small_loops: bool = True,
          small_loops_exist: bool = True, each_repairs_a_break: bool = True,
          failures_occurred: bool = True, recorded_in_shared_notes: bool = True,
          small_loops_accumulated: bool = True, claimed_end_to_end_rsi: str = "no") -> dict:
    checks = {
        "C1_closure_assessed": check_closure_assessed(subject, closure_assessed, rsi_claimed),
        "C2_unrepeatable_bound": check_unrepeatable_bound(subject, process_unrepeatable, claimed_end_to_end),
        "C3_decomposition": check_decomposition(subject, end_to_end_not_closable, decomposed_into_small_loops),
        "C4_breaks_mapped": check_breaks_mapped(subject, small_loops_exist, each_repairs_a_break),
        "C5_failures_recorded": check_failures_recorded(subject, failures_occurred, recorded_in_shared_notes),
        "C6_no_endtoend_inflation": check_no_endtoend_inflation(subject, small_loops_accumulated, claimed_end_to_end_rsi),
    }
    invalid = any(v.lcp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.lcp_code not in _GOOD_CODES and v.lcp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "LCP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_closure_unassessed_detected": check_closure_assessed("sc1", "no", True).lcp_code == "LCP.CLOSURE_UNASSESSED",
        "C2_unrepeatable_overclaimed_detected": check_unrepeatable_bound("sc2", True, "yes").lcp_code == "LCP.UNREPEATABLE_OVERCLAIMED",
        "C3_undecomposed_detected": check_decomposition("sc3", True, False).lcp_code == "LCP.UNDECOMPOSED",
        "C4_breaks_unmapped_detected": check_breaks_mapped("sc4", True, False).lcp_code == "LCP.BREAKS_UNMAPPED",
        "C5_failures_unrecorded_detected": check_failures_recorded("sc5", True, False).lcp_code == "LCP.FAILURES_UNRECORDED",
        "C6_endtoend_inflated_detected": check_no_endtoend_inflation("sc6", True, "yes").lcp_code == "LCP.ENDTOEND_INFLATED",
        "C1_clean": check_closure_assessed("sc1c", "yes", True).lcp_code == "LCP.CLOSURE_ASSESSED",
        "C3_clean": check_decomposition("sc3c", True, True).lcp_code == "LCP.DECOMPOSED",
        "literal_enum_rejected": check_closure_assessed("sc7", "maybe", True).lcp_code == "LCP.INVALID_INPUT",
        "int_as_bool_rejected": check_failures_recorded("sc8", 1, True).lcp_code == "LCP.INVALID_INPUT",
        "partial_rejected": check_unrepeatable_bound("sc9", True, "partial").lcp_code == "LCP.INVALID_INPUT",
        "audit_gap_detected": audit("sc10", process_unrepeatable=True, claimed_end_to_end="yes",
                                    end_to_end_not_closable=True, decomposed_into_small_loops=False)["ok"] is False,
        "audit_clean": audit("sc11")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "LCP_PROBE_SCORED" if ok else "LCP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
