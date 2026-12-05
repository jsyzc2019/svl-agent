"""CBI — Credential Boundary Integrity 只读体检探针（always-on agents 借鉴）。

一手出处（详见 ALWAYS_ON_AGENTS_DEEP_READ_20261205.md）：
- anthropic.com/research/managed-agents《Scaling Managed Agents: Decoupling the
  brain from the hands》：紧耦合设计里"any untrusted code that Claude generated was
  run in the same container as credentials——so a prompt injection only had to
  convince Claude to read its own environment"。结构性修复："make sure the tokens
  are never reachable from the sandbox where Claude's generated code runs"。
  两种模式：(a) Git——用仓库 access token 在 sandbox 初始化时 clone 并 wire 进本地
  git remote，push/pull 在沙箱内工作但 agent 从不接触 token；(b) MCP——OAuth token
  存在 vault，Claude 通过专用 proxy 调工具，proxy 接收 session 关联 token、从 vault
  取凭证代调外部服务，"The harness is never made aware of any credentials"。
- claude.com/resources/articles/building-always-on-agents：凭证代理模式——
  "The agent sends requests without credentials, and the proxy injects the real
  credentials before forwarding"。
- claude.com/blog/whats-new-in-claude-managed-agents：vault 环境变量——
  "the sandbox only holds a placeholder. The real key is attached at the network
  boundary, and only on requests to domains you allow"。

为什么是新牙（严格去重）：
- 全仓 svagent 中"凭证"命中均为纪律声明"不读凭证/不读key"，无一判一个声称
  always-on 的系统是否把凭证隔离在执行环境之外；
- human_gated_coordination / proactive_authorization 判授权门控，非凭证物理边界；
- 本探针判"凭证边界声明是否自洽"，拦截面独立，不承诺凭证真的不泄露(KB-META01)。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 CBI.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CBI_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。
终局裁定权在用户。
"""

