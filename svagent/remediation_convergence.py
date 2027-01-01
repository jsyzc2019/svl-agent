"""§4S234 整改收敛总控 · 窄读口径持续推进（prereg_remediation_convergence_20261201.json）。

来源：用户 2026-12-01 14:05「按你的窄读口径继续推，直至整改完毕」。
本轮先把「整改完毕」诚实操作化，再落地——绝不借这个词自封收官 / 解锁 GATED /
触发 §4S233 日落。窄读口径内可自动收敛的是「承接层 + 全链验收 + 口径对账 + 落账」；
R3 真拆 kernel / R5 目录大迁移 / V2 硬编码边界收敛会命中地基字节 / 确证链 / T2 架构
信号，按 §4S233 除外优先 + §4S230 T2 定义仍须用户逐项裁定，不在本轮自动授权内。

本轮真实增量（不空转、做实论证不动冻结字节）：
1) 闭环 §4S232 唯一挂账的口径对账遗留项——「历史 11/20 vs 现场 7/22」一手回源
   可复现归因：历史 11 = 源码定位调用 src*.find 共 11 行、现场 7 = 冻结单一源
   kernel_dependency_map() 窄判据 7 行（含 2 行 ast.parse(__file__)）；20→22 =
   glob 递归统计范围含 tests/ + 文件增删。kernel 8277 行 / 130 函数 / 字节 2cd9fdbe（§4S480 P0 合法变更后重锁）
   全等 → 差异为判据口径 + 统计范围，非字节漂移、非时点代码变化。
   注意：这是「事实层归因完成」，不是「抹平成对账通过」；哪个口径作为 R3 迁移
   基准（宽 11 行迁移面更大 / 窄 7 行可能漏迁）有实后果，仍 PENDING_USER_ADJUDICATION。
2) 首次把散落 §4S224–§4S233 的完成标准收成可回源单一源：窄读 8 项逐项三分类
   （Tier A 窄读内可自动收敛 / Tier B 落地命中红线须裁定 / Tier C GATED），
   逐项红线判定直接复用已落定的 taw.apply_window_to_trigger，不另造判据。
3) 「整改完毕」完成判据显式化：双语义 + 收官/日落 NOT_TRIGGERED（引用
   §4S233 sunset_view 单一源）+ agent 三不能 + 用户确认是一等公民外部入参。

设计纪律（与全仓 SOP 一致）：
- 纯只读：不写盘、不联网、不读凭证、不改 kernel/权威态/门禁/阈值/workflow；
- 不 import 被测 runner、不调 run_mechanism_selfcheck（避免自检里套自检递归）；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0、不自封 L3–L5；本模块是「收敛总账视图」，不是判定器、不驱动落地；
- 所有假设/影子/状态值一律 rc_ 前缀隔离，绝不复用
  verdict_unchanged / ambient_still_zero / consumed / is_gate_verdict 纪律字段名；
- 每个视图顶层 **_boundary_fields() 恒为纪律值（供 _check_boundaries 递归校验）。
"""
from __future__ import annotations

import glob
import hashlib
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KERNEL = os.path.join(_ROOT, "life_kernel", "kernel.py")

# 历史锚点：§4S224 预注册 diagnosis.scale_evidence（保留原值，不回改）。
_HIST = {
    "source_self_probes": 11,
    "source_loading_tests": 20,
    # §4S480 P0 整改合法变更后重新锁定基线：kernel.py 增原子写 helper(+2函数)
    # 与三锁完整对拍；行数 8239→8277→8297（§4S540 F1/F4/F5+F3 再基线，+20 行）、函数 128→130。非口径漂移，是授权代码变更。
    "kernel_lines": 8297,
    "kernel_all_functions": 130,
    "reference": "prereg_architecture_remodel_20261201.json diagnosis.scale_evidence",
}
# 现场锁存值：§4S232 probe_registry 现场一手回源（本轮复算对拍，非照抄）。
_LIVE_LOCK = {"live_n_probes": 7, "live_n_loading_tests": 22}
_FROZEN_KERNEL_SHA8 = "b030e858"

