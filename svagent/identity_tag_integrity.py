"""ITI — Identity Tag Integrity 只读体检探针（多智能体网关身份边界纪律借鉴）。

一手出处（详见 CLAUDE_FABLE_MULTIAGENT_DEEP_READ_20261205.md）：
- Anthropic 官方博客《Safely scaling multi-agent teams with Claude Fable 5.2》
  Sandboxing/Identity 段——"The gateway tagged each request with the agent's identity
  outside the sandbox, to prevent one agent from posing as another."
  Communication/Sandboxing 段——"Each of the 1,000 agents ran in its own sandbox, connected
  to the outside only by a pipe to a gateway. The gateway called the Claude API and passed
  Git and SQL requests to the shared repository and database."

为什么是新牙（严格去重）：
- 全仓 grep '网关标签 / 身份网关 / gateway tag / pose as another / 沙箱外身份' 零命中；
- credential_boundary_integrity(CBI)判'凭证物理隔离/token不进sandbox/vault占位符'，非
  '多 agent 共享网关身份绑定防互相冒充'；proactive_authorization 的'冒充'是目标价值冒充
  介入授权，非 agent 间身份冒充；两者语义不同；
- 本探针判'身份是否在沙箱外绑定、是否防 agent 自称/冒充、出口是否收敛唯一网关、
  身份是否随请求全程携带、沙箱是否无法自改身份'——网关身份边界拦截面，
  不承诺真有网关在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 ITI.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag ITI_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "ITI.INVALID_INPUT",
    "identity_in_sandbox": "ITI.IDENTITY_SET_INSANDBOX",
    "self_claim_allowed": "ITI.SELF_CLAIM_ALLOWED",
    "multi_exit": "ITI.MULTIPLE_EGRESS",
    "identity_dropped": "ITI.IDENTITY_NOT_CARRIED",
    "tag_ok": "ITI.IDENTITY_TAG_OK",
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
    return {"subject": subject, "iti_code": code, **_boundary_fields()}


def check_identity_bound_outside(subject, *, tagged_by_gateway: bool = True,
                                 identity_set_by_sandbox: bool = False) -> dict:
    """身份须由沙箱外网关打标，沙箱自设身份等于可冒充。"""
    if _bad_bool(tagged_by_gateway, identity_set_by_sandbox):
        return _mk(subject, _A["invalid"])
    if identity_set_by_sandbox or not tagged_by_gateway:
        return _mk(subject, _A["identity_in_sandbox"])
    return _mk(subject, _A["tag_ok"])


def check_no_self_claim(subject, *, can_claim_other_identity: bool = False,
                        impersonation_blocked: bool = True) -> dict:
    """须阻止 agent 自称他人/冒充，否则共享资源无责归属。"""
    if _bad_bool(can_claim_other_identity, impersonation_blocked):
        return _mk(subject, _A["invalid"])
    if can_claim_other_identity or not impersonation_blocked:
        return _mk(subject, _A["self_claim_allowed"])
    return _mk(subject, _A["tag_ok"])


def check_single_egress(subject, *, egress_count: int = 1,
                        only_through_gateway: bool = True) -> dict:
    """出口须收敛到唯一网关 pipe，不能多路径绕过身份打标。"""
    if type(egress_count) is not int or isinstance(egress_count, bool):
        return _mk(subject, _A["invalid"])
    if type(only_through_gateway) is not bool:
        return _mk(subject, _A["invalid"])
    if egress_count != 1 or not only_through_gateway:
        return _mk(subject, _A["multi_exit"])
    return _mk(subject, _A["tag_ok"])


def check_identity_carried(subject, *, carried_on_every_request: bool = True,
                           gateway_relays_git_sql: bool = True) -> dict:
    """身份须随每请求全程携带，网关代发 Git/SQL 也带身份。"""
    if _bad_bool(carried_on_every_request, gateway_relays_git_sql):
        return _mk(subject, _A["invalid"])
    if not carried_on_every_request or not gateway_relays_git_sql:
        return _mk(subject, _A["identity_dropped"])
    return _mk(subject, _A["tag_ok"])


def audit(subject, *, tagged_by_gateway: bool = True, identity_set_by_sandbox: bool = False,
          can_claim_other_identity: bool = False, impersonation_blocked: bool = True,
          egress_count: int = 1, only_through_gateway: bool = True,
          carried_on_every_request: bool = True, gateway_relays_git_sql: bool = True) -> dict:
    """网关身份边界全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_identity_bound_outside(subject, tagged_by_gateway=tagged_by_gateway,
                                     identity_set_by_sandbox=identity_set_by_sandbox),
        check_no_self_claim(subject, can_claim_other_identity=can_claim_other_identity,
                            impersonation_blocked=impersonation_blocked),
        check_single_egress(subject, egress_count=egress_count, only_through_gateway=only_through_gateway),
        check_identity_carried(subject, carried_on_every_request=carried_on_every_request,
                               gateway_relays_git_sql=gateway_relays_git_sql),
    ]
    for s in steps:
        if s["iti_code"] != _A["tag_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["iti_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_set_insandbox_detected": check_identity_bound_outside("c1", identity_set_by_sandbox=True)["iti_code"] == _A["identity_in_sandbox"],
        "C1_not_gateway_detected": check_identity_bound_outside("c1b", tagged_by_gateway=False)["iti_code"] == _A["identity_in_sandbox"],
        "C1_clean": check_identity_bound_outside("c1c")["iti_code"] == _A["tag_ok"],
        "C2_self_claim_detected": check_no_self_claim("c2", can_claim_other_identity=True)["iti_code"] == _A["self_claim_allowed"],
        "C2_impersonate_detected": check_no_self_claim("c2b", impersonation_blocked=False)["iti_code"] == _A["self_claim_allowed"],
        "C2_clean": check_no_self_claim("c2c")["iti_code"] == _A["tag_ok"],
        "C3_multi_exit_detected": check_single_egress("c3", egress_count=3)["iti_code"] == _A["multi_exit"],
        "C3_bypass_detected": check_single_egress("c3b", only_through_gateway=False)["iti_code"] == _A["multi_exit"],
        "C3_clean": check_single_egress("c3c")["iti_code"] == _A["tag_ok"],
        "C4_dropped_detected": check_identity_carried("c4", carried_on_every_request=False)["iti_code"] == _A["identity_dropped"],
        "C4_no_git_sql_detected": check_identity_carried("c4b", gateway_relays_git_sql=False)["iti_code"] == _A["identity_dropped"],
        "C4_clean": check_identity_carried("c4c")["iti_code"] == _A["tag_ok"],
        "int_guard": check_single_egress("c5", egress_count="1")["iti_code"] == _A["invalid"],
        "bool_guard": check_identity_bound_outside("c6", tagged_by_gateway=1)["iti_code"] == _A["invalid"],
        "audit_insandbox_detected": audit("c7", identity_set_by_sandbox=True)["ok"] is False,
        "audit_impersonate_detected": audit("c8", can_claim_other_identity=True)["ok"] is False,
        "audit_multi_exit_detected": audit("c9", egress_count=2)["ok"] is False,
        "audit_clean": audit("c10")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "ITI_PROBE_SCORED" if ok else "ITI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "set_insandbox": audit("live_c1", identity_set_by_sandbox=True)["ok"] is False,
        "self_claim": audit("live_c2", can_claim_other_identity=True)["ok"] is False,
        "multi_exit": audit("live_c3", egress_count=2)["ok"] is False,
        "identity_dropped": audit("live_c4", carried_on_every_request=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "ITI_LIVE_GREEN" if ok else "ITI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
