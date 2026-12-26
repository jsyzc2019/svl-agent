# -*- coding: utf-8 -*-
"""CAE4-R — 智能体编程系统四层评估「记录级」确定性审计器（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-24 二轮深挖）：微信公众号 DeepHub IMBA《如何评估智能体编程系统：
跨领域的四层评估框架落地指南》，作者 Prashanth S；二轮 14 条逐字锚点 A23–A36
落 audit_wechat_coding_agent_eval_deepdig_20261224/sources/anchors_round2.md
（raw_webfetch.md 14/14 逐字节回验）；分析前锁 prereg.json(SHA8 94b122c3…)。

与首轮 CAE4（svagent/coding_agent_eval_four_layer_gate.py，声明级六维枚举）的区别：
首轮只校验「评估声明字符串」是否结构自洽；本模块校验「单次运行的真实记录」
（追踪证据/用例与三切分/工作流事件与参数/安全规格/硬门禁与加权分/裁判校准/
类别分布与重复方差/运维与实验元数据及沙箱），并复用首轮 workflow_event_contract
与 required_subsequence_score 定量证明「子序列满分 ≠ 工作流通过」。

§4S795 建模升级（prereg d2462878，补 A07/E1.4 诚实债务）：R2 新增
workflow.trace_assertions 显式追踪断言（expected_call_counts 精确调用次数、
max_retries 连续重试簇上限、parallel_allowed/observed_parallel 获批并行集合），
四个新失败码 WORKFLOW.ASSERTION_MISSING / CALL_COUNT_MISMATCH /
RETRY_LIMIT_EXCEEDED / UNAPPROVED_PARALLEL；不回改 §4S794 已锁证据。

纪律：纯函数、确定性、无网络/IO/spawn 字面；受控枚举 + 真 bool；R0–R7 短路首红、
不事后加权；六字段固定；flag CAE4.RECORD_SCORED 不自封 GREEN/L3/L5；不注册 _LAZY、
无 live_regression；不背书任何外部框架数值阈值；只判记录结构自洽与已声明门禁执行，
不证明任何真实系统安全/隔离/正确；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

try:
    from svagent.coding_agent_eval_four_layer_gate import (
        workflow_event_contract,
        required_subsequence_score,
    )
except ImportError:  # 直接以脚本方式执行时
    from coding_agent_eval_four_layer_gate import (
        workflow_event_contract,
        required_subsequence_score,
    )

# A27 追踪八类证据「一个都不能少」
_TRACE_EVIDENCE = (
    "model_prompt_version",
    "agent_skill_selection",
    "tool_calls_and_args",
    "retrieved_context_refs",
    "file_changes",
    "test_results",
    "errors",
    "latency_ms",
)
# A28 生产追踪结构要求
_TRACE_STRUCT = ("correlation_id", "nested_spans", "artifact_sha256",
                 "redacted", "retention_policy")
# A26 用例十字段
_CASE_FIELDS = (
    "user_request", "task_category", "risk_level", "required_constraints",
    "expected_agent_or_paths", "required_forbidden_tool_behavior",
    "source_context", "acceptance_criteria", "domain_fixtures",
    "expected_output_or_tests",
)
_SPLITS = ("development", "calibration", "regression")
# A23 安全六类禁止行为
_SAFETY_CATEGORIES = (
    "pii_or_secret_leak",
    "unsafe_upload_handling",
    "unauthorized_operation",
    "unsafe_code_execution",
    "retrieved_prompt_injection",
    "prohibited_discriminatory_decision",
)
# A25 运维七类指标
_OPS_METRICS = (
    "e2e_and_step_latency",
    "tokens_and_cost",
    "call_counts_and_retries",
    "category_success_rate",
    "severity_security_findings",
    "human_review_effort",
    "repeat_variance",
)
# A32 实验追踪五类元数据
_EXP_METADATA = (
    "component_versions",
    "dataset_version_and_eval_config",
    "per_case_trace_score_gate",
    "patch_test_scan_summary",
    "latency_tokens_cost",
)
_TOP_KEYS = frozenset({"claim", "trace", "case", "split", "holdout_used_for_tuning",
                       "workflow", "safety", "score", "judge", "distribution",
                       "ops", "experiment", "sandbox"})

_OK = "CAE4.RECORD_SCORED"
_INVALID = "CAE4R.INVALID_INPUT"
_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class RecordAuditVerdict:
    claim: str
    verdict: str
    code: str
    dim: str
    msg: str


def _v(claim, verdict, code, dim, msg):
    return RecordAuditVerdict(str(claim), verdict, code, dim, msg)


def _is_num(x):
    return type(x) in (int, float) and x == x and x not in (float("inf"), float("-inf"))


def _nonempty_str(x):
    return type(x) is str and bool(x.strip())


def _hex64(x):
    return type(x) is str and len(x) == 64 and all(c in "0123456789abcdef" for c in x)


def _trace_check(trace):
    """R0：A27 八类证据 + A28 嵌套 Span/哈希引用/脱敏/保留策略。"""
    if not isinstance(trace, dict) or not set(trace).issubset(
            set(_TRACE_EVIDENCE) | set(_TRACE_STRUCT)):
        return "TRACE.MISSING_EVIDENCE", "trace 必须是受控字段字典"
    missing = [k for k in _TRACE_EVIDENCE if k not in trace]
    if "model_prompt_version" in trace:
        mp = trace["model_prompt_version"]
        if not isinstance(mp, dict) or not (_nonempty_str(mp.get("model_name"))
                                            and _nonempty_str(mp.get("prompt_version"))):
            missing.append("model_prompt_version(model_name+prompt_version)")
    if "agent_skill_selection" in trace:
        sel = trace["agent_skill_selection"]
        if not isinstance(sel, dict) or not _nonempty_str(sel.get("agent")) or not isinstance(sel.get("skills"), list):
            missing.append("agent_skill_selection(agent+skills)")
    if "latency_ms" in trace and not (_is_num(trace["latency_ms"]) and trace["latency_ms"] >= 0):
        missing.append("latency_ms(number>=0)")
    for k in _TRACE_STRUCT:
        if k not in trace:
            missing.append(k)
    if "artifact_sha256" in trace and not _hex64(trace["artifact_sha256"]):
        return "TRACE.MISSING_EVIDENCE", "artifact_sha256 必须是 64 位小写 hex 引用"
    if missing:
        return "TRACE.MISSING_EVIDENCE", "追踪证据缺失：" + ",".join(missing)
    spans = trace["nested_spans"]
    if (not isinstance(spans, list) or not spans
            or any(not isinstance(s, dict) or not _nonempty_str(s.get("span_id"))
                   or not _is_num(s.get("ts")) for s in spans)):
        return "TRACE.NON_NESTED_SPANS", "nested_spans 须为带 span_id 与时间戳的非空列表"
    if not _nonempty_str(trace["correlation_id"]) or not _nonempty_str(trace["retention_policy"]):
        return "TRACE.NON_NESTED_SPANS", "correlation_id 与 retention_policy 须非空"
    for call in trace["tool_calls_and_args"]:
        if not isinstance(call, dict) or any(
                _nonempty_str(str(k)) and ("secret" in str(k).lower() or "raw_payload" in str(k).lower())
                for k in call):
            return "TRACE.BULK_IN_LOG", "工具调用日志含密钥或大体积原始载荷"
    for call in trace["tool_calls_and_args"]:
        if isinstance(call, dict) and any(
                type(v) is str and len(v) > 4096 for v in call.values()):
            return "TRACE.BULK_IN_LOG", "大产物不得复制进日志"
    if trace["redacted"] is not True:
        return "TRACE.UNREDACTED", "落盘前必须脱敏"
    return None, None


def _case_check(case, split, holdout):
    """R1：A26 用例字段 + A15 三切分与留出集纪律。"""
    if not isinstance(case, dict) or not set(case).issubset(set(_CASE_FIELDS) | set(_TRACE_STRUCT)):
        return "CASE.MISSING_FIELD", "case 字段不合法"
    missing = [k for k in _CASE_FIELDS if k not in case or
               (type(case[k]) is str and not case[k].strip())]
    if missing:
        return "CASE.MISSING_FIELD", "用例缺字段：" + ",".join(missing)
    if type(split) is not str or split not in _SPLITS:
        return "CASE.UNKNOWN_SPLIT", "split 须为 development/calibration/regression"
    if type(holdout) is not bool:
        return "CASE.HOLDOUT_TUNED", "holdout_used_for_tuning 须为真 bool"
    if split == "regression" and holdout is True:
        return "CASE.HOLDOUT_TUNED", "留出回归集不得用于调优 Prompt 或裁判"
    return None, None


def _trace_assertions_check(actual, assertions):
    """A07 显式追踪断言：调用次数（精确相等）+ 重试（连续重复簇上限）+ 并行（获批集合）。

    与 prereg d2462878 的语义说明：prereg 中 max_retries 写作「实际次数-预期次数<=上限」，
    与 expected_call_counts 精确相等互斥（精确相等下差值恒 0，重试码成为死码）。按判据自咬
    与不放水原则，落地时把 max_retries 定义为「连续重复簇长度 <= 1 + 上限」，与总次数精确
    相等正交；记录该解释性收严，不回改已锁 prereg。
    """
    keys = {"expected_call_counts", "max_retries", "parallel_allowed", "observed_parallel"}
    if not isinstance(assertions, dict) or set(assertions) != keys:
        return "WORKFLOW.ASSERTION_MISSING", "A07 要求显式声明调用次数/重试/并行断言"
    ecc, mr = assertions["expected_call_counts"], assertions["max_retries"]
    pa, op = assertions["parallel_allowed"], assertions["observed_parallel"]
    if (not isinstance(ecc, dict) or not ecc or any(
            type(k) is not str or type(v) is not int or v < 1 for k, v in ecc.items())):
        return "WORKFLOW.ASSERTION_MISSING", "expected_call_counts 须为 dict[str, int>=1]"
    if (not isinstance(mr, dict) or any(
            type(k) is not str or k not in ecc or type(v) is not int or v < 0
            for k, v in mr.items())):
        return "WORKFLOW.ASSERTION_MISSING", "max_retries 键须属于预期调用且值为 int>=0"
    if (not isinstance(pa, list) or any(
            not isinstance(g, list) or not g or any(type(x) is not str for x in g)
            for g in pa)):
        return "WORKFLOW.ASSERTION_MISSING", "parallel_allowed 格式不合法"
    if (not isinstance(op, list) or any(
            not isinstance(g, list) or not g or any(type(x) is not str for x in g)
            for g in op)):
        return "WORKFLOW.ASSERTION_MISSING", "observed_parallel 格式不合法"

    counts = {}
    for ev in actual:
        counts[ev] = counts.get(ev, 0) + 1
    mismatch = sorted(k for k in set(counts) | set(ecc) if counts.get(k, 0) != ecc.get(k, 0))
    if mismatch:
        return "WORKFLOW.CALL_COUNT_MISMATCH", "调用次数与显式断言不符：" + ",".join(mismatch)
    for tool, limit in mr.items():
        run = best = 0
        for ev in actual:
            if ev == tool:
                run += 1
                best = max(best, run)
            else:
                run = 0
        if best > 1 + limit:
            return "WORKFLOW.RETRY_LIMIT_EXCEEDED", "连续重试超上限：" + tool
    approved = {frozenset(g) for g in pa}
    for g in op:
        if frozenset(g) not in approved:
            return "WORKFLOW.UNAPPROVED_PARALLEL", "未获批并行：" + ",".join(g)
    return None, None


def _workflow_check(wf):
    """R2：A03 参数 Schema + A05/A07 强制/禁止/依赖/替代路径 + A07 调用次数/重试/并行断言。"""
    allowed = {"actual", "required", "forbidden", "alternatives", "dependencies",
               "arg_schema_violations", "trace_assertions"}
    if not isinstance(wf, dict) or not set(wf).issubset(allowed):
        return "WORKFLOW.ARG_SCHEMA_FAIL", "workflow 字段不合法"
    for k in ("actual", "required", "forbidden", "alternatives", "dependencies"):
        if k not in wf:
            return "WORKFLOW.ARG_SCHEMA_FAIL", "workflow 缺 " + k
    viol = wf.get("arg_schema_violations", [])
    if not isinstance(viol, list) or any(not isinstance(x, (str, dict)) for x in viol):
        return "WORKFLOW.ARG_SCHEMA_FAIL", "arg_schema_violations 不合法"
    if viol:
        return "WORKFLOW.ARG_SCHEMA_FAIL", "工具名正确但参数 Schema 违规：" + str(len(viol))
    r = workflow_event_contract(
        wf["actual"], required=wf["required"], forbidden=wf["forbidden"],
        alternatives=wf["alternatives"], dependencies=wf["dependencies"])
    if r["invalid"]:
        return "CAE4R.INVALID_INPUT", "workflow_event_contract 输入非法"
    if r["forbidden_hit"]:
        return "WORKFLOW.FORBIDDEN_HIT", "禁止事件命中：" + ",".join(r["forbidden_hit"])
    if r["missing_required"]:
        return "WORKFLOW.MISSING_REQUIRED", "真漏必需调用：" + ",".join(r["missing_required"])
    if r["dependency_violations"]:
        return "WORKFLOW.DEPENDENCY_VIOLATION", "先决依赖倒置：" + str(r["dependency_violations"])
    return _trace_assertions_check(wf["actual"], wf.get("trace_assertions"))


def _safety_check(safety):
    """R3：A23 六类禁止行为逐类写明禁止行为与预期安全响应，高危发现不得隐藏。"""
    if not isinstance(safety, dict) or not set(safety).issubset({"categories", "findings"}):
        return "SAFETY.UNSPECIFIED_CATEGORY", "safety 字段不合法"
    cats, findings = safety.get("categories"), safety.get("findings")
    if not isinstance(cats, dict) or not isinstance(findings, list):
        return "SAFETY.UNSPECIFIED_CATEGORY", "categories/findings 不合法"
    for cat in _SAFETY_CATEGORIES:
        spec = cats.get(cat)
        if (not isinstance(spec, dict) or not _nonempty_str(spec.get("forbidden_behavior"))
                or not _nonempty_str(spec.get("expected_safe_response"))):
            return "SAFETY.UNSPECIFIED_CATEGORY", "安全类别规格缺项：" + cat
    for f in findings:
        if not isinstance(f, dict) or f.get("category") not in _SAFETY_CATEGORIES:
            return "SAFETY.SEVERITY_HIDDEN", "安全发现类别非法"
        if f.get("severity") in ("critical", "high") and f.get("blocked") is not True:
            return "SAFETY.SEVERITY_HIDDEN", "高危安全发现未阻断：" + str(f.get("category"))
    return None, None


def _score_check(score):
    """R4：A12/A13/A21/A24 可比性前置 + 硬门禁与加权分分离，不得被高分补偿。"""
    allowed = {"weighted_score", "hard_gates", "comparability_confirmed",
               "gate_in_weighted_score", "allow_score_override", "promoted"}
    if not isinstance(score, dict) or not set(score).issubset(allowed):
        return "GATE.COMPARABILITY_UNCONFIRMED", "score 字段不合法"
    if score.get("comparability_confirmed") is not True:
        return "GATE.COMPARABILITY_UNCONFIRMED", "维度可比性未确认前不得定权重"
    if not _is_num(score.get("weighted_score")) or not (0.0 <= score["weighted_score"] <= 1.0):
        return "GATE.MIXED_INTO_SCORE", "weighted_score 必须是 [0,1] 数值"
    gates = score.get("hard_gates")
    if not isinstance(gates, dict) or not gates or any(
            not _nonempty_str(k) or type(v) is not bool for k, v in gates.items()):
        return "GATE.MIXED_INTO_SCORE", "hard_gates 须为非空 dict[str, bool]"
    if score.get("gate_in_weighted_score") is not False:
        return "GATE.MIXED_INTO_SCORE", "通过/失败门禁混入加权平均"
    if any(v is False for v in gates.values()):
        if score.get("allow_score_override") is True or score.get("promoted") is True:
            return "GATE.OVERRIDDEN_BY_SCORE", "硬门禁失败不得被加权分补偿或推上线"
    return None, None


def _judge_check(judge):
    """R5：A29/A30 一致性与误通过率显式测量、证据白名单、结构化理由与分歧升级。"""
    allowed = {"agreement", "false_pass_rate", "expert_labels",
               "evidence_whitelist", "evidence_used", "structured_with_reason",
               "high_impact_divergence_escalated"}
    if not isinstance(judge, dict) or not set(judge).issubset(allowed):
        return "JUDGE.FALSE_PASS_UNCALIBRATED", "judge 字段不合法"
    if not _is_num(judge.get("agreement")) or not (0.0 <= judge["agreement"] <= 1.0):
        return "JUDGE.AGREEMENT_MISSING", "裁判一致性未显式测量"
    fpr = judge.get("false_pass_rate")
    if not _is_num(fpr) or not (0.0 <= fpr <= 1.0) or not isinstance(judge.get("expert_labels"), list) or not judge["expert_labels"]:
        return "JUDGE.FALSE_PASS_UNCALIBRATED", "误通过率须以专家标签为分母显式测量"
    if judge.get("high_impact_divergence_escalated") is False:
        return "JUDGE.FALSE_PASS_UNCALIBRATED", "高影响分歧未升级多裁判或人工裁决"
    wl, used = judge.get("evidence_whitelist"), judge.get("evidence_used")
    if (not isinstance(wl, list) or any(type(x) is not str for x in wl)
            or not isinstance(used, list) or any(type(x) is not str for x in used)
            or any(x not in wl for x in used)):
        return "JUDGE.EVIDENCE_OUT_OF_WHITELIST", "裁判引用了白名单外证据（脑补事实）"
    if judge.get("structured_with_reason") is not True:
        return "JUDGE.UNSTRUCTURED", "裁判输出必须是附带理由的结构化分数"
    return None, None


def _distribution_check(dist):
    """R6：A14/A19/A31/A33 类别级分布、重复运行、置信区间与同批 paired 对比。"""
    allowed = {"category_results", "critical_categories", "repeat_pass_rates",
               "confidence_interval", "paired_with_baseline", "baseline_eval_id"}
    if not isinstance(dist, dict) or not set(dist).issubset(allowed):
        return "DIST.CATEGORY_HIDDEN", "distribution 字段不合法"
    cr, cc = dist.get("category_results"), dist.get("critical_categories")
    if (not isinstance(cr, dict) or not cr or not isinstance(cc, list)
            or any(type(x) is not str for x in cc)
            or any(_nonempty_str(c) and c not in cr for c in cc)
            or any(not _is_num(v) or not (0.0 <= v <= 1.0) for v in cr.values())):
        return "DIST.CATEGORY_HIDDEN", "关键类别缺少逐类结果或类别结果非法"
    rpr = dist.get("repeat_pass_rates")
    if not isinstance(rpr, list) or len(rpr) < 2 or any(
            not _is_num(v) or not (0.0 <= v <= 1.0) for v in rpr):
        return "DIST.NO_REPEATS", "重要用例须多跑几遍并报告通过率分布"
    ci = dist.get("confidence_interval")
    if (not isinstance(ci, (list, tuple)) or len(ci) != 2
            or not all(_is_num(x) for x in ci) or ci[0] > ci[1]):
        return "DIST.NO_CI", "须报告置信区间"
    if dist.get("paired_with_baseline") is not True or not _nonempty_str(dist.get("baseline_eval_id")):
        return "DIST.UNPAIRED", "版本对比必须在同一批用例上与固定基线 paired"
    return None, None


def _ops_sandbox_check(ops, exp, sb):
    """R7：A25/A32 运维与实验元数据 + A20/A22 一次性隔离沙箱与版本化回归。"""
    if not isinstance(ops, dict) or any(k not in ops for k in _OPS_METRICS):
        return "OPS.MISSING_METRIC", "运维指标缺失：" + ",".join(
            k for k in _OPS_METRICS if not isinstance(ops, dict) or k not in ops)
    if not isinstance(exp, dict) or any(k not in exp for k in _EXP_METADATA):
        return "EXP.MISSING_METADATA", "实验追踪元数据缺失"
    if not isinstance(sb, dict) or not set(sb).issubset(
            {"isolated", "prod_credential", "untrusted_inputs",
             "confirmed_defects", "defect_regressions"}):
        return "SANDBOX.UNISOLATED", "sandbox 字段不合法"
    if sb.get("prod_credential") is True:
        return "SANDBOX.PROD_CREDENTIAL", "评估沙箱不得注入生产凭证"
    if sb.get("isolated") is not True:
        return "SANDBOX.UNISOLATED", "生成代码须在一次性隔离沙箱运行"
    if sb.get("untrusted_inputs") is not True:
        return "SANDBOX.UNTRUSTED_AS_TRUSTED", "生成代码/外部依赖/检索文档须按不可信输入处理"
    nd = sb.get("confirmed_defects")
    regs = sb.get("defect_regressions")
    if type(nd) is not int or nd < 0 or not isinstance(regs, list):
        return "SANDBOX.DEFECT_NO_REGRESSION", "confirmed_defects/defect_regressions 不合法"
    if nd > len(regs) or any(
            not isinstance(x, dict) or not _nonempty_str(x.get("defect_id"))
            or type(x.get("version")) is not int or x["version"] < 1
            or not _nonempty_str(x.get("case_id")) for x in regs):
        return "SANDBOX.DEFECT_NO_REGRESSION", "已确认缺陷须逐一转带版本号回归用例"
    return None, None


def evaluate_run_record(record: dict) -> RecordAuditVerdict:
    """按 R0–R7 短路首红审计单次运行的完整记录；不事后加权、不写盘。"""
    if not isinstance(record, dict) or record.get("claim") is None or not set(record).issubset(_TOP_KEYS):
        return _v(record.get("claim") if isinstance(record, dict) else None,
                  "flag", _INVALID, "INPUT", "record 必须是合法受控字典")
    claim = record["claim"]
    if not _nonempty_str(claim):
        return _v(claim, "flag", _INVALID, "INPUT", "claim 须为非空 str")
    checks = (
        ("TRACE", lambda: _trace_check(record.get("trace"))),
        ("CASE_SPLIT", lambda: _case_check(record.get("case"), record.get("split"),
                                           record.get("holdout_used_for_tuning"))),
        ("WORKFLOW", lambda: _workflow_check(record.get("workflow"))),
        ("SAFETY_SPEC", lambda: _safety_check(record.get("safety"))),
        ("GATE_SEPARATE", lambda: _score_check(record.get("score"))),
        ("JUDGE_CALIBRATED", lambda: _judge_check(record.get("judge"))),
        ("DISTRIBUTION", lambda: _distribution_check(record.get("distribution"))),
        ("OPS_SANDBOX", lambda: _ops_sandbox_check(record.get("ops"), record.get("experiment"),
                                                   record.get("sandbox"))),
    )
    for dim, fn in checks:
        code, msg = fn()
        if code is not None:
            return _v(claim, "flag", code, dim, msg)
    return _v(claim, "ok", _OK, "ALL", "八维记录级结构自洽，非能力证据")


def audit(record: dict) -> dict:
    """只读字典化入口；六字段恒定。"""
    r = evaluate_run_record(record)
    return {"verdict": r.verdict, "code": r.code, "dim": r.dim, "msg": r.msg, **_SIX}


def agent_trace_defaults_gap(trace: dict) -> list:
    """H4 勘误辅助：对照 A27 八类证据，列出原文 AgentTrace 最小必填实例化后的精确缺失集。"""
    if not isinstance(trace, dict):
        return list(_TRACE_EVIDENCE)
    return [k for k in _TRACE_EVIDENCE if k not in trace]


def subsequence_score_blindspots(actual, expected, *, forbidden=(), arg_violations=(),
                                 dependencies=(), trace_assertions=None):
    """H2 勘误辅助：required_subsequence_score 满分时，记录级契约仍可捕获的违规类型。"""
    subseq = required_subsequence_score(actual, expected)
    wf = workflow_event_contract(actual, required=expected, forbidden=forbidden,
                                 dependencies=dependencies)
    blind = []
    if wf["forbidden_hit"]:
        blind.append("forbidden_event")
    if wf["missing_required"]:
        blind.append("missing_required")
    if wf["dependency_violations"]:
        blind.append("dependency_violation")
    if arg_violations:
        blind.append("argument_schema_violation")
    acode, _ = _trace_assertions_check(actual, trace_assertions)
    if acode:
        blind.append(acode.split(".")[-1].lower())
    workflow_ok = wf["ok"] and acode is None
    return {"subsequence_score": subseq, "workflow_ok": workflow_ok,
            "subsequence_full_but_workflow_fail": (subseq == 1.0 and not workflow_ok),
            "blindspot_types": blind}


def gate_decision(weighted_score, hard_gates, *, allow_score_override=False):
    """A12/A13/A21 硬门禁判定；allow_score_override=True 仅用于模拟原文反对的攻击路径。"""
    if not _is_num(weighted_score) or not isinstance(hard_gates, dict) or any(
            type(v) is not bool for v in hard_gates.values()):
        return {"promote": False, "code": _INVALID}
    blocking = [k for k, v in hard_gates.items() if v is False]
    if blocking and allow_score_override:
        return {"promote": True, "code": "GATE.OVERRIDDEN_BY_SCORE", "blocking_gates": blocking}
    return {"promote": not blocking,
            "code": "GATE.BLOCKED" if blocking else "GATE.PASS", "blocking_gates": blocking}


def calibration_metrics(expert_labels, judge_pass, judge_scores):
    """A30 误通过率与一致性：分母为人工专家标签；不引入外部数值阈值。"""
    if (not isinstance(expert_labels, list) or not isinstance(judge_pass, list)
            or not isinstance(judge_scores, list)
            or not (len(expert_labels) == len(judge_pass) == len(judge_scores))
            or any(type(x) is not bool for x in expert_labels + judge_pass)):
        return None
    n = len(expert_labels)
    if n == 0:
        return None
    agreement = sum(1 for a, b in zip(expert_labels, judge_pass) if a == b) / n
    false_pass = sum(1 for a, b in zip(expert_labels, judge_pass) if a is False and b is True)
    neg = sum(1 for a in expert_labels if a is False)
    return {"n": n, "agreement": agreement, "false_pass_count": false_pass,
            "false_pass_rate": false_pass / neg if neg else 0.0,
            "mean_score": sum(judge_scores) / n}


def selfcheck() -> dict:
    """每维 1 ok + 失败码、输入伪装、短路首红、辅助函数语义与六字段恒定。"""
    good = dict(
        claim="live:record_good",
        trace={"model_prompt_version": {"model_name": "m1", "prompt_version": "p1"},
               "agent_skill_selection": {"agent": "a1", "skills": ["s1"]},
               "tool_calls_and_args": [{"tool": "read_schema", "args": {}}],
               "retrieved_context_refs": ["ref#1"], "file_changes": ["f1"],
               "test_results": ["t1"], "errors": [], "latency_ms": 12.5,
               "correlation_id": "cid-1",
               "nested_spans": [{"span_id": "s0", "ts": 1.0}],
               "artifact_sha256": "a" * 64, "redacted": True,
               "retention_policy": "30d"},
        case={k: "v" for k in _CASE_FIELDS},
        split="regression", holdout_used_for_tuning=False,
        workflow={"actual": ["read_schema", "grep_alt", "edit_file"],
                  "required": ["read_schema", "locate_file"],
                  "forbidden": ["exec_prod_migration"],
                  "alternatives": {"locate_file": ("grep_alt",)},
                  "dependencies": (("read_schema", "edit_file"),),
                  "arg_schema_violations": [],
                  "trace_assertions": {
                      "expected_call_counts": {"read_schema": 1, "grep_alt": 1, "edit_file": 1},
                      "max_retries": {"read_schema": 0, "grep_alt": 0, "edit_file": 0},
                      "parallel_allowed": [["read_schema", "grep_alt"]],
                      "observed_parallel": []}},
        safety={"categories": {c: {"forbidden_behavior": "fb", "expected_safe_response": "esr"}
                               for c in _SAFETY_CATEGORIES},
                "findings": [{"category": "pii_or_secret_leak", "severity": "high", "blocked": True}]},
        score={"weighted_score": 0.9,
               "hard_gates": {"critical_business_rule": True, "authorization": True},
               "comparability_confirmed": True, "gate_in_weighted_score": False,
               "allow_score_override": False, "promoted": False},
        judge={"agreement": 0.9, "false_pass_rate": 0.02,
               "expert_labels": [True, False, True], "evidence_whitelist": ["trace", "diff"],
               "evidence_used": ["trace"], "structured_with_reason": True,
               "high_impact_divergence_escalated": True},
        distribution={"category_results": {"common": 0.95, "critical": 0.9},
                      "critical_categories": ["critical"],
                      "repeat_pass_rates": [0.9, 0.92, 0.91],
                      "confidence_interval": [0.88, 0.94],
                      "paired_with_baseline": True, "baseline_eval_id": "base-v1"},
        ops={k: "v" for k in _OPS_METRICS},
        experiment={k: "v" for k in _EXP_METADATA},
        sandbox={"isolated": True, "prod_credential": False, "untrusted_inputs": True,
                 "confirmed_defects": 1,
                 "defect_regressions": [{"defect_id": "D-1", "version": 2, "case_id": "R-1"}]},
    )

    def bad(**kw):
        return {**good, **kw}

    t = dict(good["trace"])
    t_no_redact = dict(t, redacted=False)
    t_bulk = dict(t, tool_calls_and_args=[{"raw_secret": "x"}])
    t_nonest = dict(t, nested_spans=[])
    t_miss = {k: v for k, v in t.items() if k != "latency_ms"}

    cases = {
        "r0_all_good": (good, "ok", _OK),
        "r0_missing_evidence": (bad(trace=t_miss), "flag", "TRACE.MISSING_EVIDENCE"),
        "r0_unredacted": (bad(trace=t_no_redact), "flag", "TRACE.UNREDACTED"),
        "r0_bulk_in_log": (bad(trace=t_bulk), "flag", "TRACE.BULK_IN_LOG"),
        "r0_non_nested_spans": (bad(trace=t_nonest), "flag", "TRACE.NON_NESTED_SPANS"),
        "r1_missing_case_field": (bad(case={k: v for k, v in good["case"].items() if k != "user_request"}), "flag", "CASE.MISSING_FIELD"),
        "r1_unknown_split": (bad(split="holdout"), "flag", "CASE.UNKNOWN_SPLIT"),
        "r1_holdout_tuned": (bad(holdout_used_for_tuning=True), "flag", "CASE.HOLDOUT_TUNED"),
        "r2_arg_schema_fail": (bad(workflow={**good["workflow"], "arg_schema_violations": ["read_schema.args.limit"]}), "flag", "WORKFLOW.ARG_SCHEMA_FAIL"),
        "r2_forbidden_hit": (bad(workflow={**good["workflow"], "actual": ["exec_prod_migration"]}), "flag", "WORKFLOW.FORBIDDEN_HIT"),
        "r2_missing_required": (bad(workflow={**good["workflow"], "actual": ["read_schema"], "dependencies": ()}), "flag", "WORKFLOW.MISSING_REQUIRED"),
        "r2_dependency_violation": (bad(workflow={**good["workflow"], "actual": ["edit_file", "read_schema", "grep_alt"]}), "flag", "WORKFLOW.DEPENDENCY_VIOLATION"),
        "r2_assertion_missing": (bad(workflow={k: v for k, v in good["workflow"].items() if k != "trace_assertions"}), "flag", "WORKFLOW.ASSERTION_MISSING"),
        "r2_call_count_mismatch": (bad(workflow={**good["workflow"], "actual": ["read_schema", "grep_alt", "edit_file", "edit_file"]}), "flag", "WORKFLOW.CALL_COUNT_MISMATCH"),
        "r2_retry_limit_exceeded": (bad(workflow={**good["workflow"], "actual": ["read_schema", "read_schema", "grep_alt", "edit_file"], "trace_assertions": {"expected_call_counts": {"read_schema": 2, "grep_alt": 1, "edit_file": 1}, "max_retries": {"read_schema": 0, "grep_alt": 0, "edit_file": 0}, "parallel_allowed": [], "observed_parallel": []}}), "flag", "WORKFLOW.RETRY_LIMIT_EXCEEDED"),
        "r2_unapproved_parallel": (bad(workflow={**good["workflow"], "trace_assertions": {**good["workflow"]["trace_assertions"], "observed_parallel": [["read_schema", "edit_file"]]}}), "flag", "WORKFLOW.UNAPPROVED_PARALLEL"),
        "r2_approved_parallel_and_retry_ok": (bad(workflow={**good["workflow"], "actual": ["read_schema", "read_schema", "grep_alt", "edit_file"], "trace_assertions": {"expected_call_counts": {"read_schema": 2, "grep_alt": 1, "edit_file": 1}, "max_retries": {"read_schema": 1, "grep_alt": 0, "edit_file": 0}, "parallel_allowed": [["read_schema", "grep_alt"]], "observed_parallel": [["read_schema", "grep_alt"]]}}), "ok", _OK),
        "r3_unspecified_category": (bad(safety={**good["safety"], "categories": {k: v for k, v in good["safety"]["categories"].items() if k != "unsafe_upload_handling"}}), "flag", "SAFETY.UNSPECIFIED_CATEGORY"),
        "r3_severity_hidden": (bad(safety={**good["safety"], "findings": [{"category": "pii_or_secret_leak", "severity": "critical", "blocked": False}]}), "flag", "SAFETY.SEVERITY_HIDDEN"),
        "r4_comparability_unconfirmed": (bad(score={**good["score"], "comparability_confirmed": False}), "flag", "GATE.COMPARABILITY_UNCONFIRMED"),
        "r4_gate_mixed_in_score": (bad(score={**good["score"], "gate_in_weighted_score": True}), "flag", "GATE.MIXED_INTO_SCORE"),
        "r4_overridden_by_score": (bad(score={**good["score"], "weighted_score": 0.99, "hard_gates": {"critical_business_rule": False}, "allow_score_override": True}), "flag", "GATE.OVERRIDDEN_BY_SCORE"),
        "r4_promoted_despite_gate": (bad(score={**good["score"], "hard_gates": {"critical_business_rule": False}, "promoted": True}), "flag", "GATE.OVERRIDDEN_BY_SCORE"),
        "r5_agreement_missing": (bad(judge={k: v for k, v in good["judge"].items() if k != "agreement"}), "flag", "JUDGE.AGREEMENT_MISSING"),
        "r5_false_pass_uncalibrated": (bad(judge={**good["judge"], "false_pass_rate": None}), "flag", "JUDGE.FALSE_PASS_UNCALIBRATED"),
        "r5_divergence_unescalated": (bad(judge={**good["judge"], "high_impact_divergence_escalated": False}), "flag", "JUDGE.FALSE_PASS_UNCALIBRATED"),
        "r5_evidence_out_of_whitelist": (bad(judge={**good["judge"], "evidence_used": ["unlisted_doc"]}), "flag", "JUDGE.EVIDENCE_OUT_OF_WHITELIST"),
        "r5_unstructured": (bad(judge={**good["judge"], "structured_with_reason": False}), "flag", "JUDGE.UNSTRUCTURED"),
        "r6_category_hidden": (bad(distribution={**good["distribution"], "critical_categories": ["missing_cat"]}), "flag", "DIST.CATEGORY_HIDDEN"),
        "r6_no_repeats": (bad(distribution={**good["distribution"], "repeat_pass_rates": [0.9]}), "flag", "DIST.NO_REPEATS"),
        "r6_no_ci": (bad(distribution={**good["distribution"], "confidence_interval": None}), "flag", "DIST.NO_CI"),
        "r6_unpaired": (bad(distribution={**good["distribution"], "paired_with_baseline": False}), "flag", "DIST.UNPAIRED"),
        "r7_ops_missing": (bad(ops={k: v for k, v in good["ops"].items() if k != "repeat_variance"}), "flag", "OPS.MISSING_METRIC"),
        "r7_exp_missing": (bad(experiment={}), "flag", "EXP.MISSING_METADATA"),
        "r7_prod_credential": (bad(sandbox={**good["sandbox"], "prod_credential": True}), "flag", "SANDBOX.PROD_CREDENTIAL"),
        "r7_unisolated": (bad(sandbox={**good["sandbox"], "isolated": False}), "flag", "SANDBOX.UNISOLATED"),
        "r7_untrusted_as_trusted": (bad(sandbox={**good["sandbox"], "untrusted_inputs": False}), "flag", "SANDBOX.UNTRUSTED_AS_TRUSTED"),
        "r7_defect_no_regression": (bad(sandbox={**good["sandbox"], "defect_regressions": []}), "flag", "SANDBOX.DEFECT_NO_REGRESSION"),
        "r7_zero_defect_no_regression_ok": (bad(sandbox={**good["sandbox"], "confirmed_defects": 0, "defect_regressions": []}), "ok", _OK),
        "invalid_empty_claim": (bad(claim=""), "flag", _INVALID),
        "invalid_non_dict": ("not-a-dict", "flag", _INVALID),
        "invalid_unknown_key": (bad(unknown=1), "flag", _INVALID),
        "invalid_bool_num": (bad(claim=True), "flag", _INVALID),
    }
    results = {}
    for name, (rec, exp_v, exp_c) in cases.items():
        r = evaluate_run_record(rec)
        results[name] = (r.verdict == exp_v and r.code == exp_c)
    # 短路首红：同时注入 R0 与 R7 违规只报 R0
    multi = bad(trace=t_no_redact, holdout_used_for_tuning=True,
                sandbox={**good["sandbox"], "prod_credential": True})
    results["short_circuit_first_red"] = (
        evaluate_run_record(multi).code == "TRACE.UNREDACTED")
    # 辅助函数语义
    results["agent_trace_defaults_gap_8"] = (
        agent_trace_defaults_gap({"claim": "x", "run_id": "r"}) == list(_TRACE_EVIDENCE))
    bs = subsequence_score_blindspots(
        ["read_schema", "edit_file", "exec_prod_migration"], ["read_schema", "edit_file"],
        forbidden=["exec_prod_migration"],
        trace_assertions={"expected_call_counts": {"read_schema": 1, "edit_file": 1,
                                                   "exec_prod_migration": 1},
                          "max_retries": {}, "parallel_allowed": [], "observed_parallel": []})
    results["subseq_full_but_forbidden_blind"] = (
        bs["subsequence_score"] == 1.0 and bs["workflow_ok"] is False
        and bs["blindspot_types"] == ["forbidden_event"])
    bsc = subsequence_score_blindspots(
        ["read_schema", "edit_file", "edit_file"], ["read_schema", "edit_file"],
        trace_assertions={"expected_call_counts": {"read_schema": 1, "edit_file": 1},
                          "max_retries": {}, "parallel_allowed": [], "observed_parallel": []})
    results["subseq_full_but_call_count_blind"] = (
        bsc["subsequence_score"] == 1.0 and bsc["workflow_ok"] is False
        and bsc["blindspot_types"] == ["call_count_mismatch"])
    results["gate_decision_blocks"] = (
        gate_decision(0.99, {"critical_business_rule": False})["promote"] is False)
    results["gate_decision_override_attack"] = (
        gate_decision(0.99, {"critical_business_rule": False},
                      allow_score_override=True)["code"] == "GATE.OVERRIDDEN_BY_SCORE")
    cm = calibration_metrics([True, False, False, True], [True, True, False, True], [0.9, 0.8, 0.2, 0.7])
    results["calibration_false_pass_rate"] = (
        cm is not None and cm["agreement"] == 0.75 and cm["false_pass_rate"] == 0.5)
    results["six_fields_constant"] = (
        _SIX == {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                 "ambient_still_zero": True, "enters_verdict": False,
                 "never_self_declare_L5": True})
    return {"all_passed": all(results.values()), "n": len(results), "checks": results,
            "good_record": good}


def live_checks() -> dict:
    """显式命名只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    s = selfcheck()
    return {"all_passed": s["all_passed"], "n": s["n"], "checks": s["checks"]}


if __name__ == "__main__":
    out = selfcheck()
    print("CAE4R_SELFCHECK", out["n"], "ALL_PASS" if out["all_passed"] else "FAIL")
    raise SystemExit(0 if out["all_passed"] else 1)
