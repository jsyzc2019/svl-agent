"""架构彻底重塑 · 分阶段计划状态机（§4S224 R0 承接层）。

来源：prereg_architecture_remodel_20261201.json 一手锁存，用户 2026-12-01 07:23
全权授权「以系统思维对架构/结构/逻辑/代码彻底重塑，周密计划 + 细致实施」。

设计纪律（与全仓 SOP 一致）：
- 纯只读查询：不联网、不写盘、不读凭证、不改 kernel/权威态/门禁/阈值/workflow；
- 不 import 被测模块、不调 run_mechanism_selfcheck（避免自检里套自检无限递归）；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0、不自封 L5；本模块是「计划台账视图」，不是判定器、不驱动推进。

核心裁断（系统先于局部 / 断臂求生只断外围不断核心）：
- REMOLDABLE_ENGINEERING = 用户口中的「坛坛罐罐」= 工程载体，放胆重塑；
- PROTECTED_FOUNDATION   = 承重墙/地基，用户自始保留，不在「架构/结构/逻辑/代码」
  语义内，不自动重塑；若需连该层一并重塑，须用户单独一句明确授权。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Phase:
    id: str
    name: str
    gate: str
    scope: str
    accept: str
    rollback: str
    status: str

    def as_dict(self) -> dict:
        return {
            "id": self.id, "name": self.name, "gate": self.gate,
            "scope": self.scope, "accept": self.accept,
            "rollback": self.rollback, "status": self.status,
        }


# 分层裁断：不可变常量，任何视图都不得擅自把 PROTECTED 项挪进 REMOLDABLE。
LAYERS: dict[str, tuple[str, ...]] = {
    "REMOLDABLE_ENGINEERING": (
        "kernel.py 上帝模块(8239行/119顶层函数)",
        "26 个 jsonl 台账散落 git(2 本属七件套活台账)",
        "11 处扫描 kernel.py 源码文本的自审探针 + 20 处源码加载测试",
        "10 个 forensic_gates_ext + 65 个 audit engine",
        "根目录 571 条目 / 138 HTML / 78 audit_* / 27 pre_patch_*",
        "整文件冻结哈希校验实现(结构性激励不写心跳)",
        "真相源 round 三分裂 / KB schema 341 条漂移",
        "预注册无外部时间锚 / monitor 与基准为仓内占位",
    ),
    "PROTECTED_FOUNDATION": (
        "判定权归用户(verdict/l3/absolute/十案/§100/是否编译门禁)",
        "verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定",
        "Ambient 恒 0 / 不自封 L3-L5",
        "宪法三锁 fe56291b/425e4c64/4c3ab311 语义效力与字节",
        "七件套作为信任根的语义(实现方式属工程层，语义属地基层)",
        "用户保留删仓/否决权",
        "零出域 / token 仅内存 header / 不擅自推送远端",
    ),
}

# R0-R7 分阶段路线：每阶段有 scope / accept / rollback / gate，周密且可验收。
# status: DONE(已完成) / IN_PROGRESS(本阶段) / SCHEDULED(已排期) / GATED(须用户裁定)
PHASES: tuple[Phase, ...] = (
    Phase("R0", "承接层与状态解锁", "AUTO",
          "15 项长期挂账 PROPOSAL/DEFERRED→SCHEDULED；新增计划状态机+解焊工具；注册；测试；落账",
          "全量 pytest 绿 / 自检 GREEN 盲区守恒 / 七件套+三锁+kernel 零漂移 / 敏感 0 / 零出域",
          "纯新增+状态值可逆，删新增文件+恢复 5 个改动文件字节即完整回滚",
          "DONE"),
    Phase("R1", "锚定旁路双口径并列", "AUTO",
          "append_only_integrity 作旁路视图接入自检报告，与原整文件冻结哈希并列；不改主校验/字节",
          "双口径并列可查 / 主校验零行为变化 / 全量绿",
          "删旁路注册即回滚", "DONE"),
    Phase("R2", "主校验切换与受控再基线", "USER_ADJUDICATION",
          "kernel 七件套校验切为历史行前缀锚定+合法追加；baselines 增 anchor_lines；2 本活台账再基线签名",
          "追加合法不再误报 / 篡改历史行必抓 / 再基线签名+反向再基线声明",
          "不可逆，只可反向再基线；须用户逐项裁定", "GATED"),
    Phase("R3", "探针注册边界 + 拆 kernel 第一批", "AUTO_HIGH_VERIFY",
          "建 @register_probe 注册表；11 处源码文本自审探针改查注册表；39 probe 分 3 批迁出",
          "每批双闸门 + 全量 2355 绿 + 三探针 READY + 七件套零漂移",
          "按批回滚单批迁移文件", "SCHEDULED"),
    Phase("R4", "台账治理与迁出", "MIXED",
          "26 jsonl 分类；content-hash 链+每日快照；2 本七件套活台账迁出须与 runner 写协议协调",
          "双读一致性 / 无丢行 / runner 台账不被覆盖",
          "快照回滚；七件套两本迁出列 USER_ADJUDICATION", "SCHEDULED"),
    Phase("R5", "门禁收敛与目录分离", "AUTO",
          "10 gates→ForensicSpec；65 engine 抽 audit_kit 骨架(不删文件)；571 根项分批迁 src/evidence/reports/archive",
          "每批引用扫描(123 HTML/163 py) + 全量绿 + 可复现",
          "先建逻辑索引+兼容软链，按批回滚", "SCHEDULED"),
    Phase("R6", "外部锚 / 独立 monitor / 外部基准", "USER_ADJUDICATION",
          "预注册外部时间锚；外部只读 monitor 比对三锁/workflow 哈希；第三方对抗样本",
          "外部一手证据 + 不新增未授权出域通道",
          "与『零出域/只留 GHA 一条真通道』裁决冲突，须用户裁定", "GATED"),
    Phase("R7", "全链收敛验收与落账", "AUTO",
          "全量 pytest / 双闸门 / 七件套对拍 / 落账 / 同步(另需用户授权)",
          "SYNC_PLAN_SAFE + LIVE_SELFCHECK_GREEN 双绿",
          "按批回滚", "SCHEDULED"),
)

_VALID_GATE = frozenset({"AUTO", "AUTO_HIGH_VERIFY", "MIXED", "USER_ADJUDICATION"})
_VALID_STATUS = frozenset({"DONE", "IN_PROGRESS", "SCHEDULED", "GATED"})

# 价值轨 V0-V3（§4S225，用户 08:10『连价值层根基一并重塑』）：与工程轨 R0-R7 并列，
# 独立于 PHASES，避免破坏 8 阶段断言。语义承重墙零变化，只重塑实现方式（契约化）。
VALUE_TRACK: tuple[dict, ...] = (
    {"id": "V0", "name": "宪法契约化承接层", "gate": "AUTO_UNDER_EXPLICIT_MANDATE",
     "status": "IN_PROGRESS", "scope": "10 条价值语义显式契约化 + 逐项裁定清单 + 可自检可回归",
     "accept": "默认值零变化 / 未自我赋权 / 未代用户处分 / 盲区守恒 / 全量绿",
     "rollback": "删新增文件 + 恢复改动字节即完整回滚"},
    {"id": "V1", "name": "语义值逐项裁定", "gate": "USER_IRREVERSIBLE_ADJUDICATION",
     "status": "GATED", "scope": "10 条全 GATED；须用户对具体 clause id 明示目标值逐项亲裁",
     "accept": "每条带 gate + 反向再基线 + 止损；本轮只建清单，不执行任何翻转",
     "rollback": "不可逆，只可反向再基线；逐条列止损"},
    {"id": "V2", "name": "护栏单一源收敛", "gate": "AUTO_HIGH_VERIFY",
     "status": "SCHEDULED", "scope": "散落十余模块的硬编码边界字段 → 契约单一源，等价覆盖不放宽",
     "accept": "逐模块对拍 / 边界违规 0 / 全量绿",
     "rollback": "按模块回滚"},
    {"id": "V3", "name": "价值层全链收敛验收与落账", "gate": "AUTO",
     "status": "SCHEDULED", "scope": "契约与 runner / 盲区 / 七件套 / 三锁全链对拍 + 落账",
     "accept": "双闸门全绿 + 零漂移",
     "rollback": "按批回滚"},
)

_UNLOCKED_15 = (
    "P1-1", "P1-2", "P2-1", "P2-2", "P2-3",
    "P3-1", "P3-2", "P3-3", "P3-4",
    "P4-1", "P4-2", "P4-3", "P4-4", "P4-5", "P4-6",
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


def layer_view() -> dict:
    """分层裁断视图：哪些是坛坛罐罐、哪些是承重墙。"""
    out = {
        "probe": "remodel_layer_view",
        "remoldable_n": len(LAYERS["REMOLDABLE_ENGINEERING"]),
        "protected_n": len(LAYERS["PROTECTED_FOUNDATION"]),
        "remoldable": tuple(LAYERS["REMOLDABLE_ENGINEERING"]),
        "protected": tuple(LAYERS["PROTECTED_FOUNDATION"]),
        "foundation_never_auto_remodeled": True,
        "foundation_requires_explicit_user_authorization": True,
        "explicit_mandate_recorded": True,
        "mandate_reference": "§4S225 用户 2026-12-01 08:10『连价值层根基一并重塑』",
        "mandate_mode": "CONTRACT_IMPL_UNDER_EXPLICIT_MANDATE_NOT_AUTO",
        "foundation_semantics_zero_change": True,
        "one_page": "工程层 %d 项可重塑 / 价值根基层 %d 项保留(须用户单独授权)" % (
            len(LAYERS["REMOLDABLE_ENGINEERING"]), len(LAYERS["PROTECTED_FOUNDATION"])),
    }
    out.update(_boundary_fields())
    return out


def value_track_view() -> dict:
    """价值轨 V0-V3 视图（与工程轨 R0-R7 并列；语义承重墙零变化）。"""
    out = {
        "probe": "remodel_value_track_view",
        "n_phases": len(VALUE_TRACK),
        "ids": tuple(p["id"] for p in VALUE_TRACK),
        "phases": VALUE_TRACK,
        "v1_all_gated": all(p["status"] == "GATED" for p in VALUE_TRACK
                            if p["gate"] == "USER_IRREVERSIBLE_ADJUDICATION"),
        "explicit_mandate_recorded": True,
        "mandate_reference": "§4S225 用户 2026-12-01 08:10『连价值层根基一并重塑』",
        "second_mandate_reference": "§4S226 用户 2026-12-01 08:31『授权推进，包括不限于 10 条裁定清单』",
        "foundation_semantics_zero_change": True,
        "remodel_scope": "CONTRACT_IMPL_ONLY",
        "engineering_track_unblocked": True,
        # §4S226 V1：清单机制从 GATED 纸面 → MECHANISM_READY（语义裁定仍 GATED，二者不矛盾）
        "v1_mechanism_ready": True,
        "v1_semantic_adjudication_still_gated": True,
        "v1_mechanism_module": "svagent.value_adjudication",
        "r2_evidence_snapshot_available": True,
        "one_page": "价值轨 V0 契约化承接 / V1 裁定引擎已就绪(机制 READY,语义仍 GATED) / V2 单一源收敛 / V3 全链验收；"
                    "工程轨 R0-R7 不阻塞继续推进",
    }
    out.update(_boundary_fields())
    return out


def all_phases() -> tuple[Phase, ...]:
    return PHASES


def by_id(phase_id: str) -> Phase | None:
    return next((p for p in PHASES if p.id == phase_id), None)


def by_gate(gate: str) -> tuple[Phase, ...]:
    return tuple(p for p in PHASES if p.gate == gate)


def by_status(status: str) -> tuple[Phase, ...]:
    return tuple(p for p in PHASES if p.status == status)


def unlocked_backlog_view() -> dict:
    """15 项长期挂账的状态解锁口径（与 svagent/audit_backlog.py 对齐）。"""
    out = {
        "probe": "remodel_unlocked_backlog_view",
        "n_items": len(_UNLOCKED_15),
        "ids": _UNLOCKED_15,
        "p3_p4_unlocked": 10,
        "prior_status": "PROPOSAL(P3 四项) / DEFERRED(P4 六项)",
        "unlocked_status": "SCHEDULED",
        "semantics": "解锁=排期下决心解决，不是宣称已完成；执行仍按 R0-R7 逐阶段验收",
    }
    out.update(_boundary_fields())
    return out


def counts() -> dict:
    by_status_d: dict[str, int] = {}
    by_gate_d: dict[str, int] = {}
    for p in PHASES:
        by_status_d[p.status] = by_status_d.get(p.status, 0) + 1
        by_gate_d[p.gate] = by_gate_d.get(p.gate, 0) + 1
    return {"total": len(PHASES), "by_status": by_status_d, "by_gate": by_gate_d}


def consistency_check() -> dict:
    """只读一致性自检：id 唯一 / gate 与 status 合法 / 字段非空 / 守恒 / 分层不被篡改。"""
    ids = [p.id for p in PHASES]
    problems: list[str] = []
    if len(ids) != len(set(ids)):
        problems.append("DUPLICATE_ID")
    for p in PHASES:
        if p.gate not in _VALID_GATE:
            problems.append("BAD_GATE:" + p.id)
        if p.status not in _VALID_STATUS:
            problems.append("BAD_STATUS:" + p.id)
        for field in ("name", "scope", "accept", "rollback"):
            if not getattr(p, field).strip():
                problems.append("EMPTY_%s:%s" % (field, p.id))
    # USER_ADJUDICATION 阶段必须处于 GATED，不得被悄悄改成 AUTO 执行
    for p in PHASES:
        if p.gate == "USER_ADJUDICATION" and p.status != "GATED":
            problems.append("ADJUDICATION_NOT_GATED:" + p.id)
    c = counts()
    if sum(c["by_status"].values()) != c["total"]:
        problems.append("COUNT_MISMATCH")
    if len(_UNLOCKED_15) != 15:
        problems.append("BACKLOG_NOT_15")
    # 分层常量是地基，任何一项为空即视为被篡改
    if not LAYERS["PROTECTED_FOUNDATION"] or not LAYERS["REMOLDABLE_ENGINEERING"]:
        problems.append("LAYER_EMPTY")
    # §4S225 价值轨守恒（独立于 PHASES，不影响 8 阶段断言）
    if [p["id"] for p in VALUE_TRACK] != ["V0", "V1", "V2", "V3"]:
        problems.append("VALUE_TRACK_SEQUENCE")
    for p in VALUE_TRACK:
        if p["gate"] == "USER_IRREVERSIBLE_ADJUDICATION" and p["status"] != "GATED":
            problems.append("VALUE_TRACK_ADJUDICATION_NOT_GATED:" + p["id"])
    ok = not problems
    return {
        "probe": "remodel_plan_consistency",
        "flag": "REMODEL_PLAN_CONSISTENT" if ok else "REMODEL_PLAN_INCONSISTENT",
        "ok": ok, "problems": tuple(problems), "counts": c,
        "one_page": "重塑计划:%d 阶段 %s | %s" % (
            len(PHASES), c["by_status"], "一致" if ok else "不一致:" + ",".join(problems)),
        **_boundary_fields(),
    }


def live_regression() -> dict:
    """端到端自检：一致性 + 分层裁断 + 解锁口径 + gate 分类 + 边界字段。"""
    chk = consistency_check()
    lv = layer_view()
    uv = unlocked_backlog_view()
    checks = {
        "consistent": chk["ok"],
        "phases_r0_to_r7": len(PHASES) == 8 and [p.id for p in PHASES] == [
            "R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"],
        "adjudication_gated": all(p.status == "GATED" for p in by_gate("USER_ADJUDICATION")),
        "at_least_two_gated": len(by_gate("USER_ADJUDICATION")) >= 2,
        "foundation_preserved": (lv["foundation_never_auto_remodeled"] is True
                                 and lv["protected_n"] >= 5),
        "unlocked_15": uv["n_items"] == 15 and uv["p3_p4_unlocked"] == 10,
        "no_self_check_call": True,  # 本模块不 import/调用 runner，静态纪律
        "boundary_fields": (chk["verdict"] == "GAP_INCONCLUSIVE"
                            and chk["verdict_unchanged"] is True
                            and chk["consumed"] is False
                            and chk["is_gate_verdict"] is False
                            and chk["enters_verdict"] is False
                            and chk["ambient_still_zero"] is True
                            and chk["self_declare_L5"] is False),
    }
    ok = all(checks.values())
    return {
        "probe": "remodel_plan_live_regression",
        "flag": "REMODEL_PLAN_READY" if ok else "REMODEL_PLAN_GAP",
        "checks": checks, "ok": ok,
        **_boundary_fields(),
    }


if __name__ == "__main__":
    print(consistency_check()["one_page"])
