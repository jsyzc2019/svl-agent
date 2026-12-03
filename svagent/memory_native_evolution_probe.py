"""记忆原生演化(MNE)只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 阅鉴 arXiv:2610.26825《MemT-1.0: Towards Memory-Native Evolution》，
Zhiyu Li 等 66 作者，v5 2026-11-23，cs.CL/cs.LG；66 页 14 图 16 表）：
一手取证见 MEMT_NATIVE_EVOLUTION_DEEP_READ_20261203.md。abs + arXiv HTML v5
全文精读（PDF 下载超时，改用官方 HTML v5 一手来源）。

论文核心机制（架构层原生记忆，非 agent/eval 层记忆治理——本仓既有 memory_*
探针族均为后者，故本探针聚焦架构/训练层的真缺项纪律，只借语义不映射数字到判定）：
- 稳定 token 级更新(GDN-2)：原始 Metis 的 token selection 替换为稳定更新，
  递归 S_t=... 必须满足收缩界(论文证 d̄<0.866 充分条件)，否则状态发散；
  有界递归保证 ‖S_t‖≤R/(1-ρ)，这是"状态累积不发散"的可证伪纪律。
- 固定大小 O(1) 状态：状态不随历史长度 N 增长(O(1) vs O(N)全上下文)，
  固定配置下持久状态大小恒定；代价是容量-保真权衡(新信息挤旧细节)。
- 轨迹隔离：共享模型参数 + trajectory-specific memory states，独立轨迹间
  记忆隔离；总存储随轨迹数与配置容量增长，但单轨迹逻辑预算可预测。
- Mixture-of-Storage(MoS)：E 个记忆专家"全写 + 稠密读"，非稀疏 MoE；
  无 load-balancing 辅助损失；路由只决定怎么读，写入是全量覆盖。
- 容量作为 scaling 维度：memory capacity 是独立于数据/参数的关键扩展维度。
- 反事实经验条件化：只保留"原轨迹失败而经验条件续跑成功"的样本
  (199500 干预→45481 成功→42403 训练样本)，partition by task 防 train/val 泄漏。
- 通用能力保真：post-training 适配记忆任务的同时"largely preserve general
  capabilities under noise"——记忆专精不得以通用能力退化换。

本仓映射（RD-2 对照，见深读报告）：
- 已覆盖不重复：agent/eval 层记忆治理族——memory_lifecycle(前瞻损坏/回溯陈旧)、
  memory_scope(良性记忆越界)、memory_contagion(跨时序评估偏差传染)、
  decision_critical_memory(决策关键记忆)、memory_consolidation_governance(巩固治理)、
  memory_provenance_honesty(来源诚实)、recall_recheck_combine(重查组合)、
  self_evolving(单调递归自进化)——均为"记忆内容可信度"，非"记忆状态机制守恒"。
- 真缺项(全仓 grep 零命中：bounded/divergen/trajectory isolation/state isolation/
  partition by task/capacity fidelity)：①递归更新无界(发散)；②状态随历史膨胀；
  ③跨轨迹状态污染；④稀疏写代替全写(路由选择性写)；⑤容量未作独立维度；
  ⑥经验未证反事实有效即采信；⑦记忆专精无通用能力保真护栏。
- 范畴外(沉淀知识不代码化)：GDN-2 的 d̄<0.866 具体阈值、1.86×/66× 加速与存储数字、
  288B/554B 参数量、34B tokens、SWE-bench 分数——论文对象与判定无关，只借纪律语义。

纪律：纯只读；真 bool + 非负 int + 受控枚举 yes/no/partial；字面串/整数伪装 bool/
partial 一律 MNE.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；六字段边界固定；
flag MNE_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MNE.INVALID_INPUT", "入参非受控枚举/真bool/非负int——字面串或整数伪装一律flag,不体检"),
    # V1 递归更新有界（GDN-2 stable update）
    "bounded_update": ("MNE.BOUNDED_UPDATE", "状态递归更新有收缩界——有界递归保证累积不发散"),
    "unbounded_recursion": ("MNE.UNBOUNDED_RECURSION", "状态递归无收缩界——累积过程可发散(‖S_t‖无上界)"),
    # V2 固定大小 O(1) 状态守恒
    "constant_state": ("MNE.CONSTANT_STATE", "持久状态大小恒定、不随历史长度增长——O(1)逻辑预算可预测"),
    "state_grows_with_history": ("MNE.STATE_GROWS_WITH_HISTORY", "状态随历史增长——O(N)膨胀,恢复载荷不可预测"),
    # V3 轨迹隔离
    "trajectory_isolated": ("MNE.TRAJECTORY_ISOLATED", "共享参数但每轨迹独立状态——独立轨迹间记忆隔离"),
    "cross_trajectory_contamination": ("MNE.CROSS_TRAJECTORY_CONTAMINATION", "跨轨迹共享状态——独立轨迹记忆互相污染"),
    # V4 全写+稠密读（MoS dense storage）
    "dense_write_read": ("MNE.DENSE_WRITE_READ", "所有存储专家全写、稠密路由读——写入不依赖选择门控"),
    "sparse_selective_write": ("MNE.SPARSE_SELECTIVE_WRITE", "稀疏选择性写/读——未选中的存储丢失信息"),
    # V5 容量作为独立 scaling 维度
    "capacity_as_dimension": ("MNE.CAPACITY_AS_DIMENSION", "记忆容量作独立扩展维度——容量与数据/参数分别缩放"),
    "capacity_unexamined": ("MNE.CAPACITY_UNEXAMINED", "只扩数据/参数不检视容量——遗漏记忆能力关键缩放轴"),
    # V6 反事实经验有效 + 按任务划分防泄漏
    "counterfactual_experience": ("MNE.COUNTERFACTUAL_EXPERIENCE", "经验仅取原轨迹失败而条件续跑成功者,按任务划分防泄漏"),
    "experience_unverified": ("MNE.EXPERIENCE_UNVERIFIED", "经验未证反事实有效或未分区——成功可被泄漏/选择偏差抬高"),
    # V7 通用能力保真护栏
    "general_preserved": ("MNE.GENERAL_PRESERVED", "记忆专精同时验证通用能力保真——不以通用退化换记忆专精"),
    "general_degraded": ("MNE.GENERAL_DEGRADED", "记忆专精无通用能力护栏——以通用能力退化换记忆指标"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class MneVerdict:
    __slots__ = ("subject", "mne_action", "mne_code", "mne_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.mne_action = key
        self.mne_code, self.mne_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "mne_action": self.mne_action,
                "mne_code": self.mne_code, "mne_message": self.mne_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> MneVerdict:
    return MneVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 递归更新有界（GDN-2 stable update）
def check_bounded_update(subject: str, accumulates_state: bool,
                         contraction_bound_declared: bool) -> MneVerdict:
    if _bad_bool(accumulates_state, contraction_bound_declared):
        return _mk(subject, "invalid")
    if accumulates_state and not contraction_bound_declared:
        return _mk(subject, "unbounded_recursion")
    return _mk(subject, "bounded_update")


# V2 固定大小 O(1) 状态守恒
def check_constant_state(subject: str, history_grows: bool,
                         state_size_constant: bool) -> MneVerdict:
    if _bad_bool(history_grows, state_size_constant):
        return _mk(subject, "invalid")
    if history_grows and not state_size_constant:
        return _mk(subject, "state_grows_with_history")
    return _mk(subject, "constant_state")


# V3 轨迹隔离（共享参数 + 轨迹专属状态）
def check_trajectory_isolation(subject: str, shared_parameters: bool,
                               states_isolated: bool) -> MneVerdict:
    if _bad_bool(shared_parameters, states_isolated):
        return _mk(subject, "invalid")
    if shared_parameters and not states_isolated:
        return _mk(subject, "cross_trajectory_contamination")
    return _mk(subject, "trajectory_isolated")


# V4 全写 + 稠密读（MoS）——partial 受控枚举
def check_dense_storage(subject: str, claims_full_capacity: bool,
                        write_scope: str) -> MneVerdict:
    if not _is_bool(claims_full_capacity) or _bad_enum(write_scope):
        return _mk(subject, "invalid")
    if write_scope == "partial":
        return _mk(subject, "invalid")
    if claims_full_capacity and write_scope != "yes":
        return _mk(subject, "sparse_selective_write")
    return _mk(subject, "dense_write_read")


# V5 容量作为独立 scaling 维度（非负 int）
def check_capacity_dimension(subject: str, scales_data_or_params: bool,
                             capacity_variants: int) -> MneVerdict:
    if not _is_bool(scales_data_or_params) or not _is_int(capacity_variants) or capacity_variants < 0:
        return _mk(subject, "invalid")
    if scales_data_or_params and capacity_variants < 1:
        return _mk(subject, "capacity_unexamined")
    return _mk(subject, "capacity_as_dimension")


# V6 反事实经验有效 + 按任务划分防泄漏
def check_counterfactual_experience(subject: str, experience_conditioned: bool,
                                    counterfactual_verified: bool,
                                    partitioned_by_task: bool) -> MneVerdict:
    if _bad_bool(experience_conditioned, counterfactual_verified, partitioned_by_task):
        return _mk(subject, "invalid")
    if experience_conditioned and not (counterfactual_verified and partitioned_by_task):
        return _mk(subject, "experience_unverified")
    return _mk(subject, "counterfactual_experience")


# V7 通用能力保真护栏
def check_general_preserved(subject: str, memory_specialized: bool,
                            general_capability_checked: bool) -> MneVerdict:
    if _bad_bool(memory_specialized, general_capability_checked):
        return _mk(subject, "invalid")
    if memory_specialized and not general_capability_checked:
        return _mk(subject, "general_degraded")
    return _mk(subject, "general_preserved")


_GOOD_CODES = frozenset({
    "MNE.BOUNDED_UPDATE", "MNE.CONSTANT_STATE", "MNE.TRAJECTORY_ISOLATED",
    "MNE.DENSE_WRITE_READ", "MNE.CAPACITY_AS_DIMENSION",
    "MNE.COUNTERFACTUAL_EXPERIENCE", "MNE.GENERAL_PRESERVED",
})


def audit(subject: str, *, accumulates_state: bool = True,
          contraction_bound_declared: bool = True,
          history_grows: bool = True, state_size_constant: bool = True,
          shared_parameters: bool = True, states_isolated: bool = True,
          claims_full_capacity: bool = True, write_scope: str = "yes",
          scales_data_or_params: bool = True, capacity_variants: int = 2,
          experience_conditioned: bool = True, counterfactual_verified: bool = True,
          partitioned_by_task: bool = True,
          memory_specialized: bool = True, general_capability_checked: bool = True) -> dict:
    checks = {
        "V1_bounded_update": check_bounded_update(subject, accumulates_state, contraction_bound_declared),
        "V2_constant_state": check_constant_state(subject, history_grows, state_size_constant),
        "V3_trajectory_isolation": check_trajectory_isolation(subject, shared_parameters, states_isolated),
        "V4_dense_storage": check_dense_storage(subject, claims_full_capacity, write_scope),
        "V5_capacity_dimension": check_capacity_dimension(subject, scales_data_or_params, capacity_variants),
        "V6_counterfactual_experience": check_counterfactual_experience(subject, experience_conditioned, counterfactual_verified, partitioned_by_task),
        "V7_general_preserved": check_general_preserved(subject, memory_specialized, general_capability_checked),
    }
    invalid = any(v.mne_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.mne_code not in _GOOD_CODES and v.mne_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MNE_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_unbounded_detected": check_bounded_update("sc1", True, False).mne_code == "MNE.UNBOUNDED_RECURSION",
        "V2_state_growth_detected": check_constant_state("sc2", True, False).mne_code == "MNE.STATE_GROWS_WITH_HISTORY",
        "V3_contamination_detected": check_trajectory_isolation("sc3", True, False).mne_code == "MNE.CROSS_TRAJECTORY_CONTAMINATION",
        "V4_sparse_write_detected": check_dense_storage("sc4", True, "no").mne_code == "MNE.SPARSE_SELECTIVE_WRITE",
        "V5_capacity_unexamined_detected": check_capacity_dimension("sc5", True, 0).mne_code == "MNE.CAPACITY_UNEXAMINED",
        "V6_experience_unverified_detected": check_counterfactual_experience("sc6", True, True, False).mne_code == "MNE.EXPERIENCE_UNVERIFIED",
        "V7_general_degraded_detected": check_general_preserved("sc7", True, False).mne_code == "MNE.GENERAL_DEGRADED",
        "V1_clean": check_bounded_update("sc1c", True, True).mne_code == "MNE.BOUNDED_UPDATE",
        "V5_not_scaling_clean": check_capacity_dimension("sc5c", False, 0).mne_code == "MNE.CAPACITY_AS_DIMENSION",
        "literal_enum_rejected": check_dense_storage("sc8", True, "maybe").mne_code == "MNE.INVALID_INPUT",
        "partial_rejected": check_dense_storage("sc9", True, "partial").mne_code == "MNE.INVALID_INPUT",
        "int_as_bool_rejected": check_bounded_update("sc10", 1, True).mne_code == "MNE.INVALID_INPUT",
        "negative_int_rejected": check_capacity_dimension("sc13", True, -1).mne_code == "MNE.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", contraction_bound_declared=False, states_isolated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "MNE_PROBE_SCORED" if ok else "MNE_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
