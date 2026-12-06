""" ISG — Incremental Stack Gate 只读体检探针（InfoQ PR 重构文章借鉴）。

一手出处（详见 INFOQ_PR_REBUILD_DEEP_READ_20261206.md）：
InfoQ《GitHub 能流畅打开百万行 PR 了，但人类审查 200 行就开始掉质量》：
- 'GitHub 自己的堆叠式 Pull Request 已于 2026 年 7 月 30 日进入公开预览阶段，
  明确用于应对 AI 生成的巨型 Pull Request'；
- DEV Community 援引 Microsoft 研究：'PR 超过约 200 行时审查质量会急剧下降'。

为什么是新牙（严格去重）：generational_evidence_audit.check_change_scope 判产物/程序
变更的代际独立验证、overview_delivery_integrity.check_chunk_chain 保交付链完整、
aei_verification 验发布，均不判 '大变更拆成可独立验证的增量栈、每栈可独立回放、
不得单体黑箱提交'。全仓无该判据。

纪律：纯只读声明自洽，不承诺真有堆叠式 PR 产品在跑（存在≠有效性 KB-META01/KB-RSI07）；
self-reported 数字（200行/2200文件/百万行）不采信为普遍规律，仅作锚点。
受控枚举 mode + 真 bool，字面串/整数伪装一律 ISG.INVALID_INPUT；短路返回不事后加权；
中文锚点集中 _A；六字段边界固定；flag ISG_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"stack", "monolithic", "independent", "dependent", "replay", "no_replay"})

_A = {
    "invalid": "ISG.INVALID_INPUT",
    "monolithic_commit": "ISG.MONOLITHIC_COMMIT",
    "not_independent": "ISG.NOT_INDEPENDENT",
    "no_replay": "ISG.NO_REPLAY",
    "stack_ok": "ISG.STACK_OK",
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
    return {"subject": subject, "isg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_stack_decomposition(subject, *, mode: str = "stack",
                              decomposed_into_stack: bool = True,
                              monolithic_submit: bool = False) -> dict:
    """大变更须拆为增量栈；单体黑箱提交拦截。"""
    if mode not in _MODE or _bad_bool(decomposed_into_stack, monolithic_submit):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "monolithic" or monolithic_submit or not decomposed_into_stack:
        return _mk(subject, _A["monolithic_commit"], blocked_at="decomposition")
    return _mk(subject, _A["stack_ok"])


def check_independent_verifiability(subject, *, mode: str = "independent",
                                    each_stack_independently_verifiable: bool = True,
                                    stacks_mutually_dependent: bool = False) -> dict:
    """每栈须可独立验证；栈间互相依赖致不可独立回放的拦截。"""
    if mode not in _MODE or _bad_bool(each_stack_independently_verifiable, stacks_mutually_dependent):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "dependent" or stacks_mutually_dependent or not each_stack_independently_verifiable:
        return _mk(subject, _A["not_independent"], blocked_at="independence")
    return _mk(subject, _A["stack_ok"])


def check_no_monolithic_commit(subject, *, mode: str = "replay",
                               each_stack_replayable: bool = True,
                               hidden_in_bulk: bool = False) -> dict:
    """每栈须可单独回放验证；藏在批量里的拦截。"""
    if mode not in _MODE or _bad_bool(each_stack_replayable, hidden_in_bulk):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "no_replay" or hidden_in_bulk or not each_stack_replayable:
        return _mk(subject, _A["no_replay"], blocked_at="replay")
    return _mk(subject, _A["stack_ok"])


def selfcheck() -> dict:
    det = {
        "stack_clean": check_stack_decomposition("s")["isg_code"] == _A["stack_ok"],
        "monolithic_rejected": check_stack_decomposition("s", mode="monolithic", monolithic_submit=True)["isg_code"] == _A["monolithic_commit"],
        "not_decomposed_rejected": check_stack_decomposition("s", decomposed_into_stack=False)["isg_code"] == _A["monolithic_commit"],
        "independent_clean": check_independent_verifiability("s")["isg_code"] == _A["stack_ok"],
        "dependent_rejected": check_independent_verifiability("s", mode="dependent", stacks_mutually_dependent=True)["isg_code"] == _A["not_independent"],
        "not_verifiable_rejected": check_independent_verifiability("s", each_stack_independently_verifiable=False)["isg_code"] == _A["not_independent"],
        "replay_clean": check_no_monolithic_commit("s")["isg_code"] == _A["stack_ok"],
        "no_replay_rejected": check_no_monolithic_commit("s", mode="no_replay", each_stack_replayable=False)["isg_code"] == _A["no_replay"],
        "hidden_rejected": check_no_monolithic_commit("s", hidden_in_bulk=True)["isg_code"] == _A["no_replay"],
        "str_mode_invalid": check_stack_decomposition("s", mode="stacked")["isg_code"] == _A["invalid"],
        "int_bool_invalid": check_stack_decomposition("s", monolithic_submit=1)["isg_code"] == _A["invalid"],
        "str_bool_invalid": check_independent_verifiability("s", stacks_mutually_dependent="no")["isg_code"] == _A["invalid"],
        "blocked_at_present": check_stack_decomposition("s", monolithic_submit=True)["blocked_at"] == "decomposition",
        "six_fields_fixed": all(check_stack_decomposition("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["stack_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "ISG_PROBE_SCORED" if ok else "ISG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "stack_clean": check_stack_decomposition("live")["isg_code"] == _A["stack_ok"],
        "independent_clean": check_independent_verifiability("live")["isg_code"] == _A["stack_ok"],
        "replay_clean": check_no_monolithic_commit("live")["isg_code"] == _A["stack_ok"],
    }
    return {"flag": "ISG_PROBE_SCORED" if all(shots.values()) else "ISG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
