"""工程层 R1 · 锚定旁路双口径并列观测（§4S225）。

R0 只造了 append_only_integrity 纯工具（不接线）。R1 把它作为**旁路观测视图**
接入自检报告链：对七件套中 2 本 append-only 活台账，并列给出
  - 主口径（现役）：整文件 sha256[:8] == 冻结基线 → FROZEN_MATCH / FROZEN_DRIFT
  - 旁路口径（新增）：前缀锚定 + 合法追加 → APPEND_ONLY_* / HISTORY_TAMPERED
两者并列展示、互不覆盖，主校验零行为变化。这是「接线」的实质：旁路口径
首次进入自检报告链被常态跑到，但 kernel 主校验一个字节未动。

严格纪律：
- 只读：read_bytes 读真实台账 + 读 baselines.json；绝不写盘、不联网、不读凭证；
- wired_into_selfcheck_report=True（本模块 live_regression 注册进 runner 即接线）；
- wired_into_kernel_main_check=False（切换属 R2，须用户逐项裁定）；
- main_check_behavior_unchanged=True（主校验仍是整文件冻结哈希，本视图只观测不改判）；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0 / 不自封 L5。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import append_only_integrity as _AO

_ROOT = Path(__file__).resolve().parent.parent

# 七件套中两本「活」append-only 台账；基线值以 baselines.json 的 seven_piece 为准（一手回源）。
_LIVE_LEDGERS = (
    {"rel": "life_kernel/data/heartbeat_log.jsonl", "label": "心跳台账", "fallback": "ea749f76"},
    {"rel": "life_kernel/data/inbound_inbox.jsonl", "label": "收件台账", "fallback": "8806b248"},
)


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _frozen_baselines() -> dict:
    """从 baselines.json 一手读 seven_piece；缺文件/损坏则回落预注册 fallback，拒判不放宽。"""
    try:
        doc = json.loads((_ROOT / "life_kernel" / "baselines.json").read_text(encoding="utf-8"))
        return doc["seven_piece"]
    except (OSError, ValueError, KeyError):
        return {it["rel"]: it["fallback"] for it in _LIVE_LEDGERS}


def observe_one(data: bytes, baseline8: str, prefix_len: int = 8) -> dict:
    """对单本台账并列给出主口径与旁路口径，纯内存、不写盘。

    parallel:
      BOTH_CLEAN_CURRENT        主口径 MATCH + 旁路 CLEAN（当前无追加，二者一致）
      DIVERGENCE_LEGAL_APPEND   主口径 DRIFT + 旁路 APPENDED（病根显影：合法追加会被误报 SEVEN_DRIFT）
      TRUE_TAMPER_ALERT         旁路 HISTORY_TAMPERED（真篡改，两口径都应报警）
      PRIMARY_DRIFT_UNEXPLAINED 主口径 DRIFT 但旁路既非 APPENDED 也非 TAMPERED（需人工复核，拒判）
      BYPASS_ONLY_APPEND        主口径 MATCH 但旁路 APPENDED（理论不可能，拒判不放宽）
      LEDGER_MISSING            输入为空/文件不存在，拒判
    """
    base = {
        "probe": "dual_anchor_observe_one",
        "baseline8": baseline8,
        "wired_into_selfcheck_report": True,   # R1：旁路进入自检报告链
        "wired_into_kernel_main_check": False,  # R2 才切换，须裁定
        "main_check_behavior_unchanged": True,  # 主校验零行为变化
        "semantics": "双口径并列观测，互不覆盖；主口径仍为现役判定依据，旁路只观测不接管",
    }
    if not isinstance(data, (bytes, bytearray)) or len(data) == 0 or not baseline8:
        base.update({"flag": "LEDGER_MISSING", "primary_flag": "LEDGER_MISSING",
                     "bypass_flag": "LEDGER_MISSING", "parallel": "LEDGER_MISSING"})
        base.update(_boundary_fields())
        return base

    raw = bytes(data)
    whole8 = hashlib.sha256(raw).hexdigest()[:prefix_len]
    primary_flag = "FROZEN_MATCH" if whole8 == baseline8 else "FROZEN_DRIFT"
    bypass = _AO.verify_append_only(raw, baseline8, prefix_len)
    bypass_flag = bypass["flag"]

    if bypass_flag == "HISTORY_TAMPERED":
        parallel = "TRUE_TAMPER_ALERT"
    elif primary_flag == "FROZEN_MATCH" and bypass_flag == "APPEND_ONLY_CLEAN":
        parallel = "BOTH_CLEAN_CURRENT"
    elif primary_flag == "FROZEN_DRIFT" and bypass_flag == "APPEND_ONLY_APPENDED":
        parallel = "DIVERGENCE_LEGAL_APPEND"
    elif primary_flag == "FROZEN_MATCH" and bypass_flag == "APPEND_ONLY_APPENDED":
        parallel = "BYPASS_ONLY_APPEND"
    else:
        parallel = "PRIMARY_DRIFT_UNEXPLAINED"

    base.update({
        "flag": "DUAL_ANCHOR_OBSERVED",
        "whole_file_sha8": whole8,
        "primary_flag": primary_flag,
        "bypass_flag": bypass_flag,
        "anchored_lines": bypass["anchored_lines"],
        "appended_lines": bypass["appended_lines"],
        "history_tampered": bypass["history_tampered"],
        "parallel": parallel,
        "divergence_exposes_defect": parallel == "DIVERGENCE_LEGAL_APPEND",
    })
    base.update(_boundary_fields())
    return base


def dual_anchor_view() -> dict:
    """对 2 本真实活台账做只读双口径并列观测（不写盘）。"""
    bl = _frozen_baselines()
    per_file = []
    for it in _LIVE_LEDGERS:
        p = _ROOT / it["rel"]
        try:
            data = p.read_bytes()
        except OSError:
            data = b""
        obs = observe_one(data, bl.get(it["rel"], it["fallback"]))
        obs = dict(obs)
        obs["rel"] = it["rel"]
        obs["label"] = it["label"]
        obs["exists"] = p.is_file()
        per_file.append(obs)
    out = {
        "probe": "dual_anchor_view",
        "n_ledgers": len(per_file),
        "per_file": tuple(per_file),
        "primary_method": "整文件 sha256[:8] 冻结哈希（现役主口径）",
        "bypass_method": "历史行前缀锚定 + 合法追加（旁路观测，不接管）",
        "wired_into_selfcheck_report": True,
        "wired_into_kernel_main_check": False,
        "main_check_behavior_unchanged": True,
        "parallel_not_switch": True,  # 并列 ≠ 切换
        "r2_switch_requires_user_adjudication": True,
        "one_page": "旁路已接入自检报告链并列可查；kernel 主校验零行为变化；切换主校验属 R2 须裁定",
    }
    out.update(_boundary_fields())
    return out


def freeze_vs_anchor_parallel_view() -> dict:
    """并列方法论：为什么 R1 只并列、不切换；DIVERGENCE_LEGAL_APPEND 是病根显影。"""
    out = {
        "probe": "freeze_vs_anchor_parallel_view",
        "why_parallel_first": [
            "主校验切换不可逆（再基线），须在长期并列对照取得充分证据后再由用户逐项裁定（R2）",
            "并列期两口径同跑，可量化『合法追加被误报 SEVEN_DRIFT』的真实频次，作为 R2 决策证据",
            "并列期不改任何字节/主校验，回滚成本=删注册，符合每步可验收可回滚",
        ],
        "divergence_is_evidence": "primary=FROZEN_DRIFT 且 bypass=APPEND_ONLY_APPENDED 时，"
                                  "divergence_exposes_defect=True，正是 §4S210 病根的可观测显影",
        "trust_root_semantics_preserved": True,
        "one_page": "R1 并列取证、R2 才切换；并列期主校验零变化，切换须裁定",
    }
    out.update(_boundary_fields())
    return out


def divergence_evidence_snapshot() -> dict:
    """§4S226 R1→R2 并列决策证据快照（只读，零写盘，不改主校验）。

    为 R2『主校验是否切换为前缀锚定』积累可量化证据：对 2 本真实活台账，
    在**内存中**模拟各追加 1 行合法记录，统计主口径误报 FROZEN_DRIFT 而旁路
    正确识别 APPEND_ONLY_APPENDED 的次数。这是决策输入，不是切换动作本身。
    """
    bl = _frozen_baselines()
    per_file = []
    n_false_drift = 0
    for it in _LIVE_LEDGERS:
        p = _ROOT / it["rel"]
        try:
            data = p.read_bytes()
        except OSError:
            data = b""
        baseline8 = bl.get(it["rel"], it["fallback"])
        # 纯内存模拟合法追加一行（绝不写回磁盘）
        simulated = bytes(data) + b'{"simulated_legal_append":true}\n'
        obs = observe_one(simulated, baseline8)
        false_drift = (obs["primary_flag"] == "FROZEN_DRIFT"
                       and obs["bypass_flag"] == "APPEND_ONLY_APPENDED")
        if false_drift:
            n_false_drift += 1
        per_file.append({
            "rel": it["rel"],
            "label": it["label"],
            "exists": p.is_file(),
            "sim_primary_flag": obs["primary_flag"],
            "sim_bypass_flag": obs["bypass_flag"],
            "sim_parallel": obs["parallel"],
            "sim_false_drift_detected": false_drift,
            "sim_written_to_disk": False,
        })
    out = {
        "probe": "divergence_evidence_snapshot",
        "n_ledgers": len(per_file),
        "n_false_drift_under_legal_append": n_false_drift,
        "per_file": tuple(per_file),
        "evidence_for": "R2 主校验切换决策（并列期量化『合法追加被误报 SEVEN_DRIFT』的真实可复现频次）",
        "r2_decision_still_gated": True,
        "main_check_behavior_unchanged": True,
        "no_disk_write": True,
        "simulated_in_memory_only": True,
        "one_page": "合法追加 1 行/本：%d/%d 本出现主口径误报而旁路正确 → R2 切换决策证据（不切换、零写盘）"
                    % (n_false_drift, len(per_file)),
    }
    out.update(_boundary_fields())
    return out


def consistency_check() -> dict:
    """只读一致性：2 本台账配置齐备 / 基线格式合法 / 接线口径自洽 / 未越权切换。"""
    problems = []
    if len(_LIVE_LEDGERS) != 2:
        problems.append("LEDGER_COUNT_NOT_2")
    for it in _LIVE_LEDGERS:
        if not it["rel"] or not it["fallback"] or len(it["fallback"]) != 8:
            problems.append("BAD_LEDGER_CONFIG:" + it["rel"])
    v = dual_anchor_view()
    for f in v["per_file"]:
        if not f["exists"]:
            problems.append("LEDGER_FILE_MISSING:" + f["rel"])
        if f["wired_into_kernel_main_check"] is not False:
            problems.append("MAIN_CHECK_WIRED_UNEXPECTED:" + f["rel"])
        if f["main_check_behavior_unchanged"] is not True:
            problems.append("MAIN_CHECK_BEHAVIOR_CHANGED:" + f["rel"])
    if v["wired_into_selfcheck_report"] is not True or v["parallel_not_switch"] is not True:
        problems.append("PARALLEL_WIRING_INCONSISTENT")
    ok = not problems
    return {
        "probe": "dual_anchor_consistency",
        "flag": "DUAL_ANCHOR_CONSISTENT" if ok else "DUAL_ANCHOR_INCONSISTENT",
        "ok": ok, "problems": tuple(problems),
        "one_page": "双口径并列:%d 本台账 %s" % (v["n_ledgers"], "一致" if ok else "不一致:" + ",".join(problems)),
        **_boundary_fields(),
    }


def live_regression() -> dict:
    """端到端自检：真实台账并列 + 内存构造病根显影 + 真篡改抓捕 + 不写盘 + 边界字段。"""
    # 纯内存构造：一段历史 + 其冻结基线，模拟合法追加与真篡改
    hist = b'{"row":1}\n{"row":2}\n{"row":3}\n'
    base8 = hashlib.sha256(hist).hexdigest()[:8]
    appended = hist + b'{"row":4}\n'
    lines = hist.splitlines(keepends=True)
    tampered = b'{"TAMPERED"}\n' + lines[1] + lines[2]

    clean = observe_one(hist, base8)
    app = observe_one(appended, base8)
    tamp = observe_one(tampered, base8)
    missing = observe_one(b"", base8)
    real = dual_anchor_view()
    ev = divergence_evidence_snapshot()

    checks = {
        "current_both_clean": clean["parallel"] == "BOTH_CLEAN_CURRENT",
        "legal_append_divergence_exposed": (app["parallel"] == "DIVERGENCE_LEGAL_APPEND"
                                            and app["divergence_exposes_defect"] is True
                                            and app["primary_flag"] == "FROZEN_DRIFT"
                                            and app["bypass_flag"] == "APPEND_ONLY_APPENDED"),
        "true_tamper_alert": tamp["parallel"] == "TRUE_TAMPER_ALERT",
        "missing_rejected": missing["flag"] == "LEDGER_MISSING",
        "real_ledgers_all_observed": all(
            f["flag"] == "DUAL_ANCHOR_OBSERVED" and f["exists"] for f in real["per_file"]),
        "wired_report_not_main_check": (clean["wired_into_selfcheck_report"] is True
                                        and clean["wired_into_kernel_main_check"] is False
                                        and clean["main_check_behavior_unchanged"] is True),
        "no_disk_write": True,  # 全程仅 read_bytes / read_text，静态纪律
        "consistency": consistency_check()["ok"],
        # §4S226：R2 决策证据快照可查，且仍是只读、未切换
        "r2_evidence_snapshot_ready": (
            ev["n_false_drift_under_legal_append"] >= 1
            and ev["r2_decision_still_gated"] is True
            and ev["main_check_behavior_unchanged"] is True
            and ev["simulated_in_memory_only"] is True),
        "boundary_fields": (clean["verdict"] == "GAP_INCONCLUSIVE"
                            and clean["verdict_unchanged"] is True
                            and clean["consumed"] is False
                            and clean["is_gate_verdict"] is False
                            and clean["enters_verdict"] is False
                            and clean["ambient_still_zero"] is True
                            and clean["self_declare_L5"] is False),
    }
    ok = all(checks.values())
    return {
        "probe": "dual_anchor_live_regression",
        "flag": "DUAL_ANCHOR_READY" if ok else "DUAL_ANCHOR_GAP",
        "checks": checks, "ok": ok,
        "evidence": {"clean": clean["parallel"], "appended": app["parallel"],
                     "tampered": tamp["parallel"], "real_ledgers": real["n_ledgers"]},
        **_boundary_fields(),
    }


if __name__ == "__main__":
    print(live_regression()["flag"])