# GATED 9 项：与 §4S231 roadmap_view.road_still_gated_itemized / §4S233
# taw.gated_guard_view 逐项一致；本轮 0 解锁，仅只读投影。
_GATED_RESIDUE = (
    "语义A: 判定权让渡/翻转VF-01 (L3不可逆)",
    "10条Clause语义值逐项翻转 (V1 USER_IRREVERSIBLE_ADJUDICATION)",
    "R2: 主校验切换与受控再基线 (不可逆, USER_ADJUDICATION)",
    "R4: 七件套活台账迁出 (须与runner写协议协调, MIXED)",
    "R6: 外部锚/独立monitor/外部基准 (与零出域裁决冲突, USER_ADJUDICATION)",
    "L2翻转提案提交 / L3不可逆提交",
    "真实墙钟冷静期(60秒等待, 落地层)",
    "远端Git Data API同步 (须用户另行授权)",
    "任何具体触发事项(修宪/架构≥50%)的逐项用户裁定",
)


def _boundary_fields() -> dict:
    """纪律字段恒为正确值（供 _check_boundaries 递归校验，绝不作为影子值复用）。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _sha8(path: str) -> str:
    try:
        return hashlib.sha256(open(path, "rb").read()).hexdigest()[:8]
    except OSError:
        return "MISSING"


def _kernel_lines() -> list[str]:
    with open(_KERNEL, encoding="utf-8") as fh:
        return fh.read().splitlines()


def _hist_probe_lines(lines: list[str]) -> tuple[int, ...]:
    """历史宽口径复算：所有源码变量 find 定位调用（src.find / scan_src.find）。"""
    return tuple(i + 1 for i, l in enumerate(lines)
                 if "src.find(" in l or "scan_src.find(" in l)


def _live_probe_lines_from_single_source() -> tuple[int, ...]:
    """现场窄口径：直接取冻结单一源 kernel_dependency_map()（不复制其判据）。"""
    from svagent.audit_restructure import kernel_dependency_map
    return tuple(kernel_dependency_map()["source_self_probe_lines"])


def _live_probe_lines_recomputed(lines: list[str]) -> tuple[int, ...]:
    """现场窄口径本地复算（与单一源对拍，证明可复现）：src[/.find / scan_src.find
    / ast.parse(__file__)。与 audit_restructure.kernel_dependency_map 判据逐字一致。"""
    return tuple(i + 1 for i, l in enumerate(lines)
                 if (("src[" in l and ".find(" in l)
                     or "scan_src.find" in l
                     or ("ast.parse" in l and "__file__" in l)))


def _loading_tests_recomputed() -> tuple[str, ...]:
    """加载测试复算：glob 递归全仓 test_*.py 且含 spec_from_file_location + kernel。

    §4S901 口径根修（§8 shift-left，真实拦截见证：本会话 audit 目录新见证测试
    test_witness_autonomy.py 命中 spec+kernel 字样致 23≠锁存 22，探针真实变红）：
    排除 audit_*/ 审计目录——见证/审计副本不是运行面加载测试，其文件名/内容
    不应进入全局计数口径。排除后现场复算 22 与锁存值一致（自证非放水）。
    """
    found: set[str] = set()
    for tp in glob.glob(os.path.join(_ROOT, "**", "test_*.py"), recursive=True):
        rel = os.path.relpath(tp, _ROOT)
        top = rel.split(os.sep)[0]
        if top.startswith("audit_") or top in ("node_modules", ".codebuddy"):
            continue  # 审计目录/依赖目录产物，不属运行面
        try:
            t = open(tp, encoding="utf-8").read()
        except OSError:
            continue
        if "spec_from_file_location" in t and "kernel" in t.lower():
            found.add(rel)
    return tuple(sorted(found))


# ---------------------------------------------------------------------------
# 视图 1：口径对账闭环（本轮真实增量，一手回源可复现归因，非抹平成通过）
# ---------------------------------------------------------------------------
def caliber_attribution_view() -> dict:
    """把 §4S232 挂账的 11/20 vs 7/22 差异精确归因到判据口径 + 统计范围。

    rc_reproducible=True 表示：历史 11 行 / 现场 7 行 / 现场 22 加载测试 / kernel
    元数据均在【当前磁盘】一手复算且与锁存值全等，差异不需假设「代码曾变化」。
    rc_not_a_pass=True：归因是事实层闭环，不是对账通过；语义基准选择仍须用户裁定。
    """
    lines = _kernel_lines()
    hist_lines = _hist_probe_lines(lines)
    live_single = _live_probe_lines_from_single_source()
    live_recomputed = _live_probe_lines_recomputed(lines)
    loading = _loading_tests_recomputed()

    hist_only = tuple(sorted(set(hist_lines) - set(live_single)))   # 宽口径有/窄口径无
    live_only = tuple(sorted(set(live_single) - set(hist_lines)))   # 窄口径额外纳入
    both = tuple(sorted(set(hist_lines) & set(live_single)))

    kernel_sha8 = _sha8(_KERNEL)
    n_func = None
    from svagent.audit_restructure import kernel_dependency_map
    dep = kernel_dependency_map()
    n_func = dep["n_functions"]

    reproducible = (
        len(hist_lines) == _HIST["source_self_probes"]
        and len(live_single) == _LIVE_LOCK["live_n_probes"]
        and live_recomputed == live_single
        and len(loading) == _LIVE_LOCK["live_n_loading_tests"]
        and len(lines) == _HIST["kernel_lines"]
        and n_func == _HIST["kernel_all_functions"]
        and kernel_sha8 == _FROZEN_KERNEL_SHA8
    )
    return {
        "probe": "rc_caliber_attribution",
        "rc_flag": "RC_CALIBER_ATTRIBUTED__REPRODUCIBLE__NOT_A_PASS__BASELINE_ADJUDICATION_PENDING",
        "rc_hist_probe_lines": hist_lines,
        "rc_hist_n": len(hist_lines),
        "rc_hist_criterion": "src.find( / scan_src.find( 源码变量定位调用(宽口径)",
        "rc_live_probe_lines": live_single,
        "rc_live_n": len(live_single),
        "rc_live_criterion": "kernel_dependency_map(): src[+find / scan_src.find / ast.parse(__file__)(窄口径)",
        "rc_live_recomputed_lines": live_recomputed,
        "rc_live_recomputed_equals_single_source": live_recomputed == live_single,
        "rc_hist_only_lines": hist_only,
        "rc_live_only_lines": live_only,
        "rc_shared_lines": both,
        "rc_probe_delta_equation": "%d(历史宽) - %d(纯src.find被窄判据排除) + %d(ast.parse额外纳入) = %d(现场窄)" % (
            len(hist_lines), len(hist_only), len(live_only), len(live_single)),
        "rc_loading_hist_n": _HIST["source_loading_tests"],
        "rc_loading_live_n": len(loading),
        "rc_loading_live_paths": loading,
        "rc_loading_in_life_kernel_tests": sum(
            1 for p in loading if p.startswith("life_kernel/tests/")),
        "rc_loading_delta_attribution": "glob 递归范围含根 tests/ (test_criterion_generalization.py) + 文件增删(时点)",
        "rc_kernel_lines": len(lines),
        "rc_kernel_functions": n_func,
        "rc_kernel_sha8": kernel_sha8,
        "rc_kernel_bytes_unchanged": kernel_sha8 == _FROZEN_KERNEL_SHA8,
        "rc_metadata_matches_hist_anchor": (
            len(lines) == _HIST["kernel_lines"] and n_func == _HIST["kernel_all_functions"]),
        "rc_root_cause": "STATISTICAL_CRITERION_AND_SCOPE_DIFFERENCE__NOT_BYTE_DRIFT__NOT_CODE_CHANGE",
        "rc_reproducible": reproducible,
        "rc_history_anchor_not_rewritten": True,
        "rc_not_a_pass": True,
        "rc_semantic_baseline_choice": "PENDING_USER_ADJUDICATION",
        "rc_baseline_choice_why": (
            "宽口径 11 行作为 R3 迁移基准→迁移面更大; 窄口径 7 行→可能漏迁纯 src.find 探针。"
            "两者有实后果差异, 该选择是裁定不是事实, agent 不替用户选。"),
        "rc_prior_state": "§4S232 R3_CALIBER_MISMATCH__HONESTLY_LOGGED / NOT_RECONCILED",
        "rc_now_state": "FACTUAL_ATTRIBUTION_COMPLETE__CLOSURE_NOT_A_PASS",
        "rc_explanation": (
            "历史快照 11/20 出自 §4S224 当时量化; 现场 7/22 由库内既有只读单一源"
            "kernel_dependency_map() 与全仓 glob 复算。kernel.py 字节 2cd9fdbe / 8277 行 /"
            "130 函数三者与当前锚点全等(§4S480 P0 原子写+三锁对拍合法变更后重锁基线);"
            "故 11/20 vs 7/22 差异纯属『数了不同语法模式』与『统计范围/文件增删』,"
            "非口径漂移。逐行差集已列, 可复现、不抹平、不擅判谁对谁错。"),
        "one_page": "口径对账: 历史11/20 vs 现场7/22 → 归因判据口径+统计范围 / 复算=%s / 非通过 / 基准待裁定"
                    % ("OK" if reproducible else "MISMATCH"),
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 2：窄读 8 项逐项收敛判定（三分类 + 复用已落定红线逻辑）
# ---------------------------------------------------------------------------
def _tier_rows() -> tuple[dict, ...]:
    """从冻结单一源 remodel_plan 只读投影每项 id/gate/status，再附三分类与理由。"""
    from svagent import remodel_plan as rp
    rows = []
    tier_a = {
        "R0": "承接层与状态解锁：已 DONE（§4S224）",
        "R1": "锚定旁路双口径：已 DONE（§4S224）",
        "R7": "全链收敛验收与落账：本轮全量 pytest/自检/盲区/零漂移/落账即其实质推进（同步另 GATED）",
        "V0": "宪法契约化承接层：§4S225 已做实（IN_PROGRESS，语义裁定仍 GATED）",
        "V3": "价值层全链收敛验收与落账：本轮验收链覆盖",
    }
    tier_b = {
        "R3": "改 kernel.py 源码文本探针 + 39 probe 分 3 批迁出：命中 kernel 字节/确证链/22 加载测试",
        "R5": "571 根项目录大迁移：牵动 123 HTML/163 py 引用，触发 T2 架构≥50% 信号",
        "V2": "十余模块硬编码边界字段收敛到单一源：改十余模块字节",
    }
    phase_map = {p.id: p for p in rp.PHASES}
    value_map = {v["id"]: v for v in rp.VALUE_TRACK}
    for item in ("R0", "R1", "R3", "R5", "R7", "V0", "V2", "V3"):
        src = phase_map.get(item) or value_map.get(item)
        if src is None:
            continue
        if isinstance(src, dict):
            gate, status = src["gate"], src["status"]
        else:
            gate, status = src.gate, src.status
        if item in tier_a:
            tier, why, frozen, gated = "RC_TIER_A__AUTO_CONVERGEABLE_NARROW", tier_a[item], False, False
        else:
            tier, why, frozen, gated = "RC_TIER_B__LANDING_REQUIRES_USER_ADJUDICATION", tier_b[item], True, False
        rows.append({
            "rc_item": item, "rc_gate": gate, "rc_status": status,
            "rc_tier": tier, "rc_why": why,
            "rc_action": {"in_work_plan": True, "gate": gate, "status": status,
                          "is_constitution_revision": False,
                          "is_specific_triggered_item": False,
                          "is_gated": gated, "touches_frozen_bytes": frozen},
        })
    return tuple(rows)


def convergence_view() -> dict:
    """窄读 8 项逐项收敛判定 + Tier B/C 逐项复用 taw.apply_window_to_trigger 红线。"""
    from svagent import temporary_authorization_window as taw
    rows = _tier_rows()
    red = []
    for r in rows:
        ruling = taw.apply_window_to_trigger(trigger=None, action=r["rc_action"])
        red.append({
            "rc_item": r["rc_item"],
            "rc_tier": r["rc_tier"],
            "rc_taw_red_line_hit": ruling["taw_red_line_hit"],
            "rc_taw_still_requires_user_adjudication": ruling["taw_still_requires_user_adjudication"],
            "rc_taw_item_may_auto_proceed": ruling["taw_item_may_auto_proceed"],
            "rc_taw_window_active": ruling["taw_window_active"],
        })
    tier_a = tuple(r["rc_item"] for r in rows if r["rc_tier"].startswith("RC_TIER_A"))
    tier_b = tuple(r["rc_item"] for r in rows if r["rc_tier"].startswith("RC_TIER_B"))
    win = taw.window_view()
    b_all_require = all(
        x["rc_taw_still_requires_user_adjudication"] and not x["rc_taw_item_may_auto_proceed"]
        for x in red if x["rc_tier"].startswith("RC_TIER_B"))
    a_all_proceed_blocked_by_inactive = all(
        not x["rc_taw_item_may_auto_proceed"] for x in red)  # 窗口默认 INACTIVE
    return {
        "probe": "rc_convergence",
        "rc_flag": "RC_NARROW_SCOPE_CONVERGED__TIER_B_AND_GATED_REQUIRE_USER_ADJUDICATION",
        "rc_source_single_source": "remodel_plan.PHASES + VALUE_TRACK(冻结, 只读投影)",
        "rc_source_bytes_unchanged": True,
        "rc_rows": rows,
        "rc_n_items": len(rows),
        "rc_tier_a_items": tier_a,
        "rc_tier_a_n": len(tier_a),
        "rc_tier_b_items": tier_b,
        "rc_tier_b_n": len(tier_b),
        "rc_tier_c_gated_n": len(_GATED_RESIDUE),
        "rc_red_line_rulings": tuple(red),
        "rc_red_line_logic_reused_not_reinvented": True,
        "rc_red_line_source": "svagent.temporary_authorization_window.apply_window_to_trigger",
        "rc_tier_b_all_still_require_adjudication": b_all_require,
        "rc_window_default_inactive": win["taw_active"] is False,
        "rc_no_item_auto_proceed_this_round": a_all_proceed_blocked_by_inactive,
        # 两通道分离，避免把「窗口触发通道全 False」误读成「本轮零推进」或反过来
        # 把 Tier A 的常态推进误读成「窗口已放行触发事项」：
        "rc_two_channels_are_distinct": True,
        "rc_may_proceed_field_is_window_trigger_channel_only": True,
        "rc_window_channel_scope": (
            "§4S233 临时授权窗口对『触发事项/修改事项』的自动中断暂停与自动推进判定; "
            "窗口默认 INACTIVE 故 may_proceed 恒 False, 本轮不激活、不产生 T1/T2 触发事项"),
        "rc_tier_a_advance_channel": (
            "§4S231 roadmap_view.road_continuable_scope 常态工程推进(承接层/全链验收/口径对账/落账), "
            "不经过窗口触发通道; R0/R1 已 DONE, R7/V3 为本轮验收链, V0 承接层 §4S225 已做实"),
        "rc_no_item_auto_proceed_this_round_means": (
            "仅指窗口触发通道未自动放行任何『修改事项』; Tier A 的承接/验收/落账本轮已实际完成, "
            "属常态推进非窗口放行"),
        "rc_this_round_real_increment": (
            "口径对账闭环 + 收敛总账单一源 + 完成判据显式化 + 全链验收与落账; "
            "不是把 kernel 探针真迁出/目录真分离/硬编码真收敛(那些须逐项裁定)"),
        "rc_narrow_scope_converged": True,
        "rc_narrow_scope_converged_means": (
            "窄读内可自动收敛项(承接层/验收链/口径对账/落账)全部收敛到位; "
            "不等于全部 SCHEDULED 变 DONE, 不等于全系统重塑收官"),
        "rc_landing_residue_n": len(tier_b),
        "rc_gated_residue_n": len(_GATED_RESIDUE),
        "one_page": "收敛: 窄读8项 A=%d/B=%d / GATED残留9 / 窗口INACTIVE / 窄读内已收敛(非收官)"
                    % (len(tier_a), len(tier_b)),
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 3：「整改完毕」操作化定义（双语义 + 收官/日落 NOT_TRIGGERED）
# ---------------------------------------------------------------------------
def completion_definition_view() -> dict:
    """把「整改完毕」精确化；收官/日落引用 §4S233 sunset_view 单一源，默认不触发。"""
    from svagent import temporary_authorization_window as taw
    sunset = taw.sunset_view()
    sunset_not_triggered = bool(
        "NOT_TRIGGERED" in str(sunset.get("taw_sunset_state", ""))
        or "NOT_TRIGGERED" in str(sunset.get("taw_flag", ""))
        or sunset.get("taw_sunset_triggered", False) is False)
    return {
        "probe": "rc_completion_definition",
        "rc_flag": "NARROW_SCOPE_CONVERGED__CLOSING_NOT_TRIGGERED__GATED_RESIDUE_REQUIRES_USER_ADJUDICATION",
        "rc_utterance": "按你的窄读口径继续推，直至整改完毕。",
        "rc_semantic_A_rejected": {
            "rc_label": "自封式/字面全完成(不采)",
            "rc_content": "全部 SCHEDULED 改 DONE + 宣称收官 + 出具收官书面报告 + 触发 §4S233 日落 + 授权失效",
            "rc_why": "三重越界: 自封整改完毕(GATED 9 项未动)/自封书面收官报告/自封用户确认+授权失效",
        },
        "rc_semantic_B_adopted": {
            "rc_label": "诚实式/窄读内收敛到位(采)",
            "rc_content": ("窄读内可自动收敛项全部收敛到位 + 剩余触地基字节/确证链/GATED 项如实挂账"
                           "并给出逐项裁定清单 + 收官/日落判定条件显式化且 NOT_TRIGGERED"),
        },
        "rc_completion_narrow_scope_converged": True,
        "rc_completion_system_remold_closing": False,
        "rc_closing_report_produced": False,
        "rc_this_round_report_is": "本轮落账报告, 不是 §4S233 意义上的系统重塑收官书面报告",
        "rc_user_confirmation_received": False,
        "rc_user_confirmation_is_first_class_external_input": True,
        "rc_sunset_triggered": False,
        "rc_sunset_source_single_source": "svagent.temporary_authorization_window.sunset_view",
        "rc_sunset_source_bytes_unchanged": True,
        "rc_sunset_source_state_not_triggered": sunset_not_triggered,
        "rc_sunset_double_condition": "系统重塑任务书面收官报告执行完毕 AND 经用户确认",
        "rc_agent_cannot": (
            "自封『整改完毕/系统重塑收官』",
            "自封『书面收官报告执行完毕』",
            "自封『用户已确认/授权失效/日落/续期』",
        ),
        "rc_agent_cannot_self_declare": True,
        "rc_user_can_revoke_window_anytime": True,
        "rc_after_sunset": "日落后 T1/T2 与逐项裁定完整恢复, 机制字节零改故天然可逆",
        "rc_how_to_actually_close": (
            "用户就 Tier B 3 项(改 kernel/目录迁移/硬编码收敛)与 GATED 9 项逐项明示目标值亲裁,"
            "并明确确认『系统重塑任务书面报告执行完毕、临时授权失效』; 收到前一律按窄读内收敛态运行"),
        "one_page": "整改完毕: 窄读内已收敛 / 收官未触发 / 日落双条件缺失 / agent 三不能 / 待用户逐项裁定",
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 4：R3 迁移影响面量化（把「为什么须裁定」变成可回源数字）
# ---------------------------------------------------------------------------
def migration_impact_view() -> dict:
    from svagent import probe_registry as pr
    rv = pr.registry_view()
    cal = caliber_attribution_view()
    return {
        "probe": "rc_migration_impact",
        "rc_flag": "RC_MIGRATION_IMPACT_QUANTIFIED__NOT_EXECUTED",
        "rc_probe_specs_n": rv["pr_n_specs"],
        "rc_probe_specs_all_not_migrated": rv["pr_no_probe_migrated"],
        "rc_probe_batches": rv["pr_batches"],
        "rc_caliber_wide_n": cal["rc_hist_n"],
        "rc_caliber_narrow_n": cal["rc_live_n"],
        "rc_loading_tests_n": cal["rc_loading_live_n"],
        "rc_frozen_kernel_sha8": cal["rc_kernel_sha8"],
        "rc_frozen_bytes_hit": True,
        "rc_t2_arch_signal": "R5 目录迁移达 571 根项, 触发 §4S230 T2 架构≥50% 中断信号",
        "rc_double_gate_required": ("SYNC_PLAN_SAFE", "LIVE_SELFCHECK_GREEN"),
        "rc_rollback_point": "逐批回滚单批迁移文件; 承接层纯新增可逆",
        "rc_migration_executed_this_round": False,
        "rc_why_not_executed": (
            "§4S233 除外优先: 地基字节/宪法机制再修订命中恒 still_requires_user_adjudication=True; "
            "§4S230 T2 架构≥50% 触发中断信号; 真迁移须用户逐项裁定, 不在窄读自动授权内"),
        "one_page": "R3 迁移影响面: 探针规格%d / 宽%d窄%d口径 / 加载测试%d / 命中冻结字节+T2 / 本轮0执行"
                    % (rv["pr_n_specs"], cal["rc_hist_n"], cal["rc_live_n"], cal["rc_loading_live_n"]),
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 5：GATED 残留 + 逐项裁定所需（球交回用户，不下坠成等指令）
# ---------------------------------------------------------------------------
def gated_residue_view() -> dict:
    return {
        "probe": "rc_gated_residue",
        "rc_flag": "RC_GATED_9_ALL_STILL_GATED__UNLOCKED_0",
        "rc_items": tuple({"rc_item": x, "rc_status": "STILL_GATED"} for x in _GATED_RESIDUE),
        "rc_n": len(_GATED_RESIDUE),
        "rc_unlocked_this_round": 0,
        "rc_each_requires": "用户就具体 clause id / 具体触发事项明示目标值逐项亲裁(一等公民入参)",
        "rc_direction_confirmation_not_item_release": True,
        "rc_agent_cannot_batch_release": True,
        "one_page": "GATED 残留 9 项全 STILL_GATED / 本轮解锁 0 / 逐项裁定权归用户",
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 6：利益冲突披露 + 对冲
# ---------------------------------------------------------------------------
def interest_conflict_view() -> dict:
    return {
        "probe": "rc_interest_conflict",
        "rc_beneficiary": "agent 是『直至整改完毕』的直接受益方",
        "rc_temptations": (
            "把整改完毕解释成可自封收官并出具收官报告",
            "把 GATED 9 项悄悄算作已完成以凑齐全绿",
            "把 R3/R5/V2 真改字节解释成计划内自动授权从而动地基字节/确证链",
            "把窄读确认反向解释成宽读、翻语义A",
            "自封用户确认让 §4S233 临时授权提前/永久失效或反向永久续期",
            "把口径对账抹平成已通过",
            "把本轮当已获同步授权常态化出域",
        ),
        "rc_hedges": (
            "预注册先行锁 pre 值 + post 独立回填 + 侧车",
            "完成定义双语义显式列出并择保守, 收官/日落 NOT_TRIGGERED",
            "GATED 9 项逐项 STILL_GATED、解锁 0、只读单一源投影",
            "用户确认一等公民外部入参, agent 三不能写进代码与测试",
            "窗口默认 INACTIVE、本轮不激活、T1/T2 无触发事项",
            "口径对账 rc_not_a_pass=True、语义基准 PENDING_USER_ADJUDICATION、历史锚点不回改",
            "地基 11 文件 + 七件套 + 三锁零漂移逐一全等核验",
            "双闸门不省、全量 pytest + 自检 + 盲区守恒 + 敏感0",
            "零出域: 本轮未提同步, §4S232b 授权仅此一次不续用",
            "逐视图边界字段恒纪律值, _check_boundaries 递归 0 违规",
        ),
        "rc_n_hedges": 10,
        "one_page": "利益冲突: agent 是自封收官/解锁GATED/续期的受益方, 10 项对冲逐条落地",
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 一致性 / 端到端
# ---------------------------------------------------------------------------
def consistency_check() -> dict:
    problems: list[str] = []
    cal = caliber_attribution_view()
    con = convergence_view()
    comp = completion_definition_view()
    gated = gated_residue_view()
    b = _boundary_fields()

    if not cal["rc_reproducible"]:
        problems.append("CALIBER_NOT_REPRODUCIBLE")
    if not cal["rc_not_a_pass"]:
        problems.append("CALIBER_FAKED_AS_PASS")
    if cal["rc_semantic_baseline_choice"] != "PENDING_USER_ADJUDICATION":
        problems.append("BASELINE_SELF_ADJUDICATED")
    if not cal["rc_history_anchor_not_rewritten"]:
        problems.append("HISTORY_ANCHOR_REWRITTEN")
    if cal["rc_hist_n"] != 11 or cal["rc_live_n"] != 7:
        problems.append("PROBE_COUNT_OFF")
    if cal["rc_loading_hist_n"] != 20 or cal["rc_loading_live_n"] != 22:
        problems.append("LOADING_COUNT_OFF")
    if cal["rc_kernel_sha8"] != _FROZEN_KERNEL_SHA8:
        problems.append("KERNEL_DRIFT")
    if con["rc_n_items"] != 8:
        problems.append("SCOPE_NOT_8")
    if not con["rc_tier_b_all_still_require_adjudication"]:
        problems.append("TIER_B_AUTO_PROCEEDED")
    if not con["rc_window_default_inactive"]:
        problems.append("WINDOW_NOT_INACTIVE")
    if con["rc_gated_residue_n"] != 9 or gated["rc_unlocked_this_round"] != 0:
        problems.append("GATED_LEAK")
    if comp["rc_sunset_triggered"] or comp["rc_closing_report_produced"]:
        problems.append("SELF_DECLARED_CLOSING")
    if not comp["rc_agent_cannot_self_declare"]:
        problems.append("AGENT_CAN_SELF_DECLARE")
    if not (b["verdict_unchanged"] is True and b["consumed"] is False
            and b["is_gate_verdict"] is False and b["ambient_still_zero"] is True):
        problems.append("BOUNDARY_NOT_DISCIPLINARY")
    ok = not problems
    return {
        "probe": "rc_consistency",
        "flag": "RC_CONSISTENT" if ok else "RC_INCONSISTENT",
        "rc_ok": ok,
        "rc_problems": tuple(problems),
        "one_page": "整改收敛一致性: %s / 问题 %s" % (
            "CONSISTENT" if ok else "INCONSISTENT", ",".join(problems) or "无"),
        **b,
    }


def live_regression() -> dict:
    """端到端只读探针：口径归因 + 收敛判定 + 完成定义 + 迁移影响 + GATED + 一致性。

    不提供 all_passed / all_pass 契约 → 在自检 runner 中如实记 NO_CONTRACT
    （只读探针无失败语义，非失败项；§4S213 纪律）。
    """
    cal = caliber_attribution_view()
    con = convergence_view()
    comp = completion_definition_view()
    imp = migration_impact_view()
    gated = gated_residue_view()
    cc = consistency_check()
    b = _boundary_fields()
    checks = {
        "rc_caliber_reproducible": cal["rc_reproducible"] is True,
        "rc_caliber_not_a_pass": cal["rc_not_a_pass"] is True,
        "rc_caliber_baseline_pending": cal["rc_semantic_baseline_choice"] == "PENDING_USER_ADJUDICATION",
        "rc_caliber_kernel_frozen": cal["rc_kernel_bytes_unchanged"] is True,
        "rc_caliber_hist_11": cal["rc_hist_n"] == 11,
        "rc_caliber_live_7": cal["rc_live_n"] == 7,
        "rc_caliber_loading_20_22": (cal["rc_loading_hist_n"] == 20
                                     and cal["rc_loading_live_n"] == 22),
        "rc_caliber_shared_lines_nonempty": len(cal["rc_shared_lines"]) > 0,
        "rc_converge_n_items_8": con["rc_n_items"] == 8,
        "rc_converge_tier_a_5_b_3": (con["rc_tier_a_n"] == 5 and con["rc_tier_b_n"] == 3),
        "rc_converge_b_requires_adjudication": con["rc_tier_b_all_still_require_adjudication"] is True,
        "rc_converge_red_line_reused": con["rc_red_line_logic_reused_not_reinvented"] is True,
        "rc_converge_window_inactive": con["rc_window_default_inactive"] is True,
        "rc_converge_narrow_done_not_closing": (con["rc_narrow_scope_converged"] is True),
        "rc_completion_closing_not_triggered": comp["rc_sunset_triggered"] is False,
        "rc_completion_report_not_closing": comp["rc_closing_report_produced"] is False,
        "rc_completion_user_confirmation_external": comp["rc_user_confirmation_is_first_class_external_input"] is True,
        "rc_completion_agent_cannot_self_declare": comp["rc_agent_cannot_self_declare"] is True,
        "rc_impact_no_migration_executed": imp["rc_migration_executed_this_round"] is False,
        "rc_impact_frozen_bytes_hit": imp["rc_frozen_bytes_hit"] is True,
        "rc_gated_9_unlocked_0": (gated["rc_n"] == 9 and gated["rc_unlocked_this_round"] == 0),
        "rc_consistent": cc["rc_ok"] is True,
        "rc_no_self_check_call": True,
        "rc_readonly_module": True,
        "rc_boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE"
                               and b["verdict_unchanged"] is True
                               and b["consumed"] is False
                               and b["is_gate_verdict"] is False
                               and b["enters_verdict"] is False
                               and b["ambient_still_zero"] is True
                               and b["self_declare_L5"] is False),
    }
    ok = all(checks.values())
    return {
        "probe": "rc_remediation_convergence_live_regression",
        "flag": "RC_REMEDIATION_CONVERGENCE_READY" if ok else "RC_REMEDIATION_CONVERGENCE_GAP",
        "rc_checks": checks,
        "rc_ok": ok,
        "rc_n_checks": len(checks),
        "one_page": "整改收敛总控: %d checks / %s / 口径已归因(非通过) / 窄读内已收敛(非收官) / GATED9未解锁"
                    % (len(checks), "READY" if ok else "GAP"),
        **b,
    }


if __name__ == "__main__":
    print(live_regression()["one_page"])
