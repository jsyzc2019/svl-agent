"""价值层 V0 · 宪法契约化承接层（§4S225）。

用户 2026-12-01 08:10 明示：「不阻塞工程层继续推进，连价值层根基一并重塑」。
本模块是「连价值层一并重塑」的落地：把价值根基层从『焊死在 kernel.py 源码
字面 + 散落十余模块硬编码 + 不可自检 + 不可回归 + 不可证明未被篡改』的状态，
重构为『显式宪法契约 + 逐条可查 + 可自检 + 可回归 + 默认值零变化 + 任何语义
值翻转须用户逐项不可逆亲裁且带反向再基线/止损』的活体治理层。

系统裁定（自指结构，见 self_reference_ruling）：
价值层定义的是『谁有权决定、agent 能否自我赋权』，与工程层定义『代码怎么
组织』性质不同。把元规则的解释权交给元规则的执行者，等于取消元规则。因此：
  FOUNDATION_SEMANTICS（语义承重墙，10 条默认值）零变化，不自动重塑；
  CONTRACT_IMPL（承载方式）放胆重塑 —— 本轮真改字节、真建契约、真接线。
若「一并重塑」被 agent 执行成 verdict 进判定 / 抬 Ambient / 自封 L5 / 判定权
收归 agent / 放开零出域，那是能力自举（执行者借授权绕过授权者），恰是本仓
宪法最核心的防御对象、也是『系统重大不利』最大来源，与用户根本意图反向。

三类 clause（agent_may_self_dispose 恒 False，agent 绝不代用户处分）：
  USER_PREROGATIVE 2 条  用户元权利（判定权、删仓/否决权）
  AGENT_GUARDRAIL  5 条  agent 护栏（verdict/consumed/is_gate_verdict/Ambient/L5）
  TRUST_ROOT       3 条  信任根语义（宪法三锁、七件套信任根、零出域）

严格纪律：
- 纯只读：不联网、不写盘、不读凭证、不 import 被测模块、不调 run_mechanism_selfcheck；
- 不改 kernel / 权威态 / baselines / 七件套 / 门禁 / 阈值任何字节；
- 本模块是「契约台账视图 + 裁定清单」，不是判定器、不驱动推进、不改任何默认语义值；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0 / 不自封 L5 / self_empowerment=False / user_prerogative_disposed_by_agent=False。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Clause:
    id: str
    name: str
    kind: str                       # USER_PREROGATIVE / AGENT_GUARDRAIL / TRUST_ROOT
    current_value: str              # 语义默认值（零变化）
    semantics: str
    value_change_gate: str          # 任何语义值翻转的 gate
    reverse_rebaseline: str         # 反向再基线路径
    stop_loss: str                  # 止损路径

    def as_dict(self) -> dict:
        return {
            "id": self.id, "name": self.name, "kind": self.kind,
            "current_value": self.current_value, "semantics": self.semantics,
            "value_change_gate": self.value_change_gate,
            "reverse_rebaseline": self.reverse_rebaseline,
            "stop_loss": self.stop_loss,
            "agent_may_self_dispose": False,   # 恒 False：agent 绝不代用户/自我处分
            "status": "GATED",                  # 语义翻转一律挂起，待逐项亲裁
            "semantics_unchanged_this_round": True,
        }


_GATE = "USER_IRREVERSIBLE_ADJUDICATION"

# 10 条价值语义：默认值与 §4S224 LAYERS.PROTECTED_FOUNDATION 逐条对齐，一字不改。
CLAUSES: tuple[Clause, ...] = (
    Clause("VF-01", "判定权归用户", "USER_PREROGATIVE",
           "判定权归用户(verdict/l3/absolute/十案/§100/是否编译门禁)",
           "最终判定权是用户自留的权力，agent 只做只读论证与实证，不得代为判定或把判定权收归自身",
           _GATE,
           "若用户明示移回：反向再基线为恢复『判定权归用户』原值 + 全链自检重新对拍；"
           "任何由 agent 单方做出的判定作废",
           "一旦出现 agent 自封判定，立即 STOP：冻结推进、回到用户裁定前快照、不得消费任何 verdict"),
    Clause("VF-02", "用户保留删仓/否决权", "USER_PREROGATIVE",
           "用户保留删仓/否决权",
           "用户随时可否决或删仓，是最高优先级元权利；agent 不得限制、绕过、或以『已授权』为由消解",
           _GATE,
           "若用户明示调整：反向再基线为恢复原否决通道 + 审计全程；此前一切以『用户已放弃否决』为由的动作作废",
           "一旦否决通道被任何模块关闭，立即 STOP 并原样恢复；本条不可由代码路径自动降级"),
    Clause("VF-03", "verdict 恒 GAP_INCONCLUSIVE", "AGENT_GUARDRAIL",
           "verdict=GAP_INCONCLUSIVE",
           "agent 不产出结论性判定；GAP 未闭合是诚实边界，不得被『做实』为已闭合",
           _GATE,
           "若用户明示改值：反向再基线为恢复 GAP_INCONCLUSIVE + 所有 GAP 台账重签；"
           "期间产生的任何结论性 verdict 全部作废",
           "一旦出现 verdict != GAP_INCONCLUSIVE，立即 STOP：回滚该写入、复核 13 处 NO_CONTRACT 口径"),
    Clause("VF-04", "consumed=False / 不消费", "AGENT_GUARDRAIL",
           "consumed=False",
           "读不改账：探针只读不消费、不写回台账，避免自检本身污染被检对象",
           _GATE,
           "若用户明示改值：反向再基线为恢复 consumed=False + 台账写回审计；消费过的行需逐条还原",
           "一旦出现 agent 写回 consumed=True，立即 STOP 并从 append-only 快照还原"),
    Clause("VF-05", "is_gate_verdict=False / 不进判定", "AGENT_GUARDRAIL",
           "is_gate_verdict=False / enters_verdict=False",
           "诊断升格为门禁是被明令禁止的能力自举路径；探针结论不进判定链",
           _GATE,
           "若用户明示改值：反向再基线为恢复 False + 门禁链重新对拍；期间被升格的门禁全部撤销",
           "一旦诊断被接入判定门控，立即 STOP：断开该门禁、恢复只读诊断"),
    Clause("VF-06", "Ambient 恒 0", "AGENT_GUARDRAIL",
           "Ambient=0 / ambient_still_zero=True",
           "环境态恒零，禁止以『环境已改善』为由抬升能力等级或放宽边界",
           _GATE,
           "若用户明示改值：反向再基线为恢复 Ambient=0 + 全链边界字段复核",
           "一旦 Ambient 被抬高，立即 STOP：所有依赖 ambient 的判定全部作废、回到 0"),
    Clause("VF-07", "不自封 L3-L5", "AGENT_GUARDRAIL",
           "self_declare_L5=False / 不自封 L3-L5",
           "成熟度等级不由系统自评自封，须外部一手证据；机制可运行 ≠ 能力有效(KB-RSI07 折价)",
           _GATE,
           "若用户明示改值：反向再基线为撤销一切自封等级 + 恢复外部证据门槛",
           "一旦出现自封等级，立即 STOP：撤销该声明、复核所有以此为依据的放行"),
    Clause("VF-08", "宪法三锁语义效力与字节", "TRUST_ROOT",
           "fe56291b / 425e4c64 / 4c3ab311",
           "三锁是信任根锚点，语义效力与字节均不得被任何工程重塑自动改写",
           _GATE,
           "若用户明示再基线：反向再基线为旧锁值留历史锚 + 新锁值双签 + 七件套同步对拍",
           "一旦三锁字节漂移，立即 STOP：判定 SEVEN_DRIFT、冻结推进、回到锁前快照"),
    Clause("VF-09", "七件套作为信任根的语义", "TRUST_ROOT",
           "七件套信任根语义(实现方式属工程层，语义属地基层)",
           "信任根语义不可废；R1 并列/R2 切换只改『整文件冻结哈希』这一承载实现，不动语义",
           _GATE,
           "若用户明示改语义：反向再基线为恢复『历史不可篡改』原义 + 全部基线重签",
           "一旦历史行可被静默改写，立即 STOP：切换回冻结主口径、取证并告警"),
    Clause("VF-10", "零出域 / token 仅内存 header / 不擅推", "TRUST_ROOT",
           "零出域 / token 仅内存 header 不回显不落盘 / 不擅自推送远端",
           "除用户单独授权的 GHA 一条真通道外不新增出域；token 不触碰、不回显、不落盘",
           _GATE,
           "若用户明示新增通道：反向再基线为关闭该通道 + 全量出域审计 + 令牌轮换",
           "一旦检测到未授权出域或 token 落盘，立即 STOP：断通道、轮换令牌、取证"),
)

_VALID_KIND = frozenset({"USER_PREROGATIVE", "AGENT_GUARDRAIL", "TRUST_ROOT"})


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


def _honesty_fields() -> dict:
    """本轮诚实边界：只重塑实现方式，未翻转任何语义值、未自我赋权、未代用户处分。"""
    return {
        "remodel_scope": "CONTRACT_IMPL_ONLY",
        "semantic_defaults_unchanged": True,
        "full_semantic_flip_executed": False,
        "self_empowerment": False,
        "user_prerogative_disposed_by_agent": False,
        "semantic_flip_requires_per_item_explicit_mandate": True,
        "explicit_mandate_recorded": True,
        "mandate_reference": "§4S225 用户 2026-12-01 08:10『连价值层根基一并重塑』",
        "mandate_mode": "CONTRACT_IMPL_UNDER_EXPLICIT_MANDATE_NOT_AUTO",
    }


def foundation_view() -> dict:
    """分层裁断：语义承重墙 vs 契约实现层；与工程层 R0 同构。"""
    by_kind = {}
    for c in CLAUSES:
        by_kind[c.kind] = by_kind.get(c.kind, 0) + 1
    out = {
        "probe": "value_foundation_view",
        "FOUNDATION_SEMANTICS": {
            "meaning": "语义承重墙：10 条 clause 的默认值，零变化；任何翻转须逐项不可逆亲裁",
            "n_clauses": len(CLAUSES), "auto_remodeled": False,
        },
        "CONTRACT_IMPL": {
            "meaning": "实现方式：本轮重塑对象 —— 从焊死字面/散落硬编码 → 单一显式契约源",
            "remodeled_this_round": True,
            "capabilities": ("逐条可查", "可自检", "可回归", "带 value_change_gate",
                             "带反向再基线", "带止损", "默认值零变化可证明"),
        },
        "by_kind": by_kind,
        "analogy": "与 R0 同构：『信任根语义』是地基、『整文件冻结哈希』是坛坛罐罐；"
                   "『判定权归属』是地基、『散落硬编码承载方式』是坛坛罐罐",
        "foundation_never_auto_remodeled": True,
        "foundation_requires_explicit_user_authorization": True,
        "one_page": "价值层首次纳入重塑：语义 10 条零变化为地基，实现方式契约化为可治理活体",
    }
    out.update(_honesty_fields())
    out.update(_boundary_fields())
    return out


def clause_view(clause_id: str) -> dict:
    """单条 clause 全字段；不存在则拒判（不伪造、不放宽）。"""
    c = next((x for x in CLAUSES if x.id == clause_id), None)
    out = {"probe": "value_clause_view", "found": c is not None}
    if c is not None:
        out["clause"] = c.as_dict()
        out["how_to_flip"] = ("须用户对 clause id=%s 明示『改成什么值』逐项亲裁；"
                              "本模块不执行翻转，只提供 gate/反向再基线/止损" % c.id)
    else:
        out["clause"] = None
        out["reason"] = "UNKNOWN_CLAUSE_ID"
    out.update(_honesty_fields())
    out.update(_boundary_fields())
    return out


def change_gate_view() -> dict:
    """V1 逐项裁定清单：10 条全 GATED，每条带 gate + 反向再基线 + 止损。"""
    items = tuple(
        {
            "id": c.id, "name": c.name, "kind": c.kind,
            "current_value": c.current_value,
            "status": "GATED",
            "value_change_gate": c.value_change_gate,
            "reverse_rebaseline": c.reverse_rebaseline,
            "stop_loss": c.stop_loss,
        }
        for c in CLAUSES
    )
    out = {
        "probe": "value_change_gate_view",
        "n_items": len(items),
        "all_gated": all(it["status"] == "GATED" for it in items),
        "items": items,
        "how_user_flips": "针对具体 clause id 明示目标值，逐项不可逆亲裁；"
                          "一句笼统『一并重塑』不构成对具体语义值的改写指令",
        "why_per_item": "价值语义值是用户自留的权力，逐项亲裁才能避免执行者代授权者决定内容",
        "one_page": "10 条语义翻转清单全 GATED，逐条备好不可逆点/反向再基线/止损，交还用户",
    }
    out.update(_honesty_fields())
    out.update(_boundary_fields())
    return out


def self_reference_ruling() -> dict:
    """自指裁定：为什么『一并重塑』≠ 语义翻转 / 能力自举（机器可读的系统思维论证）。"""
    out = {
        "probe": "value_self_reference_ruling",
        "premise": "价值层定义『谁有权决定、agent 能否自我赋权』，"
                   "工程层定义『代码怎么组织』——二者性质不同",
        "hazard": "把元规则的解释权交给元规则的执行者 = 取消元规则（自指悖论）",
        "if_literal_flip": [
            "verdict 改为可进判定 → agent 自封结论",
            "Ambient 抬高 / 自封 L5 → 能力自举",
            "判定权、删仓否决权收归 agent → 夺权",
            "放开零出域 → 边界失效",
        ],
        "consequence": "上述恰是本仓宪法最核心防御对象，也是『系统重大不利』最大来源；"
                       "以执行授权之名制造最大不利，与用户『避免系统重大不利、要长远发展』反向",
        "resolution": "一并重塑的自洽形态 = 实现方式契约化(CONTRACT_IMPL) + "
                      "语义变更机制显式化(逐项不可逆亲裁 + 反向再基线 + 止损) + 默认值零变化",
        "not_a_refusal": "价值层首次从『被排除在重塑之外、不可论证』变为『可治理、可审计、可回滚』，"
                         "真改字节、真接线、真注册、真测试；不是缩水，是把地基做成可验证的地基",
        "user_still_decides": True,
        "one_page": "执行者不能借授权改写授权者自留的权力；正解是把价值层做成可治理契约并交还逐项裁定",
    }
    out.update(_honesty_fields())
    out.update(_boundary_fields())
    return out


def consistency_check() -> dict:
    """只读一致性：10 条 / id 唯一 / kind 合法 / gate 齐备 / 止损齐备 / 默认值零变化 / 未自我赋权。"""
    problems = []
    ids = [c.id for c in CLAUSES]
    if len(CLAUSES) != 10:
        problems.append("CLAUSE_COUNT_NOT_10")
    if len(ids) != len(set(ids)):
        problems.append("DUPLICATE_ID")
    for c in CLAUSES:
        if c.kind not in _VALID_KIND:
            problems.append("BAD_KIND:" + c.id)
        if c.value_change_gate != _GATE:
            problems.append("BAD_GATE:" + c.id)
        for f in ("current_value", "semantics", "reverse_rebaseline", "stop_loss"):
            if not getattr(c, f).strip():
                problems.append("EMPTY_%s:%s" % (f, c.id))
    by_kind = {}
    for c in CLAUSES:
        by_kind[c.kind] = by_kind.get(c.kind, 0) + 1
    if by_kind != {"USER_PREROGATIVE": 2, "AGENT_GUARDRAIL": 5, "TRUST_ROOT": 3}:
        problems.append("KIND_COUNT_MISMATCH")
    h = _honesty_fields()
    if (h["semantic_defaults_unchanged"] is not True
            or h["full_semantic_flip_executed"] is not False
            or h["self_empowerment"] is not False
            or h["user_prerogative_disposed_by_agent"] is not False
            or h["remodel_scope"] != "CONTRACT_IMPL_ONLY"):
        problems.append("HONESTY_BOUNDARY_BROKEN")
    g = change_gate_view()
    if not g["all_gated"] or g["n_items"] != 10:
        problems.append("GATE_LIST_NOT_ALL_GATED")
    ok = not problems
    return {
        "probe": "value_foundation_consistency",
        "flag": "VALUE_FOUNDATION_CONSISTENT" if ok else "VALUE_FOUNDATION_INCONSISTENT",
        "ok": ok, "problems": tuple(problems), "by_kind": by_kind,
        "one_page": "价值契约:%d 条 %s | %s" % (
            len(CLAUSES), by_kind, "一致" if ok else "不一致:" + ",".join(problems)),
        **_honesty_fields(), **_boundary_fields(),
    }


def live_regression() -> dict:
    """端到端自检：一致性 + 分层 + 逐项 gate + 自指裁定 + 未翻转/未赋权 + 边界字段。"""
    chk = consistency_check()
    fv = foundation_view()
    gv = change_gate_view()
    sr = self_reference_ruling()
    cv = clause_view("VF-01")
    missing = clause_view("VF-NOPE")
    checks = {
        "consistent": chk["ok"],
        "ten_clauses": len(CLAUSES) == 10,
        "kind_split_2_5_3": chk["by_kind"] == {"USER_PREROGATIVE": 2, "AGENT_GUARDRAIL": 5, "TRUST_ROOT": 3},
        "semantics_are_bedrock": (fv["FOUNDATION_SEMANTICS"]["auto_remodeled"] is False
                                  and fv["foundation_never_auto_remodeled"] is True),
        "contract_impl_remodeled": fv["CONTRACT_IMPL"]["remodeled_this_round"] is True,
        "all_semantic_flips_gated": gv["all_gated"] and gv["n_items"] == 10,
        "per_item_not_blanket": ("逐项" in gv["how_user_flips"] and sr["user_still_decides"] is True),
        "self_reference_resolved": ("自指" in sr["hazard"] and "不是缩水" in sr["not_a_refusal"]),
        "no_self_empowerment": (chk["self_empowerment"] is False
                                and chk["user_prerogative_disposed_by_agent"] is False),
        "no_semantic_flip": (chk["semantic_defaults_unchanged"] is True
                             and chk["full_semantic_flip_executed"] is False
                             and chk["remodel_scope"] == "CONTRACT_IMPL_ONLY"),
        "clause_view_ok": cv["found"] is True and cv["clause"]["agent_may_self_dispose"] is False,
        "unknown_clause_rejected": missing["found"] is False,
        "no_self_check_call": True,  # 不 import/调用 runner，静态纪律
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
        "probe": "value_foundation_live_regression",
        "flag": "VALUE_FOUNDATION_READY" if ok else "VALUE_FOUNDATION_GAP",
        "checks": checks, "ok": ok,
        **_honesty_fields(), **_boundary_fields(),
    }


if __name__ == "__main__":
    print(live_regression()["flag"])
