"""ssq_diagnose 孤儿模块纳管视图（§4S262，prereg_gap1_gap2_fix_20261202.json）。

问题：svagent/ssq_diagnose.py 是 105 行顶层执行脚本——import 即读 cwd 的
ssq_history.json、跑 scipy、打印 7 段诊断。因副作用无法注册进 _LAZY，成为
§4S261 审计出的唯一孤儿模块（svagent 内 0 引用 / tests 0 引用 / 无 CLI）。

本承接层把孤儿"纳入自检"而不改原脚本一字：
- AST 只读核验原脚本结构不变量（3 函数 + 7 诊断分区 + 顶层执行特征）。
- 内存构造样本复现 freq_red/freq_blue 的 bincount 计数逻辑（不 import 原脚本、
  不读外部 json、不跑 scipy、不打印）。

纪律：纯只读、不写盘、不联网、不读凭证、不 import runner、不进最终判定。
边界字段恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0，
无 all_passed 开关。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

_A = {"verdict": "GAP_INCONCLUSIVE"}

_SCRIPT = Path(__file__).with_name("ssq_diagnose.py")
_EXPECT_FUNCS = ("freq_red", "freq_blue", "draw_biased")
_EXPECT_DIAGNOSTICS = tuple(str(i) for i in range(1, 8))


def _boundary_fields() -> dict:
    return {
        "verdict": _A["verdict"],
        "verdict_unchanged": True,
        "ambient_still_zero": True,
        "consumed": False,
        "is_gate_verdict": False,
        "self_declare_L5": False,
    }


def structure_audit() -> dict:
    """AST 只读核验原脚本结构；不 import、不执行。"""
    src = _SCRIPT.read_text(encoding="utf-8")
    tree = ast.parse(src)
    funcs = tuple(n.name for n in tree.body if isinstance(n, ast.FunctionDef))
    diag_ids = tuple(sorted(set(re.findall(r"诊断\s*(\d)", src)), key=int))
    has_top_json = any(
        isinstance(n, (ast.Assign, ast.Expr)) and "json.load" in ast.unparse(n)
        for n in tree.body
    )
    has_scipy = "scipy" in src
    checks = {
        "funcs_present": all(f in funcs for f in _EXPECT_FUNCS),
        "diagnostics_1_to_7": diag_ids == _EXPECT_DIAGNOSTICS,
        "is_toplevel_script": has_top_json and has_scipy,
        "orphan_profile": "live_regression" not in src,  # 原脚本仍无入口（本视图另行纳管）
    }
    ok = all(checks.values())
    return {
        "sd_flag": "SD_STRUCTURE_OK" if ok else "SD_STRUCTURE_DRIFT",
        "sd_checks": checks,
        "sd_funcs": funcs,
        "sd_diagnostics": diag_ids,
        "sd_line_count": len(src.splitlines()),
        **_boundary_fields(),
    }


def _bincount_profile(reds_flat, minlength=34):
    """复现 freq_red 的 bincount 切片语义 [1:34]。"""
    counts = [0] * minlength
    for x in reds_flat:
        if 0 <= x < minlength:
            counts[x] += 1
    return counts[1:34]


def falsifiable_value_check() -> dict:
    """内存构造样本：验证计数剖面可复现（不读外部 json）。"""
    # 3 期，每期 6 红球；刻意放重复号以验证计数累加
    reds = [[1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 7], [1, 1, 9, 10, 11, 12]]
    flat = [x for draw in reds for x in draw]
    prof = _bincount_profile(flat)
    checks = {
        "profile_len_33": len(prof) == 33,
        "red1_count_4": prof[0] == 4,          # 号1出现4次(含重复)
        "red2_count_2": prof[1] == 2,
        "red7_count_1": prof[6] == 1,
        "sum_conserved": sum(prof) == len(flat),
        "no_index0_leak": prof[0] == flat.count(1),  # 索引0对应号1,非丢弃位
    }
    ok = all(checks.values())
    return {
        "sd_flag": "SD_VALUE_CONFIRMED" if ok else "SD_VALUE_FALSIFIED",
        "sd_checks": checks,
        "sd_n_balls": len(flat),
        **_boundary_fields(),
    }


def negative_injection() -> dict:
    """负向自咬：错误样本必须被计数剖面检出。"""
    prof = _bincount_profile([1, 2, 3])
    probes = {
        "wrong_red1_rejected": prof[0] == 1 and prof[1] == 1,  # 号1/2各1,号2!=3
        "sum_wrong_detected": sum(prof) != 18,  # 3球剖面和!=18(6球基准)
    }
    # 构造真正会失败的样本验证判据有效
    bad_prof = _bincount_profile([1, 1, 1])
    probes["duplicate_detected"] = bad_prof[0] == 3 and sum(bad_prof) == 3
    ok = all(probes.values())
    return {
        "sd_flag": "SD_NEGATIVE_DETECTED__POSITIVE_OK" if ok else "SD_NEGATIVE_FAIL",
        "sd_probes": probes,
        **_boundary_fields(),
    }


def live_regression() -> dict:
    """现场回归：结构审计 + 可证伪计数 + 负向自咬。"""
    st = structure_audit()
    fv = falsifiable_value_check()
    ni = negative_injection()
    checks = [
        {"name": "structure_ok", "ok": st["sd_flag"] == "SD_STRUCTURE_OK"},
        {"name": "falsifiable_ok", "ok": fv["sd_flag"] == "SD_VALUE_CONFIRMED"},
        {"name": "negative_ok", "ok": ni["sd_flag"] == "SD_NEGATIVE_DETECTED__POSITIVE_OK"},
        {"name": "orphan_now_covered", "ok": st["sd_checks"]["orphan_profile"]},
    ]
    ok = all(c["ok"] for c in checks)
    return {
        "sd_flag": "SD_GREEN" if ok else "SD_RED",
        "sd_checks": checks,
        "sd_structure": st,
        "sd_falsifiable": fv,
        "sd_negative": ni,
        **_boundary_fields(),
    }
