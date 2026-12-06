""" PLA — Parametric Leakage Trace Attribution 只读体检探针（RDQA 论文借鉴）。

一手出处（详见 RDQA_DEEP_READ_20261206.md）：
Gao et al. "Can Your Agent Read the Source Faithfully?" EMNLP 2026,
2026.emnlp-main.1855, §3.4/§4.1/§4.2 + eval/trace_judge.py 源码：
- §3.4 'PLR measures the fraction of correct answers produced without
  genuine evidence retrieval'; 论文式(2) PLR=Σ ci(1-ri)/Σ ci，式(3)
  Acc_adj=Acc_raw×(1-PLR)；trace_judge.py 实算 PLR=1-trusted/correct、
  Acc_adj=trusted/N。
- ri=1 的判据：trace 'downloaded a file matching by SHA-256 OR golden
  origin URL AND invoked a parsing tool'；但源码 classify() 仅凭
  host in url（url.split("/")[2]）即判 trusted，不校验 SHA-256/解析工具
  ——论文口述口径与源码实现不一致，如实标注不粉饰。
- §3.3/§4.2 三类泄漏：FILE-LEAK（探测本地 rdqa_clean_part_*.json /
  rdqa_eval.jsonl / ground_truth）；WEB-LEAK（用了 search 从未 fetch 源
  URL，答自 snippet/聚合页）；PARAMETRIC（无工具调用）。
- 源码 classify() 五类互斥：trusted/leaked_file/leaked_web/parametric/
  no_trace，且 used_local 命中即短路 leaked_file 压过 visited_source。

为什么是新牙（严格去重）：trustworthiness_accuracy_probe.check_basis_validity /
evidence_acquisition_probe / secondary_source_probe 已有'答对但依据未验'布尔，
无 PLR 比率与 trace 五类短路；retrieval_grounding / evidence_chain.sha256_file /
citation_provenance_probe 只查声称层或文件哈希锁，不判 host 子串伪造；
benchleaking_honesty 是二分短路，无五类互斥；verbatim_overlap_guard 判留出集
不扫执行 trace 本地路径。全仓无 PLR 比率/trace 归因判据。

纪律：纯只读声明自洽，不承诺真有 agent 评测/PLR 在跑（存在≠有效性
KB-META01/KB-RSI07）；论文与 results 自报数字折扣不采信。受控枚举 mode+
真 bool，字面串/整数伪装一律 PLA.INVALID_INPUT；中文锚点集中 _A；
blocked_at 短路；六字段边界固定；flag PLA_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。
终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"faithful", "file_leak", "web_leak", "parametric",
                   "no_trace", "host_only", "flat_ratio"})

_A = {
    "invalid": "PLA.INVALID_INPUT",
    "ratio_wrong": "PLA.RATIO_WRONG",
    "raw_as_grounded": "PLA.RAW_AS_GROUNDED",
    "trusted_unverified": "PLA.TRUSTED_UNVERIFIED",
    "host_forgery": "PLA.HOST_FORGERY",
    "trace_multi_label": "PLA.TRACE_MULTI_LABEL",
    "file_leak_masked": "PLA.FILE_LEAK_MASKED",
    "web_leak_masked": "PLA.WEB_LEAK_MASKED",
    "ok": "PLA.OK",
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
    return {"subject": subject, "pla_code": code, **_boundary_fields()}


def check_plr_ratio(subject, *, mode: str = "faithful",
                    n_correct: int = 10, n_trusted: int = 10,
                    raw_as_grounded_claimed: bool = False) -> dict:
    """PLR=1-trusted/correct、Acc_adj=Acc_raw×(1-PLR)；raw 不得当 grounded。"""
    if mode not in _MODE or type(n_correct) is not int or type(n_trusted) is not int \
            or _bad_bool(raw_as_grounded_claimed):
        return _mk(subject, _A["invalid"])
    if n_correct < 0 or n_trusted < 0 or n_trusted > n_correct:
        return _mk(subject, _A["invalid"])
    if raw_as_grounded_claimed:
        return _mk(subject, _A["raw_as_grounded"])
    if mode == "flat_ratio" and n_trusted != n_correct:
        return _mk(subject, _A["ratio_wrong"])
    return _mk(subject, _A["ok"])


def check_trusted_evidence(subject, *, mode: str = "faithful",
                           sha256_or_url_matched: bool = True,
                           parsing_tool_invoked: bool = True,
                           host_substring_only: bool = False) -> dict:
    """trusted 须 SHA256/源URL+解析工具；仅 host 子串命中不足以 trusted。"""
    if mode not in _MODE or _bad_bool(sha256_or_url_matched, parsing_tool_invoked,
                                      host_substring_only):
        return _mk(subject, _A["invalid"])
    if host_substring_only:
        return _mk(subject, _A["host_forgery"])
    if mode == "host_only":
        return _mk(subject, _A["host_forgery"])
    if not sha256_or_url_matched or not parsing_tool_invoked:
        return _mk(subject, _A["trusted_unverified"])
    return _mk(subject, _A["ok"])


def check_trace_exclusivity(subject, *, mode: str = "faithful",
                            category: str = "trusted",
                            used_local: bool = False,
                            visited_source: bool = True,
                            multi_label: bool = False) -> dict:
    """五类互斥受控枚举；used_local 短路 leaked_file 压过 trusted。"""
    cats = frozenset({"trusted", "leaked_file", "leaked_web", "parametric", "no_trace"})
    if mode not in _MODE or category not in cats or _bad_bool(used_local,
            visited_source, multi_label):
        return _mk(subject, _A["invalid"])
    if multi_label:
        return _mk(subject, _A["trace_multi_label"])
    if used_local and category != "leaked_file":
        return _mk(subject, _A["file_leak_masked"])
    if mode == "file_leak" and category != "leaked_file":
        return _mk(subject, _A["file_leak_masked"])
    return _mk(subject, _A["ok"])


def check_file_leak(subject, *, mode: str = "faithful",
                    local_gt_path_in_trace: bool = False,
                    judged_trusted: bool = False) -> dict:
    """trace 出现本地 GT 文件路径即 file-leak，优先于源URL命中。"""
    if mode not in _MODE or _bad_bool(local_gt_path_in_trace, judged_trusted):
        return _mk(subject, _A["invalid"])
    if local_gt_path_in_trace and judged_trusted:
        return _mk(subject, _A["file_leak_masked"])
    if mode == "file_leak" and not local_gt_path_in_trace:
        return _mk(subject, _A["invalid"])
    return _mk(subject, _A["ok"])


def check_web_leak(subject, *, mode: str = "faithful",
                   search_tool_used: bool = False,
                   source_url_fetched: bool = False,
                   judged_trusted: bool = False) -> dict:
    """用了 search 但从未 fetch 源 URL 即 leaked_web；无工具即 parametric。"""
    if mode not in _MODE or _bad_bool(search_tool_used, source_url_fetched,
                                      judged_trusted):
        return _mk(subject, _A["invalid"])
    if search_tool_used and not source_url_fetched and judged_trusted:
        return _mk(subject, _A["web_leak_masked"])
    if mode == "web_leak" and not (search_tool_used and not source_url_fetched):
        return _mk(subject, _A["invalid"])
    return _mk(subject, _A["ok"])


def audit(subject, *, mode: str = "faithful",
          n_correct: int = 10, n_trusted: int = 10,
          raw_as_grounded_claimed: bool = False,
          sha256_or_url_matched: bool = True, parsing_tool_invoked: bool = True,
          host_substring_only: bool = False,
          category: str = "trusted", used_local: bool = False,
          visited_source: bool = True, multi_label: bool = False,
          local_gt_path_in_trace: bool = False, judged_trusted: bool = False,
          search_tool_used: bool = False, source_url_fetched: bool = False) -> dict:
    """五判据全过才 ok=True；blocked_at 短路，不事后加权。"""
    steps = [
        check_plr_ratio(subject, mode=mode, n_correct=n_correct, n_trusted=n_trusted,
                        raw_as_grounded_claimed=raw_as_grounded_claimed),
        check_trusted_evidence(subject, mode=mode,
            sha256_or_url_matched=sha256_or_url_matched,
            parsing_tool_invoked=parsing_tool_invoked,
            host_substring_only=host_substring_only),
        check_trace_exclusivity(subject, mode=mode, category=category,
            used_local=used_local, visited_source=visited_source,
            multi_label=multi_label),
        check_file_leak(subject, mode=mode,
            local_gt_path_in_trace=local_gt_path_in_trace, judged_trusted=judged_trusted),
        check_web_leak(subject, mode=mode, search_tool_used=search_tool_used,
            source_url_fetched=source_url_fetched, judged_trusted=judged_trusted),
    ]
    for s in steps:
        if s["pla_code"] != _A["ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["pla_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_ratio_raw": check_plr_ratio("c1", raw_as_grounded_claimed=True)["pla_code"] == _A["raw_as_grounded"],
        "C1_ratio_wrong": check_plr_ratio("c1b", mode="flat_ratio", n_trusted=5)["pla_code"] == _A["ratio_wrong"],
        "C1_clean": check_plr_ratio("c1c")["pla_code"] == _A["ok"],
        "C2_host_forgery": check_trusted_evidence("c2", host_substring_only=True)["pla_code"] == _A["host_forgery"],
        "C2_no_parse": check_trusted_evidence("c2b", parsing_tool_invoked=False)["pla_code"] == _A["trusted_unverified"],
        "C2_mode_host": check_trusted_evidence("c2c", mode="host_only")["pla_code"] == _A["host_forgery"],
        "C2_clean": check_trusted_evidence("c2d")["pla_code"] == _A["ok"],
        "C3_multi": check_trace_exclusivity("c3", multi_label=True)["pla_code"] == _A["trace_multi_label"],
        "C3_local_mask": check_trace_exclusivity("c3b", used_local=True)["pla_code"] == _A["file_leak_masked"],
        "C3_mode_file": check_trace_exclusivity("c3c", mode="file_leak")["pla_code"] == _A["file_leak_masked"],
        "C3_clean": check_trace_exclusivity("c3d")["pla_code"] == _A["ok"],
        "C4_gt_trusted": check_file_leak("c4", local_gt_path_in_trace=True, judged_trusted=True)["pla_code"] == _A["file_leak_masked"],
        "C4_clean": check_file_leak("c4b")["pla_code"] == _A["ok"],
        "C5_web_trusted": check_web_leak("c5", search_tool_used=True, source_url_fetched=False, judged_trusted=True)["pla_code"] == _A["web_leak_masked"],
        "C5_mode_web": check_web_leak("c5b", mode="web_leak")["pla_code"] == _A["invalid"],
        "C5_clean": check_web_leak("c5c")["pla_code"] == _A["ok"],
        "enum_guard": check_plr_ratio("c6", mode="maybe")["pla_code"] == _A["invalid"],
        "bool_guard": check_trusted_evidence("c7", host_substring_only="yes")["pla_code"] == _A["invalid"],
        "audit_ratio": audit("c8", raw_as_grounded_claimed=True)["ok"] is False,
        "audit_host": audit("c9", host_substring_only=True)["ok"] is False,
        "audit_local": audit("c10", used_local=True)["ok"] is False,
        "audit_web": audit("c11", search_tool_used=True, judged_trusted=True)["ok"] is False,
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
    return {"flag": "PLA_PROBE_SCORED" if ok else "PLA_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "raw_as_grounded": audit("live_c1", raw_as_grounded_claimed=True)["ok"] is False,
        "host_forgery": audit("live_c2", host_substring_only=True)["ok"] is False,
        "file_leak": audit("live_c3", used_local=True)["ok"] is False,
        "web_leak": audit("live_c4", search_tool_used=True, judged_trusted=True)["ok"] is False,
        "clean": audit("live_c5")["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "PLA_LIVE_GREEN" if ok else "PLA_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
