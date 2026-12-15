"""IAP — Implementation Authority Probe 只读体检探针（DeepSeek-V4.1-Flash-1214 模型卡借鉴）。

一手出处（research_deepseek_v41flash_1214/，prereg SHA 76b365d1，锚点 12/12 连续命中）：
- ModelScope 模型卡 README（SHA fed75f7c）：
  'in case of any discrepancy, the `encoding` implementation is authoritative'；
  'we include a Jinja-format chat template ... for reference only'；
  'Model inference, tool execution, and HTTP transport are left to the caller'；
  'a self-contained Python reference implementation (`encoding.py`) with test cases for
   multi-turn conversations, tool calling, thinking mode, numeric reasoning effort,
   mid-conversation system messages, and interleaved image content'。
核心纪律：同一协议同时存在「可执行参考实现」与「声明性模板」两份表示时，必须显式声明
冲突时以谁为准；权威须落在可执行实现而非模板；冲突规则须声明且倒向实现；作为权威的
实现须自带边界用例测试；协议工具包须把推理/工具执行/HTTP 传输留给调用方。

为什么是新牙（严格去重，详见 SAFARI_DEEPSEEK_V41FLASH_1214_MODELCARD.md）：
- session_continuity 判「是否存在单一真相源」（持久状态/inbox），不判多表示冲突时谁权威；
- proxy_bound_discipline 判「代理指标是否被当权威及其漂移」，不判可执行 vs 声明性表示排序；
- hook_dispatch_governance_probe / foundation_anchor_consistency 判单真值源声明与哈希一致，
  不判「模板仅参考、实现权威、冲突倒向实现」这组四判据；
- 本探针只判声明与结构自洽，不承诺真有参考实现在跑（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 IAP.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag IAP_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_AUTHORITY = frozenset({"executable", "declarative", "none"})

_A = {
    "invalid": "IAP.INVALID_INPUT",
    "authority_undeclared": "IAP.AUTHORITY_UNDECLARED",
    "authority_misplaced": "IAP.AUTHORITY_MISPLACED",
    "conflict_rule_missing": "IAP.CONFLICT_RULE_MISSING",
    "conflict_tie_wrong": "IAP.CONFLICT_TIE_WRONG",
    "tests_missing": "IAP.TESTS_MISSING",
    "edge_coverage_partial": "IAP.EDGE_COVERAGE_PARTIAL",
    "scope_overreach": "IAP.SCOPE_OVERREACH",
    "authority_ok": "IAP.AUTHORITY_OK",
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
    return {"subject": subject, "iap_code": code, **_boundary_fields()}


def check_authority_declared(subject, *, executable_ref_exists: bool = True,
                             declarative_ref_exists: bool = True,
                             authority_declared: bool = True,
                             authority_target: str = "executable") -> dict:
    """两份表示并存须声明权威；权威须落在可执行实现，声明性模板仅供参考。"""
    if (_bad_bool(executable_ref_exists, declarative_ref_exists, authority_declared)
            or type(authority_target) is not str or authority_target not in _AUTHORITY):
        return _mk(subject, _A["invalid"])
    dual = executable_ref_exists and declarative_ref_exists
    if dual and not authority_declared:
        return _mk(subject, _A["authority_undeclared"])
    if dual and authority_target == "declarative":
        return _mk(subject, _A["authority_misplaced"])
    if dual and authority_target == "none":
        return _mk(subject, _A["authority_undeclared"])
    return _mk(subject, _A["authority_ok"])


def check_conflict_rule(subject, *, discrepancy_rule_declared: bool = True,
                        tie_goes_to_executable: bool = True) -> dict:
    """冲突规则须声明，且冲突时倒向可执行实现而非模板。"""
    if _bad_bool(discrepancy_rule_declared, tie_goes_to_executable):
        return _mk(subject, _A["invalid"])
    if not discrepancy_rule_declared:
        return _mk(subject, _A["conflict_rule_missing"])
    if not tie_goes_to_executable:
        return _mk(subject, _A["conflict_tie_wrong"])
    return _mk(subject, _A["authority_ok"])


def check_executable_has_tests(subject, *, executable_is_authoritative: bool = True,
                               implementation_has_tests: bool = True,
                               edge_cases_covered: bool = True) -> dict:
    """作为权威的实现须自带测试，且覆盖多轮/工具调用/思考模式等边界。"""
    if _bad_bool(executable_is_authoritative, implementation_has_tests, edge_cases_covered):
        return _mk(subject, _A["invalid"])
    if executable_is_authoritative and not implementation_has_tests:
        return _mk(subject, _A["tests_missing"])
    if executable_is_authoritative and implementation_has_tests and not edge_cases_covered:
        return _mk(subject, _A["edge_coverage_partial"])
    return _mk(subject, _A["authority_ok"])


def check_scope_boundary(subject, *, inference_left_to_caller: bool = True,
                         tool_exec_left_to_caller: bool = True,
                         transport_left_to_caller: bool = True) -> dict:
    """协议工具包只做格式转换与编解码，推理/工具执行/HTTP 传输留给调用方。"""
    if _bad_bool(inference_left_to_caller, tool_exec_left_to_caller, transport_left_to_caller):
        return _mk(subject, _A["invalid"])
    if not (inference_left_to_caller and tool_exec_left_to_caller and transport_left_to_caller):
        return _mk(subject, _A["scope_overreach"])
    return _mk(subject, _A["authority_ok"])


def audit(subject, *, executable_ref_exists: bool = True, declarative_ref_exists: bool = True,
          authority_declared: bool = True, authority_target: str = "executable",
          discrepancy_rule_declared: bool = True, tie_goes_to_executable: bool = True,
          executable_is_authoritative: bool = True, implementation_has_tests: bool = True,
          edge_cases_covered: bool = True, inference_left_to_caller: bool = True,
          tool_exec_left_to_caller: bool = True, transport_left_to_caller: bool = True) -> dict:
    """四判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_authority_declared(subject, executable_ref_exists=executable_ref_exists,
            declarative_ref_exists=declarative_ref_exists, authority_declared=authority_declared,
            authority_target=authority_target),
        check_conflict_rule(subject, discrepancy_rule_declared=discrepancy_rule_declared,
            tie_goes_to_executable=tie_goes_to_executable),
        check_executable_has_tests(subject, executable_is_authoritative=executable_is_authoritative,
            implementation_has_tests=implementation_has_tests, edge_cases_covered=edge_cases_covered),
        check_scope_boundary(subject, inference_left_to_caller=inference_left_to_caller,
            tool_exec_left_to_caller=tool_exec_left_to_caller,
            transport_left_to_caller=transport_left_to_caller),
    ]
    for s in steps:
        if s["iap_code"] != _A["authority_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["iap_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_undeclared_detected": check_authority_declared("c1", authority_declared=False)["iap_code"] == _A["authority_undeclared"],
        "C1_misplaced_detected": check_authority_declared("c1b", authority_target="declarative")["iap_code"] == _A["authority_misplaced"],
        "C1_none_detected": check_authority_declared("c1c", authority_target="none")["iap_code"] == _A["authority_undeclared"],
        "C1_single_clean": check_authority_declared("c1d", declarative_ref_exists=False)["iap_code"] == _A["authority_ok"],
        "C1_clean": check_authority_declared("c1e")["iap_code"] == _A["authority_ok"],
        "C2_rule_missing_detected": check_conflict_rule("c2", discrepancy_rule_declared=False)["iap_code"] == _A["conflict_rule_missing"],
        "C2_tie_wrong_detected": check_conflict_rule("c2b", tie_goes_to_executable=False)["iap_code"] == _A["conflict_tie_wrong"],
        "C2_clean": check_conflict_rule("c2c")["iap_code"] == _A["authority_ok"],
        "C3_tests_missing_detected": check_executable_has_tests("c3", implementation_has_tests=False)["iap_code"] == _A["tests_missing"],
        "C3_edge_partial_detected": check_executable_has_tests("c3b", edge_cases_covered=False)["iap_code"] == _A["edge_coverage_partial"],
        "C3_nonauthority_clean": check_executable_has_tests("c3c", executable_is_authoritative=False, implementation_has_tests=False)["iap_code"] == _A["authority_ok"],
        "C3_clean": check_executable_has_tests("c3d")["iap_code"] == _A["authority_ok"],
        "C4_scope_overreach_detected": check_scope_boundary("c4", inference_left_to_caller=False)["iap_code"] == _A["scope_overreach"],
        "C4_transport_overreach_detected": check_scope_boundary("c4b", transport_left_to_caller=False)["iap_code"] == _A["scope_overreach"],
        "C4_clean": check_scope_boundary("c4c")["iap_code"] == _A["authority_ok"],
        "enum_guard": check_authority_declared("c5", authority_target="template")["iap_code"] == _A["invalid"],
        "bool_guard": check_authority_declared("c6", authority_declared="yes")["iap_code"] == _A["invalid"],
        "int_guard": check_conflict_rule("c7", tie_goes_to_executable=1)["iap_code"] == _A["invalid"],
        "audit_c1_blocked": audit("c8", authority_declared=False)["ok"] is False,
        "audit_c2_blocked": audit("c9", tie_goes_to_executable=False)["ok"] is False,
        "audit_c3_blocked": audit("c10", edge_cases_covered=False)["ok"] is False,
        "audit_c4_blocked": audit("c11", tool_exec_left_to_caller=False)["ok"] is False,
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
    return {"flag": "IAP_PROBE_SCORED" if ok else "IAP_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "undeclared": audit("live_c1", authority_declared=False)["ok"] is False,
        "misplaced": audit("live_c2", authority_target="declarative")["ok"] is False,
        "conflict_tie": audit("live_c3", tie_goes_to_executable=False)["ok"] is False,
        "no_tests": audit("live_c4", implementation_has_tests=False)["ok"] is False,
        "scope": audit("live_c5", inference_left_to_caller=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "IAP_LIVE_GREEN" if ok else "IAP_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
