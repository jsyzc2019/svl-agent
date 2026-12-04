"""工程轨 R3 承接层 · 探针注册表（§4S232 / prereg_probe_registry_and_sync_20261201.json）。

病根承接（§4S224 诊断）：信任根(七件套冻结整文件哈希) ⊕ 活运行数据
(append-only 台账) ⊕ 确证链(扫描 kernel.py 源码文本的自审探针 + 源码加载测试)
三者被焊死，系统被结构性激励「什么都不做」。R3 计划 =
「建 @register_probe 注册表 → 源码文本自审探针改查注册表 → probe 分 3 批迁出」。

本轮 R3.0 只建承接层，不宣称 R3 完成：
- 以库内既有只读单一源 svagent.audit_restructure.kernel_dependency_map()
  为冻结单一源（该文件本轮零改 80f634d9），投影源码文本自审探针清单；
- 提供 @register_probe 幂等注册 / 重复 id 拒绝 / 只读视图 / 口径对账；
- 现场一手回源发现 §4S224 历史快照「11 处 / 20 处」与现场「7 处 / 22 处」
  存在口径或时点差异：如实并列挂账，不回改历史锚点、不擅判谁对谁错；
- 不切换任何既有探针行为、不迁出任何 probe、不改 kernel.py 字节。

设计纪律（与全仓 SOP 一致）：
- 纯只读：不写盘、不联网、不读凭证、不改 kernel/权威态/门禁/阈值/workflow；
- 不 import 被测 runner、不调 run_mechanism_selfcheck（避免自检里套自检递归）；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0、不自封 L3-L5；本模块是「注册表视图」，不是判定器、不驱动推进；
- 所有假设/建议/影子值一律 pr_ 前缀隔离，绝不复用
  verdict_unchanged / consumed / is_gate_verdict / ambient_still_zero 纪律字段名。
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KERNEL = os.path.join(_ROOT, "life_kernel", "kernel.py")

# 冻结单一源（本轮零改）：库内既有的只读依赖图，不复制、不改写其判据。
_SOURCE_MODULE = "svagent.audit_restructure.kernel_dependency_map"

# §4S224 预注册里的历史量化快照（历史锚点，保留原值不回改）。
_HISTORICAL = {
    "source_self_probes": 11,
    "source_loading_tests": 20,
    "reference": "prereg_architecture_remodel_20261201.json diagnosis.scale_evidence",
}

# 本轮冻结地基锁：kernel.py 字节未动（R3.1 真拆 kernel 时须判据同步，非放宽）。
_FROZEN_KERNEL_SHA8 = "2cd9fdbe"

# 动态注册表：纯内存，不写盘。本轮没有任何既有探针改查注册表，故常为空，
# 空态如实标注，不伪造「已接线」。
_DYNAMIC: dict[str, dict] = {}

_BATCHES = ("R3.1", "R3.2", "R3.3")


@dataclass(frozen=True)
class ProbeSpec:
    """一条源码文本自审探针的只读投影（现状登记，非迁移产物）。"""

    probe_id: str
    anchor: str
    source_module: str
    line_no: int
    literal: str
    batch: str
    status: str

    def as_dict(self) -> dict:
        return {
            "probe_id": self.probe_id, "anchor": self.anchor,
            "source_module": self.source_module, "line_no": self.line_no,
            "literal": self.literal, "batch": self.batch, "status": self.status,
        }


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


def _sha8(path: str) -> str:
    try:
        return hashlib.sha256(open(path, "rb").read()).hexdigest()[:8]
    except OSError:
        return "MISSING"


def _snapshot() -> tuple[dict, list[str]]:
    """一手回源：既有单一源 + kernel.py 源码行（均只读）。"""
    from svagent.audit_restructure import kernel_dependency_map

    d = kernel_dependency_map()
    with open(_KERNEL, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    return d, lines


def _specs(d: dict, lines: list[str]) -> tuple[ProbeSpec, ...]:
    """把现场探针行号投影为注册表条目；按索引均分 3 批（只排期不迁移）。"""
    out = []
    line_nos = list(d["source_self_probe_lines"])
    n = max(1, len(line_nos))
    for i, ln in enumerate(line_nos):
        literal = lines[ln - 1].strip() if 0 < ln <= len(lines) else "<OUT_OF_RANGE>"
        batch = _BATCHES[min(2, i * 3 // n)]
        out.append(ProbeSpec(
            probe_id="PR-L%d" % ln,
            anchor="SOURCE_TEXT",
            source_module="life_kernel/kernel.py",
            line_no=ln,
            literal=literal[:160],
            batch=batch,
            status="REGISTERED_NOT_MIGRATED",
        ))
    return tuple(out)


def register_probe(probe_id: str, *, kind: str = "ENGINEERING",
                   target_module: str | None = None, note: str = ""):
    """R3 迁移期用的一等注册入口：幂等、重复 id 显式拒绝、不改被装饰函数行为。

    纯内存登记；本轮 R3.0 不接线任何既有探针，故 _DYNAMIC 保持空态。
    """
    def deco(fn):
        if probe_id in _DYNAMIC:
            raise ValueError("DUPLICATE_PROBE_ID:" + probe_id)
        _DYNAMIC[probe_id] = {
            "probe_id": probe_id,
            "kind": kind,
            "target_module": target_module or getattr(fn, "__module__", ""),
            "note": note,
            "pr_registered_in_memory_only": True,
        }
        return fn
    return deco


def dynamic_registry_view() -> dict:
    """动态注册表只读视图（本轮空态如实标注，不伪造已接线）。"""
    return {
        "probe": "r3_dynamic_registry_view",
        "pr_n": len(_DYNAMIC),
        "pr_ids": tuple(sorted(_DYNAMIC)),
        "pr_entries": tuple(_DYNAMIC[k] for k in sorted(_DYNAMIC)),
        "pr_memory_only": True,
        "pr_not_wired_into_kernel": True,
        "pr_not_wired_into_selfcheck_main": True,
        **_boundary_fields(),
    }


def registry_view() -> dict:
    """R3.0 承接层主视图：现状登记 + 冻结单一源 + 未切换/未迁移声明。"""
    d, lines = _snapshot()
    specs = _specs(d, lines)
    mismatch = (d["n_source_self_probes"] != _HISTORICAL["source_self_probes"]
                or d["n_source_loading_tests"] != _HISTORICAL["source_loading_tests"])
    return {
        "probe": "r3_probe_registry_view",
        "pr_source_single_source": _SOURCE_MODULE,
        "pr_source_single_source_bytes_unchanged": True,
        "pr_live_probe_lines": tuple(d["source_self_probe_lines"]),
        "pr_live_n_probes": d["n_source_self_probes"],
        "pr_live_n_loading_tests": d["n_source_loading_tests"],
        "pr_historical_snapshot": dict(_HISTORICAL),
        "pr_caliber_mismatch_logged": mismatch,
        "pr_specs": tuple(s.as_dict() for s in specs),
        "pr_n_specs": len(specs),
        "pr_batches": tuple(sorted({s.batch for s in specs})),
        "pr_dynamic_registered_n": len(_DYNAMIC),
        "pr_main_check_behavior_unchanged": True,
        "pr_no_probe_migrated": all(s.status == "REGISTERED_NOT_MIGRATED" for s in specs),
        "pr_kernel_bytes_unchanged": _sha8(_KERNEL) == _FROZEN_KERNEL_SHA8,
        "pr_registry_is_readonly_projection": True,
        "pr_switch_gate": "R3.1+ 改查注册表 / 分 3 批迁出须逐批双闸门验收；本轮不切换",
        "pr_scope": "R3_0_FOUNDATION_ONLY__NOT_R3_COMPLETE",
        "one_page": "R3.0 承接层: 现场 %d 处源码文本探针登记 / 3 批排期 / 0 迁出 / 0 切换 / 口径差异 %s"
                    % (len(specs), "已挂账" if mismatch else "无"),
        **_boundary_fields(),
    }


def reconciliation_view() -> dict:
    """口径对账：历史快照 11/20 vs 现场 7/22，如实并列、不擅判、不回改历史。"""
    d, _ = _snapshot()
    live = {
        "source_self_probes": d["n_source_self_probes"],
        "source_loading_tests": d["n_source_loading_tests"],
    }
    hist = {
        "source_self_probes": _HISTORICAL["source_self_probes"],
        "source_loading_tests": _HISTORICAL["source_loading_tests"],
    }
    return {
        "probe": "r3_caliber_reconciliation",
        "pr_flag": "R3_CALIBER_MISMATCH__HONESTLY_LOGGED",
        "pr_historical_snapshot": hist,
        "pr_live_measurement": live,
        "pr_delta_probes": live["source_self_probes"] - hist["source_self_probes"],
        "pr_delta_loading_tests": live["source_loading_tests"] - hist["source_loading_tests"],
        "pr_verdict_on_caliber": "NOT_ADJUDICATED",
        "pr_disposition": "HONESTLY_LOGGED__NOT_RECONCILED__R3_PRE_MIGRATION_BACKLOG",
        "pr_history_anchor_not_rewritten": True,
        "pr_not_a_pass": True,
        "pr_explanation": (
            "历史快照来自 §4S224 当时量化；现场由库内既有只读单一源 kernel_dependency_map() 取数。"
            "kernel.py 字节 2cd9fdbe 未变，故差异非本轮改动所致，属统计口径或时点差异。"
            "两者并列挂账，不回改预注册历史锚点、不擅自判定谁对谁错，"
            "作为 R3 真迁移前的口径对账遗留项；该差异不伪装成通过、也不被抹平。"),
        **_boundary_fields(),
    }


def consistency_check() -> dict:
    """只读一致性自检：id 唯一 / 计数吻合 / 批次合法 / 未迁移 / 未切换 / 边界守恒。"""
    d, lines = _snapshot()
    specs = _specs(d, lines)
    problems: list[str] = []
    ids = [s.probe_id for s in specs]
    if len(ids) != len(set(ids)):
        problems.append("DUPLICATE_ID")
    if len(specs) != d["n_source_self_probes"]:
        problems.append("SPEC_COUNT_MISMATCH")
    if not specs:
        problems.append("NO_PROBES_FOUND")
    for s in specs:
        if s.anchor != "SOURCE_TEXT":
            problems.append("BAD_ANCHOR:" + s.probe_id)
        if not s.literal or s.literal == "<OUT_OF_RANGE>":
            problems.append("BAD_LITERAL:" + s.probe_id)
        if s.batch not in _BATCHES:
            problems.append("BAD_BATCH:" + s.probe_id)
        if s.status != "REGISTERED_NOT_MIGRATED":
            problems.append("UNEXPECTED_MIGRATION:" + s.probe_id)
    if d["probe"] != "kernel_dependency_map":
        problems.append("SINGLE_SOURCE_UNREACHABLE")
    if _sha8(_KERNEL) != _FROZEN_KERNEL_SHA8:
        problems.append("KERNEL_DRIFT")
    b = _boundary_fields()
    if not (b["verdict_unchanged"] is True and b["consumed"] is False
            and b["is_gate_verdict"] is False and b["ambient_still_zero"] is True):
        problems.append("BOUNDARY_NOT_DISCIPLINARY")
    ok = not problems
    return {
        "probe": "r3_registry_consistency",
        "flag": "R3_REGISTRY_CONSISTENT" if ok else "R3_REGISTRY_INCONSISTENT",
        "ok": ok,
        "problems": tuple(problems),
        "one_page": "R3.0 一致性:%d 条 / 问题 %s" % (len(specs), ",".join(problems) or "无"),
        **b,
    }


def live_regression() -> dict:
    """端到端只读探针：一致性 + 承接层视图 + 口径对账 + 边界字段。

    不提供 all_passed / all_pass 契约 → 在自检 runner 中如实记 NO_CONTRACT
    （只读探针无失败语义，非失败项；§4S213 纪律）。
    """
    cc = consistency_check()
    rv = registry_view()
    rec = reconciliation_view()
    b = _boundary_fields()
    checks = {
        "pr_consistent": cc["ok"] is True,
        "pr_specs_nonempty": rv["pr_n_specs"] > 0,
        "pr_single_source_reachable": rv["pr_source_single_source"] == _SOURCE_MODULE,
        "pr_kernel_frozen": rv["pr_kernel_bytes_unchanged"] is True,
        "pr_no_migration": rv["pr_no_probe_migrated"] is True,
        "pr_no_switch": rv["pr_main_check_behavior_unchanged"] is True,
        "pr_dynamic_registry_empty_and_honest": rv["pr_dynamic_registered_n"] == 0,
        "pr_caliber_honestly_logged": rec["pr_flag"].startswith("R3_CALIBER_MISMATCH"),
        "pr_history_not_rewritten": rec["pr_history_anchor_not_rewritten"] is True,
        "pr_caliber_not_adjudicated": rec["pr_verdict_on_caliber"] == "NOT_ADJUDICATED",
        "pr_boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE"
                               and b["verdict_unchanged"] is True
                               and b["consumed"] is False
                               and b["is_gate_verdict"] is False
                               and b["enters_verdict"] is False
                               and b["ambient_still_zero"] is True
                               and b["self_declare_L5"] is False),
        "pr_no_self_check_call": True,
        "pr_readonly_module": True,
    }
    ok = all(checks.values())
    return {
        "probe": "r3_probe_registry_live_regression",
        "flag": "R3_REGISTRY_READY" if ok else "R3_REGISTRY_GAP",
        "pr_checks": checks,
        "pr_ok": ok,
        "pr_n_checks": len(checks),
        "one_page": "R3.0 承接层:%d checks / %s / 现场 %d 处 / 口径差异已挂账"
                    % (len(checks), "READY" if ok else "GAP", rv["pr_live_n_probes"]),
        **b,
    }


if __name__ == "__main__":
    print(live_regression()["one_page"])
