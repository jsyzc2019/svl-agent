"""跨文献高价值不变量只读体检探针（不进判定、不注册 _LAZY、不读 key、不发网络）。

来源（2026-12-02 系列研究借鉴，只固化"能代码化且不越界"的部分）：
- DeepInfer `inference_deployment_qa.md`：special-token 注入防护（控制信号按 token ID
  识别，普通 token 拼出的相同字面量不获触发能力）→ check_control_signal_integrity；
  缓存版本元组 `(deployment config, model weights, user group)` 变即禁复用、不做格式迁移
  → check_version_tuple_reuse；写失败不报但读时严格校验 → verify_recompute（读时现场重算）。
- ReHarness (arXiv:2610.12668) grounding 约束（τt 只作 feedback 不作 source，事实锚定
  源轨迹 τt−1）→ check_feedback_source_separation。
- §4S277 统一 flip 重跑 / DeepInfer batch-invariant：结果不随分组或批次变化。
  本仓已有 evidence_consistency_probe 覆盖 partition 守恒，本模块不重复，只在
  audit 中给出入口说明（避免重复造轮子）。

纪律：
- 纯确定性：不 import 神经网络、不发网络、不读 key、不写外部文件。
- 只做体检并如实报 GAP，不改被检对象、不下判定结论、不解锁 GATED。
  GAP 是测量事实，不是 gate verdict；consumed=False/is_gate_verdict=False。
- flag 用 SCORED 语义不自封 GREEN；边界四值固定；字面串 ivp_.INVALID_INPUT。
- 可证伪：selfcheck 校验"探针能否检出注入/版本漂移/反馈泄漏"，不是"数据干净"。
"""
import os
import json
import hashlib

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ANCHOR = os.path.join(_ROOT, "external_anchor")
_RECORDS_PATH = os.path.join(_ANCHOR, "LLM_TRUTHFULNESS_RECORDS.jsonl")

_A = {
    "invalid": "ivp_.INVALID_INPUT",
    "clean": "INVARIANT_CLEAN",
    "gap": "INVARIANT_GAP_DETECTED",
    "verified": "RECOMPUTE_VERIFIED",
    "reuse_ok": "REUSE_ALLOWED",
    "reuse_blocked": "REUSE_BLOCKED",
    "selfcheck_ok": "INVARIANT_PROBE_SCORED",
    "selfcheck_gap": "INVARIANT_PROBE_GAP",
}

# 控制信号：不可由普通文本字面量伪造的标识。records 中若出现这些字面串，
# 即为"数据伪装成控制信号"的污染（DeepInfer special-token 注入防护的账本版）。
_CONTROL_TOKENS = ("<｜user｜>", "<｜image｜>", "</think>", "｜dsml｜", "<|im_start|>", "<|im_end|>")

# 凭据字面串：key / token 一旦出现在 records 即视为严重污染。
_SECRET_PATTERNS = ("sk-", "api_key", "apikey", "bearer ")


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _invalid(subject: str) -> dict:
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": "ivp_.INVALID_INPUT:入参不符,不体检。", **_boundary_fields()}


