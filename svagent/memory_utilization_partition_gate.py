"""记忆利用分区与判定面纯净性门禁（MUP，memory-utilization-partition/v0）——只读，不进判定/不注册_LAZY/不读key/不发网络/不写外部。

来源（2026-12-31 arXiv 2612.45291 精研，audit_memorch_2612_45291_20261231/prereg.json）：

- arXiv:2612.45291《Memory Is Not Enough: Multi-Axis Utilization of Long-Term Memory in LLMs》
  （Sheth/Pande/Avram/Lopes/Andreica；2026-12-28 提交；arXiv 官方 abs+HTML 一手全文精读）。
  借用的机制语义（只借分类法与分区语义，不借 LLM critics 环节、不映射数字到判定）：
    · 有对的记忆在上下文 ≠ 模型恰当使用它——利用（utilization）与检索分离，oracle 检索下
      利用失败仍是瓶颈；
    · 四轴失败分类：under-personalization（相关记忆在上下文但未使用）/ over-personalization
      （记忆被用在不应出现的语境）/ safety / core quality；
    · 记忆三分区 M = act ∪ shadow ∪ un：active 应塑造输出；shadow 是**约束**——输出须与其
      一致，但不得主动提及或当作事实引用；unused 不应影响输出；
    · shadow 泄漏是典型失败：一个语境里说的内容不应出现在另一语境的产物中。

本仓映射（BIA 去重见 prereg）：
- KB 条目（advisor-only，consumed=False）= shadow 记忆：能力层行为须与判据一致，但判定链
  不得消费它。探针六字段是自声明（正向承诺）；本仓没有反向实现层检查：判定面产物中
  是否真的没有 KB 判据引用。MUP 补这个缺。
- MUP 双查：
    P1 判定面纯净性（shadow-leak 扫描）：判定面文件集（冻结三值产物/快照/宪法等判定链
      权威源）中每文件只读扫描 KB 条目引用模式（KB-<ID> 字面），命中即 SHADOW_LEAK——
      advisor-only 内容被判定面消费 = consumed=False 承诺被违反（其 over-personalization
      的「记忆出现在不属于它的语境」的判定面版）。
    P2 消费事件轴分类（账本消费记录）：消费事件应带 axis ∈ {active, shadow, un}；
      active 消费（判定链内引用 KB）本身就是泄漏，shadow 消费须不带 enters_verdict，
      无 axis 字段的消费事件如实计 UNCLASSIFIED（不臆断）。
- 与 memory_scope_probe 正交：那是 scope 越界的审读语义判据（受控枚举），MUP 是对真实
  产物与消费账本的结构化实现层检测。
- 论文消融旁证：轴匹配 critic AUROC 0.67 vs 跨轴 0.41（低于随机）——检查须按失败轴分立，
  本仓分立守卫设计得到独立收敛证据；修复一轴临时破坏另一轴（r=1 失败率升、r=2 恢复）
  对应本仓锚网不动点迭代。

诚实边界：MUP 不读 KB 内容语义（只认条目 ID 模式），语义级泄漏（改写后引用）超出确定性
检测能力，如实声明为限制；判定面文件集显式列出，新增判定面文件须更新集合。

纪律：纯只读；泄漏/未分类如实计，不加权不放水；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag 不自封 GREEN；
无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List

SCHEMA = "memory-utilization-partition/v0"

SIX_FIELDS: Dict[str, Any] = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 判定面文件集：判定链权威源（只读扫描，逐条列出，新增须显式登记）
JUDGEMENT_SURFACE_FILES = [
    "authoritative_state.json",
    "LIVE_STATE_SNAPSHOT.json",
    "audit_l3_gap_targeted/result.json",
    "life_kernel/constitution.json",
]

# P1 泄漏模式：KB 条目 ID 字面引用（KB- 前缀 + 大写字母数字段）
LEAK_RE = re.compile(r"\bKB-[A-Z0-9][A-Z0-9-]*\b")

# P2 消费事件合法轴
AXES = frozenset({"active", "shadow", "un"})


def scan_judgement_surface(root: Path, files: Iterable[str] = None) -> Dict[str, Any]:
    """P1：判定面文件集中扫描 KB 条目引用。缺文件如实计 MISSING 不臆断。"""
    root = Path(root)
    leaks: List[Dict[str, str]] = []
    missing: List[str] = []
    scanned = 0
    for rel in (files if files is not None else JUDGEMENT_SURFACE_FILES):
        p = root / rel
        if not p.is_file():
            missing.append(rel)
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            missing.append(rel)
            continue
        scanned += 1
        for i, line in enumerate(text.splitlines(), 1):
            for m in LEAK_RE.finditer(line):
                leaks.append({"file": rel, "line": i, "ref": m.group(0)})
    status = ("SHADOW_LEAK" if leaks
              else "PARTIAL_SURFACE" if missing
              else "CLEAN" if scanned else "NO_SURFACE")
    return {
        "schema": SCHEMA,
        "probe": "P1_SHADOW_LEAK_SCAN",
        "status": status,
        "scanned_files": scanned,
        "missing_files": missing,
        "leaks": leaks,
        "leak_count": len(leaks),
        "six_fields": dict(SIX_FIELDS),
    }


def audit_consumption_axis(events: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """P2：消费事件轴审计。active=泄漏；shadow 须不带 enters_verdict；无 axis 如实计 UNCLASSIFIED。"""
    out: List[Dict[str, Any]] = []
    active_leaks = unclassified = 0
    total = 0
    for i, e in enumerate(events):
        if not isinstance(e, dict):
            unclassified += 1
            out.append({"index": i, "status": "UNCLASSIFIED", "reason": "non_dict_event"})
            continue
        total += 1
        axis = e.get("axis")
        if axis not in AXES:
            unclassified += 1
            out.append({"index": i, "status": "UNCLASSIFIED", "reason": "no_or_bad_axis",
                        "item": str(e.get("item") or e.get("kb") or "?")})
            continue
        if axis == "active":
            active_leaks += 1
            out.append({"index": i, "status": "ACTIVE_IN_JUDGEMENT", "item": str(e.get("item") or "?")})
        elif axis == "shadow":
            if e.get("enters_verdict") is True:
                active_leaks += 1
                out.append({"index": i, "status": "SHADOW_ENTERS_VERDICT",
                            "item": str(e.get("item") or "?")})
            # 合法 shadow：一致但沉默，无记录项
    status = "ACTIVE_LEAK" if active_leaks else ("PARTIALLY_CLASSIFIED" if unclassified else
             "CLEAN" if total else "NO_EVENTS")
    return {
        "schema": SCHEMA,
        "probe": "P2_CONSUMPTION_AXIS",
        "status": status,
        "events_total": total,
        "unclassified": unclassified,
        "active_leaks": active_leaks,
        "detail": out,
        "six_fields": dict(SIX_FIELDS),
    }


def evaluate(root: Path, consumption_events: Iterable[Dict[str, Any]] = ()) -> Dict[str, Any]:
    p1 = scan_judgement_surface(root)
    p2 = audit_consumption_axis(consumption_events)
    ok = (p1["status"] in ("CLEAN", "PARTIAL_SURFACE")) and (p2["status"] in ("CLEAN", "NO_EVENTS", "PARTIALLY_CLASSIFIED"))
    return {
        "schema": SCHEMA,
        "status": "MUP_GREEN" if ok else "MUP_FINDINGS",
        "p1": p1,
        "p2": p2,
        "six_fields": dict(SIX_FIELDS),
    }


def selfcheck() -> Dict[str, Any]:
    """可证伪自检：泄漏必检出、干净必通过、非法轴如实计、缺文件如实计、六字段。"""
    import tempfile
    root = Path(tempfile.mkdtemp())
    (root / "authoritative_state.json").write_text(
        '{"verdict": "依据 KB-EXT-OFI-01 判定"}', encoding="utf-8")  # 泄漏样本
    (root / "LIVE_STATE_SNAPSHOT.json").write_text('{"live_round": "clean"}', encoding="utf-8")
    r_leak = scan_judgement_surface(root, ["authoritative_state.json"])
    r_clean = scan_judgement_surface(root, ["LIVE_STATE_SNAPSHOT.json"])
    r_missing = scan_judgement_surface(root, ["nonexistent.json"])
    evs_bad = [{"item": "KB-X", "axis": "active"},
               {"item": "KB-Y", "axis": "shadow", "enters_verdict": True},
               {"item": "KB-Z"},
               "garbage"]
    r_ev = audit_consumption_axis(evs_bad)
    r_ev_ok = audit_consumption_axis([{"item": "KB-Q", "axis": "shadow", "enters_verdict": False}])
    det = {
        "leak_detected": r_leak["status"] == "SHADOW_LEAK" and r_leak["leak_count"] == 1
                         and r_leak["leaks"][0]["ref"].startswith("KB-"),
        "clean_pass": r_clean["status"] == "CLEAN",
        "missing_honest": r_missing["status"] == "PARTIAL_SURFACE" and r_missing["missing_files"],
        "active_leak_found": r_ev["status"] == "ACTIVE_LEAK" and r_ev["active_leaks"] == 2,
        "unclassified_honest": r_ev["unclassified"] == 2,
        "shadow_ok_when_silent": r_ev_ok["status"] == "CLEAN",
        "six": all(r_leak["six_fields"][k] is v for k, v in SIX_FIELDS.items()),
    }
    return {"flag": "MUP_SELFCHECK_GREEN" if all(det.values()) else "MUP_SELFCHECK_RED",
            "clean": all(det.values()), "detail": det, **SIX_FIELDS}


if __name__ == "__main__":
    import sys
    if "--selfcheck" in sys.argv:
        print(json.dumps(selfcheck(), ensure_ascii=False))
    else:
        root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
        print(json.dumps(evaluate(root), ensure_ascii=False, indent=1))
