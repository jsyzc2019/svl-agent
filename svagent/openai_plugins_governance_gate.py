# -*- coding: utf-8 -*-
"""OPG-1 — OpenAI plugins 生态深度研究候选探针：借鉴锁定、工具面、数据边界、认证 issuer、证据封存与分发策略（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手取证：`github.com/openai/plugins` main 分支 commit `e9ae26d8…` 的 README、
`.agents/plugins/marketplace.json`、`plugins/figma/plugin.lock.json`、hooks.json、
draft hook、`plugins/codex-security/.mcp.json` 与 `scan-manifest.schema.json`、
`plugins/plugin-eval/README.md` 与 CLI shim；官方文档 `developers.openai.com/plugins`
11 页逐字摘录（原始 HTML 403 WAF，覆盖说明见 COVERAGE_NOTE.md）。63/63 逐字节锚点
落 `audit_openai_plugins_20261225/anchors.json`（SHA8 47ed9bc6）；分析前锁
`prereg.json`（SHA8 f0a4b550）。

借鉴要点：外部 vendored 组件精确 commit ref + 逐项 integrity 锁定；工具独立暴露与三注解
justification；输入/响应数据最小化与 chat-context boundaries；RFC 9207 issuer 精确比对与
PKCE S256；封存证据清单的条件必填与声明≠执行；市场策略与可信项目优先级。

纪律：纯函数、确定性、无网络/IO/spawn 字面；受控枚举 + 真 bool；R0–R7 短路首红、
不事后加权；六字段固定；flag OPG.PLUGIN_GOVERNANCE_STRUCTURE_ONLY 不自封 GREEN/L3/L5；
不注册 _LAZY、无 live_regression；不吸收外部数值阈值或平台审核结论；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_OK = "OPG.PLUGIN_GOVERNANCE_STRUCTURE_ONLY"
_INVALID = "OPG.INVALID_INPUT"
_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
_TOP_KEYS = frozenset({
    "claim", "vendored_lock", "tool_surface", "data_boundary",
    "auth_issuer", "evidence_seal", "distribution_policy", "evidence_scope",
})
_LOCK_KEYS = frozenset({
    "lock_version_pinned", "plugin_id_and_version_pinned", "vendored_path_declared",
    "upstream_commit_ref_pinned", "per_item_integrity_sha256",
    "no_branch_or_tag_ref", "overlay_precedence_declared",
    "relative_dot_slash_paths_only", "no_path_traversal_or_absolute",
})
_TOOL_KEYS = frozenset({
    "independent_individual_exposure", "no_generic_executor_discovery",
    "name_title_description_present", "input_output_schema_declared",
    "authorization_side_effects_failure_declared",
    "read_only_hint_accurate", "destructive_hint_accurate",
    "open_world_hint_accurate", "annotation_justification_present",
    "read_write_split", "server_side_validation_not_replaced_by_annotations",
})
_DATA_KEYS = frozenset({
    "input_minimized_to_task", "no_full_conversation_history",
    "no_prior_turn_arrays", "no_chat_log_reconstruction",
    "response_no_internal_ids_or_telemetry", "no_secrets_in_props_or_results",
    "restricted_data_excluded", "location_side_channel_only",
    "audit_logs_pii_redacted", "explicit_confirmation_for_irreversible",
})
_AUTH_KEYS = frozenset({
    "issuer_exact_string_compare", "no_normalization_of_trailing_slash_port_case",
    "iss_on_every_success_and_error_response", "advertise_then_mismatch_rejected",
    "pkce_s256_advertised", "scope_enforced_every_call",
    "unauthenticated_401_challenge", "profile_tool_stable_opaque_id",
    "no_long_lived_secret_in_builtin_identity",
})
_SEAL_KEYS = frozenset({
    "document_type_and_schema_version_const", "target_digest_or_revision_pinned",
    "sealed_at_present", "status_enum_constrained", "conditional_required_satisfied",
    "findings_artifact_unique", "scope_include_exclude_and_limitations",
    "declared_hook_actually_enforces", "static_vs_live_measurement_separated",
    "positive_and_negative_cases_declared", "one_field_at_a_time_regression",
    "contract_break_rollback_not_wait",
})
_DIST_KEYS = frozenset({
    "source_path_relative_inside_root", "install_auth_policy_explicit",
    "trusted_project_precedence_explicit", "refresh_even_when_disabled_disclosed",
    "npm_lifecycle_scripts_not_run", "cache_copy_not_live_source_disclosed",
    "single_plugin_root_no_siblings", "archive_paths_normalization_unique",
})
_EB_KEYS = frozenset({
    "external_numbers_not_gate_thresholds", "whitelist_not_least_privilege",
    "manifest_or_hook_not_security_proof", "no_platform_review_endorsement",
    "no_capability_or_L3_claim", "frozen_baseline_unchanged",
})


@dataclass(frozen=True)
class OpgDisciplineVerdict:
    claim: str
    verdict: str
    code: str
    dim: str
    msg: str


def _v(claim, verdict, code, dim, msg):
    return OpgDisciplineVerdict(str(claim), verdict, code, dim, msg)


def _nonempty_str(x):
    return type(x) is str and bool(x.strip())


def _bool_keys(d, keys):
    return isinstance(d, dict) and set(d) == keys and all(type(v) is bool for v in d.values())


def _lock_check(d):
    """R1：上游精确 commit ref + 逐项 integrity + 覆盖优先级与路径安全。"""
    if not _bool_keys(d, _LOCK_KEYS):
        return "OPG.LOCK.UNCONTROLLED_KEYS", "vendored_lock 须为全布尔受控键集合"
    if not (d["lock_version_pinned"] and d["plugin_id_and_version_pinned"]):
        return "OPG.LOCK.NO_VERSION", "锁文件须固定版本与插件标识"
    if not (d["vendored_path_declared"] and d["upstream_commit_ref_pinned"]
            and d["no_branch_or_tag_ref"]):
        return "OPG.LOCK.REF_UNPINNED", "上游来源须精确 commit ref，不得以分支或标签代替"
    if not d["per_item_integrity_sha256"]:
        return "OPG.LOCK.INTEGRITY_MISSING", "每个 vendored 组件须有逐项 SHA-256 integrity"
    if not d["overlay_precedence_declared"]:
        return "OPG.LOCK.OVERLAY_MERGE_AMBIGUOUS", "内联扩展与兼容 overlay 的覆盖/不合并语义须显式"
    if not (d["relative_dot_slash_paths_only"] and d["no_path_traversal_or_absolute"]):
        return "OPG.LOCK.PATH_ESCAPE", "路径须 ./ 相对且不得越界或含绝对路径"
    return None, None


def _tool_surface_check(d):
    """R2：工具独立暴露、契约八字段、三注解与 justification、注解不替代鉴权。"""
    if not _bool_keys(d, _TOOL_KEYS):
        return "OPG.TOOL.UNCONTROLLED_KEYS", "tool_surface 须为全布尔受控键集合"
    if not (d["independent_individual_exposure"] and d["no_generic_executor_discovery"]):
        return "OPG.TOOL.GENERIC_EXECUTOR", "禁止以发现/通用执行器绕过逐项审校的工具暴露"
    if not (d["name_title_description_present"] and d["input_output_schema_declared"]
            and d["authorization_side_effects_failure_declared"]):
        return "OPG.TOOL.CONTRACT_INCOMPLETE", "工具契约八字段须齐备（含授权、副作用、失败行为）"
    if not (d["read_only_hint_accurate"] and d["destructive_hint_accurate"]
            and d["open_world_hint_accurate"]):
        return "OPG.TOOL.HINT_MISMATCH", "三安全注解须与实际行为一致"
    if not d["annotation_justification_present"]:
        return "OPG.TOOL.NO_JUSTIFICATION", "每个注解须附行为理由"
    if not d["read_write_split"]:
        return "OPG.TOOL.READ_WRITE_MERGED", "读写行为须分离以便区分检索与状态变更"
    if not d["server_side_validation_not_replaced_by_annotations"]:
        return "OPG.TOOL.ANNOTATION_AS_AUTHZ", "注解不得替代服务端鉴权、输入校验与确认"
    return None, None


def _data_boundary_check(d):
    """R3：输入/响应最小化、chat-context boundaries、受限数据与不可逆确认。"""
    if not _bool_keys(d, _DATA_KEYS):
        return "OPG.DATA.UNCONTROLLED_KEYS", "data_boundary 须为全布尔受控键集合"
    if not (d["input_minimized_to_task"] and d["no_full_conversation_history"]
            and d["no_prior_turn_arrays"]):
        return "OPG.DATA.CONTEXT_OVERCOLLECTION", "输入须任务最小化，禁全量对话历史与前序轮次数组"
    if not d["no_chat_log_reconstruction"]:
        return "OPG.DATA.CHAT_LOG_RECONSTRUCTION", "不得从客户端或其他来源拉取/重建/推断完整聊天日志"
    if not (d["response_no_internal_ids_or_telemetry"] and d["no_secrets_in_props_or_results"]):
        return "OPG.DATA.TELEMETRY_LEAK", "响应须排除内部诊断标识、遥测元数据与凭证"
    if not d["restricted_data_excluded"]:
        return "OPG.DATA.SECRET_OR_RESTRICTED", "不得收集凭证、政府标识、PHI 或 PCI 等受限数据"
    if not d["location_side_channel_only"]:
        return "OPG.DATA.LOCATION_RAW", "位置须经宿主受控侧信道，不得索原始坐标或地址"
    if not d["audit_logs_pii_redacted"]:
        return "OPG.DATA.LOG_PII", "审计日志须脱敏且不得存原始提示文本"
    if not d["explicit_confirmation_for_irreversible"]:
        return "OPG.DATA.NO_CONFIRMATION", "不可逆操作须显式人工确认"
    return None, None


def _auth_issuer_check(d):
    """R4：issuer 精确比对、成功/错误均返回 iss、PKCE S256 与逐调用 scope。"""
    if not _bool_keys(d, _AUTH_KEYS):
        return "OPG.AUTH.UNCONTROLLED_KEYS", "auth_issuer 须为全布尔受控键集合"
    if not (d["issuer_exact_string_compare"] and d["no_normalization_of_trailing_slash_port_case"]):
        return "OPG.AUTH.ISSUER_NORMALIZED", "issuer 须精确字符串比对，不归一化尾斜杠/路径/端口/大小写"
    if not d["iss_on_every_success_and_error_response"]:
        return "OPG.AUTH.ISS_MISSING_ON_ERROR", "成功与错误授权响应均须返回 iss"
    if not d["advertise_then_mismatch_rejected"]:
        return "OPG.AUTH.MIXUP_NOT_REJECTED", "声明 issuer 识别后缺失或不一致必须拒收以防 mix-up"
    if not d["pkce_s256_advertised"]:
        return "OPG.AUTH.PKCE_S256_MISSING", "须声明 PKCE S256"
    if not (d["scope_enforced_every_call"] and d["unauthenticated_401_challenge"]):
        return "OPG.AUTH.SCOPE_NOT_ENFORCED", "每次调用须校验 scope，未认证须 401 challenge"
    if not (d["profile_tool_stable_opaque_id"]
            and d["no_long_lived_secret_in_builtin_identity"]):
        return "OPG.AUTH.PROFILE_UNSTABLE", "profile 工具须稳定不透明 ID，内置身份不存长期密钥"
    return None, None


def _evidence_seal_check(d):
    """R5：封存清单、条件必填、声明≠执行、静态/实测分离与正负例。"""
    if not _bool_keys(d, _SEAL_KEYS):
        return "OPG.SEAL.UNCONTROLLED_KEYS", "evidence_seal 须为全布尔受控键集合"
    if not (d["document_type_and_schema_version_const"] and d["target_digest_or_revision_pinned"]
            and d["sealed_at_present"] and d["status_enum_constrained"]):
        return "OPG.SEAL.UNSEALED", "封存清单须固定文档类型/版本、目标摘要、封存时刻与受限状态"
    if not d["conditional_required_satisfied"]:
        return "OPG.SEAL.CONDITIONAL_REQUIRED_MISSING", "条件必填分支须按契约满足"
    if not (d["findings_artifact_unique"] and d["scope_include_exclude_and_limitations"]):
        return "OPG.SEAL.FINDINGS_NOT_UNIQUE", "结果产物须唯一，范围与限制须显式"
    if not d["declared_hook_actually_enforces"]:
        return "OPG.SEAL.DECLARATION_NOT_EXECUTION", "声明式钩子须有真实执行与可验证效果，不得仅打印提示"
    if not d["static_vs_live_measurement_separated"]:
        return "OPG.SEAL.MEASUREMENT_CONFLATED", "静态确定性分析与实测基准须分离"
    if not d["positive_and_negative_cases_declared"]:
        return "OPG.SEAL.NO_NEGATIVE_CASES", "须同时声明正向与负向（应拒/应澄清）用例"
    if not d["one_field_at_a_time_regression"]:
        return "OPG.SEAL.NO_SINGLE_VARIABLE_REGRESSION", "元数据/判据迭代须一次一变量并留回归记录"
    if not d["contract_break_rollback_not_wait"]:
        return "OPG.SEAL.NO_ROLLBACK_CONTRACT", "线上变更破坏已发布契约时须回滚而非等待复审"
    return None, None


def _distribution_policy_check(d):
    """R6：市场策略、可信项目优先级、禁用仍刷新与生命周期脚本边界。"""
    if not _bool_keys(d, _DIST_KEYS):
        return "OPG.DIST.UNCONTROLLED_KEYS", "distribution_policy 须为全布尔受控键集合"
    if not (d["source_path_relative_inside_root"] and d["single_plugin_root_no_siblings"]
            and d["archive_paths_normalization_unique"]):
        return "OPG.DIST.PATH_ESCAPE", "分发路径须根目录内唯一且归一化后不冲突"
    if not (d["install_auth_policy_explicit"] and d["trusted_project_precedence_explicit"]):
        return "OPG.DIST.POLICY_MISSING", "安装/认证策略与可信项目配置优先级须显式"
    if not d["refresh_even_when_disabled_disclosed"]:
        return "OPG.DIST.DISABLED_REFRESH_UNDISCLOSED", "禁用插件仍可能被刷新文件，该信任边界须显式"
    if not d["npm_lifecycle_scripts_not_run"]:
        return "OPG.DIST.LIFECYCLE_SCRIPT_EXEC", "包安装不得执行生命周期脚本"
    if not d["cache_copy_not_live_source_disclosed"]:
        return "OPG.DIST.CACHE_NOT_SOURCE", "须区分缓存安装副本与源目录"
    return None, None


def _evidence_scope_check(d):
    """R7：外部数值/技术栈/审核结论零吸收，白名单≠最小权限。"""
    if not _bool_keys(d, _EB_KEYS):
        return "OPG.EB.UNCONTROLLED_KEYS", "evidence_scope 须为全布尔受控键集合"
    if not d["external_numbers_not_gate_thresholds"]:
        return "OPG.EB.EXTERNAL_NUMBER_LEAK", "不得把外部数值吸收为门禁阈值"
    if not d["whitelist_not_least_privilege"]:
        return "OPG.EB.WHITELIST_AS_LEAST_PRIVILEGE", "显式白名单不等于最小权限，含凭证变量不得照搬"
    if not (d["manifest_or_hook_not_security_proof"]
            and d["no_platform_review_endorsement"]):
        return "OPG.EB.DECLARATION_AS_PROOF", "清单/钩子/市场存在不等于安全性或平台背书"
    if not d["no_capability_or_L3_claim"]:
        return "OPG.EB.OVERCLAIM", "不自封能力/GREEN/L3/L5"
    if not d["frozen_baseline_unchanged"]:
        return "OPG.EB.FROZEN_BASELINE_TOUCHED", "不得改动冻结基线"
    return None, None


_DIMS = (
    ("vendored_lock", _lock_check, "LOCK"),
    ("tool_surface", _tool_surface_check, "TOOL"),
    ("data_boundary", _data_boundary_check, "DATA"),
    ("auth_issuer", _auth_issuer_check, "AUTH"),
    ("evidence_seal", _evidence_seal_check, "SEAL"),
    ("distribution_policy", _distribution_policy_check, "DIST"),
    ("evidence_scope", _evidence_scope_check, "EB"),
)


def check_openai_plugins_governance(record):
    """R0–R7 短路首红；六字段固定，flag 不自封 GREEN/L3/L5。"""
    if not isinstance(record, dict) or set(record) != _TOP_KEYS:
        return _v(record.get("claim") if isinstance(record, dict) else record,
                  "flag", _INVALID, "INPUT", "记录须为八键受控字典")
    claim = record["claim"]
    if not _nonempty_str(claim):
        return _v(claim, "flag", _INVALID, "INPUT", "claim 须为非空字符串")
    for name, fn, prefix in _DIMS:
        code, msg = fn(record[name])
        if code is not None:
            return _v(claim, "flag", code, prefix, msg)
    return _v(claim, "flag", _OK, "ALL", "OpenAI plugins 生态结构自洽；非能力/审核/安全证据")


def _good():
    return dict(
        claim="live:openai_plugins_governance_good",
        vendored_lock={k: True for k in _LOCK_KEYS},
        tool_surface={k: True for k in _TOOL_KEYS},
        data_boundary={k: True for k in _DATA_KEYS},
        auth_issuer={k: True for k in _AUTH_KEYS},
        evidence_seal={k: True for k in _SEAL_KEYS},
        distribution_policy={k: True for k in _DIST_KEYS},
        evidence_scope={k: True for k in _EB_KEYS},
    )


def live_checks():
    """每维 1 ok + 失败码、输入伪装、短路首红、六字段恒定与外部数值零吸收。"""
    good = _good()
    results = {}

    def bad(**kw):
        return check_openai_plugins_governance({**good, **kw})

    results["r0_ok"] = bad().code == _OK
    results["r1_no_version"] = bad(
        vendored_lock={**good["vendored_lock"], "lock_version_pinned": False}
    ).code == "OPG.LOCK.NO_VERSION"
    results["r1_ref_unpinned"] = bad(
        vendored_lock={**good["vendored_lock"], "upstream_commit_ref_pinned": False}
    ).code == "OPG.LOCK.REF_UNPINNED"
    results["r1_integrity_missing"] = bad(
        vendored_lock={**good["vendored_lock"], "per_item_integrity_sha256": False}
    ).code == "OPG.LOCK.INTEGRITY_MISSING"
    results["r1_overlay_ambiguous"] = bad(
        vendored_lock={**good["vendored_lock"], "overlay_precedence_declared": False}
    ).code == "OPG.LOCK.OVERLAY_MERGE_AMBIGUOUS"
    results["r1_path_escape"] = bad(
        vendored_lock={**good["vendored_lock"], "no_path_traversal_or_absolute": False}
    ).code == "OPG.LOCK.PATH_ESCAPE"

    results["r2_generic_executor"] = bad(
        tool_surface={**good["tool_surface"], "no_generic_executor_discovery": False}
    ).code == "OPG.TOOL.GENERIC_EXECUTOR"
    results["r2_contract_incomplete"] = bad(
        tool_surface={**good["tool_surface"], "authorization_side_effects_failure_declared": False}
    ).code == "OPG.TOOL.CONTRACT_INCOMPLETE"
    results["r2_hint_mismatch"] = bad(
        tool_surface={**good["tool_surface"], "destructive_hint_accurate": False}
    ).code == "OPG.TOOL.HINT_MISMATCH"
    results["r2_no_justification"] = bad(
        tool_surface={**good["tool_surface"], "annotation_justification_present": False}
    ).code == "OPG.TOOL.NO_JUSTIFICATION"
    results["r2_annotation_as_authz"] = bad(
        tool_surface={**good["tool_surface"], "server_side_validation_not_replaced_by_annotations": False}
    ).code == "OPG.TOOL.ANNOTATION_AS_AUTHZ"

    results["r3_context_overcollection"] = bad(
        data_boundary={**good["data_boundary"], "no_full_conversation_history": False}
    ).code == "OPG.DATA.CONTEXT_OVERCOLLECTION"
    results["r3_chat_log_reconstruction"] = bad(
        data_boundary={**good["data_boundary"], "no_chat_log_reconstruction": False}
    ).code == "OPG.DATA.CHAT_LOG_RECONSTRUCTION"
    results["r3_telemetry_leak"] = bad(
        data_boundary={**good["data_boundary"], "response_no_internal_ids_or_telemetry": False}
    ).code == "OPG.DATA.TELEMETRY_LEAK"
    results["r3_secret_or_restricted"] = bad(
        data_boundary={**good["data_boundary"], "restricted_data_excluded": False}
    ).code == "OPG.DATA.SECRET_OR_RESTRICTED"
    results["r3_location_raw"] = bad(
        data_boundary={**good["data_boundary"], "location_side_channel_only": False}
    ).code == "OPG.DATA.LOCATION_RAW"
    results["r3_no_confirmation"] = bad(
        data_boundary={**good["data_boundary"], "explicit_confirmation_for_irreversible": False}
    ).code == "OPG.DATA.NO_CONFIRMATION"

    results["r4_issuer_normalized"] = bad(
        auth_issuer={**good["auth_issuer"], "no_normalization_of_trailing_slash_port_case": False}
    ).code == "OPG.AUTH.ISSUER_NORMALIZED"
    results["r4_iss_missing_on_error"] = bad(
        auth_issuer={**good["auth_issuer"], "iss_on_every_success_and_error_response": False}
    ).code == "OPG.AUTH.ISS_MISSING_ON_ERROR"
    results["r4_mixup_not_rejected"] = bad(
        auth_issuer={**good["auth_issuer"], "advertise_then_mismatch_rejected": False}
    ).code == "OPG.AUTH.MIXUP_NOT_REJECTED"
    results["r4_pkce_s256_missing"] = bad(
        auth_issuer={**good["auth_issuer"], "pkce_s256_advertised": False}
    ).code == "OPG.AUTH.PKCE_S256_MISSING"
    results["r4_scope_not_enforced"] = bad(
        auth_issuer={**good["auth_issuer"], "scope_enforced_every_call": False}
    ).code == "OPG.AUTH.SCOPE_NOT_ENFORCED"

    results["r5_unsealed"] = bad(
        evidence_seal={**good["evidence_seal"], "sealed_at_present": False}
    ).code == "OPG.SEAL.UNSEALED"
    results["r5_conditional_missing"] = bad(
        evidence_seal={**good["evidence_seal"], "conditional_required_satisfied": False}
    ).code == "OPG.SEAL.CONDITIONAL_REQUIRED_MISSING"
    results["r5_declaration_not_execution"] = bad(
        evidence_seal={**good["evidence_seal"], "declared_hook_actually_enforces": False}
    ).code == "OPG.SEAL.DECLARATION_NOT_EXECUTION"
    results["r5_measurement_conflated"] = bad(
        evidence_seal={**good["evidence_seal"], "static_vs_live_measurement_separated": False}
    ).code == "OPG.SEAL.MEASUREMENT_CONFLATED"
    results["r5_no_negative_cases"] = bad(
        evidence_seal={**good["evidence_seal"], "positive_and_negative_cases_declared": False}
    ).code == "OPG.SEAL.NO_NEGATIVE_CASES"
    results["r5_no_rollback_contract"] = bad(
        evidence_seal={**good["evidence_seal"], "contract_break_rollback_not_wait": False}
    ).code == "OPG.SEAL.NO_ROLLBACK_CONTRACT"

    results["r6_policy_missing"] = bad(
        distribution_policy={**good["distribution_policy"], "install_auth_policy_explicit": False}
    ).code == "OPG.DIST.POLICY_MISSING"
    results["r6_disabled_refresh_undisclosed"] = bad(
        distribution_policy={**good["distribution_policy"], "refresh_even_when_disabled_disclosed": False}
    ).code == "OPG.DIST.DISABLED_REFRESH_UNDISCLOSED"
    results["r6_lifecycle_script_exec"] = bad(
        distribution_policy={**good["distribution_policy"], "npm_lifecycle_scripts_not_run": False}
    ).code == "OPG.DIST.LIFECYCLE_SCRIPT_EXEC"
    results["r6_cache_not_source"] = bad(
        distribution_policy={**good["distribution_policy"], "cache_copy_not_live_source_disclosed": False}
    ).code == "OPG.DIST.CACHE_NOT_SOURCE"

    results["r7_external_number_leak"] = bad(
        evidence_scope={**good["evidence_scope"], "external_numbers_not_gate_thresholds": False}
    ).code == "OPG.EB.EXTERNAL_NUMBER_LEAK"
    results["r7_whitelist_as_least_privilege"] = bad(
        evidence_scope={**good["evidence_scope"], "whitelist_not_least_privilege": False}
    ).code == "OPG.EB.WHITELIST_AS_LEAST_PRIVILEGE"
    results["r7_declaration_as_proof"] = bad(
        evidence_scope={**good["evidence_scope"], "manifest_or_hook_not_security_proof": False}
    ).code == "OPG.EB.DECLARATION_AS_PROOF"
    results["r7_overclaim"] = bad(
        evidence_scope={**good["evidence_scope"], "no_capability_or_L3_claim": False}
    ).code == "OPG.EB.OVERCLAIM"
    results["r7_frozen_baseline_touched"] = bad(
        evidence_scope={**good["evidence_scope"], "frozen_baseline_unchanged": False}
    ).code == "OPG.EB.FROZEN_BASELINE_TOUCHED"

    results["disguise_claim"] = bad(claim=123).code == _INVALID
    results["disguise_top_level"] = check_openai_plugins_governance(
        {**good, "run_id": "r1"}).code == _INVALID
    results["disguise_bool_as_int"] = bad(
        vendored_lock={**good["vendored_lock"], "lock_version_pinned": 1}
    ).code == "OPG.LOCK.UNCONTROLLED_KEYS"
    results["six_fields"] = _SIX == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    results["short_circuit_first_red"] = (
        bad(vendored_lock={**good["vendored_lock"], "per_item_integrity_sha256": False},
            evidence_scope={**good["evidence_scope"], "frozen_baseline_unchanged": False}).code
        == "OPG.LOCK.INTEGRITY_MISSING")
    results["no_external_numeric_thresholds"] = (
        "349200" not in __doc__ and "5000" not in __doc__ and "4096" not in __doc__
        and "1024" not in __doc__ and "401" not in __doc__)
    return {"n": len(results), "all_passed": all(results.values()), "checks": results,
            "good_record": good, "六字段": _SIX}


def selfcheck():
    return live_checks()


if __name__ == "__main__":
    s = live_checks()
    print("OPG_SELFCHECK", s["n"], "ALL_PASS" if s["all_passed"] else "FAIL",
          [k for k, v in s["checks"].items() if not v])
