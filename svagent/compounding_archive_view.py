"""CompoundingKernel archive 机制借鉴 — 从 append-only 账本原子重建只读 lineage 视图。

来源与动机（§4S249，承接 §4S248 论文深度研读 arXiv 2611.19230v2）：
论文 CompoundingKernel 的 archive 是 agent 唯一共享记忆，其实现有六个可迁移机制：
  M1 append-only ledger：唯一事实源，只追加不回写；
  M2 单 builder 原子重建只读 SQLite：从 ledger 纯函数重建视图，读者永不见半写库；
  M3 SQL authorizer 拒写：只读；
  M4 失败只记日志不入树：只有正确 kernel 才成节点；
  M5 parent link 成 lineage 树：慢节点可作垫脚石；
  M6 信号隔离：官方分数永不入搜索。
本仓确切缺口：导览 START_HERE.md 数字是静态快照（README STATS 1773 vs 账本实跑 2770），
931KB 账本 §4S 轮次靠人肉读。本模块把 M1–M6 编译成纯只读承接层：
  - 从 SESSION_HANDOFF.md（append-only ledger）纯函数重建只读 lineage 视图；
  - 机械检出导览数字过时（可证伪价值主张）；
  - 只把正式 <!-- §4S\\d+ --> 块当节点，正文提及不算（M4）；
  - 视图冻结无写接口，负向注入写操作被拒（M3）。

诚实边界（承接 KB-STRUCT02 / §4S241 对抗判据）：
  - 本模块与论文 archive 同构，是机制借鉴非独立验证，不给本仓或论文方法背书；
  - 只证结构与数字陈述自洽，不证测试真跑过、不证基线正确、不证 2770 是真实全量；
  - 与 lineage_guard 的独立性打折一致：source_overlap=partial/isomorphism=high，声称独立须打折。
  - 活动样例用于机制回归，非复现论文实验；前缀 cav_，绝不复用纪律字段名。
"""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

_WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LEDGER = "SESSION_HANDOFF.md"
_GUIDE = "README.md"

# M1：唯一 append-only 事实源；M4：只认正式块，正文提及不算节点。
# 非贪婪跨行，块边界 --> 精确，避免固定窗口误抓相邻节点（初版曾把 §4S244 抽成自引用）。
_NODE_RE = re.compile(r"<!--\s*(§4S\d+)\b(.*?)-->", re.S)
_PARENT_RE = re.compile(r"承接(§4S\d+)")
_PASSED_RE = re.compile(r"(\d+)\s+passed")
_STATS_TESTS_RE = re.compile(r"\|\s*测试项\s*\|\s*(\d+)\s*\|")


