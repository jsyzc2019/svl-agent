"""§4S251 proof_claim_comparator —— 借鉴 Hadwiger 论文(arXiv:2611.32334)的可机器验证正确性管线。

论文机制（AI Disclosure: Gemini 实验 harness 发现证明 + agentic harness 产出 Lean4 形式化 + 人类验证）：
  - Challenge.lean：18 行独立规约（零自定义定义）= 需求锚点
  - Solution：15025 行端到端证明（零 sorry / 仅标准公理）
  - ChallengeAudit.lean + comparator：机器校验 Solution 证明的命题与 Challenge 逐字相等
    —— 封死「证明了另一个更容易命题」的 soundness gap
  - check_clean.py：静态审计零 sorry / 零自定义公理 / 无元编程 / 无 native_decide / #print axioms

本仓缺口（实证）：prereg 的 falsifiable_value.claim 是自然语言命题，digest 只锁「没被偷改」，
自检 _check_boundaries 只查纪律字段——没有任何机器校验「模块实际验证的 == 它声称要验证的」。
§4S249/250 落账后 compounding_archive_view 的 falsifiable_value_check 已变成 CAV_VALUE_FALSIFIED
（5 字段漂移），而当前 selfcheck 全绿未察觉。本模块把这个 soundness 校验编译进本仓。

四件套映射：
  Challenge 侧  = prereg.falsifiable_value.known_facts_locked（独立声明命题）
  Solution 侧   = 模块 falsifiable_value_check().cav_observed（实际验证命题）
  comparator    = 逐字段严格相等比对，漂移→SOUNDNESS_GAP_DETECTED，全等→PROPOSITION_EQUIVALENT
  check_clean   = 静态审计被测模块无逃逸手段 + 边界字段齐全

诚实边界：只证「声明命题与实现命题的等价性结构」，不证数学正确、不证测试真跑过、不证基线正确、
不给本仓或论文背书（KB-RSI07 / KB-STRUCT02）。漂移是发现项不是失败项。

只读纪律：不写工作区、不联网、不读凭证、不 import runner、不进判定。
verdict=GAP_INCONCLUSIVE、ambient=0、consumed=False、is_gate_verdict=False、不自封 L5。
命名空间 pcc_ 前缀，绝不复用纪律字段名。
"""
from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

_WS = str(Path(__file__).resolve().parent.parent)
_TARGET_MODULE = "svagent/compounding_archive_view.py"
_TARGET_PREREG = "prereg_compounding_archive_view_20261201.json"


