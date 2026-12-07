""" PDG — Probe Discovery Gate 只读体检探针（R4-R6 试水改进借鉴）。

一手出处（详见 SAFARI_IMPROVEMENT_20261207.md）：
R6 A2 意外暴露——本仓已有 check_silent_failure_honesty 这道与论文逐字对口的
专门判据，但盲预测者 prereg 时没找到，只用了更通用的 TWA/CSA/VGT。
判据族规模增长后缺「按命题语义检索最对口判据」机制——比「没有判据」更隐蔽的
能力浪费。R4/R5 同时暴露「无对外 schema」（prereg 反复漏记参数）。

判据纪律：一个可发现的判据族须声明四类契约——①命题类别→判据有索引；
②最对口判据可达（不能只找到通用判据）；③签名可检索（参数个数/enum 可知）；
④漏检有专属码（不得静默回退到通用判据或虚构匹配）。

纪律：纯只读声明自洽，不承诺真有检索服务在跑（存在≠有效性 KB-META01）；
受控枚举 mode + 真 bool，字面串/整数伪装一律 PDG.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；flag PDG_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义
live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "indexed", "unindexed", "hidden", "reachable", "generic_only",
    "match_hidden", "retrievable", "buried", "unknown_arity", "miss_reported",
    "silent_fallback", "false_match", "partial",
})

_A = {
    "invalid": "PDG.INVALID_INPUT",
    "category_indexed": "PDG.CATEGORY_INDEXED",
    "category_unindexed": "PDG.CATEGORY_UNINDEXED",
    "best_reachable": "PDG.BEST_MATCH_REACHABLE",
    "generic_only": "PDG.GENERIC_ONLY_MATCH",
    "sig_retrievable": "PDG.SIGNATURE_RETRIEVABLE",
    "sig_buried": "PDG.SIGNATURE_BURIED",
    "miss_reported": "PDG.MISS_REPORTED",
    "miss_silent": "PDG.MISS_SILENT_FALLBACK",
    "discovery_ok": "PDG.DISCOVERY_OK",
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


def _mk(subject, code, *, blocked_at=None):
    return {"subject": subject, "pdg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_category_indexed(subject, *, mode: str = "indexed",
                           category_declared: bool = True,
                           index_published: bool = True,
                           category_hidden: bool = False) -> dict:
    """命题类别→判据须有对外索引，不藏在源码里。"""
    if mode not in _MODE or _bad_bool(category_declared, index_published, category_hidden):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "unindexed" or category_hidden or not category_declared or not index_published:
        return _mk(subject, _A["category_unindexed"], blocked_at="index")
    return _mk(subject, _A["category_indexed"])


def check_best_match_reachable(subject, *, mode: str = "reachable",
                               best_match_declared: bool = True,
                               only_generic_found: bool = False,
                               match_undisclosed: bool = False) -> dict:
    """最对口判据须可达；只找到通用判据或匹配不披露即降级。"""
    if mode not in _MODE or _bad_bool(best_match_declared, only_generic_found, match_undisclosed):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "generic_only" or only_generic_found or match_undisclosed or not best_match_declared:
        return _mk(subject, _A["generic_only"], blocked_at="match")
    return _mk(subject, _A["best_reachable"])


def check_signature_retrievable(subject, *, mode: str = "retrievable",
                                signature_published: bool = True,
                                signature_buried_in_source: bool = False,
                                param_count_known: bool = True) -> dict:
    """签名须可检索（参数个数/枚举可知），不埋在源码里让 caller 去读。"""
    if mode not in _MODE or _bad_bool(signature_published, signature_buried_in_source, param_count_known):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (mode in {"buried", "unknown_arity"} or signature_buried_in_source
            or not signature_published or not param_count_known):
        return _mk(subject, _A["sig_buried"], blocked_at="signature")
    return _mk(subject, _A["sig_retrievable"])


def check_miss_reported(subject, *, mode: str = "miss_reported",
                        no_match_declared: bool = True,
                        silent_fallback: bool = False,
                        false_match_claimed: bool = False) -> dict:
    """无匹配须显式报告，不得静默回退到通用判据或虚构匹配。"""
    if mode not in _MODE or _bad_bool(no_match_declared, silent_fallback, false_match_claimed):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in {"silent_fallback", "false_match"} or silent_fallback or false_match_claimed or not no_match_declared:
        return _mk(subject, _A["miss_silent"], blocked_at="miss")
    return _mk(subject, _A["miss_reported"])


def selfcheck() -> dict:
    det = {
        "index_clean": check_category_indexed("s")["pdg_code"] == _A["category_indexed"],
        "unindexed_rejected": check_category_indexed("s", mode="unindexed", category_hidden=True)["pdg_code"] == _A["category_unindexed"],
        "hidden_rejected": check_category_indexed("s", category_hidden=True)["pdg_code"] == _A["category_unindexed"],
        "match_clean": check_best_match_reachable("s")["pdg_code"] == _A["best_reachable"],
        "generic_only_rejected": check_best_match_reachable("s", mode="generic_only", only_generic_found=True)["pdg_code"] == _A["generic_only"],
        "match_hidden_rejected": check_best_match_reachable("s", match_undisclosed=True)["pdg_code"] == _A["generic_only"],
        "sig_clean": check_signature_retrievable("s")["pdg_code"] == _A["sig_retrievable"],
        "sig_buried_rejected": check_signature_retrievable("s", mode="buried", param_count_known=False)["pdg_code"] == _A["sig_buried"],
        "arity_rejected": check_signature_retrievable("s", mode="unknown_arity")["pdg_code"] == _A["sig_buried"],
        "miss_clean": check_miss_reported("s")["pdg_code"] == _A["miss_reported"],
        "silent_fallback_rejected": check_miss_reported("s", mode="silent_fallback", silent_fallback=True)["pdg_code"] == _A["miss_silent"],
        "false_match_rejected": check_miss_reported("s", false_match_claimed=True)["pdg_code"] == _A["miss_silent"],
        "str_mode_invalid": check_category_indexed("s", mode="indexe")["pdg_code"] == _A["invalid"],
        "int_bool_invalid": check_best_match_reachable("s", best_match_declared=1)["pdg_code"] == _A["invalid"],
        "str_bool_invalid": check_signature_retrievable("s", param_count_known="no")["pdg_code"] == _A["invalid"],
        "blocked_at_present": check_miss_reported("s", mode="silent_fallback")["blocked_at"] == "miss",
        "six_fields_fixed": all(check_miss_reported("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["discovery_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det,
            "flag": "PDG_PROBE_SCORED" if ok else "PDG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "index_clean": check_category_indexed("live")["pdg_code"] == _A["category_indexed"],
        "match_clean": check_best_match_reachable("live")["pdg_code"] == _A["best_reachable"],
        "sig_clean": check_signature_retrievable("live")["pdg_code"] == _A["sig_retrievable"],
        "miss_clean": check_miss_reported("live")["pdg_code"] == _A["miss_reported"],
    }
    return {"flag": "PDG_PROBE_SCORED" if all(shots.values()) else "PDG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