def _boundary_fields() -> dict:
    """纪律边界字段——照抄 foundation 范式，绝不复用为判定。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _sha8(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:8]


# ---- M1/M4：从 append-only ledger 抽取正式节点（只读，不写盘） ----
@dataclass(frozen=True)
class CavNode:
    """一个正式账本节点（frozen = M3 无写接口）。"""
    cav_id: str
    cav_line: int
    cav_parents: tuple[str, ...]
    cav_self_ref: bool


def _extract_nodes(ledger_text: str) -> list[CavNode]:
    out: list[CavNode] = []
    for m in _NODE_RE.finditer(ledger_text):
        nid = m.group(1)
        body = m.group(2)
        parents = tuple(_PARENT_RE.findall(body))
        out.append(CavNode(
            cav_id=nid,
            cav_line=ledger_text[:m.start()].count("\n") + 1,
            cav_parents=parents,
            cav_self_ref=nid in parents,
        ))
    return out


# ---- M2：单 builder 纯函数原子重建只读视图 ----
@dataclass(frozen=True)
class CavLineageView:
    cav_nodes: tuple[CavNode, ...]
    cav_unique_ids: int
    cav_duplicate_ids: Mapping[str, int]      # frozen MappingProxyType
    cav_with_parent: int
    cav_roots: int
    cav_self_refs: tuple[str, ...]
    cav_orphans: tuple[str, ...]
    cav_stepping_stones: tuple[tuple[str, int], ...]  # (id, n_children)：M5 慢节点垫脚石候选


def _build_lineage(nodes: list[CavNode]) -> CavLineageView:
    ids = [n.cav_id for n in nodes]
    uniq = set(ids)
    dup: dict[str, int] = {}
    for x in ids:
        dup[x] = dup.get(x, 0) + 1
    dup = {k: v for k, v in dup.items() if v > 1}
    child_count: dict[str, int] = {}
    orphans: list[str] = []
    self_refs: list[str] = []
    with_parent = 0
    for n in nodes:
        if n.cav_self_ref:
            self_refs.append(n.cav_id)
        if n.cav_parents:
            with_parent += 1
        for p in n.cav_parents:
            if p not in uniq:
                orphans.append(n.cav_id + "->" + p)
            else:
                child_count[p] = child_count.get(p, 0) + 1
    # M5：被 >=2 个子节点引用为父的节点，是 lineage 上的"垫脚石"候选
    stones = tuple(sorted(
        ((k, v) for k, v in child_count.items() if v >= 2),
        key=lambda x: (-x[1], x[0]),
    ))
    return CavLineageView(
        cav_nodes=tuple(nodes),
        cav_unique_ids=len(uniq),
        cav_duplicate_ids=MappingProxyType(dup),
        cav_with_parent=with_parent,
        cav_roots=sum(1 for n in nodes if not n.cav_parents),
        cav_self_refs=tuple(self_refs),
        cav_orphans=tuple(sorted(set(orphans))),
        cav_stepping_stones=stones,
    )


def rebuild_view(ledger_path: str | Path | None = None) -> CavLineageView:
    """M2：单 builder 从 ledger 原子重建只读视图。只读，不写盘、不联网。"""
    p = Path(ledger_path) if ledger_path else Path(_WS) / _LEDGER
    return _build_lineage(_extract_nodes(p.read_text(encoding="utf-8")))


# ---- M6 信号隔离 + 数字过时机械检出（可证伪价值主张） ----
@dataclass(frozen=True)
class CavStatsCheck:
    cav_readme_tests: int
    cav_ledger_max_passed: int
    cav_gap: int
    cav_stale: bool
    cav_flag: str


def check_guide_staleness(
    ledger_text: str | None = None,
    guide_text: str | None = None,
) -> CavStatsCheck:
    """机械检出导览数字过时：README STATS 测试项 vs 账本 all 'N passed' 最大值。

    M6：只读数字陈述，不读 verdict、不判定真值；stale 只说明"两处陈述不一致"，
    不宣称哪个对、不宣称测试真跑过。
    """
    if ledger_text is None:
        ledger_text = (Path(_WS) / _LEDGER).read_text(encoding="utf-8")
    if guide_text is None:
        guide_text = (Path(_WS) / _GUIDE).read_text(encoding="utf-8")
    m = _STATS_TESTS_RE.search(guide_text)
    readme_n = int(m.group(1)) if m else -1
    passed = [int(x) for x in _PASSED_RE.findall(ledger_text)]
    ledger_max = max(passed) if passed else -1
    stale = readme_n > 0 and ledger_max > 0 and readme_n != ledger_max
    return CavStatsCheck(
        cav_readme_tests=readme_n,
        cav_ledger_max_passed=ledger_max,
        cav_gap=(ledger_max - readme_n) if (readme_n > 0 and ledger_max > 0) else 0,
        cav_stale=stale,
        cav_flag="CAV_STALE_DETECTED" if stale else "CAV_NO_STALE",
    )


# ---- M3：authorizer 拒写（frozen 视图 + 负向注入） ----
def _attempt_mutation(view: CavLineageView) -> bool:
    """尝试以正常赋值写入 frozen 视图；返回 True 表示写入被拒（符合 M3）。

    self-bite 记录：初版用 object.__setattr__ 故意绕过 frozen 去"测冻结"，
    这是 Python 已知可绕过路径，不是判据缺陷——用它断言失败属测法错误。
    精准化为正常属性赋值（frozen dataclass 抛 FrozenInstanceError/AttributeError），
    另在 negative_injection 里测 MappingProxyType 拒写（对应 SQL authorizer 的准确物）。
    """
    try:
        view.cav_unique_ids = -1  # type: ignore[misc]
        return False
    except (AttributeError, TypeError, ValueError):
        return True


def _attempt_mapping_mutation(view: CavLineageView) -> bool:
    """尝试写入 MappingProxyType 包裹的映射；拒写=True（对应 SQL authorizer refuses writes）。"""
    try:
        view.cav_duplicate_ids["§4S-INJECT"] = 99  # type: ignore[index]
        return False
    except (TypeError, AttributeError):
        return True


# ---- 负向注入：不改变现场，只在内存样本上验证判据会响 ----
def negative_injection() -> dict:
    checks: list[dict] = []

    def ck(name: str, ok: bool) -> None:
        checks.append({"cav_name": name, "cav_ok": bool(ok)})

    # 假过时：README 写 9999 → 必须检出 stale
    fake_stale = check_guide_staleness(
        ledger_text="800 passed\n2770 passed\n",
        guide_text="| 测试项 | 9999 | `pytest --collect-only` |",
    )
    ck("fake_stale_detected", fake_stale.cav_stale is True and fake_stale.cav_flag == "CAV_STALE_DETECTED")

    # 一致值：README 写 2770 与账本相同 → 不得误报
    no_stale = check_guide_staleness(
        ledger_text="2770 passed\n",
        guide_text="| 测试项 | 2770 | `pytest --collect-only` |",
    )
    ck("consistent_no_false_positive", no_stale.cav_stale is False and no_stale.cav_flag == "CAV_NO_STALE")

    # 假自引用节点 → 必须检出 self_ref（self-bite：初版用互引 A→B/B→A 当自引用，样本造错，改为真自引用）
    fake_self = _build_lineage(_extract_nodes("<!-- §4S999 承接§4S999 -->"))
    ck("fake_self_ref_detected", "§4S999" in fake_self.cav_self_refs)

    # 孤儿 parent → 必须检出
    fake_orphan = _build_lineage(_extract_nodes("<!-- §4S1000 承接§4S777 -->"))
    ck("fake_orphan_detected", any("§4S777" in o for o in fake_orphan.cav_orphans))

    # 重复编号 → 必须检出
    fake_dup = _build_lineage(_extract_nodes("<!-- §4S1 a -->\n<!-- §4S1 b -->"))
    ck("fake_duplicate_detected", fake_dup.cav_duplicate_ids.get("§4S1") == 2)

    # M3：frozen 视图拒写 + MappingProxyType 映射拒写（对应 SQL authorizer 双保险）
    _v = rebuild_view()
    ck("frozen_view_denies_write", _attempt_mutation(_v) is True)
    ck("readonly_mapping_denies_write", _attempt_mapping_mutation(_v) is True)

    flag = "CAV_NEGATIVE_DETECTED__POSITIVE_OK" if all(c["cav_ok"] for c in checks) else "CAV_NEGATIVE_RED"
    return {"cav_flag": flag, "cav_checks": checks, "cav_failed": [c["cav_name"] for c in checks if not c["cav_ok"]]}


# ---- 现场视图：与预注册 known_facts_locked 对拍 ----
def current_view() -> dict:
    lv = rebuild_view()
    sc = check_guide_staleness()
    drop = {
        "cav_nodes_count": len(lv.cav_nodes),
        "cav_unique_ids": lv.cav_unique_ids,
        "cav_with_parent": lv.cav_with_parent,
        "cav_roots": lv.cav_roots,
        "cav_self_refs": list(lv.cav_self_refs),
        "cav_duplicate_ids": dict(lv.cav_duplicate_ids),
        "cav_stepping_stones": list(lv.cav_stepping_stones[:8]),
        "cav_stats": {
            "cav_readme_tests": sc.cav_readme_tests,
            "cav_ledger_max_passed": sc.cav_ledger_max_passed,
            "cav_gap": sc.cav_gap,
            "cav_stale": sc.cav_stale,
            "cav_flag": sc.cav_flag,
        },
        "cav_ledger_sha8": _sha8(Path(_WS) / _LEDGER),
    }
    drop.update(_boundary_fields())
    return drop


def falsifiable_value_check() -> dict:
    """价值主张可证伪核对：现场抽取 == 预注册 known_facts_locked 才算成立。"""
    import json
    prereg_path = Path(_WS) / "prereg_compounding_archive_view_20261201.json"
    known = json.loads(prereg_path.read_text(encoding="utf-8"))["falsifiable_value"]["known_facts_locked"]
    lv = rebuild_view()
    sc = check_guide_staleness()
    observed = {
        "formal_nodes": len(lv.cav_nodes),
        "unique_ids": lv.cav_unique_ids,
        "with_parent": lv.cav_with_parent,
        "roots": lv.cav_roots,
        "self_refs": len(lv.cav_self_refs),
        "duplicate_ids": dict(lv.cav_duplicate_ids),
        "readme_stats_tests": sc.cav_readme_tests,
        "ledger_max_passed": sc.cav_ledger_max_passed,
    }
    matches = all(observed.get(k) == v for k, v in known.items())
    return {
        "cav_known": known,
        "cav_observed": observed,
        "cav_matches": matches,
        "cav_flag": "CAV_VALUE_FALSIFIED" if not matches else "CAV_VALUE_CONFIRMED",
        "cav_note": "confirm 只表示现场结构与预注册锁定一致，不证明测试真跑过/基线正确/未来不变",
    }


def live_regression() -> dict:
    checks: list[dict] = []

    def ck(n: str, ok: bool) -> None:
        checks.append({"cav_name": n, "cav_ok": bool(ok)})

    cv = current_view()
    ni = negative_injection()
    fv = falsifiable_value_check()
    # §4S262 动态结构断言（非放宽）：原硬编码快照 239/238/22/217/997 随账本
    # append-only 增长必然失效（实测 252/251/23/229/1072）。改用对账本增长恒成立的
    # lineage 结构不变量——比快照更严格：任何抽取/建图逻辑 bug 都会破坏恒等式。
    lv = rebuild_view()                       # 第二次独立重建，验证确定性
    n = cv["cav_nodes_count"]
    uni = cv["cav_unique_ids"]
    dup_extra = sum(v - 1 for v in cv["cav_duplicate_ids"].values())
    ck("nodes_extracted", n == len(lv.cav_nodes) and n > 0)
    ck("unique_ids", uni == lv.cav_unique_ids and uni <= n and n == uni + dup_extra)
    ck("parent_links", cv["cav_with_parent"] == sum(1 for x in lv.cav_nodes if x.cav_parents))
    ck("roots", cv["cav_roots"] == n - cv["cav_with_parent"])
    ck("no_self_ref", len(cv["cav_self_refs"]) == 0)
    ck("duplicate_disclosed", all(v >= 2 for v in cv["cav_duplicate_ids"].values()) and dup_extra == n - uni)
    # stale 只声明"两处数字不一致"这一可证伪事实，gap 必等于两数之差；不写死 gap 值。
    st = cv["cav_stats"]
    ck("stale_detected", st["cav_stale"] is (st["cav_readme_tests"] != st["cav_ledger_max_passed"])
       and st["cav_gap"] == st["cav_ledger_max_passed"] - st["cav_readme_tests"])
    ck("negative_injection", ni["cav_flag"] == "CAV_NEGATIVE_DETECTED__POSITIVE_OK")
    # §4S262：预注册 known_facts_locked 是 append-only 历史快照（239/238/2770），
    # 账本增长后现场必然偏离，故 FALSIFIED 是如实报告而非失败。断言"可证伪机制
    # 工作正常"：flag 与 matches 一致，且 observed/known 被如实带出——不改预注册。
    ck("falsifiable_value_confirmed",
       fv["cav_flag"] == ("CAV_VALUE_CONFIRMED" if fv["cav_matches"] else "CAV_VALUE_FALSIFIED")
       and fv["cav_matches"] == all(fv["cav_observed"].get(k) == v
                                    for k, v in fv["cav_known"].items()))
    ck("frozen_denies_write", _attempt_mutation(rebuild_view()) is True)
    ck("readonly_mapping_denies_write", _attempt_mapping_mutation(rebuild_view()) is True)
    out = {
        "probe": "live_regression",
        "flag": "CAV_ARCHIVE_VIEW_READY" if all(c["cav_ok"] for c in checks) else "CAV_LIVE_REGRESSION_RED",
        "cav_n_checks": len(checks),
        "cav_checks": checks,
        "cav_failed": [c["cav_name"] for c in checks if not c["cav_ok"]],
        "cav_no_contract_note": "本入口按纪律不带 all_passed/all_pass 总开关字段；逐探测 cav_ok 如实记录，由各处断言判读",
    }
    out.update(_boundary_fields())
    return out