def _pcc_boundary_fields() -> dict:
    """纪律边界字段——恒为纪律值，不进判定、不自封。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "ambient_still_zero": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class PccComparison:
    """comparator 逐字段比对结果。"""
    pcc_flag: str
    pcc_equivalent_fields: tuple
    pcc_drift_fields: tuple
    pcc_missing_fields: tuple
    pcc_challenge: dict
    pcc_solution: dict
    pcc_n_fields: int
    pcc_equivalence: bool


def _pcc_load_challenge(prereg_path: str) -> dict:
    """Challenge 侧：从 prereg 抽独立声明命题（对应 Challenge.lean 独立规约）。"""
    p = Path(_WS) / prereg_path
    d = json.loads(p.read_text(encoding="utf-8"))
    return dict(d["falsifiable_value"]["known_facts_locked"])


def _pcc_load_solution(module_rel: str) -> dict:
    """Solution 侧：从被测模块实际输出抽实现命题（对应 Solution 证明）。"""
    import importlib
    mod_name = module_rel.replace("/", ".").replace(".py", "")
    mod = importlib.import_module(mod_name)
    fv = mod.falsifiable_value_check()
    return dict(fv["cav_observed"])


def _pcc_compare(challenge: dict, solution: dict) -> PccComparison:
    """comparator：逐字段严格相等比对。漂移列出字段，全等则等价。"""
    equiv, drift, missing = [], [], []
    for k, v in challenge.items():
        if k not in solution:
            missing.append(k)
        elif solution[k] == v:
            equiv.append(k)
        else:
            drift.append(k)
    # challenge 有但 solution 没有也算 soundness gap（实现没覆盖声明）
    flag = "PCC_SOUNDNESS_GAP_DETECTED" if (drift or missing) else "PCC_PROPOSITION_EQUIVALENT"
    return PccComparison(
        pcc_flag=flag,
        pcc_equivalent_fields=tuple(sorted(equiv)),
        pcc_drift_fields=tuple(sorted(drift)),
        pcc_missing_fields=tuple(sorted(missing)),
        pcc_challenge=dict(challenge),
        pcc_solution=dict(solution),
        pcc_n_fields=len(challenge),
        pcc_equivalence=(not drift and not missing),
    )


def _pcc_independent_partition() -> dict:
    """独立口径：从 Challenge(prereg) 与 Solution(模块输出) 两个一手源做规范化字节级分区。

    不复用 _pcc_compare 的字段循环，给 live_regression 提供动态期望（WORK_ITEMS.md §4S855
    遗留结构债②根治）。Challenge 侧仍由 prereg SHA 冻结，动态化只作用于随仓库合法增长的
    Solution 侧期望——不放水：真漂移必检出、分区完备互斥、comparator 必须与独立口径一致。
    """
    ch = _pcc_load_challenge(_TARGET_PREREG)
    so = _pcc_load_solution(_TARGET_MODULE)
    ck, sk = set(ch.keys()), set(so.keys())

    def canon(v) -> str:
        return json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

    return {
        "challenge": ch,
        "solution": so,
        "drift": sorted(k for k in ck & sk if canon(ch[k]) != canon(so[k])),
        "equivalent": sorted(k for k in ck & sk if canon(ch[k]) == canon(so[k])),
        "missing": sorted(ck - sk),
    }


# check_clean 静态审计：逃逸手段模式（对应零 sorry / 零自定义公理 / 无元编程 / 无 native_decide）
_PCC_ESCAPE_PATTERNS = {
    "object_setattr_bypass": r"object\.__setattr__\s*\(",
    "dynamic_exec": r"\bexec\s*\(",
    "dynamic_eval": r"\beval\s*\(",
    "native_decide": r"native_decide",
    "sorry_placeholder": r"\bsorry\b",
    "custom_axiom": r"\baxiom\s+\w+",
}


def _pcc_clean_audit(module_rel: str) -> dict:
    """check_clean：静态审计被测模块无逃逸手段 + 边界字段齐全。"""
    import re
    src = (Path(_WS) / module_rel).read_text(encoding="utf-8")
    hits = {}
    for name, pat in _PCC_ESCAPE_PATTERNS.items():
        found = re.findall(pat, src)
        if found:
            hits[name] = len(found)
    # 边界纪律字段审计（从源码文本确认存在）
    required_boundary = ("GAP_INCONCLUSIVE", "consumed", "is_gate_verdict")
    missing_boundary = [b for b in required_boundary if b not in src]
    clean = (not hits) and (not missing_boundary)
    return {
        "pcc_clean": clean,
        "pcc_escape_hits": hits,
        "pcc_missing_boundary": tuple(missing_boundary),
        "pcc_flag": "PCC_CLEAN_OK" if clean else "PCC_CLEAN_VIOLATION",
    }


def current_comparison() -> dict:
    """真跑 comparator：Challenge(prereg) vs Solution(模块实际输出)。"""
    ch = _pcc_load_challenge(_TARGET_PREREG)
    so = _pcc_load_solution(_TARGET_MODULE)
    cmp = _pcc_compare(ch, so)
    clean = _pcc_clean_audit(_TARGET_MODULE)
    out = {
        "pcc_flag": cmp.pcc_flag,
        "pcc_equivalence": cmp.pcc_equivalence,
        "pcc_n_fields": cmp.pcc_n_fields,
        "pcc_equivalent_fields": list(cmp.pcc_equivalent_fields),
        "pcc_drift_fields": list(cmp.pcc_drift_fields),
        "pcc_missing_fields": list(cmp.pcc_missing_fields),
        "pcc_clean_flag": clean["pcc_flag"],
        "pcc_clean": clean["pcc_clean"],
        "pcc_target_module": _TARGET_MODULE,
        "pcc_target_prereg": _TARGET_PREREG,
    }
    out.update(_pcc_boundary_fields())
    return out


def positive_control() -> dict:
    """已知一致命题：comparator 必须判等价（不误报）。"""
    base = {"a": 1, "b": 2, "c": {"x": 3}}
    cmp = _pcc_compare(base, dict(base))
    return {
        "pcc_flag": "PCC_POSITIVE_OK" if cmp.pcc_equivalence else "PCC_POSITIVE_FAIL",
        "pcc_equivalence": cmp.pcc_equivalence,
    }


def weak_proposition_injection() -> dict:
    """注入弱化命题：把 challenge 某个真实漂移字段改成 solution 值 → 必须精确检出其余全部漂移。

    §4S855 遗留结构债②根治：被弱化字段由当前独立口径动态选取，不再写死 formal_nodes 与
    剩余漂移数量；弱化单字段不能掩盖其余真实漂移这一判据保持不变且更严格（集合精确相等）。
    """
    part = _pcc_independent_partition()
    ch, so = part["challenge"], part["solution"]
    drift = part["drift"]
    if not drift:
        return {
            "pcc_flag": "PCC_WEAK_INJECT_NO_DRIFT",
            "pcc_weakened_field": None,
            "pcc_remaining_drift": [],
            "pcc_expected_remaining_drift": [],
            "pcc_note": "无真实漂移可弱化——Challenge 冻结命题下不应发生",
        }
    weakened = drift[0]
    weak = dict(ch)
    weak[weakened] = so.get(weakened)
    cmp = _pcc_compare(weak, so)
    expected_remaining = sorted(set(drift) - {weakened})
    undetected = weakened not in cmp.pcc_drift_fields
    ok = (not cmp.pcc_equivalence and undetected
          and bool(expected_remaining)
          and sorted(cmp.pcc_drift_fields) == expected_remaining)
    return {
        "pcc_flag": "PCC_WEAK_INJECT_DETECTED" if ok else "PCC_WEAK_INJECT_ESCAPED",
        "pcc_weakened_field": weakened,
        "pcc_remaining_drift": list(cmp.pcc_drift_fields),
        "pcc_expected_remaining_drift": expected_remaining,
        "pcc_note": "弱化单一字段不能掩盖其它真实漂移——comparator 对整体命题逐字段校验",
    }


def fake_equivalent_escape() -> dict:
    """逃逸注入：构造 challenge==solution 全等（声称等价）→ 检查是否真等价（不误判）。"""
    base = {"k1": "v1", "k2": "v2"}
    cmp = _pcc_compare(base, dict(base))
    return {
        "pcc_flag": "PCC_ESCAPE_CORRECTLY_EQUIVALENT" if cmp.pcc_equivalence else "PCC_ESCAPE_MISJUDGED",
        "pcc_equivalence": cmp.pcc_equivalence,
    }


def clean_audit_negative_injection() -> dict:
    """逃逸手段注入：含 object.__setattr__ 的源码必须被 check_clean 检出。"""
    import re
    fake_src = "def f():\n    object.__setattr__(x, 'y', 1)\n"
    pat = _PCC_ESCAPE_PATTERNS["object_setattr_bypass"]
    detected = bool(re.findall(pat, fake_src))
    return {
        "pcc_flag": "PCC_CLEAN_NEG_DETECTED" if detected else "PCC_CLEAN_NEG_ESCAPED",
        "pcc_detected": detected,
    }


def negative_injection() -> dict:
    """负向自咬：弱化命题 + 逃逸手段 + 一致不误报，全部可检出。"""
    checks = []

    def ck(n, ok):
        checks.append({"pcc_name": n, "pcc_ok": bool(ok)})

    wi = weak_proposition_injection()
    ck("weak_proposition_detected", wi["pcc_flag"] == "PCC_WEAK_INJECT_DETECTED")
    ne = clean_audit_negative_injection()
    ck("escape_audit_detected", ne["pcc_flag"] == "PCC_CLEAN_NEG_DETECTED")
    pc = positive_control()
    ck("consistent_not_false_positive", pc["pcc_flag"] == "PCC_POSITIVE_OK")
    fe = fake_equivalent_escape()
    ck("equivalent_not_misjudged", fe["pcc_flag"] == "PCC_ESCAPE_CORRECTLY_EQUIVALENT")
    failed = [c["pcc_name"] for c in checks if not c["pcc_ok"]]
    out = {
        "pcc_flag": "PCC_NEGATIVE_DETECTED__POSITIVE_OK" if not failed else "PCC_NEGATIVE_FAILED",
        "pcc_checks": checks,
        "pcc_failed": failed,
    }
    out.update(_pcc_boundary_fields())
    return out


def live_regression() -> dict:
    checks = []

    def ck(n, ok):
        checks.append({"pcc_name": n, "pcc_ok": bool(ok)})

    cv = current_comparison()
    ni = negative_injection()

    # 真命题校验：comparator 字段齐全、有明确 flag、clean 审计通过
    ck("comparator_runs", cv["pcc_flag"] in ("PCC_SOUNDNESS_GAP_DETECTED", "PCC_PROPOSITION_EQUIVALENT"))
    ck("fields_covered", cv["pcc_n_fields"] == 8)
    # §4S855 遗留结构债②根治：动态口径来自独立字节级分区（不放水——Challenge 由 prereg 冻结，
    # 真漂移必检出、flag 不翻绿、分区完备互斥、comparator 与独立口径逐字段一致）
    part = _pcc_independent_partition()
    ck("drift_detected_real",
       sorted(cv["pcc_drift_fields"]) == part["drift"]
       and cv["pcc_flag"] == "PCC_SOUNDNESS_GAP_DETECTED"
       and not cv["pcc_equivalence"]
       and bool(part["drift"]))
    ck("consistent_not_drift",
       sorted(cv["pcc_equivalent_fields"]) == part["equivalent"]
       and sorted(cv["pcc_missing_fields"]) == part["missing"]
       and not (set(part["drift"]) & set(part["equivalent"]))
       and set(part["drift"]) | set(part["equivalent"]) | set(part["missing"]) == set(part["challenge"]))
    ck("clean_audit_ok", cv["pcc_clean_flag"] == "PCC_CLEAN_OK")
    ck("negative_injection_ok", ni["pcc_flag"] == "PCC_NEGATIVE_DETECTED__POSITIVE_OK")

    failed = [c["pcc_name"] for c in checks if not c["pcc_ok"]]
    flag = "PCC_GREEN" if not failed else "PCC_RED"
    out = {
        "pcc_flag": flag,
        "pcc_checks": checks,
        "pcc_failed": failed,
        "pcc_current": cv,
        "pcc_negative": ni,
        "pcc_n_checks": len(checks),
    }
    out.update(_pcc_boundary_fields())
    return out
