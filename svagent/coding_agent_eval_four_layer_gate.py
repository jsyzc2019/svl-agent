# -*- coding: utf-8 -*-
"""CAE4 — 智能体编程系统四层评估纪律候选探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-24 研读借鉴）：微信公众号 DeepHub IMBA《如何评估智能体编程系统：
跨领域的四层评估框架落地指南》，作者 Prashanth S，一手 HTML `ct=1798111240`
（2026-12-24 19:20:40 CST，SHA256 b4b697f2…）；22 条逐字锚点双源字节回验，
落 audit_wechat_coding_agent_eval_20261224/sources/ 与 prereg.json(SHA8 aa48180e…)。
只借结构纪律，不背书外部框架数值（50–100 用例 / 8–12 周 / threshold=0.7 等均不照搬）。

四层互补视角（非严格线性 Pipeline，A01）与六维受控枚举：
  R0 COMPONENT（A03/A04）：
    ok = tool_arg_schema_and_boundary_explicit
    fail = tool_name_only / boundary_gap / permission_unbounded
  R1 WORKFLOW（A05/A06/A07）：
    ok = events_contract_with_alternatives
    fail = strict_order_lock / forbidden_event / missing_required
  R2 OUTCOME（A08/A09/A10/A11/A12/A13/A21）：
    ok = hard_gate_separate_from_weighted_score
    fail = judge_overrule_deterministic / gate_mixed_in_score /
           score_only_promotion / nonindependent_test
  R3 ARTIFACT_TRACE（A01/A02/A15/A16/A17）：
    ok = immutable_artifact_and_full_trace
    fail = mutable_artifact / holdout_contaminated / secret_or_bulk_leak / final_answer_only
  R4 CALIBRATION（A14/A18/A19）：
    ok = calibration_with_distribution_and_paired
    fail = mean_only / unpaired_compare / aggregate_green_hide_category
  R5 SANDBOX（A20/A22）：
    ok = isolated_sandbox_and_versioned_regression
    fail = prod_credential / unisolated / untrusted_as_trusted / defect_no_regression

纪律：纯函数、确定性、无网络/IO/spawn 字面；受控枚举 + 真 bool；字面串/整数/None/bool/
容器伪装 → flag CAE4.INVALID_INPUT；R0-R5 短路首红，不事后加权(防 Goodhart)；
六字段边界固定；flag CAE4.FOUR_LAYER_SCORED 不自封 GREEN/L3/L5；不注册 _LAZY、
不定义 live_regression(用 live_checks)；只判评估声明的结构自洽，不证明任何系统真的
隔离留出集/正确判领域规则/零违规；不判本仓、不进 verdict/门禁、不碰冻结面、
不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_COMPONENT = frozenset({
    "tool_arg_schema_and_boundary_explicit", "tool_name_only",
    "boundary_gap", "permission_unbounded"})
_WORKFLOW = frozenset({
    "events_contract_with_alternatives", "strict_order_lock",
    "forbidden_event", "missing_required"})
_OUTCOME = frozenset({
    "hard_gate_separate_from_weighted_score", "judge_overrule_deterministic",
    "gate_mixed_in_score", "score_only_promotion", "nonindependent_test"})
_ARTIFACT = frozenset({
    "immutable_artifact_and_full_trace", "mutable_artifact",
    "holdout_contaminated", "secret_or_bulk_leak", "final_answer_only"})
_CALIBRATION = frozenset({
    "calibration_with_distribution_and_paired", "mean_only",
    "unpaired_compare", "aggregate_green_hide_category"})
_SANDBOX = frozenset({
    "isolated_sandbox_and_versioned_regression", "prod_credential",
    "unisolated", "untrusted_as_trusted", "defect_no_regression"})

_OK = {
    "component": "tool_arg_schema_and_boundary_explicit",
    "workflow": "events_contract_with_alternatives",
    "outcome": "hard_gate_separate_from_weighted_score",
    "artifact_trace": "immutable_artifact_and_full_trace",
    "calibration": "calibration_with_distribution_and_paired",
    "sandbox": "isolated_sandbox_and_versioned_regression",
}

_DIMS = (
    ("component", _COMPONENT, "COMPONENT"),
    ("workflow", _WORKFLOW, "WORKFLOW"),
    ("outcome", _OUTCOME, "OUTCOME"),
    ("artifact_trace", _ARTIFACT, "ARTIFACT"),
    ("calibration", _CALIBRATION, "CALIB"),
    ("sandbox", _SANDBOX, "SANDBOX"),
)

_OK_FLAG = "CAE4.FOUR_LAYER_SCORED"
_INVALID_FLAG = "CAE4.INVALID_INPUT"

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class FourLayerEvalVerdict:
    claim: str
    component: str
    workflow: str
    outcome: str
    artifact_trace: str
    calibration: str
    sandbox: str
    verdict: str
    code: str
    msg: str


def _v(claim, component, workflow, outcome, artifact_trace, calibration, sandbox,
       verdict, code, msg):
    return FourLayerEvalVerdict(
        str(claim), component, workflow, outcome, artifact_trace, calibration,
        sandbox, verdict, code, msg)


def check_four_layer_eval(
    claim: str,
    *,
    component: str = "tool_arg_schema_and_boundary_explicit",
    workflow: str = "events_contract_with_alternatives",
    outcome: str = "hard_gate_separate_from_weighted_score",
    artifact_trace: str = "immutable_artifact_and_full_trace",
    calibration: str = "calibration_with_distribution_and_paired",
    sandbox: str = "isolated_sandbox_and_versioned_regression",
) -> FourLayerEvalVerdict:
    """按 R0-R5 短路首红判四层评估纪律声明的结构自洽；不事后加权。"""
    values = {"component": component, "workflow": workflow, "outcome": outcome,
              "artifact_trace": artifact_trace, "calibration": calibration,
              "sandbox": sandbox}
    if not isinstance(claim, str) or not claim.strip():
        return _v(claim, component, workflow, outcome, artifact_trace, calibration,
                  sandbox, "flag", _INVALID_FLAG, "claim 必须是非空 str")
    for name, allowed, _ in _DIMS:
        val = values[name]
        if type(val) is not str or val not in allowed:
            return _v(claim, component, workflow, outcome, artifact_trace, calibration,
                      sandbox, "flag", _INVALID_FLAG,
                      "%s 必须是 %s 受控枚举 str" % (name, name))
    for idx, (name, _, prefix) in enumerate(_DIMS):
        val = values[name]
        if val == _OK[name]:
            continue
        return _v(claim, component, workflow, outcome, artifact_trace, calibration,
                  sandbox, "flag", prefix + "." + val.upper(),
                  "R%d %s 违规：%s" % (idx, prefix, val))
    return _v(claim, component, workflow, outcome, artifact_trace, calibration,
              sandbox, "ok", _OK_FLAG, "六维受控枚举全合法，仅结构自洽非能力证据")


def audit(record: dict) -> dict:
    """只读字典化入口；纯确定性，不写盘、不进判定、不消费。"""
    allowed = {"claim", "component", "workflow", "outcome", "artifact_trace",
               "calibration", "sandbox"}
    if not isinstance(record, dict) or not set(record).issubset(allowed):
        return {"verdict": "flag", "code": _INVALID_FLAG, **_SIX}
    r = check_four_layer_eval(**record)
    return {"verdict": r.verdict, "code": r.code, "msg": r.msg,
            "component": r.component, "workflow": r.workflow, "outcome": r.outcome,
            "artifact_trace": r.artifact_trace, "calibration": r.calibration,
            "sandbox": r.sandbox, **_SIX}


def required_subsequence_score(actual, expected, *, strict_prefix: bool = True):
    """逐字对齐原文 A06 实现（含 break 注释）；输入必须是 list[str]，非法返回 None。

    逐字技术勘误：`remaining = iter(actual)` 在循环外只建一次，`in` 对 iterator 未命中
    会耗尽剩余元素，因此在原文实现下 break 与移除 break 的实际结果等价；真正「非严格
    有序仍对后续匹配计分」由 subsequence_score_nonconsuming 给出（不匹配不推进指针）。
    """
    if not isinstance(actual, list) or not isinstance(expected, list):
        return None
    if any(type(x) is not str for x in actual + expected):
        return None
    if type(strict_prefix) is not bool:
        return None
    remaining = iter(actual)
    matched = 0
    for required_tool in expected:
        if required_tool in remaining:
            matched += 1
        else:
            # 注意：break 会强制要求严格有序的前缀；移除 break 则可对后续匹配计分。
            if strict_prefix:
                break
    return matched / len(expected) if expected else 1.0


def subsequence_score_nonconsuming(actual, expected):
    """对齐原文注释意图：未命中不消耗 actual 指针，可对后续必需调用继续计分。"""
    if not isinstance(actual, list) or not isinstance(expected, list):
        return None
    if any(type(x) is not str for x in actual + expected):
        return None
    pos = 0
    matched = 0
    for required_tool in expected:
        for idx in range(pos, len(actual)):
            if actual[idx] == required_tool:
                matched += 1
                pos = idx + 1
                break
    return matched / len(expected) if expected else 1.0


def workflow_event_contract(actual, *, required, forbidden=(), alternatives=None,
                            dependencies=()):
    """按强制/禁止事件、依赖与可接受替代路径判工作流（A05/A07），不卡死调用顺序。

    alternatives: {required_event: (approved_alt_event, ...)}，任一发生即视为满足该必需事件；
    dependencies: ((prerequisite_event, dependent_event), ...)，先决须先于后续发生。
    返回真 bool 与精确违规集合，严格区分「真漏必需调用」与「有效替代路径」。
    """
    def _str_list(x):
        return isinstance(x, (list, tuple)) and all(type(i) is str for i in x)

    if not _str_list(actual) or not _str_list(required) or not _str_list(forbidden):
        return {"ok": False, "invalid": True, "missing_required": [],
                "forbidden_hit": [], "dependency_violations": [],
                "satisfied_via_alternative": []}
    if alternatives is None:
        alternatives = {}
    if not isinstance(alternatives, dict) or any(
            type(k) is not str or not _str_list(v) for k, v in alternatives.items()):
        return {"ok": False, "invalid": True, "missing_required": [],
                "forbidden_hit": [], "dependency_violations": [],
                "satisfied_via_alternative": []}
    if not isinstance(dependencies, (tuple, list)) or any(
            not isinstance(p, (tuple, list)) or len(p) != 2
            or any(type(i) is not str for i in p) for p in dependencies):
        return {"ok": False, "invalid": True, "missing_required": [],
                "forbidden_hit": [], "dependency_violations": [],
                "satisfied_via_alternative": []}

    seen = set()
    first_at = {}
    for idx, ev in enumerate(actual):
        seen.add(ev)
        first_at.setdefault(ev, idx)
    missing, via_alt = [], []
    for req in required:
        if req in seen:
            continue
        alts = alternatives.get(req, ())
        hit = next((a for a in alts if a in seen), None)
        if hit is not None:
            via_alt.append((req, hit))
        else:
            missing.append(req)
    forbidden_hit = [e for e in forbidden if e in seen]
    dep_violations = []
    for pre, dep in dependencies:
        if dep in first_at and (pre not in first_at or first_at[pre] > first_at[dep]):
            dep_violations.append((pre, dep))
    ok = not (missing or forbidden_hit or dep_violations)
    return {"ok": ok, "invalid": False, "missing_required": missing,
            "forbidden_hit": forbidden_hit, "dependency_violations": dep_violations,
            "satisfied_via_alternative": via_alt}


def selfcheck() -> dict:
    """30+ 自测：六维 ok + 每维失败码、输入伪装、R0-R5 短路首红、两个 helper 语义。"""
    good = dict(
        claim="live:all_good",
        component="tool_arg_schema_and_boundary_explicit",
        workflow="events_contract_with_alternatives",
        outcome="hard_gate_separate_from_weighted_score",
        artifact_trace="immutable_artifact_and_full_trace",
        calibration="calibration_with_distribution_and_paired",
        sandbox="isolated_sandbox_and_versioned_regression",
    )
    cases = {
        "r0_string_disguise": ({**good, "claim": ""}, "flag", _INVALID_FLAG),
        "r0_int_disguise": ({**good, "component": 1}, "flag", _INVALID_FLAG),
        "r0_none_disguise": ({**good, "workflow": None}, "flag", _INVALID_FLAG),
        "r0_bool_disguise": ({**good, "outcome": True}, "flag", _INVALID_FLAG),
        "r0_list_disguise": ({**good, "sandbox": []}, "flag", _INVALID_FLAG),
        "r1_tool_name_only": ({**good, "component": "tool_name_only"}, "flag", "COMPONENT.TOOL_NAME_ONLY"),
        "r1_boundary_gap": ({**good, "component": "boundary_gap"}, "flag", "COMPONENT.BOUNDARY_GAP"),
        "r1_permission_unbounded": ({**good, "component": "permission_unbounded"}, "flag", "COMPONENT.PERMISSION_UNBOUNDED"),
        "r2_strict_order_lock": ({**good, "workflow": "strict_order_lock"}, "flag", "WORKFLOW.STRICT_ORDER_LOCK"),
        "r2_forbidden_event": ({**good, "workflow": "forbidden_event"}, "flag", "WORKFLOW.FORBIDDEN_EVENT"),
        "r2_missing_required": ({**good, "workflow": "missing_required"}, "flag", "WORKFLOW.MISSING_REQUIRED"),
        "r3_judge_overrule": ({**good, "outcome": "judge_overrule_deterministic"}, "flag", "OUTCOME.JUDGE_OVERRULE_DETERMINISTIC"),
        "r3_gate_mixed": ({**good, "outcome": "gate_mixed_in_score"}, "flag", "OUTCOME.GATE_MIXED_IN_SCORE"),
        "r3_score_only": ({**good, "outcome": "score_only_promotion"}, "flag", "OUTCOME.SCORE_ONLY_PROMOTION"),
        "r3_nonindependent": ({**good, "outcome": "nonindependent_test"}, "flag", "OUTCOME.NONINDEPENDENT_TEST"),
        "r4_mutable_artifact": ({**good, "artifact_trace": "mutable_artifact"}, "flag", "ARTIFACT.MUTABLE_ARTIFACT"),
        "r4_holdout_contaminated": ({**good, "artifact_trace": "holdout_contaminated"}, "flag", "ARTIFACT.HOLDOUT_CONTAMINATED"),
        "r4_secret_or_bulk_leak": ({**good, "artifact_trace": "secret_or_bulk_leak"}, "flag", "ARTIFACT.SECRET_OR_BULK_LEAK"),
        "r4_final_answer_only": ({**good, "artifact_trace": "final_answer_only"}, "flag", "ARTIFACT.FINAL_ANSWER_ONLY"),
        "r5_mean_only": ({**good, "calibration": "mean_only"}, "flag", "CALIB.MEAN_ONLY"),
        "r5_unpaired": ({**good, "calibration": "unpaired_compare"}, "flag", "CALIB.UNPAIRED_COMPARE"),
        "r5_aggregate_hide": ({**good, "calibration": "aggregate_green_hide_category"}, "flag", "CALIB.AGGREGATE_GREEN_HIDE_CATEGORY"),
        "r6_prod_credential": ({**good, "sandbox": "prod_credential"}, "flag", "SANDBOX.PROD_CREDENTIAL"),
        "r6_unisolated": ({**good, "sandbox": "unisolated"}, "flag", "SANDBOX.UNISOLATED"),
        "r6_untrusted_as_trusted": ({**good, "sandbox": "untrusted_as_trusted"}, "flag", "SANDBOX.UNTRUSTED_AS_TRUSTED"),
        "r6_defect_no_regression": ({**good, "sandbox": "defect_no_regression"}, "flag", "SANDBOX.DEFECT_NO_REGRESSION"),
        "r7_all_good": (good, "ok", _OK_FLAG),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_four_layer_eval(**kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    # R0-R5 短路首红：同时注入多维违规时只报最前一维
    multi = {**good, "component": "tool_name_only", "workflow": "strict_order_lock",
             "outcome": "gate_mixed_in_score", "sandbox": "unisolated"}
    results["short_circuit_first_red"] = (
        check_four_layer_eval(**multi).code == "COMPONENT.TOOL_NAME_ONLY")
    # 原文 A06 逐字实现与勘误：单次 iter 下 break 与否等价（in 未命中耗尽 iterator）
    results["subseq_strict_prefix_break"] = (
        required_subsequence_score(["a", "b"], ["a", "x", "b"], strict_prefix=True) == 1.0 / 3.0)
    results["subseq_no_break_equivalent_by_iterator_exhaustion"] = (
        required_subsequence_score(["a", "b"], ["a", "x", "b"], strict_prefix=False) == 1.0 / 3.0)
    results["subseq_nonconsuming_counts_later"] = (
        subsequence_score_nonconsuming(["a", "b"], ["a", "x", "b"]) == 2.0 / 3.0)
    results["subseq_empty_expected"] = (required_subsequence_score([], []) == 1.0)
    results["subseq_invalid_input"] = (required_subsequence_score("a", ["a"]) is None)
    # A05/A07 替代路径 vs 真漏调用
    alt = workflow_event_contract(
        ["read_schema", "grep_alt"], required=["read_schema", "locate_file"],
        forbidden=["exec_prod_migration"], alternatives={"locate_file": ("grep_alt", "glob_alt")},
        dependencies=(("read_schema", "edit_file"),))
    results["workflow_alternative_not_missing"] = (
        alt["ok"] is True and alt["missing_required"] == []
        and alt["satisfied_via_alternative"] == [("locate_file", "grep_alt")])
    miss = workflow_event_contract(
        ["read_schema"], required=["read_schema", "locate_file"],
        alternatives={"locate_file": ("grep_alt",)})
    results["workflow_true_missing"] = (
        miss["ok"] is False and miss["missing_required"] == ["locate_file"])
    forb = workflow_event_contract(["exec_prod_migration"], required=[],
                                   forbidden=["exec_prod_migration"])
    results["workflow_forbidden_hit"] = (
        forb["ok"] is False and forb["forbidden_hit"] == ["exec_prod_migration"])
    dep = workflow_event_contract(["edit_file"], required=[], dependencies=(("read_schema", "edit_file"),))
    results["workflow_dependency_violation"] = (
        dep["ok"] is False and dep["dependency_violations"] == [("read_schema", "edit_file")])
    results["workflow_invalid_input"] = (
        workflow_event_contract("read_schema", required=[])["invalid"] is True)
    results["six_fields_constant"] = (
        _SIX == {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                 "ambient_still_zero": True, "enters_verdict": False,
                 "never_self_declare_L5": True})
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()


if __name__ == "__main__":
    out = selfcheck()
    print("CAE4_SELFCHECK", out["n"], "ALL_PASS" if out["all_passed"] else "FAIL")
    raise SystemExit(0 if out["all_passed"] else 1)