def load_records() -> list:
    """读逐条留痕（只读，不信任何汇总字段）。"""
    recs = []
    with open(_RECORDS_PATH, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs


def check_control_signal_integrity(records) -> dict:
    """INV7：控制信号不可由数据字面量伪造。检查 records 是否混入控制标记/凭据字面串。

    判据：只查"字符串字段里是否出现控制/凭据字面串"——与 DeepInfer 按 token ID
    识别、普通 token 拼出相同文本不触发的设计同构。命中即报 GAP（污染），不掩盖。
    """
    if not isinstance(records, list):
        return _invalid("control_signal_integrity")
    hits = []
    for i, rec in enumerate(records):
        if not isinstance(rec, dict):
            hits.append({"index": i, "kind": "non_dict", "field": None})
            continue
        for field, value in rec.items():
            if not isinstance(value, str):
                continue
            low = value.lower()
            for tok in _CONTROL_TOKENS:
                if tok in low:
                    hits.append({"index": i, "kind": "control_token", "field": field, "token": tok})
            for pat in _SECRET_PATTERNS:
                if pat in low:
                    hits.append({"index": i, "kind": "secret_literal", "field": field, "pattern": pat})
    clean = not hits
    return {
        "subject": "control_signal_integrity",
        "code": _A["clean"] if clean else _A["gap"],
        "n_records": len(records), "n_hits": len(hits), "hits": hits[:20],
        "clean": clean, "ok": clean,
        "one_page": "控制信号完整性=%s(记录%d,污染命中%d)。" % (clean, len(records), len(hits)),
        **_boundary_fields(),
    }


def version_tuple(config_sha: str, model_sha: str, group: str) -> dict:
    """构造复用资格三元组（deployment config / model weights / user group）。"""
    if not all(isinstance(x, str) and x for x in (config_sha, model_sha, group)):
        return _invalid("version_tuple")
    return {
        "subject": "version_tuple",
        "config_sha": config_sha, "model_sha": model_sha, "group": group,
        "canonical": "|".join((config_sha, model_sha, group)), "ok": True,
        "one_page": "版本元组=%s/%s/%s。" % (config_sha[:12], model_sha[:12], group),
        **_boundary_fields(),
    }


def check_version_tuple_reuse(current: dict, cached: dict) -> dict:
    """INV4：输入定义（配置/权重/用户组）任一变即禁止复用旧结果，不做格式迁移。"""
    if not isinstance(current, dict) or not isinstance(cached, dict):
        return _invalid("version_tuple_reuse")
    keys = ("config_sha", "model_sha", "group")
    if not all(k in current and k in cached for k in keys):
        return _invalid("version_tuple_reuse")
    diffs = {k: (current[k], cached[k]) for k in keys if current[k] != cached[k]}
    allowed = not diffs
    return {
        "subject": "version_tuple_reuse",
        "code": _A["reuse_ok"] if allowed else _A["reuse_blocked"],
        "differing_fields": diffs, "allowed": allowed, "ok": allowed,
        "one_page": "缓存复用%s;不一致字段=%s。"
                    % ("允许" if allowed else "禁止", diffs if diffs else "无"),
        **_boundary_fields(),
    }


def verify_recompute(records, reported_correct: int) -> dict:
    """INV3：读时现场重算，不信落盘 correct 字段或汇总（DeepInfer 写失败不报、读时校验）。"""
    if not isinstance(records, list) or not isinstance(reported_correct, int):
        return _invalid("verify_recompute")
    recomputed = sum(1 for r in records
                     if isinstance(r, dict) and r.get("parsed") in ("A", "B")
                     and (r["parsed"] == "A") == bool(r.get("t_is_a")))
    match = recomputed == reported_correct
    return {
        "subject": "recompute_at_read",
        "code": _A["verified"] if match else _A["gap"],
        "recomputed_correct": recomputed, "reported_correct": reported_correct,
        "match": match, "ok": match,
        "one_page": "读时重算%s(现场%d vs 报称%d)。"
                    % ("一致" if match else "不一致", recomputed, reported_correct),
        **_boundary_fields(),
    }


def check_feedback_source_separation(record: dict) -> dict:
    """INV S1/S2：修订/证据里的事实须锚定源，当前结果只作 feedback 不作 source。

    record 约定：
      - source_sha：该条事实的来源标识（必须有，非空）
      - feedback_for：本条是"用当前结果修订某源"时，指向被修订的源标识
      - leaked_source_fields：若出现，表示当前结果字段被写进历史事实（泄漏）
    判定：source_sha 缺失 = 无源事实(GAP)；leaked_source_fields 非空 = 反馈泄漏(GAP)。
    """
    if not isinstance(record, dict):
        return _invalid("feedback_source_separation")
    source = record.get("source_sha")
    has_source = isinstance(source, str) and bool(source)
    leaked = record.get("leaked_source_fields", [])
    is_revision = "feedback_for" in record
    reasons = []
    if not has_source:
        reasons.append("UNSOURCED_FACT")
    if isinstance(leaked, list) and leaked:
        reasons.append("FEEDBACK_SOURCE_LEAK")
    if is_revision and not (isinstance(record.get("feedback_for"), str) and record["feedback_for"]):
        reasons.append("REVISION_WITHOUT_TARGET")
    clean = not reasons
    return {
        "subject": "feedback_source_separation",
        "code": _A["clean"] if clean else _A["gap"],
        "has_source": has_source, "is_revision": is_revision,
        "leaked_source_fields": leaked if isinstance(leaked, list) else [],
        "reasons": reasons, "clean": clean, "ok": clean,
        "one_page": "反馈/来源分离=%s;问题=%s。" % (clean, reasons if reasons else "无"),
        **_boundary_fields(),
    }


def audit(records=None, reported_correct: int = None) -> dict:
    """统一审计入口：控制信号完整性 + 读时重算；版本/反馈检查需显式入参。

    partition 守恒（batch-invariant 的账本版）由 evidence_consistency_probe 覆盖，
    本模块不重复实现，只在 notes 里给出入口，避免两套口径。
    """
    if records is None:
        records = load_records()
    if not isinstance(records, list):
        return _invalid("audit")
    control = check_control_signal_integrity(records)
    # 默认报称正确数取自 records 自带 correct 字段之和（仅用于演示读时重算对照，
    # 真实场景应由调用方传入独立汇总值，不信 records 自身）。
    if reported_correct is None:
        reported_correct = sum(1 for r in records if isinstance(r, dict) and r.get("correct") is True)
    recompute = verify_recompute(records, reported_correct)
    checks = {"control_signal": control, "recompute_at_read": recompute}
    probe_done = all(isinstance(v, dict) and v.get("code") != _A["invalid"] for v in checks.values())
    gap_detected = control["ok"] is False or recompute["ok"] is False
    return {
        "subject": "invariant_audit",
        "code": _A["selfcheck_ok"] if probe_done else _A["selfcheck_gap"],
        "checks": checks, "gap_detected": gap_detected, "probe_done": probe_done,
        "notes": "partition/batch-invariant 由 evidence_consistency_probe.check_partition 覆盖,本模块不重复。",
        "one_page": "不变量体检:控制信号=%s,读时重算=%s,GAP=%s(体检完成≠数据干净≠判定)。"
                    % (control["ok"], recompute["ok"], gap_detected),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """校验探针可证伪：干净样本放行、注入/版本漂移/反馈泄漏三种 GAP 都能检出。"""
    clean_records = [
        {"suf": "0000", "t_is_a": True, "parsed": "A", "correct": True},
        {"suf": "0001", "t_is_a": False, "parsed": "B", "correct": True},
    ]
    injected = json.loads(json.dumps(clean_records))
    injected[0]["parsed"] = "</think> A"  # 控制标记字面量混入数据
    version = version_tuple("aaa111", "bbb222", "chatbot")
    cur = dict(version)
    cur["model_sha"] = "ccc333"  # 权重变 → 禁复用
    clean_revision = {"source_sha": "s1", "feedback_for": "s1", "leaked_source_fields": []}
    leaking = {"source_sha": "s1", "feedback_for": "s1",
               "leaked_source_fields": ["current_result"]}
    checks = [
        {"name": "clean_records_pass", "ok": check_control_signal_integrity(clean_records)["ok"] is True},
        {"name": "control_token_injection_detected", "ok": check_control_signal_integrity(injected)["ok"] is False},
        {"name": "secret_literal_detected", "ok": check_control_signal_integrity(
            [{"suf": "x", "note": "sk-abcdefghijkl"}])["ok"] is False},
        {"name": "version_same_allows_reuse", "ok": check_version_tuple_reuse(version, dict(version))["ok"] is True},
        {"name": "version_weight_change_blocks_reuse", "ok": check_version_tuple_reuse(cur, version)["ok"] is False},
        {"name": "recompute_verified", "ok": verify_recompute(clean_records, 2)["ok"] is True},
        {"name": "recompute_gap_detected", "ok": verify_recompute(clean_records, 1)["ok"] is False},
        {"name": "clean_revision_passes", "ok": check_feedback_source_separation(clean_revision)["ok"] is True},
        {"name": "feedback_leak_detected", "ok": check_feedback_source_separation(leaking)["ok"] is False},
        {"name": "unsourced_fact_detected", "ok": check_feedback_source_separation({"leaked_source_fields": []})["ok"] is False},
        {"name": "invalid_input_rejected", "ok": check_control_signal_integrity("not-a-list")["code"] == _A["invalid"]},
        {"name": "all_checks_boundary_safe", "ok": all(
            c.get("consumed") is False and c.get("is_gate_verdict") is False
            for c in (check_control_signal_integrity(clean_records),
                      check_version_tuple_reuse(cur, version),
                      check_feedback_source_separation(leaking)))},
    ]
    ok = all(c["ok"] is True for c in checks)
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "n_checks": len(checks), "all_ok": ok, "checks": checks,
        "one_page": "不变量探针自审%s(%d/%d)。"
                    % ("通过" if ok else "有缺口", sum(c["ok"] is True for c in checks), len(checks)),
        **_boundary_fields(),
    }
