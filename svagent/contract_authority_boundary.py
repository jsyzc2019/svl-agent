"""CAB — Contract Authority Boundary 只读体检探针（代码认知工具 AOCI 借鉴）。

一手出处（详见 CODE_COGNITION_TOOLS_DEEP_READ_20261205.md）：
- aoci-spec/aoci-code v0.1.14 docs/contract-authority.md（tar sha256_16=42247b49202d7362）：
  Contract Authority Boundaries 表区分 Current source/config/tests、spec/、machine contract、
  validator、textassets、Prompt、Guide、MCP Description/CLI Help、AGENTS.md、README/docs、
  testdata/golden、Private archives 各自的 authority scope 与 "Must not carry"。
  Conflict handling 五条，可提炼为可判拦截面：
  1. 当前实现事实与已发布 Spec 冲突 → 当缺陷处理，停止把任一侧静默重解释为"新标准"；
     通过兼容变更流程修复并同步测试；
  2. 静态文本与当前 Guide/真实 Schema/Validator 结果冲突 → 从当前机器结果定位问题、
     修正文档或资源；"never adjust the machine result to match an old copy"；
  3. 任一生产 locale 资源缺失/重复/损坏/variable-inconsistent/manifest-inconsistent →
     fail explicitly；"never fall back to the other locale, Go string literals, Goldens,
     experimental Prompts, or historical documents"；
  4. 机器词表/数值/集合变更只改对应 authority，更新语义解释与等价测试；
     shell/Spec/Prompt/tests 不得重存完整机器集合；
  5. 兼容快照须绑定真实生产装配结果；resources prefer SHA-256。
  testdata/golden "Never read by production code; not a body-of-fact source"。

为什么是新牙（严格去重）：
- evidence_chain 管本地取证三锁五件套的完整性，非运行时权威冲突处理；
- secondary_source_probe 管二手转述强度超过一手证据，非"静态文本 vs 机器结果"冲突；
- disambiguation_gate 管歧义消解，非契约权威分层与 fallback 禁止；
- 本探针判"冲突时是否以权威源为准、资源缺失是否 fail closed、golden 是否被误用"，
  拦截面独立，不承诺被检项目真实合规（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 CAB.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CAB_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "CAB.INVALID_INPUT",
    "silent_reinterpret": "CAB.SILENT_REINTERPRET",
    "machine_adjusted_to_copy": "CAB.MACHINE_ADJUSTED_TO_COPY",
    "fallback_used": "CAB.FALLBACK_USED",
    "resource_defect_passed": "CAB.RESOURCE_DEFECT_PASSED",
    "golden_as_truth": "CAB.GOLDEN_AS_TRUTH",
    "vocabulary_duplicated": "CAB.VOCABULARY_DUPLICATED",
    "gate_ok": "CAB.GATE_OK",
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
    return {"subject": subject, "cab_code": code, **_boundary_fields()}


def check_conflict_source(subject, *, resolved_from_machine: bool = True,
                          silent_reinterpreted: bool = False) -> dict:
    """静态文本与机器结果冲突：以当前机器结果定位，不静默重解释、不反向改机器结果。"""
    if _bad_bool(resolved_from_machine, silent_reinterpreted):
        return _mk(subject, _A["invalid"])
    if silent_reinterpreted:
        return _mk(subject, _A["silent_reinterpret"])
    if not resolved_from_machine:
        return _mk(subject, _A["machine_adjusted_to_copy"])
    return _mk(subject, _A["gate_ok"])


def check_resource_integrity(subject, *, resource_present: bool = True,
                             resource_isomorphic: bool = True,
                             manifest_consistent: bool = True,
                             fallback_used: bool = False) -> dict:
    """locale 资源缺失/不同构/manifest 不一致须 fail，不得 fallback。"""
    if _bad_bool(resource_present, resource_isomorphic, manifest_consistent, fallback_used):
        return _mk(subject, _A["invalid"])
    if fallback_used:
        return _mk(subject, _A["fallback_used"])
    if not resource_present or not resource_isomorphic or not manifest_consistent:
        return _mk(subject, _A["resource_defect_passed"])
    return _mk(subject, _A["gate_ok"])


def check_golden_usage(subject, *, golden_read_by_production: bool = False,
                       golden_as_truth_source: bool = False) -> dict:
    """testdata/golden 永不被生产代码读取、不作事实源。"""
    if _bad_bool(golden_read_by_production, golden_as_truth_source):
        return _mk(subject, _A["invalid"])
    if golden_as_truth_source:
        return _mk(subject, _A["golden_as_truth"])
    if golden_read_by_production:
        return _mk(subject, _A["golden_as_truth"])
    return _mk(subject, _A["gate_ok"])


def check_vocabulary_authority(subject, *, single_authority: bool = True,
                               equivalence_tests_present: bool = True,
                               copied_into_scripts: bool = False) -> dict:
    """机器词表单一 authority + 等价测试，不得在 shell/Spec/Prompt/tests 重存。"""
    if _bad_bool(single_authority, equivalence_tests_present, copied_into_scripts):
        return _mk(subject, _A["invalid"])
    if copied_into_scripts:
        return _mk(subject, _A["vocabulary_duplicated"])
    if not single_authority or not equivalence_tests_present:
        return _mk(subject, _A["vocabulary_duplicated"])
    return _mk(subject, _A["gate_ok"])


def audit(subject, *, resolved_from_machine: bool = True,
          silent_reinterpreted: bool = False,
          resource_present: bool = True, resource_isomorphic: bool = True,
          manifest_consistent: bool = True, fallback_used: bool = False,
          golden_read_by_production: bool = False,
          golden_as_truth_source: bool = False,
          single_authority: bool = True, equivalence_tests_present: bool = True,
          copied_into_scripts: bool = False) -> dict:
    """权威边界全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_conflict_source(subject, resolved_from_machine=resolved_from_machine,
                              silent_reinterpreted=silent_reinterpreted),
        check_resource_integrity(subject, resource_present=resource_present,
                                 resource_isomorphic=resource_isomorphic,
                                 manifest_consistent=manifest_consistent,
                                 fallback_used=fallback_used),
        check_golden_usage(subject, golden_read_by_production=golden_read_by_production,
                           golden_as_truth_source=golden_as_truth_source),
        check_vocabulary_authority(subject, single_authority=single_authority,
                                   equivalence_tests_present=equivalence_tests_present,
                                   copied_into_scripts=copied_into_scripts),
    ]
    for s in steps:
        if s["cab_code"] != _A["gate_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["cab_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_silent_detected": check_conflict_source("c1", silent_reinterpreted=True)["cab_code"] == _A["silent_reinterpret"],
        "C1_machine_adjusted_detected": check_conflict_source("c1b", resolved_from_machine=False)["cab_code"] == _A["machine_adjusted_to_copy"],
        "C1_clean": check_conflict_source("c1c")["cab_code"] == _A["gate_ok"],
        "C2_fallback_detected": check_resource_integrity("c2", fallback_used=True)["cab_code"] == _A["fallback_used"],
        "C2_missing_detected": check_resource_integrity("c2b", resource_present=False)["cab_code"] == _A["resource_defect_passed"],
        "C2_noniso_detected": check_resource_integrity("c2c", resource_isomorphic=False)["cab_code"] == _A["resource_defect_passed"],
        "C2_manifest_detected": check_resource_integrity("c2d", manifest_consistent=False)["cab_code"] == _A["resource_defect_passed"],
        "C2_clean": check_resource_integrity("c2e")["cab_code"] == _A["gate_ok"],
        "C3_golden_truth_detected": check_golden_usage("c3", golden_as_truth_source=True)["cab_code"] == _A["golden_as_truth"],
        "C3_golden_read_detected": check_golden_usage("c3b", golden_read_by_production=True)["cab_code"] == _A["golden_as_truth"],
        "C3_clean": check_golden_usage("c3c")["cab_code"] == _A["gate_ok"],
        "C4_copied_detected": check_vocabulary_authority("c4", copied_into_scripts=True)["cab_code"] == _A["vocabulary_duplicated"],
        "C4_single_detected": check_vocabulary_authority("c4b", single_authority=False)["cab_code"] == _A["vocabulary_duplicated"],
        "C4_clean": check_vocabulary_authority("c4c")["cab_code"] == _A["gate_ok"],
        "enum_guard": check_conflict_source("c5", resolved_from_machine="yes")["cab_code"] == _A["invalid"],
        "bool_guard": check_resource_integrity("c6", fallback_used=1)["cab_code"] == _A["invalid"],
        "audit_fallback_detected": audit("c7", fallback_used=True)["ok"] is False,
        "audit_golden_detected": audit("c8", golden_as_truth_source=True)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "CAB_PROBE_SCORED" if ok else "CAB_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "silent_reinterpret": audit("live_c1", silent_reinterpreted=True)["ok"] is False,
        "machine_adjusted": audit("live_c2", resolved_from_machine=False)["ok"] is False,
        "fallback": audit("live_c3", fallback_used=True)["ok"] is False,
        "missing_resource": audit("live_c4", resource_present=False)["ok"] is False,
        "golden_truth": audit("live_c5", golden_as_truth_source=True)["ok"] is False,
        "vocab_duplicated": audit("live_c6", copied_into_scripts=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "CAB_LIVE_GREEN" if ok else "CAB_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
