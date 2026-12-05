""" topology matrix integrity — 协作拓扑邻接矩阵一致性只读体检探针（ConvRSI 借鉴）。

一手出处（详见 CONVRSI_PARALLEL_RSI_DEEP_READ_20261205.md）：
- arXiv:2611.20891 ConvRSI §3.2/§4.2：邻接矩阵 A∈R_≥0^{N×N} 描述 agent 通信，
  'A_i_j>0 means agent i receives information from agent j'；加自环 A~=A+I，
  度 D~_ii=∑_j A~_ij，对称归一化 S=D~^-1/2 A~ D~^-1/2；有向图 S 不必对称。
- 度矩阵由邻接派生：'D~_ii = 1 + ∑_j A_i_j; it is derived from the adjacency'；
  GCN 按 S 聚合各接收者的发送者表示，'The GCN updates those nodes synchronously'。

为什么是新牙（严格去重）：
- deliberation_engine 的'路径无自环'是采样轨迹单调推进，非图卷积节点自环 A~=A+I；
- responsibility_diffusion_probe 的'拓扑'是 agent 配置 YAML，非邻接矩阵一致性；
- 全仓 grep adjacency/graph convolution/邻接矩阵/协作拓扑 无图卷积邻接一致性判据。
- 只判声明自洽，不承诺真有图卷积/拓扑在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 style + 真 bool，字面串/整数伪装一律 TMI.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag TMI_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_STYLE = frozenset({"undirected", "directed", "unspecified"})

_A = {
    "invalid": "TMI.INVALID_INPUT",
    "topology_not_explicit": "TMI.TOPOLOGY_NOT_EXPLICIT",
    "no_self_loop": "TMI.NO_SELF_LOOP",
    "degree_not_derived": "TMI.DEGREE_NOT_DERIVED",
    "not_topology_aggregated": "TMI.NOT_TOPOLOGY_AGGREGATED",
    "symmetry_mismatch": "TMI.SYMMETRY_MISMATCH",
    "topology_ok": "TMI.TOPOLOGY_OK",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "tmi_code": code, **_boundary_fields()}


def check_topology_explicit(subject, *, adjacency_declared: bool = True,
                            receiver_sender_convention: bool = True) -> dict:
    """须显式声明邻接矩阵与'行接收列发送'约定。"""
    if _bad_bool(adjacency_declared, receiver_sender_convention):
        return _mk(subject, _A["invalid"])
    if not adjacency_declared or not receiver_sender_convention:
        return _mk(subject, _A["topology_not_explicit"])
    return _mk(subject, _A["topology_ok"])


def check_self_loop(subject, *, self_loop_added: bool = True,
                    degree_includes_self: bool = True) -> dict:
    """须加自环 A~=A+I，且度计入自环（D~_ii=1+∑A_ij）。"""
    if _bad_bool(self_loop_added, degree_includes_self):
        return _mk(subject, _A["invalid"])
    if not self_loop_added:
        return _mk(subject, _A["no_self_loop"])
    if not degree_includes_self:
        return _mk(subject, _A["no_self_loop"])
    return _mk(subject, _A["topology_ok"])


def check_degree_derived(subject, *, degree_from_adjacency: bool = True,
                         normalization_declared: bool = True) -> dict:
    """度矩阵须由邻接派生，且声明归一化 S=D~^-1/2 A~ D~^-1/2。"""
    if _bad_bool(degree_from_adjacency, normalization_declared):
        return _mk(subject, _A["invalid"])
    if not degree_from_adjacency or not normalization_declared:
        return _mk(subject, _A["degree_not_derived"])
    return _mk(subject, _A["topology_ok"])


def check_topology_aggregation(subject, *, aggregates_by_topology: bool = True,
                               synchronous_update: bool = True) -> dict:
    """须按拓扑聚合信息并同步更新节点，不得退化为无结构平均。"""
    if _bad_bool(aggregates_by_topology, synchronous_update):
        return _mk(subject, _A["invalid"])
    if not aggregates_by_topology or not synchronous_update:
        return _mk(subject, _A["not_topology_aggregated"])
    return _mk(subject, _A["topology_ok"])


def check_symmetry(subject, *, style: str = "undirected",
                   symmetric_normalization: bool = True) -> dict:
    """无向图归一化须对称；有向图允许非对称 S，不得强行对称化。"""
    if style not in _STYLE or _bad_bool(symmetric_normalization):
        return _mk(subject, _A["invalid"])
    if style == "undirected" and not symmetric_normalization:
        return _mk(subject, _A["symmetry_mismatch"])
    return _mk(subject, _A["topology_ok"])


def audit(subject, *, adjacency_declared: bool = True, receiver_sender_convention: bool = True,
          self_loop_added: bool = True, degree_includes_self: bool = True,
          degree_from_adjacency: bool = True, normalization_declared: bool = True,
          aggregates_by_topology: bool = True, synchronous_update: bool = True,
          style: str = "undirected", symmetric_normalization: bool = True) -> dict:
    """拓扑一致性全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_topology_explicit(subject, adjacency_declared=adjacency_declared,
                                receiver_sender_convention=receiver_sender_convention),
        check_self_loop(subject, self_loop_added=self_loop_added, degree_includes_self=degree_includes_self),
        check_degree_derived(subject, degree_from_adjacency=degree_from_adjacency,
                             normalization_declared=normalization_declared),
        check_topology_aggregation(subject, aggregates_by_topology=aggregates_by_topology,
                                   synchronous_update=synchronous_update),
        check_symmetry(subject, style=style, symmetric_normalization=symmetric_normalization),
    ]
    for s in steps:
        if s["tmi_code"] != _A["topology_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["tmi_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_not_explicit_detected": check_topology_explicit("c1", adjacency_declared=False)["tmi_code"] == _A["topology_not_explicit"],
        "C1_no_convention_detected": check_topology_explicit("c1b", receiver_sender_convention=False)["tmi_code"] == _A["topology_not_explicit"],
        "C1_clean": check_topology_explicit("c1c")["tmi_code"] == _A["topology_ok"],
        "C2_no_loop_detected": check_self_loop("c2", self_loop_added=False)["tmi_code"] == _A["no_self_loop"],
        "C2_degree_excl_detected": check_self_loop("c2b", degree_includes_self=False)["tmi_code"] == _A["no_self_loop"],
        "C2_clean": check_self_loop("c2c")["tmi_code"] == _A["topology_ok"],
        "C3_degree_undeclared_detected": check_degree_derived("c3", degree_from_adjacency=False)["tmi_code"] == _A["degree_not_derived"],
        "C3_no_norm_detected": check_degree_derived("c3b", normalization_declared=False)["tmi_code"] == _A["degree_not_derived"],
        "C3_clean": check_degree_derived("c3c")["tmi_code"] == _A["topology_ok"],
        "C4_no_aggregate_detected": check_topology_aggregation("c4", aggregates_by_topology=False)["tmi_code"] == _A["not_topology_aggregated"],
        "C4_async_detected": check_topology_aggregation("c4b", synchronous_update=False)["tmi_code"] == _A["not_topology_aggregated"],
        "C4_clean": check_topology_aggregation("c4c")["tmi_code"] == _A["topology_ok"],
        "C5_sym_mismatch_detected": check_symmetry("c5", style="undirected", symmetric_normalization=False)["tmi_code"] == _A["symmetry_mismatch"],
        "C5_directed_asym_ok": check_symmetry("c5b", style="directed", symmetric_normalization=False)["tmi_code"] == _A["topology_ok"],
        "C5_clean": check_symmetry("c5c")["tmi_code"] == _A["topology_ok"],
        "enum_guard": check_symmetry("c6", style="maybe")["tmi_code"] == _A["invalid"],
        "bool_guard": check_topology_explicit("c7", adjacency_declared=1)["tmi_code"] == _A["invalid"],
        "audit_no_loop_detected": audit("c8", self_loop_added=False)["ok"] is False,
        "audit_degree_detected": audit("c9", degree_from_adjacency=False)["ok"] is False,
        "audit_sym_detected": audit("c10", symmetric_normalization=False)["ok"] is False,
        "audit_directed_ok": audit("c11", style="directed", symmetric_normalization=False)["ok"] is True,
        "audit_clean": audit("c12")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "TMI_PROBE_SCORED" if ok else "TMI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "not_explicit": audit("live_c1", adjacency_declared=False)["ok"] is False,
        "no_loop": audit("live_c2", self_loop_added=False)["ok"] is False,
        "degree_undeclared": audit("live_c3", degree_from_adjacency=False)["ok"] is False,
        "no_aggregate": audit("live_c4", aggregates_by_topology=False)["ok"] is False,
        "sym_mismatch": audit("live_c5", symmetric_normalization=False)["ok"] is False,
        "directed_ok": audit("live_c6", style="directed", symmetric_normalization=False)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "TMI_LIVE_GREEN" if ok else "TMI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
