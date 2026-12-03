"""Self-Refine 迭代精修完整性（SRI）只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 阅鉴 madaan/self-refine 官方仓库，用户给 URL 截断为 self-re，
按唯一匹配 madaan/self-refine 取证）：
一手取证见 SELF_REFINE_INTEGRITY_DEEP_READ_20261203.md。
官方仓库 madaan/self-refine（Aman Madaan 等 NeurIPS 2023，arXiv:2303.17651，
HEAD 9a206d41，pushed 2024-10-04，Trees 219 条 truncated=False），raw 精读：
- src/acronym/run_mcts.py：Self-Refine 的 MCTS 变体（唯一把迭代精修做成搜索树的文件）：
  · TreeNode.visits 从 1 起（避免除零），value 沿父链 backpropagate；
  · select() 用 UCB1 = weighted_sum(normalize_scores(child))/child.visits
    + C*sqrt(log(node.visits)/child.visits)——探索项随父访问数增长；
  · normalize_scores() 显式排除 "Total score" 键——只用 5 个成分分数归一，
    防聚合总分与成分分在加权求和里重复计分；
  · weights 字典显式声明 5 维权重(0.2/0.2/0.3/0.2/0.1)，非隐式；
  · expand() 用 expanded_nodes_cache 去重：新候选若已在 cache 就重新生成，
    防迭代原地打转生成重复节点；
  · 最终 dfs() 用 Total score 取叶子最大值 —— **选择判据(UCB1) 与
    交付判据(Total score) 分离**：树内导航为探索，最终交付为质量最大化。
- src/gsm/feedback.py vs feedback_no_update.py：一对消融对照：
  · feedback.py 的 update_prompt() 把(solution,feedback,improved_soln)回写进 prompt，
    把本轮改进示例喂给下一轮（自我强化/示例污染风险）；
  · feedback_no_update.py 去掉 update_prompt，只做单轮反馈不回写——干净对照；
  · 二者并置说明"反馈样本是否回写上下文"须显式披露，否则改进来源不可归因。
- src/gsm/gsm_selfref_eval.py：attempt_to_acc[i] 逐轮准确率曲线；
  只在 iter_idx>0 且 prev_accuracy==0 且 is_corr==1 时写 report（错误→正确的转化案例），
  并把 timeout(1) 套在 exec(solution) 上防死循环；
  每轮 accuracy 一旦正确就把 iter_idx>=当前都置 1 并 break（单调化清理）。

本仓映射（RD-2 对照，见深读报告）：
- 已覆盖不重复：feedback_compounding_probe(§4S305 反馈复合/赢家诅咒)、
  feedback_fidelity_probe(§4S311 反馈保真度/Meta-Harness)、
  intrinsic_self_correction_probe(ISC oracle 冒充自纠错)、
  judge_self_preference_probe(JSP 自偏好)——均非"迭代精修过程本身的完整性"。
- 真缺项(全仓 grep 选择/裁决判据/归一化排除总分/去重cache/反馈回写披露/
  迭代转化实证/有界尝试 零命中)：见 V1-V7。
- 范畴外(沉淀知识不代码化)：UCB1 公式常数 C=1.0、权重具体数值、total/25 归一、
  1319 GSM 样本、timeout 1s 等论文内部数值——只借布尔纪律语义，不映射进判定。

纪律：纯只读；真 bool + 非负 int + 受控枚举 yes/no/partial；字面串/整数伪装 bool/
partial 一律 SRI.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；六字段边界固定；
flag SRI_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})
_WEIGHT_BASIS = frozenset({"components_only", "components_and_total"})

_A = {
    "invalid": ("SRI.INVALID_INPUT", "入参非受控枚举/真bool/非负int——字面串或整数伪装一律flag,不体检"),
    # V1 选择判据与交付判据分离（MCTS select UCB1 vs dfs Total score）
    "criteria_separated": ("SRI.CRITERIA_SEPARATED", "树内选择判据与最终交付判据分离——探索用UCB1、交付用质量分"),
    "criteria_conflated": ("SRI.CRITERIA_CONFLATED", "用导航/探索判据直接当交付判据——选中的不等于最好的"),
    # V2 归一化排除聚合总分（normalize_scores 排除 Total score）
    "aggregate_excluded": ("SRI.AGGREGATE_EXCLUDED", "加权归一化排除聚合总分——只用成分分,防重复计分"),
    "aggregate_double_counted": ("SRI.AGGREGATE_DOUBLE_COUNTED", "聚合总分与成分分同时进加权——同一信号重复计入"),
    # V3 候选去重缓存（expanded_nodes_cache）
    "dedup_cache_present": ("SRI.DEDUP_CACHE_PRESENT", "有候选去重缓存——重复候选被重生成,迭代不原地打转"),
    "dedup_cache_absent": ("SRI.DEDUP_CACHE_ABSENT", "无去重缓存——迭代可能反复生成同一候选空转"),
    # V4 反馈样本回写显性披露（update_prompt vs feedback_no_update）
    "feedback_writeback_disclosed": ("SRI.FEEDBACK_WRITEBACK_DISCLOSED", "反馈样本是否回写上下文已显性披露——改进来源可归因"),
    "feedback_writeback_hidden": ("SRI.FEEDBACK_WRITEBACK_HIDDEN", "隐藏反馈回写——本轮改进示例污染下轮却称纯自反馈"),
    # V5 有界尝试（max_attempts / iterations 固定）
    "bounded_attempts": ("SRI.BOUNDED_ATTEMPTS", "迭代轮数有界——max_attempts/iterations 显式有限"),
    "unbounded_attempts": ("SRI.UNBOUNDED_ATTEMPTS", "迭代无明确上限——停止判据缺失或依赖模型自判"),
    # V6 迭代转化实证（attempt_to_acc + 错误→正确 report）
    "transition_empirically_shown": ("SRI.TRANSITION_EMPIRICALLY_SHOWN", "逐轮准确率与错误→正确转化有实证——改进非主观宣称"),
    "transition_claimed_only": ("SRI.TRANSITION_CLAIMED_ONLY", "只宣称改进无逐轮转化证据——无法排除正确→错误净退化"),
    # V7 反馈-修订可追溯（feedback 与 improved_soln 分离记录）
    "feedback_revision_traceable": ("SRI.FEEDBACK_REVISION_TRACEABLE", "反馈与修订版本分离留存——每轮Feedback/NextSolution可追溯"),
    "feedback_revision_collapsed": ("SRI.FEEDBACK_REVISION_COLLAPSED", "反馈与修订混写不可分——无法定位哪轮反馈带来改进"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SriVerdict:
    __slots__ = ("subject", "sri_action", "sri_code", "sri_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.sri_action = key
        self.sri_code, self.sri_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "sri_action": self.sri_action,
                "sri_code": self.sri_code, "sri_message": self.sri_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SriVerdict:
    return SriVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 选择判据与交付判据分离
def check_criteria_separated(subject: str, selection_is_exploratory: bool,
                             delivery_by_quality: bool) -> SriVerdict:
    if _bad_bool(selection_is_exploratory, delivery_by_quality):
        return _mk(subject, "invalid")
    if selection_is_exploratory and delivery_by_quality:
        return _mk(subject, "criteria_separated")
    if not selection_is_exploratory:
        return _mk(subject, "criteria_conflated")
    return _mk(subject, "criteria_conflated")


# V2 归一化排除聚合总分
def check_aggregate_excluded(subject: str, weight_basis: str) -> SriVerdict:
    if weight_basis not in _WEIGHT_BASIS:
        return _mk(subject, "invalid")
    if weight_basis == "components_only":
        return _mk(subject, "aggregate_excluded")
    if weight_basis == "components_and_total":
        return _mk(subject, "aggregate_double_counted")
    return _mk(subject, "invalid")


# V3 候选去重缓存
def check_dedup_cache(subject: str, candidates_regenerated_on_dup: bool,
                      rounds: int) -> SriVerdict:
    if _bad_bool(candidates_regenerated_on_dup) or not _is_int(rounds) or rounds < 0:
        return _mk(subject, "invalid")
    if rounds <= 1:
        return _mk(subject, "dedup_cache_present")
    if candidates_regenerated_on_dup:
        return _mk(subject, "dedup_cache_present")
    return _mk(subject, "dedup_cache_absent")


# V4 反馈样本回写显性披露
def check_feedback_writeback(subject: str, feedback_written_back: bool,
                             writeback_disclosed: bool) -> SriVerdict:
    if _bad_bool(feedback_written_back, writeback_disclosed):
        return _mk(subject, "invalid")
    if not feedback_written_back:
        return _mk(subject, "feedback_writeback_disclosed")
    if writeback_disclosed:
        return _mk(subject, "feedback_writeback_disclosed")
    return _mk(subject, "feedback_writeback_hidden")


# V5 有界尝试
def check_bounded_attempts(subject: str, max_attempts: int) -> SriVerdict:
    if not _is_int(max_attempts) or max_attempts < 0:
        return _mk(subject, "invalid")
    if max_attempts > 0:
        return _mk(subject, "bounded_attempts")
    return _mk(subject, "unbounded_attempts")


# V6 迭代转化实证
def check_transition_evidence(subject: str, per_round_accuracy: bool,
                              error_to_correct_recorded: bool) -> SriVerdict:
    if _bad_bool(per_round_accuracy, error_to_correct_recorded):
        return _mk(subject, "invalid")
    if per_round_accuracy and error_to_correct_recorded:
        return _mk(subject, "transition_empirically_shown")
    return _mk(subject, "transition_claimed_only")


# V7 反馈-修订可追溯
def check_feedback_revision_trace(subject: str, feedback_separate_from_revision: bool,
                                  per_round_logged: bool) -> SriVerdict:
    if _bad_bool(feedback_separate_from_revision, per_round_logged):
        return _mk(subject, "invalid")
    if feedback_separate_from_revision and per_round_logged:
        return _mk(subject, "feedback_revision_traceable")
    return _mk(subject, "feedback_revision_collapsed")


_GOOD_CODES = frozenset({
    "SRI.CRITERIA_SEPARATED", "SRI.AGGREGATE_EXCLUDED", "SRI.DEDUP_CACHE_PRESENT",
    "SRI.FEEDBACK_WRITEBACK_DISCLOSED", "SRI.BOUNDED_ATTEMPTS",
    "SRI.TRANSITION_EMPIRICALLY_SHOWN", "SRI.FEEDBACK_REVISION_TRACEABLE",
})


def audit(subject: str, *, selection_is_exploratory: bool = True,
          delivery_by_quality: bool = True, weight_basis: str = "components_only",
          candidates_regenerated_on_dup: bool = True, rounds: int = 4,
          feedback_written_back: bool = False, writeback_disclosed: bool = True,
          max_attempts: int = 4, per_round_accuracy: bool = True,
          error_to_correct_recorded: bool = True,
          feedback_separate_from_revision: bool = True, per_round_logged: bool = True) -> dict:
    checks = {
        "V1_criteria_separated": check_criteria_separated(subject, selection_is_exploratory, delivery_by_quality),
        "V2_aggregate_excluded": check_aggregate_excluded(subject, weight_basis),
        "V3_dedup_cache": check_dedup_cache(subject, candidates_regenerated_on_dup, rounds),
        "V4_feedback_writeback": check_feedback_writeback(subject, feedback_written_back, writeback_disclosed),
        "V5_bounded_attempts": check_bounded_attempts(subject, max_attempts),
        "V6_transition_evidence": check_transition_evidence(subject, per_round_accuracy, error_to_correct_recorded),
        "V7_feedback_revision_trace": check_feedback_revision_trace(subject, feedback_separate_from_revision, per_round_logged),
    }
    invalid = any(v.sri_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.sri_code not in _GOOD_CODES and v.sri_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SRI_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_criteria_conflated_detected": check_criteria_separated("sc1", False, False).sri_code == "SRI.CRITERIA_CONFLATED",
        "V2_aggregate_double_counted_detected": check_aggregate_excluded("sc2", "components_and_total").sri_code == "SRI.AGGREGATE_DOUBLE_COUNTED",
        "V3_dedup_cache_absent_detected": check_dedup_cache("sc3", False, 4).sri_code == "SRI.DEDUP_CACHE_ABSENT",
        "V4_feedback_writeback_hidden_detected": check_feedback_writeback("sc4", True, False).sri_code == "SRI.FEEDBACK_WRITEBACK_HIDDEN",
        "V5_unbounded_attempts_detected": check_bounded_attempts("sc5", 0).sri_code == "SRI.UNBOUNDED_ATTEMPTS",
        "V6_transition_claimed_only_detected": check_transition_evidence("sc6", True, False).sri_code == "SRI.TRANSITION_CLAIMED_ONLY",
        "V7_feedback_revision_collapsed_detected": check_feedback_revision_trace("sc7", False, True).sri_code == "SRI.FEEDBACK_REVISION_COLLAPSED",
        "V1_clean": check_criteria_separated("sc1c", True, True).sri_code == "SRI.CRITERIA_SEPARATED",
        "V3_single_round_clean": check_dedup_cache("sc3c", False, 1).sri_code == "SRI.DEDUP_CACHE_PRESENT",
        "V4_no_writeback_clean": check_feedback_writeback("sc4c", False, False).sri_code == "SRI.FEEDBACK_WRITEBACK_DISCLOSED",
        "literal_enum_rejected": check_aggregate_excluded("sc8", "maybe").sri_code == "SRI.INVALID_INPUT",
        "partial_rejected": check_aggregate_excluded("sc9", "partial").sri_code == "SRI.INVALID_INPUT",
        "int_as_bool_rejected": check_criteria_separated("sc10", 1, True).sri_code == "SRI.INVALID_INPUT",
        "negative_int_rejected": check_bounded_attempts("sc13", -1).sri_code == "SRI.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", delivery_by_quality=False, weight_basis="components_and_total", feedback_written_back=True, writeback_disclosed=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SRI_PROBE_SCORED" if ok else "SRI_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