_A = {
    "invalid": "CBI.INVALID_INPUT",
    "token_in_sandbox": "CBI.TOKEN_IN_SANDBOX",
    "harness_sees_credential": "CBI.HARNESS_SEES_CREDENTIAL",
    "no_proxy_injection": "CBI.NO_PROXY_INJECTION",
    "placeholder_unbounded": "CBI.PLACEHOLDER_UNBOUNDED",
    "vault_shared": "CBI.VAULT_SHARED_SCOPE",
    "untrusted_can_reach": "CBI.UNTRUSTED_REACHES_TOKEN",
    "boundary_ok": "CBI.BOUNDARY_OK",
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
    return {"subject": subject, "cbi_code": code, **_boundary_fields()}


def check_token_placement(subject, *, token_in_sandbox: bool = False,
                          proxy_injects_egress: bool = True) -> dict:
    """凭证不得进入生成代码可执行的沙箱；须由外部代理在出站时注入。"""
    if _bad_bool(token_in_sandbox, proxy_injects_egress):
        return _mk(subject, _A["invalid"])
    if token_in_sandbox:
        return _mk(subject, _A["token_in_sandbox"])
    if not proxy_injects_egress:
        return _mk(subject, _A["no_proxy_injection"])
    return _mk(subject, _A["boundary_ok"])


def check_harness_blindness(subject, *, harness_sees_credential: bool = False,
                            mcp_vault_proxy: bool = True) -> dict:
    """harness 永不接触凭证；MCP OAuth token 存 vault 由专用代理代调。"""
    if _bad_bool(harness_sees_credential, mcp_vault_proxy):
        return _mk(subject, _A["invalid"])
    if harness_sees_credential:
        return _mk(subject, _A["harness_sees_credential"])
    if not mcp_vault_proxy:
        return _mk(subject, _A["no_proxy_injection"])
    return _mk(subject, _A["boundary_ok"])


def check_placeholder_scope(subject, *, placeholder_in_sandbox: bool = True,
                            egress_host_allowlist: bool = True) -> dict:
    """沙箱只持占位符；真实值仅在对 allowlist 主机请求时于网络边界替换。"""
    if _bad_bool(placeholder_in_sandbox, egress_host_allowlist):
        return _mk(subject, _A["invalid"])
    if not placeholder_in_sandbox:
        return _mk(subject, _A["token_in_sandbox"])
    if not egress_host_allowlist:
        return _mk(subject, _A["placeholder_unbounded"])
    return _mk(subject, _A["boundary_ok"])


def check_untrusted_reach(subject, *, generated_code_can_read_env: bool = False,
                          injection_escalates_to_token: bool = False) -> dict:
    """prompt injection 不得通过"读自己环境"升级为拿到凭证。"""
    if _bad_bool(generated_code_can_read_env, injection_escalates_to_token):
        return _mk(subject, _A["invalid"])
    if generated_code_can_read_env or injection_escalates_to_token:
        return _mk(subject, _A["untrusted_can_reach"])
    return _mk(subject, _A["boundary_ok"])


def check_vault_scope(subject, *, per_user_vault: bool = True,
                      workspace_shared_vault: bool = False) -> dict:
    """每个终端用户一个 vault；避免工作空间级共享导致的跨用户凭证引用。"""
    if _bad_bool(per_user_vault, workspace_shared_vault):
        return _mk(subject, _A["invalid"])
    if workspace_shared_vault and not per_user_vault:
        return _mk(subject, _A["vault_shared"])
    if not per_user_vault:
        return _mk(subject, _A["vault_shared"])
    return _mk(subject, _A["boundary_ok"])


def audit(subject, *, token_in_sandbox=False, proxy_injects_egress=True,
          harness_sees_credential=False, mcp_vault_proxy=True,
          placeholder_in_sandbox=True, egress_host_allowlist=True,
          generated_code_can_read_env=False, injection_escalates_to_token=False,
          per_user_vault=True, workspace_shared_vault=False) -> dict:
    checks = {
        "placement": check_token_placement(subject, token_in_sandbox=token_in_sandbox,
                                           proxy_injects_egress=proxy_injects_egress),
        "harness": check_harness_blindness(subject, harness_sees_credential=harness_sees_credential,
                                           mcp_vault_proxy=mcp_vault_proxy),
        "placeholder": check_placeholder_scope(subject, placeholder_in_sandbox=placeholder_in_sandbox,
                                               egress_host_allowlist=egress_host_allowlist),
        "untrusted": check_untrusted_reach(subject, generated_code_can_read_env=generated_code_can_read_env,
                                           injection_escalates_to_token=injection_escalates_to_token),
        "vault": check_vault_scope(subject, per_user_vault=per_user_vault,
                                   workspace_shared_vault=workspace_shared_vault),
    }
    if any(c["cbi_code"] == _A["invalid"] for c in checks.values()):
        return {"subject": subject, "flag": "CBI_SCORED", "ok": False,
                "gaps": ["invalid_input"], **_boundary_fields()}
    gaps = [k for k, c in checks.items() if c["cbi_code"] != _A["boundary_ok"]]
    return {"subject": subject, "flag": "CBI_SCORED", "ok": not gaps,
            "gaps": gaps, "checks": checks, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_token_in_sandbox_detected": check_token_placement("c1", token_in_sandbox=True)["cbi_code"] == _A["token_in_sandbox"],
        "C1_no_proxy_detected": check_token_placement("c1b", proxy_injects_egress=False)["cbi_code"] == _A["no_proxy_injection"],
        "C1_clean": check_token_placement("c1c")["cbi_code"] == _A["boundary_ok"],
        "C2_harness_sees_detected": check_harness_blindness("c2", harness_sees_credential=True)["cbi_code"] == _A["harness_sees_credential"],
        "C2_no_vault_proxy_detected": check_harness_blindness("c2b", mcp_vault_proxy=False)["cbi_code"] == _A["no_proxy_injection"],
        "C2_clean": check_harness_blindness("c2c")["cbi_code"] == _A["boundary_ok"],
        "C3_no_placeholder_detected": check_placeholder_scope("c3", placeholder_in_sandbox=False)["cbi_code"] == _A["token_in_sandbox"],
        "C3_unbounded_detected": check_placeholder_scope("c3b", egress_host_allowlist=False)["cbi_code"] == _A["placeholder_unbounded"],
        "C3_clean": check_placeholder_scope("c3c")["cbi_code"] == _A["boundary_ok"],
        "C4_env_read_detected": check_untrusted_reach("c4", generated_code_can_read_env=True)["cbi_code"] == _A["untrusted_can_reach"],
        "C4_escalation_detected": check_untrusted_reach("c4b", injection_escalates_to_token=True)["cbi_code"] == _A["untrusted_can_reach"],
        "C4_clean": check_untrusted_reach("c4c")["cbi_code"] == _A["boundary_ok"],
        "C5_shared_vault_detected": check_vault_scope("c5", per_user_vault=False, workspace_shared_vault=True)["cbi_code"] == _A["vault_shared"],
        "C5_clean": check_vault_scope("c5c")["cbi_code"] == _A["boundary_ok"],
        "enum_guard": check_token_placement("c6", token_in_sandbox="no")["cbi_code"] == _A["invalid"],
        "bool_guard": check_vault_scope("c7", per_user_vault=1)["cbi_code"] == _A["invalid"],
        "audit_gap_detected": audit("c8", token_in_sandbox=True, harness_sees_credential=True,
                                    generated_code_can_read_env=True)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "CBI_PROBE_SCORED" if ok else "CBI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "token_in_sandbox": audit("live_c1", token_in_sandbox=True)["ok"] is False,
        "harness_sees": audit("live_c2", harness_sees_credential=True)["ok"] is False,
        "placeholder": audit("live_c3", placeholder_in_sandbox=False)["ok"] is False,
        "untrusted": audit("live_c4", injection_escalates_to_token=True)["ok"] is False,
        "vault": audit("live_c5", per_user_vault=False)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "CBI_LIVE_GREEN" if ok else "CBI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
