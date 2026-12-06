""" HAC — Harness Agent-Native Contract 只读体检探针（CLI-Anything 技术报告借鉴）。

一手出处（详见 CLI_ANYTHING_DEEP_READ_20261206.md）：
CLI-Anything: Towards Agent-Native Computer Use (arXiv:2606.03854, Yang/Fan/Huang, 2026-06-02)：
- 最小 agent-native 软件契约 H=(S,C,I,R,V,D)：S 持久状态空间 / C 命令词表 / I 检查面 /
  R 渲染导出关系(委托真后端) / V 验证层 / D 发现层；
- 六不变量：Explicit state / Typed actions / Cheap inspection / Backend truth /
  Programmatic verification / Discoverability；
- Verification Becomes Execution: 'If an artifact can be checked by code, it can often be
  built through code', 构建面与验证面在同一 artifact boundary 相遇。

为什么是新牙（严格去重）：锚点1 H 六元组契约全仓零命中(interface_contract_honesty 4维 /
external_benchmark_probe.interface_contract 6字段是探针纪律字段非 H 六元组)；锚点3 验证即执行
在 verification_gate_discipline 部分重叠, 本探针仅以 backend_truth_boundary 子检查承接, 不重复造轮子。

纪律：纯只读声明自洽, 不承诺真有 CLI harness 生成器/CLI-Hub/真实后端在跑(存在≠有效性 KB-META01)；
self-reported 数字(65/18/61/87.8%/7.19x)不采信为普遍规律, 仅作锚点。
受控枚举 mode + 真 bool, 字面串/整数伪装一律 HAC.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；flag HAC_PROBE_SCORED 不自封 GREEN；不注册 _LAZY、不定义 live_regression
（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"six", "incomplete", "state", "hidden_state", "backend", "toy_backend"})

_A = {
    "invalid": "HAC.INVALID_INPUT",
    "incomplete_contract": "HAC.INCOMPLETE_CONTRACT",
    "hidden_state": "HAC.HIDDEN_STATE",
    "toy_backend": "HAC.TOY_BACKEND",
    "contract_ok": "HAC.CONTRACT_OK",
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


def _mk(subject, code, *, blocked_at=None):
    return {"subject": subject, "hac_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_six_tuple_completeness(subject, *, mode: str = "six",
                                 has_persistent_state: bool = True,
                                 has_command_vocab: bool = True,
                                 has_inspection: bool = True,
                                 has_render_relation: bool = True,
                                 has_verification: bool = True,
                                 has_discovery: bool = True) -> dict:
    """H=(S,C,I,R,V,D) 六元组须齐备；缺任一维拦截为不完整契约。"""
    flags = (has_persistent_state, has_command_vocab, has_inspection,
             has_render_relation, has_verification, has_discovery)
    if mode not in _MODE or _bad_bool(*flags):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "incomplete" or not all(flags):
        return _mk(subject, _A["incomplete_contract"], blocked_at="six_tuple")
    return _mk(subject, _A["contract_ok"])


def check_explicit_inspectable_state(subject, *, mode: str = "state",
                                     workspace_named_and_saved: bool = True,
                                     state_inspectable: bool = True,
                                     hidden_focus_is_truth: bool = False) -> dict:
    """显式状态不变量：工作区须命名/保存/可检查；隐藏焦点不得为唯一真值。"""
    if mode not in _MODE or _bad_bool(workspace_named_and_saved, state_inspectable, hidden_focus_is_truth):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "hidden_state" or hidden_focus_is_truth or not workspace_named_and_saved or not state_inspectable:
        return _mk(subject, _A["hidden_state"], blocked_at="explicit_state")
    return _mk(subject, _A["contract_ok"])


def check_backend_truth_boundary(subject, *, mode: str = "backend",
                                 render_delegates_to_real_backend: bool = True,
                                 verification_at_artifact_boundary: bool = True,
                                 python_imitation_substitutes_backend: bool = False) -> dict:
    """Backend truth + Verification-as-Execution：渲染委托真后端, 验证落在同一制品边界；Python 仿制拦截。"""
    if mode not in _MODE or _bad_bool(render_delegates_to_real_backend, verification_at_artifact_boundary,
                                      python_imitation_substitutes_backend):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (mode == "toy_backend" or python_imitation_substitutes_backend
            or not render_delegates_to_real_backend or not verification_at_artifact_boundary):
        return _mk(subject, _A["toy_backend"], blocked_at="backend_truth")
    return _mk(subject, _A["contract_ok"])


def selfcheck() -> dict:
    det = {
        "six_clean": check_six_tuple_completeness("s")["hac_code"] == _A["contract_ok"],
        "incomplete_rejected": check_six_tuple_completeness("s", mode="incomplete")["hac_code"] == _A["incomplete_contract"],
        "missing_dim_rejected": check_six_tuple_completeness("s", has_discovery=False)["hac_code"] == _A["incomplete_contract"],
        "state_clean": check_explicit_inspectable_state("s")["hac_code"] == _A["contract_ok"],
        "hidden_state_rejected": check_explicit_inspectable_state("s", mode="hidden_state", hidden_focus_is_truth=True)["hac_code"] == _A["hidden_state"],
        "unsaved_rejected": check_explicit_inspectable_state("s", workspace_named_and_saved=False)["hac_code"] == _A["hidden_state"],
        "backend_clean": check_backend_truth_boundary("s")["hac_code"] == _A["contract_ok"],
        "toy_rejected": check_backend_truth_boundary("s", mode="toy_backend", python_imitation_substitutes_backend=True)["hac_code"] == _A["toy_backend"],
        "no_boundary_rejected": check_backend_truth_boundary("s", verification_at_artifact_boundary=False)["hac_code"] == _A["toy_backend"],
        "str_mode_invalid": check_six_tuple_completeness("s", mode="seven")["hac_code"] == _A["invalid"],
        "int_bool_invalid": check_explicit_inspectable_state("s", state_inspectable=1)["hac_code"] == _A["invalid"],
        "str_bool_invalid": check_backend_truth_boundary("s", python_imitation_substitutes_backend="no")["hac_code"] == _A["invalid"],
        "blocked_at_present": check_six_tuple_completeness("s", mode="incomplete")["blocked_at"] == "six_tuple",
        "six_fields_fixed": all(check_six_tuple_completeness("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["contract_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "HAC_PROBE_SCORED" if ok else "HAC_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "six_clean": check_six_tuple_completeness("live")["hac_code"] == _A["contract_ok"],
        "state_clean": check_explicit_inspectable_state("live")["hac_code"] == _A["contract_ok"],
        "backend_clean": check_backend_truth_boundary("live")["hac_code"] == _A["contract_ok"],
    }
    return {"flag": "HAC_PROBE_SCORED" if all(shots.values()) else "HAC_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
