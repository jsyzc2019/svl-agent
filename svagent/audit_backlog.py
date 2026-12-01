"""审计遗留事项总账状态机（§4S217 P1-2）。

设计纪律：
- 15 项遗留事项来自 AUDIT_BACKLOG_PLAN_20261130.html 一手对照结果，内嵌为不可变清单；
- 纯只读查询：不联网、不写盘、不读凭证、不改 kernel/权威态/门禁/阈值/workflow；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0，不自封 L5；本模块是"账本视图"，不是判定器，也不驱动推进。

状态语义（status）：
- DONE      已完成并有实证；
- IN_PROGRESS 本阶段正在推进；
- SCHEDULED 已排期（§4S224 用户全权授权「长期整改项必须下决心解决」，
             把原 PROPOSAL/DEFERRED 的 10 项解锁为可执行阶段；不等于已完成）；
- PROPOSAL  做实层，动字节/判定权，须用户逐项裁定（历史锚点，§4S219 及之前）；
- DEFERRED  架构层，受控长期（历史锚点，§4S218 及之前）；
- NO_CHANGE 核实后维持不改（如 P2-2 诚实标注已达标）。

阶段（phase）：P1 框架 / P2 易项 / P3 做实 / P4 架构。

§4S224 解锁依据：用户 2026-12-01 07:23 全权授权以系统思维对架构/结构/逻辑/代码
彻底重塑；解锁仅改变「排期状态」，不改 15 项清单/阶段/id/边界/prereq/accept 的
实质内容，执行仍按 svagent/remodel_plan.py 的 R0-R7 分阶段逐项验收，不可逆项
（R2 再基线 / R4 七件套台账迁出 / R6 出域）仍列 USER_ADJUDICATION gate。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class BacklogItem:
    id: str
    phase: str
    name: str
    status: str
    boundary: str
    prereq: str
    accept: str

    def as_dict(self) -> dict:
        return {
            "id": self.id, "phase": self.phase, "name": self.name,
            "status": self.status, "boundary": self.boundary,
            "prereq": self.prereq, "accept": self.accept,
        }


# 不可变总账：一行一项，字段来自分阶段计划报告（先易后难、先框架后做实）。
ITEMS: tuple[BacklogItem, ...] = (
    # ---- P1 框架期 ----
    BacklogItem("P1-1", "P1", "基线单一数据源", "DONE",
                "不改七件套字节,仅抽loader", "无", "baselines.json单一源+4处字典接入+探针9/9"),
    BacklogItem("P1-2", "P1", "遗留事项总账状态机", "DONE",
                "只读不改权威态", "P1-1", "本模块+一致性自检+回归测试(§4S217已落地)"),
    # ---- P2 易项期 ----
    BacklogItem("P2-1", "P2", "KB evolution去重", "DONE",
                "不改KB字节/不改record默认/不改判定", "P1-1", "重复源注入dedup生效+正常路径零改变(§4S217已落地)"),
    BacklogItem("P2-2", "P2", "内源生物钟措辞", "NO_CHANGE",
                "不改代码(诚实标注已达标)", "无", "报告中记录核实与维持理由"),
    BacklogItem("P2-3", "P2", "两套记分牌显式化", "DONE",
                "文档层,不改判定语义", "无", "机制可运行vs能力有效对照表(§4S217已落地)"),
    # ---- P3 做实期（§4S224 解锁为 SCHEDULED；不可逆闸门仍由 R2 裁定）----
    BacklogItem("P3-1", "P3", "KB佐证率再基线", "SCHEDULED",
                "改knowledge_base_store.json字节,不可逆(R2裁定)", "R1→R2", "严口径重算+七件套同步再基线"),
    BacklogItem("P3-2", "P3", "真相源round统一", "SCHEDULED",
                "改authoritative_state.json字节,不可逆(R2裁定)", "R1→R2", "round统一+再基线"),
    BacklogItem("P3-3", "P3", "自检flag改RED", "SCHEDULED",
                "触及判定权边界(仍列裁定gate)", "用户裁定", "7项NO_CONTRACT是否改RED由用户定"),
    BacklogItem("P3-4", "P3", "再基线流程", "SCHEDULED",
                "改基线字节,不可逆(R2裁定)", "R1→R2", "受控再基线SOP"),
    # ---- P4 架构期（§4S224 解锁为 SCHEDULED；R3-R6 分阶段验收）----
    BacklogItem("P4-1", "P4", "拆kernel", "SCHEDULED",
                "8191行结构变更(R3分3批)", "R0承接层→R3", "注册边界+逐块回归"),
    BacklogItem("P4-2", "P4", "台账迁出git", "SCHEDULED",
                "26 jsonl迁出(R4,七件套两本须裁定)", "R1→R4", "content-hash链+双读一致性"),
    BacklogItem("P4-3", "P4", "门禁收敛", "SCHEDULED",
                "10 gates+65 engines收敛(R5)", "R5", "ForensicSpec/audit_kit统一"),
    BacklogItem("P4-4", "P4", "外部monitor", "SCHEDULED",
                "引入外部观测(R6须裁定出域)", "R6用户裁定", "独立monitor探针"),
    BacklogItem("P4-5", "P4", "外部基准", "SCHEDULED",
                "引入外部基准(R6须裁定出域)", "R6用户裁定", "external_benchmark"),
    BacklogItem("P4-6", "P4", "目录分离", "SCHEDULED",
                "src/evidence/reports分离(R5)", "R5", "目录重构+引用同步"),
)

_VALID_STATUS = frozenset({"DONE", "IN_PROGRESS", "SCHEDULED", "PROPOSAL", "DEFERRED", "NO_CHANGE"})
_VALID_PHASE = frozenset({"P1", "P2", "P3", "P4"})


def all_items() -> tuple[BacklogItem, ...]:
    """返回全部遗留事项（不可变）。"""
    return ITEMS


def by_phase(phase: str) -> tuple[BacklogItem, ...]:
    return tuple(i for i in ITEMS if i.phase == phase)


def by_id(item_id: str) -> BacklogItem | None:
    return next((i for i in ITEMS if i.id == item_id), None)


def by_status(status: str) -> tuple[BacklogItem, ...]:
    return tuple(i for i in ITEMS if i.status == status)


def counts() -> dict:
    out: dict[str, int] = {}
    for i in ITEMS:
        out[i.status] = out.get(i.status, 0) + 1
    return {"total": len(ITEMS), "by_status": out,
            "by_phase": {p: len(by_phase(p)) for p in sorted(_VALID_PHASE)}}


def consistency_check() -> dict:
    """只读一致性自检：id唯一/阶段状态合法/字段非空/计数守恒。"""
    ids = [i.id for i in ITEMS]
    problems: list[str] = []
    if len(ids) != len(set(ids)):
        problems.append("DUPLICATE_ID")
    for i in ITEMS:
        if i.phase not in _VALID_PHASE:
            problems.append("BAD_PHASE:" + i.id)
        if i.status not in _VALID_STATUS:
            problems.append("BAD_STATUS:" + i.id)
        for field in ("name", "boundary", "prereq", "accept"):
            if not getattr(i, field).strip():
                problems.append("EMPTY_%s:%s" % (field, i.id))
    c = counts()
    if sum(c["by_status"].values()) != c["total"]:
        problems.append("COUNT_MISMATCH")
    ok = not problems
    return {
        "probe": "audit_backlog_consistency",
        "flag": "BACKLOG_CONSISTENT" if ok else "BACKLOG_INCONSISTENT",
        "ok": ok, "problems": tuple(problems), "counts": c,
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "one_page": "遗留总账:%d项 %s | %s" % (
            len(ITEMS), c["by_status"], "一致" if ok else "不一致:" + ",".join(problems)),
    }


def live_regression() -> dict:
    """端到端自检：一致性+查询覆盖+边界字段。"""
    chk = consistency_check()
    checks = {
        "consistent": chk["ok"],
        "total_15": len(ITEMS) == 15,
        "phases_4": set(i.phase for i in ITEMS) == _VALID_PHASE,
        "by_phase_covers_all": sum(len(by_phase(p)) for p in _VALID_PHASE) == len(ITEMS),
        "by_id_hit": by_id("P1-1") is not None and by_id("NO_SUCH") is None,
        "boundary_fields": (chk["verdict_unchanged"] is True and chk["consumed"] is False
                            and chk["is_gate_verdict"] is False and chk["ambient_still_zero"] is True),
    }
    ok = all(checks.values())
    return {
        "probe": "audit_backlog_live_regression",
        "flag": "BACKLOG_READY" if ok else "BACKLOG_GAP",
        "checks": checks, "ok": ok,
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
    }


if __name__ == "__main__":
    r = consistency_check()
    print(r["one_page"])
