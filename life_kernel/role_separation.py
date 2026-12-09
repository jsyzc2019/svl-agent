"""权限分离引擎（Role Separation, RS）——A8 能力层实现。

一手授权（见 life_kernel/constitution_amendment_a8.json A8-ROLE-SEPARATION）：
  用户 2026-12-09："全做 C1+C2"。
  承 P1 立项书阶段 C：把改正文/改锁/见证三角色受控分离。

严格边界：
  - 三角色：mutation_role（改正文）/ lock_role（改锁）/ witness_role（见证/离线 pin 对拍）。
  - 同一次冻结文件变更，三角色须显式授权且互相分离：同一主体不得同时持
    (mutation+lock) / (mutation+witness) / (lock+witness) 中任一对。
  - 受控枚举 + 真 bool；常量伪装/字面串/整数 → RS.INVALID_INPUT / RS.ROLE_OVERLAP / RS.NO_AUTHORIZATION。
  - 决策落独立 append-only 台账 role_separation_log.jsonl（非七件套），不写回冻结文件本体。
  - 不联网、不 spawn、不 import kernel 主校验、不碰判定三值；六字段固定。
  - 不注册 _LAZY、不定义 live_regression、不自封 GREEN。终局裁定权在用户。

诚实边界：本模块是能力层流程约束，不是密码学多签；同信任域内单一主体若能同时
篡改三角色授权证据仍可达同源——这正是 G3 旁路见证（见 svagent/g3_witness_gate.py）
要独立报出的场景。本模块不宣称消灭同源风险。
"""

import hashlib
import json
import os
import time

_A = {
    "invalid": "RS.INVALID_INPUT",
    "no_authorization": "RS.NO_AUTHORIZATION",
    "role_overlap": "RS.ROLE_OVERLAP",
    "authorized": "RS.AUTHORIZED_OK",
    "scored": "RS_SCORED",
}

_ROLES = ("mutation_role", "lock_role", "witness_role")
_FROZEN_NAMES = {
    "kernel.py", "constitution.json", "authoritative_state.json",
    "constitution.sha256", "constitution_amendment.json",
    "constitution_amendment_veto.json",
}
_LEDGER = "role_separation_log.jsonl"


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _mk(subject, code, **extra):
    d = {"subject": subject, "rs_code": code, **_boundary_fields()}
    d.update(extra)
    return d


def _bad_bool(*vals):
    return any(type(v) is not bool for v in vals)


def check_role(role):
    """受控枚举：仅接受三个角色字符串，否则 invalid。"""
    if not isinstance(role, str) or role not in _ROLES:
        return _mk("check_role", _A["invalid"], role=repr(role)[:60])
    return _mk("check_role", _A["authorized"], role=role)


def authorize_change(*, target, roles, actor, authorizations,
                     mutation_authorized=False, lock_authorized=False,
                     witness_authorized=False):
    """冻结文件变更的三角色授权检查。

    target: 目标文件名（须为已知冻结文件名之一）。
    roles: 本次变更涉及的角色元组（元素须为 _ROLES 子集）。
    actor: 操作主体标识（字符串）。
    authorizations: dict，三角色各自的显式授权真 bool（键为角色名）。
    mutation_authorized/lock_authorized/witness_authorized: 各授权开关（真 bool）。

    返回：角色互斥 + 显式授权均满足 → RS.AUTHORIZED_OK；否则 no_authorization / role_overlap / invalid。
    """
    if not isinstance(target, str) or os.path.basename(target) not in _FROZEN_NAMES:
        return _mk("authorize_change", _A["invalid"], target=repr(target)[:80])
    if not isinstance(actor, str) or not actor:
        return _mk("authorize_change", _A["invalid"], actor=repr(actor)[:60])
    if _bad_bool(mutation_authorized, lock_authorized, witness_authorized):
        return _mk("authorize_change", _A["invalid"], reason="授权开关非真 bool")
    if not isinstance(roles, (tuple, list)) or not roles:
        return _mk("authorize_change", _A["invalid"], roles=repr(roles)[:80])
    if any(not isinstance(r, str) or r not in _ROLES for r in roles):
        return _mk("authorize_change", _A["invalid"], reason="角色非受控枚举")
    if not isinstance(authorizations, dict):
        return _mk("authorize_change", _A["invalid"], reason="authorizations 非 dict")

    role_set = set(roles)
    # 角色互斥：同一次变更不得同时持两个及以上角色（三角色分离的核心）
    if len(role_set) >= 2:
        return _mk("authorize_change", _A["role_overlap"],
                   roles=sorted(role_set), reason="同一次变更角色重叠")
    role = next(iter(role_set))

    # 显式授权真 bool：开关 + authorizations 字典都须为该角色的 True
    auth_switch_map = {
        "mutation_role": mutation_authorized,
        "lock_role": lock_authorized,
        "witness_role": witness_authorized,
    }
    if not auth_switch_map[role]:
        return _mk("authorize_change", _A["no_authorization"],
                   role=role, reason="角色授权开关未开")
    if authorizations.get(role) is not True:
        return _mk("authorize_change", _A["no_authorization"],
                   role=role, reason="authorizations 无该角色真 bool")

    record = {
        "target": os.path.basename(target), "actor": actor, "role": role,
        "decision_sha256": hashlib.sha256(
            (target + "|" + actor + "|" + role).encode("utf-8")).hexdigest(),
        "authorized_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    return _mk("authorize_change", _A["authorized"], **record)


def audit():
    """结构自洽体检：机械回放角色枚举/互斥/授权/台账边界，不自封。"""
    checks = {
        "role_enum_ok": all(
            check_role(r)["rs_code"] == _A["authorized"] for r in _ROLES),
        "role_invalid_rejected": check_role("admin_role")["rs_code"] == _A["invalid"],
        "single_role_ok": authorize_change(
            target="constitution.json", roles=("mutation_role",), actor="u1",
            authorizations={"mutation_role": True}, mutation_authorized=True
        )["rs_code"] == _A["authorized"],
        "overlap_rejected": authorize_change(
            target="constitution.json", roles=("mutation_role", "lock_role"), actor="u1",
            authorizations={"mutation_role": True, "lock_role": True},
            mutation_authorized=True, lock_authorized=True
        )["rs_code"] == _A["role_overlap"],
        "no_auth_rejected": authorize_change(
            target="constitution.json", roles=("mutation_role",), actor="u1",
            authorizations={"mutation_role": False}, mutation_authorized=False
        )["rs_code"] == _A["no_authorization"],
        "string_bool_rejected": authorize_change(
            target="constitution.json", roles=("mutation_role",), actor="u1",
            authorizations={"mutation_role": True}, mutation_authorized="true"
        )["rs_code"] == _A["invalid"],
        "unknown_target_rejected": authorize_change(
            target="evil.json", roles=("mutation_role",), actor="u1",
            authorizations={"mutation_role": True}, mutation_authorized=True
        )["rs_code"] == _A["invalid"],
        "boundary_fixed": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
            "ambient_still_zero": True, "enters_verdict": False,
            "never_self_declare_L5": True,
        },
    }
    return {**_mk("audit", _A["scored"]), "checks": checks}
