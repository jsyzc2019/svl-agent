"""逐任务有效性审计(Benchmarks' Last Exam)体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百二十三轮；arXiv 官方 abs 一手摘要精读，见
BENCHMARK_TASK_VALIDITY_DEEP_READ_20261203.md）：

- arXiv:2611.27622《Benchmarks' Last Exam》（James Zhu/Zekki Cat；2026-11-20；
  cs.AI；15 页 6 图 2 表；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 公开榜单报聚合分数却不验证每个 task 的 prompt/environment/grader 是否同意
      什么算成功；协议失败频率与缺陷方向跨 grading design 未被测量；
    · 749 tasks/8 frontier benchmarks/767 公开模型评估，覆盖 closed-form QA/document
      rubrics/agentic execution 三类；task validity 按 grading architecture 急剧分层：
      公开报错后修订的 closed-form 达 92.5% verified validity，六个 multi-step suites
      仅 29.3%（尽管已提供 161 verified complex tasks）；
    · rubric suites 失败于 prompt 与 reference checklist 不匹配；execution harnesses
      另加不完整 state assertions、shared-channel leaks、grading-time collisions；
    · 确认缺陷中 71.7% 扣合法解的分、28.3% 允许 shortcut pass——原始榜单上限
      在很多实践任务上低估前沿能力；
    · 在 fresh container 里 grading committed patches 把 runtime bypass 从共享容器
      14.7% 降到 2.7%（5.5 倍下降，read-only/static suites 0%），针对性维护低成本恢复基准；
    · 核心：聚合分数须配逐任务 prompt/environment/grader 三方对齐审计、按架构分层、
      缺陷方向分报、隔离修复，不能只报 aggregate ceiling。

本仓映射（RD-1 对照，见深读报告）：
- benchmark_maintenance_debt(BMD) 管分数随模型进步的维护债/持续验证/修复溯源，非"逐任务三方对齐与缺陷方向"；
- challenge_provenance_verification(CPV) 管成功路径溯源与捷径分离，非"prompt/environment/grader 三方对齐审计"；
- shortcut_supervision 管捷径监督信号，非"grader 缺陷方向(扣分 vs 放水)分报与容器隔离修复"；
- joint_rubric_interference(JRI) 管 rubric 与 judge 干扰，非"rubric prompt 与 reference checklist 不匹配"；
- 全仓 grep task validity / grading architecture / withhold credit / shortcut pass / fresh container 零命中。
- 真缺项：补"逐任务三方对齐 + 架构分层 + 缺陷方向分报 + rubric/checklist 匹配 +
  execution harness 缺陷 + 隔离修复 + 上限重估"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（validity_scope）+ 真 bool，字面串/整数伪装/
partial 一律 BLA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag BLA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("BLA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 逐任务三方对齐审计
    "task_level_audited": ("BLA.TASK_LEVEL_AUDITED", "逐任务核prompt/environment/grader对齐——协议失败可见"),
    "aggregate_only": ("BLA.AGGREGATE_ONLY", "只报聚合分数——逐任务协议失败被掩盖"),
    # V2 按 grading architecture 分层（受控枚举）
    "architecture_stratified": ("BLA.ARCHITECTURE_STRATIFIED", "按grading architecture分报validity——架构差异可见"),
    "architecture_pooled": ("BLA.ARCHITECTURE_POOLED", "混报各架构validity——closed-form高validity掩盖multi-step低"),
    # V3 缺陷方向分报
    "defect_direction_separated": ("BLA.DEFECT_DIRECTION_SEPARATED", "分报扣分与放水缺陷——天花板低估方向可见"),
    "defect_direction_pooled": ("BLA.DEFECT_DIRECTION_POOLED", "只报缺陷总数不报方向——扣分/放水效应混淆"),
    # V4 rubric prompt 与 reference checklist 匹配
    "checklist_aligned": ("BLA.CHECKLIST_ALIGNED", "核rubric prompt与reference checklist匹配——rubric失败可见"),
    "checklist_mismatch": ("BLA.CHECKLIST_MISMATCH", "不核prompt/checklist匹配——rubric套件静默失败"),
    # V5 execution harness 缺陷
    "harness_audited": ("BLA.HARNESS_AUDITED", "审计state断言/通道泄漏/评分碰撞——execution缺陷可见"),
    "harness_unaudited": ("BLA.HARNESS_UNAUDITED", "不审execution harness——泄漏与碰撞被当能力"),
    # V6 隔离修复
    "isolation_repaired": ("BLA.ISOLATION_REPAIRED", "fresh container重评分修复runtime bypass——隔离生效"),
    "shared_container_unfixed": ("BLA.SHARED_CONTAINER_UNFIXED", "共享容器不隔离——runtime bypass持续虚高"),
    # V7 上限重估
    "ceiling_reestimated": ("BLA.CEILING_REESTIMATED", "按确认缺陷重估榜单上限——能力不被缺陷掩盖"),
    "ceiling_as_capability": ("BLA.CEILING_AS_CAPABILITY", "把raw ceiling当能力上限——缺陷方向未回写"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class BlaVerdict:
    __slots__ = ("subject", "bla_action", "bla_code", "bla_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.bla_action = key
        self.bla_code, self.bla_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "bla_action": self.bla_action,
                "bla_code": self.bla_code, "bla_message": self.bla_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> BlaVerdict:
    return BlaVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 逐任务三方对齐审计
def check_tripartite_alignment(subject: str, aggregate_reported: bool,
                               task_level_audited: bool) -> BlaVerdict:
    if _bad_bool(aggregate_reported, task_level_audited):
        return _mk(subject, "invalid")
    if aggregate_reported and not task_level_audited:
        return _mk(subject, "aggregate_only")
    return _mk(subject, "task_level_audited")


# V2 按 grading architecture 分层（受控枚举）
def check_architecture_stratification(subject: str, multi_architectures: bool,
                                      validity_scope: str) -> BlaVerdict:
    if not _is_bool(multi_architectures) or _bad_enum(validity_scope):
        return _mk(subject, "invalid")
    if validity_scope == "partial":
        return _mk(subject, "invalid")
    if multi_architectures and validity_scope == "no":
        return _mk(subject, "architecture_pooled")
    return _mk(subject, "architecture_stratified")


# V3 缺陷方向分报
def check_defect_direction(subject: str, defects_confirmed: bool,
                           direction_separated: bool) -> BlaVerdict:
    if _bad_bool(defects_confirmed, direction_separated):
        return _mk(subject, "invalid")
    if defects_confirmed and not direction_separated:
        return _mk(subject, "defect_direction_pooled")
    return _mk(subject, "defect_direction_separated")


# V4 rubric prompt 与 reference checklist 匹配
def check_checklist_alignment(subject: str, rubric_suite: bool,
                              checklist_checked: bool) -> BlaVerdict:
    if _bad_bool(rubric_suite, checklist_checked):
        return _mk(subject, "invalid")
    if rubric_suite and not checklist_checked:
        return _mk(subject, "checklist_mismatch")
    return _mk(subject, "checklist_aligned")


# V5 execution harness 缺陷
def check_harness_audit(subject: str, execution_suite: bool,
                        harness_audited: bool) -> BlaVerdict:
    if _bad_bool(execution_suite, harness_audited):
        return _mk(subject, "invalid")
    if execution_suite and not harness_audited:
        return _mk(subject, "harness_unaudited")
    return _mk(subject, "harness_audited")


# V6 隔离修复
def check_isolation_repair(subject: str, runtime_bypass: bool,
                           isolation_applied: bool) -> BlaVerdict:
    if _bad_bool(runtime_bypass, isolation_applied):
        return _mk(subject, "invalid")
    if runtime_bypass and not isolation_applied:
        return _mk(subject, "shared_container_unfixed")
    return _mk(subject, "isolation_repaired")


# V7 上限重估
def check_ceiling_reestimate(subject: str, defects_move_scores: bool,
                             ceiling_reestimated: bool) -> BlaVerdict:
    if _bad_bool(defects_move_scores, ceiling_reestimated):
        return _mk(subject, "invalid")
    if defects_move_scores and not ceiling_reestimated:
        return _mk(subject, "ceiling_as_capability")
    return _mk(subject, "ceiling_reestimated")


_GOOD_CODES = frozenset({
    "BLA.TASK_LEVEL_AUDITED", "BLA.ARCHITECTURE_STRATIFIED",
    "BLA.DEFECT_DIRECTION_SEPARATED", "BLA.CHECKLIST_ALIGNED",
    "BLA.HARNESS_AUDITED", "BLA.ISOLATION_REPAIRED",
    "BLA.CEILING_REESTIMATED",
})


def audit(subject: str, *, aggregate_reported: bool = True, task_level_audited: bool = True,
          multi_architectures: bool = True, validity_scope: str = "yes",
          defects_confirmed: bool = True, direction_separated: bool = True,
          rubric_suite: bool = True, checklist_checked: bool = True,
          execution_suite: bool = True, harness_audited: bool = True,
          runtime_bypass: bool = True, isolation_applied: bool = True,
          defects_move_scores: bool = True, ceiling_reestimated: bool = True) -> dict:
    checks = {
        "V1_tripartite_alignment": check_tripartite_alignment(subject, aggregate_reported, task_level_audited),
        "V2_architecture_stratification": check_architecture_stratification(subject, multi_architectures, validity_scope),
        "V3_defect_direction": check_defect_direction(subject, defects_confirmed, direction_separated),
        "V4_checklist_alignment": check_checklist_alignment(subject, rubric_suite, checklist_checked),
        "V5_harness_audit": check_harness_audit(subject, execution_suite, harness_audited),
        "V6_isolation_repair": check_isolation_repair(subject, runtime_bypass, isolation_applied),
        "V7_ceiling_reestimate": check_ceiling_reestimate(subject, defects_move_scores, ceiling_reestimated),
    }
    invalid = any(v.bla_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.bla_code not in _GOOD_CODES and v.bla_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "BLA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_aggregate_only_detected": check_tripartite_alignment("sc1", True, False).bla_code == "BLA.AGGREGATE_ONLY",
        "V2_architecture_pooled_detected": check_architecture_stratification("sc2", True, "no").bla_code == "BLA.ARCHITECTURE_POOLED",
        "V3_defect_direction_pooled_detected": check_defect_direction("sc3", True, False).bla_code == "BLA.DEFECT_DIRECTION_POOLED",
        "V4_checklist_mismatch_detected": check_checklist_alignment("sc4", True, False).bla_code == "BLA.CHECKLIST_MISMATCH",
        "V5_harness_unaudited_detected": check_harness_audit("sc5", True, False).bla_code == "BLA.HARNESS_UNAUDITED",
        "V6_shared_container_detected": check_isolation_repair("sc6", True, False).bla_code == "BLA.SHARED_CONTAINER_UNFIXED",
        "V7_ceiling_as_capability_detected": check_ceiling_reestimate("sc7", True, False).bla_code == "BLA.CEILING_AS_CAPABILITY",
        "V1_clean": check_tripartite_alignment("sc1c", True, True).bla_code == "BLA.TASK_LEVEL_AUDITED",
        "V2_clean": check_architecture_stratification("sc2c", True, "yes").bla_code == "BLA.ARCHITECTURE_STRATIFIED",
        "literal_enum_rejected": check_architecture_stratification("sc8", True, "maybe").bla_code == "BLA.INVALID_INPUT",
        "int_as_bool_rejected": check_tripartite_alignment("sc9", 1, True).bla_code == "BLA.INVALID_INPUT",
        "partial_rejected": check_architecture_stratification("sc10", True, "partial").bla_code == "BLA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", task_level_audited=False, direction_separated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "BLA_PROBE_SCORED" if ok else "BLA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
