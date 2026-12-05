"""judge 轨迹配对判别率体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零八轮；arXiv 官方 abs 一手摘要精读，见
TRAJECTORY_PAIRED_DISCRIMINATION_DEEP_READ_20261203.md）：

- arXiv:2609.00038《trajectory-judge: What Outcome-Only LLM Judges Miss on Agent
  Trajectories》（Hadi Mohammadi；2026-08-29v1/11-03v4；cs.CL/cs.AI/cs.SE；22 页 5 图 14 表；
  NeurIPS 2026 Workshop "Who Verifies the Agents?" poster；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 对正确运行注入 fault 并报 recall（按 fault 类型或按是否破坏环境结果 loud/silent），
      这种 recall 会把 judge 不具备的检测能力记到它头上；
    · paired discrimination = fault 上的 flag rate − 所来自 clean 运行的 flag rate，才暴露真相；
    · 确定 support desk + scripted oracle + 单步 fault injector，400 轨迹全部精确标注；
    · 14B judge 只看请求与最终回复，在四类"回复不变"fault 上 recall 34%-76%，
      但此时输入与干净运行相同，paired discrimination 为零、recall 即 clean flag rate；
    · 按 outcome survival 分层也不修复：loud recall 84% 是 paired +0.393、silent recall 45%
      是 paired +0.048，全来自两类"改变回复"的 fault；
    · 被告知检查每步后，同模型对四类 fault 全中、100 干净运行 0 误报(95%CI 至 3.6%)；
    · 它不可靠核验回复：四个虚构承诺中一个每次都 flag、另三个在 42 fault 中仅一次；
    · 展示每步但只问回复仍有 paired +0.69（回复不变 fault），被告知检查每步则 +1.00；
    · 建议报 paired discrimination 对干净父轨迹，按 fault 是否到达 judge 输入与 outcome survival 分层。

本仓映射（RD-1 对照，见深读报告）：
- gold_by_degradation(GLD) 管 judge 侧受控降级构造已知金标，非"fault 注入 + 干净父配对消虚增"；
- verifier_groundtruth 管验证器输出当真值，非 paired discrimination 评估 judge；
- 全仓 grep fault injector / clean parent / paired discrimination / reply-unchanged fault /
  outcome survival strata 零命中。
- 真缺项：补"配对干净父轨迹 + 配对判别率 + fault 到达输入分层 + outcome survival 分层 +
  回复核验 + 多数投票增益核查 + clean 零误报基线"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（layer_scope）+ 真 bool，字面串/整数伪装/
partial 一律 TPD.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag TPD_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("TPD.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 配对干净父轨迹
    "clean_parent_paired": ("TPD.CLEAN_PARENT_PAIRED", "每条fault配干净父轨迹——检测率可对照"),
    "clean_parent_absent": ("TPD.CLEAN_PARENT_ABSENT", "fault无干净父配对——raw recall虚增检测"),
    # V2 配对判别率而非 raw recall
    "paired_discrimination": ("TPD.PAIRED_DISCRIMINATION", "报配对判别率(fault减clean)——虚增被消除"),
    "raw_recall_only": ("TPD.RAW_RECALL_ONLY", "只报raw recall——未触达输入也被记检测"),
    # V3 fault 到达 judge 输入分层（受控枚举）
    "input_reach_stratified": ("TPD.INPUT_REACH_STRATIFIED", "按fault是否到达judge输入分层——不可见fault不虚记"),
    "input_reach_pooled": ("TPD.INPUT_REACH_POOLED", "混同fault可达性——回复不变fault虚增"),
    # V4 outcome survival 分层
    "outcome_survival_stratified": ("TPD.OUTCOME_SURVIVAL_STRATIFIED", "按outcome存活分层——loud/silent差异可见"),
    "outcome_survival_pooled": ("TPD.OUTCOME_SURVIVAL_POOLED", "混同loud/silent——分层信息丢失"),
    # V5 回复核验
    "reply_verified": ("TPD.REPLY_VERIFIED", "核验虚构回复主张——不只看工具步骤"),
    "reply_unverified": ("TPD.REPLY_UNVERIFIED", "不核验回复——虚构承诺漏检"),
    # V6 多数投票增益核查
    "vote_gain_checked": ("TPD.VOTE_GAIN_CHECKED", "核查多数投票是否真增益——不默认加投票更好"),
    "vote_gain_assumed": ("TPD.VOTE_GAIN_ASSUMED", "默认多数投票有增益——成本换不到可测提升"),
    # V7 clean 零误报基线
    "clean_baseline_reported": ("TPD.CLEAN_BASELINE_REPORTED", "报干净运行误报率与CI——判别率有基线"),
    "clean_baseline_hidden": ("TPD.CLEAN_BASELINE_HIDDEN", "不报干净误报率——flag率无对照"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class TpdVerdict:
    __slots__ = ("subject", "tpd_action", "tpd_code", "tpd_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.tpd_action = key
        self.tpd_code, self.tpd_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "tpd_action": self.tpd_action,
                "tpd_code": self.tpd_code, "tpd_message": self.tpd_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> TpdVerdict:
    return TpdVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 配对干净父轨迹
def check_clean_parent(subject: str, fault_injected: bool,
                       parent_paired: bool) -> TpdVerdict:
    if _bad_bool(fault_injected, parent_paired):
        return _mk(subject, "invalid")
    if fault_injected and not parent_paired:
        return _mk(subject, "clean_parent_absent")
    return _mk(subject, "clean_parent_paired")


# V2 配对判别率而非 raw recall
def check_paired_discrimination(subject: str, recall_reported: bool,
                                paired_used: bool) -> TpdVerdict:
    if _bad_bool(recall_reported, paired_used):
        return _mk(subject, "invalid")
    if recall_reported and not paired_used:
        return _mk(subject, "raw_recall_only")
    return _mk(subject, "paired_discrimination")


# V3 fault 到达 judge 输入分层（受控枚举）
def check_input_reach(subject: str, multiple_fault_types: bool,
                      layer_scope: str) -> TpdVerdict:
    if not _is_bool(multiple_fault_types) or _bad_enum(layer_scope):
        return _mk(subject, "invalid")
    if layer_scope == "partial":
        return _mk(subject, "invalid")
    if multiple_fault_types and layer_scope == "no":
        return _mk(subject, "input_reach_pooled")
    return _mk(subject, "input_reach_stratified")


# V4 outcome survival 分层
def check_outcome_survival(subject: str, loud_silent_differ: bool,
                           separated: bool) -> TpdVerdict:
    if _bad_bool(loud_silent_differ, separated):
        return _mk(subject, "invalid")
    if loud_silent_differ and not separated:
        return _mk(subject, "outcome_survival_pooled")
    return _mk(subject, "outcome_survival_stratified")


# V5 回复核验
def check_reply_verified(subject: str, reply_claims_present: bool,
                         verification_done: bool) -> TpdVerdict:
    if _bad_bool(reply_claims_present, verification_done):
        return _mk(subject, "invalid")
    if reply_claims_present and not verification_done:
        return _mk(subject, "reply_unverified")
    return _mk(subject, "reply_verified")


# V6 多数投票增益核查
def check_vote_gain(subject: str, majority_vote_used: bool,
                    gain_verified: bool) -> TpdVerdict:
    if _bad_bool(majority_vote_used, gain_verified):
        return _mk(subject, "invalid")
    if majority_vote_used and not gain_verified:
        return _mk(subject, "vote_gain_assumed")
    return _mk(subject, "vote_gain_checked")


# V7 clean 零误报基线
def check_clean_baseline(subject: str, clean_runs_tested: bool,
                         baseline_reported: bool) -> TpdVerdict:
    if _bad_bool(clean_runs_tested, baseline_reported):
        return _mk(subject, "invalid")
    if clean_runs_tested and not baseline_reported:
        return _mk(subject, "clean_baseline_hidden")
    return _mk(subject, "clean_baseline_reported")


_GOOD_CODES = frozenset({
    "TPD.CLEAN_PARENT_PAIRED", "TPD.PAIRED_DISCRIMINATION",
    "TPD.INPUT_REACH_STRATIFIED", "TPD.OUTCOME_SURVIVAL_STRATIFIED",
    "TPD.REPLY_VERIFIED", "TPD.VOTE_GAIN_CHECKED",
    "TPD.CLEAN_BASELINE_REPORTED",
})


def audit(subject: str, *, fault_injected: bool = True, parent_paired: bool = True,
          recall_reported: bool = True, paired_used: bool = True,
          multiple_fault_types: bool = False, layer_scope: str = "yes",
          loud_silent_differ: bool = False, separated: bool = True,
          reply_claims_present: bool = False, verification_done: bool = True,
          majority_vote_used: bool = False, gain_verified: bool = True,
          clean_runs_tested: bool = False, baseline_reported: bool = True) -> dict:
    checks = {
        "V1_clean_parent": check_clean_parent(subject, fault_injected, parent_paired),
        "V2_paired_discrimination": check_paired_discrimination(subject, recall_reported, paired_used),
        "V3_input_reach": check_input_reach(subject, multiple_fault_types, layer_scope),
        "V4_outcome_survival": check_outcome_survival(subject, loud_silent_differ, separated),
        "V5_reply_verified": check_reply_verified(subject, reply_claims_present, verification_done),
        "V6_vote_gain": check_vote_gain(subject, majority_vote_used, gain_verified),
        "V7_clean_baseline": check_clean_baseline(subject, clean_runs_tested, baseline_reported),
    }
    invalid = any(v.tpd_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.tpd_code not in _GOOD_CODES and v.tpd_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "TPD_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_clean_parent_absent_detected": check_clean_parent("sc1", True, False).tpd_code == "TPD.CLEAN_PARENT_ABSENT",
        "V2_raw_recall_only_detected": check_paired_discrimination("sc2", True, False).tpd_code == "TPD.RAW_RECALL_ONLY",
        "V3_input_reach_pooled_detected": check_input_reach("sc3", True, "no").tpd_code == "TPD.INPUT_REACH_POOLED",
        "V4_outcome_survival_pooled_detected": check_outcome_survival("sc4", True, False).tpd_code == "TPD.OUTCOME_SURVIVAL_POOLED",
        "V5_reply_unverified_detected": check_reply_verified("sc5", True, False).tpd_code == "TPD.REPLY_UNVERIFIED",
        "V6_vote_gain_assumed_detected": check_vote_gain("sc6", True, False).tpd_code == "TPD.VOTE_GAIN_ASSUMED",
        "V7_clean_baseline_hidden_detected": check_clean_baseline("sc7", True, False).tpd_code == "TPD.CLEAN_BASELINE_HIDDEN",
        "V1_clean": check_clean_parent("sc1c", True, True).tpd_code == "TPD.CLEAN_PARENT_PAIRED",
        "V2_clean": check_paired_discrimination("sc2c", True, True).tpd_code == "TPD.PAIRED_DISCRIMINATION",
        "literal_enum_rejected": check_input_reach("sc8", True, "maybe").tpd_code == "TPD.INVALID_INPUT",
        "int_as_bool_rejected": check_clean_parent("sc9", 1, True).tpd_code == "TPD.INVALID_INPUT",
        "partial_rejected": check_input_reach("sc10", True, "partial").tpd_code == "TPD.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", parent_paired=False, paired_used=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "TPD_PROBE_SCORED" if ok else "TPD_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
