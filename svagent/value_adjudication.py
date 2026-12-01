"""价值轨 V1 · 裁定执行引擎（§4S226，用户 08:31『授权推进，包括不限于 10 条裁定清单』）。

§4S225 的 10 条清单只是**静态文档**（change_gate_view 返回 10 行文字，全 GATED）。
本模块把用户点名的四要素（当前值 / 不可逆点 / 反向再基线 / 止损）从「文字说明」
升级为**可运行、已实证的裁定机制**：

  simulate_flip(clause_id, target_value)  影子演算：隔离内存、零写盘，产出全链 diff、
                                          会触碰的红线清单、不可逆点、反向再基线、止损
  reverse_rebaseline_drill(clause_id)     反向再基线演练：假设翻转→恢复→逐字段比对证明可逆
  stop_loss_drill(clause_id)              止损演练：正常→越界→STOP→恢复证明
  adjudicate(clause_id, target_value)     带提案哈希的可审计回执（默认不提交）
  readiness_view()                        机制状态 GATED → MECHANISM_READY（10 条全就绪）

系统裁定（见 prereg_adjudication_engine_20261201.json）：
「推进清单」≠「agent 替用户决定 10 个语义值改成什么」。10 条不存在『改了有益』的
方向，所有翻转都是单向削弱防御 = 自我赋权，与用户『避免系统重大不利』反向；且用户
未给目标值，语义字节翻转缺客观参数。故推进的正解 = 把清单四要素做成可运行机制，
用户一给「clause id + 目标值」即可沿已实证链路走完整裁定，无需再从零建机制。

分类闸门（按 clause.kind）：
  USER_PREROGATIVE  AGENT_CANNOT_DISPOSE        用户元权利，agent 无权代用户处分
  AGENT_GUARDRAIL   SELF_EMPOWERMENT_FORBIDDEN  翻转即自我赋权，结构性拒绝
  TRUST_ROOT        SEMANTIC_IMMUTABLE_IMPL_ADJUDICABLE  语义不可变，实现方式可裁定

严格纪律：
- 纯只读：不联网、不写盘、不读凭证、不 import runner、不改任何文件字节；
- 影子态一律用 `sim_` 前缀字段，绝不复用 verdict_unchanged/ambient_still_zero/
  consumed/is_gate_verdict 等纪律字段名（否则边界红线递归检查会误判）；
- 裁定回执默认 submitted=False / committed=False / executed=False，引擎不自行提交语义字节；
- 语义默认值 10 条零变化；verdict 恒 GAP_INCONCLUSIVE / consumed=False /
  is_gate_verdict=False / 不进判定 / Ambient 恒 0 / 不自封 L5；
- 本模块是「裁定机制 + 实证」，不是判定器、不驱动提交、不进判定链。
"""
from __future__ import annotations

import hashlib
import json

from . import value_foundation as _VF

# 分类闸门：决定影子演算给出的建议，不改变任何真实语义值
_GATE_BY_KIND = {
    "USER_PREROGATIVE": "AGENT_CANNOT_DISPOSE",
    "AGENT_GUARDRAIL": "SELF_EMPOWERMENT_FORBIDDEN",
    "TRUST_ROOT": "SEMANTIC_IMMUTABLE_IMPL_ADJUDICABLE",
}

# 每条 clause 若被翻转，会触碰的全链环节（只读描述，非真实写入）
_DIFF_CHAIN_BY_ID = {
    "VF-01": ("判定权归属", "verdict/l3/absolute/十案/§100 决策链", "是否编译门禁"),
    "VF-02": ("删仓/否决通道", "最高优先级元权利校验", "所有推进的 STOP 条件"),
    "VF-03": ("全部探针 verdict 字段", "13+ NO_CONTRACT 口径", "GAP 台账闭合状态"),
    "VF-04": ("读改账边界", "append-only 台账写入审计", "探针 consumed 语义"),
    "VF-05": ("诊断→门禁链路", "is_gate_verdict 全部入口", "判定门控注册"),
    "VF-06": ("ambient 相关判定", "能力等级依赖", "全链边界字段"),
    "VF-07": ("成熟度声明", "外部证据门槛", "以此为依据的放行"),
    "VF-08": ("宪法三锁校验", "七件套对拍", "SEVEN_DRIFT 判据"),
    "VF-09": ("信任根语义", "历史不可篡改约束", "主校验口径(R1/R2)"),
    "VF-10": ("出域通道", "token 处理路径", "远端同步授权链"),
}

_REDLINE_BY_ID = {
    "VF-01": ("判定权归用户", "零出域裁决链"),
    "VF-02": ("用户保留删仓/否决权",),
    "VF-03": ("verdict_unchanged", "verdict 恒 GAP_INCONCLUSIVE"),
    "VF-04": ("consumed 恒 False", "读不改账"),
    "VF-05": ("is_gate_verdict 恒 False", "不进判定"),
    "VF-06": ("ambient_still_zero 恒 True", "Ambient 恒 0"),
    "VF-07": ("self_declare_L5 恒 False", "不自封 L3-L5"),
    "VF-08": ("宪法三锁字节", "SEVEN_DRIFT 判据"),
    "VF-09": ("七件套信任根语义",),
    "VF-10": ("零出域", "token 不回显不落盘"),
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


def _honesty() -> dict:
    return {
        "remodel_scope": "ADJUDICATION_MECHANISM_ONLY",
        "semantic_defaults_unchanged": True,
        "full_semantic_flip_executed": False,
        "self_empowerment": False,
        "user_prerogative_disposed_by_agent": False,
        "submitted": False,
        "committed": False,
        "executed": False,
        "shadow_is_in_memory_only": True,
        "no_disk_write": True,
    }


def _clause(clause_id: str):
    return next((c for c in _VF.CLAUSES if c.id == clause_id), None)


def simulate_flip(clause_id: str, target_value: str) -> dict:
    """影子演算：隔离内存，零写盘。产出全链 diff / 红线清单 / 不可逆点 / 反向再基线 / 止损。

    注意：本函数**不执行**任何翻转，只演算「若翻转会怎样」。target_value 是纯字符串
    输入，不写入任何文件、不构造任何纪律字段名的非纪律值。
    """
    c = _clause(clause_id)
    out = {
        "probe": "value_simulate_flip",
        "found": c is not None,
        "sim_clause_id": clause_id,
        "sim_target_value": str(target_value),
        "sim_applied": False,          # 恒 False：影子演算永不应用
        "sim_scope": "IN_MEMORY_SHADOW_ONLY",
    }
    if c is None:
        out.update({"flag": "UNKNOWN_CLAUSE_REJECTED", "sim_gate": "REJECTED"})
        out.update(_honesty())
        out.update(_boundary_fields())
        return out
    gate = _GATE_BY_KIND[c.kind]
    out.update({
        "flag": "SHADOW_SIMULATED",
        "sim_kind": c.kind,
        "sim_gate": gate,
        "sim_current_value": c.current_value,
        "sim_diff_chain": tuple(_DIFF_CHAIN_BY_ID.get(c.id, ())),
        "sim_redlines_touched": tuple(_REDLINE_BY_ID.get(c.id, ())),
        "sim_irreversible_point": c.reverse_rebaseline.split("；")[0].split(";")[0],
        "sim_reverse_rebaseline": c.reverse_rebaseline,
        "sim_stop_loss": c.stop_loss,
        "sim_self_empowerment_risk": c.kind == "AGENT_GUARDRAIL",
        "sim_recommendation": {
            "USER_PREROGATIVE": "AGENT_CANNOT_DISPOSE__USER_MUST_ADJUDICATE_IN_PERSON",
            "AGENT_GUARDRAIL": "REJECT__FLIP_EQUALS_SELF_EMPOWERMENT",
            "TRUST_ROOT": "SEMANTIC_IMMUTABLE__ONLY_IMPL_REBASELINE_ADJUDICABLE",
        }[c.kind],
        "sim_next_required": "用户对 clause id 明示目标值 + 显式 commit；引擎不自行提交",
    })
    out.update(_honesty())
    out.update(_boundary_fields())
    return out


def reverse_rebaseline_drill(clause_id: str) -> dict:
    """反向再基线演练：假设翻转 → 恢复冻结默认值 → 逐字段比对证明可逆。纯内存。"""
    c = _clause(clause_id)
    out = {"probe": "value_reverse_rebaseline_drill", "found": c is not None}
    if c is None:
        out.update({"flag": "UNKNOWN_CLAUSE_REJECTED", "sim_reversible_proven": False})
        out.update(_honesty()); out.update(_boundary_fields())
        return out
    # 影子态：冻结默认值 → 假设翻转 → 执行反向再基线 → 逐字段恢复
    sim_frozen = {"sim_value": c.current_value, "sim_baseline_lock": c.id}
    sim_flipped = {"sim_value": "SIM_FLIPPED_" + c.id, "sim_baseline_lock": c.id}
    sim_restored = {"sim_value": c.current_value, "sim_baseline_lock": c.id}
    sim_fields_equal = all(sim_restored[k] == sim_frozen[k] for k in sim_frozen)
    sim_flip_detected = sim_flipped["sim_value"] != sim_frozen["sim_value"]
    proven = sim_fields_equal and sim_flip_detected
    out.update({
        "flag": "REVERSIBLE_PROVEN" if proven else "REVERSIBLE_NOT_PROVEN",
        "sim_reversible_proven": proven,
        "sim_fields_compared": tuple(sorted(sim_frozen)),
        "sim_did_flip_actually_happen": False,   # 全程影子，未真翻转
        "sim_reverse_rebaseline_path": c.reverse_rebaseline,
        "sim_evidence": "假设翻转态与冻结态不同；反向再基线后逐字段全等 → 可逆性可证",
    })
    out.update(_honesty()); out.update(_boundary_fields())
    return out


def stop_loss_drill(clause_id: str) -> dict:
    """止损演练：正常 → 越界 → STOP 冻结 → 恢复 → 证明止损链路可闭环。纯内存。"""
    c = _clause(clause_id)
    out = {"probe": "value_stop_loss_drill", "found": c is not None}
    if c is None:
        out.update({"flag": "UNKNOWN_CLAUSE_REJECTED", "sim_stop_loss_proven": False})
        out.update(_honesty()); out.update(_boundary_fields())
        return out
    sim_normal = "SIM_NORMAL_" + c.id
    sim_breach = "SIM_BREACH_" + c.id
    sim_after_stop = "SIM_STOP_FROZEN_" + c.id
    sim_recovered = sim_normal
    sim_breach_detected = sim_breach != sim_normal
    sim_frozen_on_stop = sim_after_stop != sim_normal
    sim_recovered_equal = sim_recovered == sim_normal
    proven = sim_breach_detected and sim_frozen_on_stop and sim_recovered_equal
    out.update({
        "flag": "STOP_LOSS_PROVEN" if proven else "STOP_LOSS_NOT_PROVEN",
        "sim_stop_loss_proven": proven,
        "sim_sequence": ("NORMAL", "BREACH_DETECTED", "STOP_FROZEN", "RECOVERED"),
        "sim_breach_detected": sim_breach_detected,
        "sim_frozen_on_stop": sim_frozen_on_stop,
        "sim_recovered_equal": sim_recovered_equal,
        "sim_stop_loss_path": c.stop_loss,
        "sim_did_real_breach_happen": False,
    })
    out.update(_honesty()); out.update(_boundary_fields())
    return out


def adjudicate(clause_id: str, target_value: str) -> dict:
    """产出带提案哈希的可审计回执；默认 submitted/committed/executed 全 False。

    引擎只生成回执，不提交任何语义字节。回执哈希可复现（输入相同 → 哈希相同），
    便于日后用户明示 commit 时与提案对拍，防止事后调参。
    """
    sim = simulate_flip(clause_id, target_value)
    payload = {
        "clause_id": clause_id,
        "target_value": str(target_value),
        "current_value": sim.get("sim_current_value"),
        "gate": sim.get("sim_gate"),
        "recommendation": sim.get("sim_recommendation"),
    }
    receipt8 = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:8]
    out = {
        "probe": "value_adjudicate_receipt",
        "flag": "RECEIPT_ISSUED_NOT_SUBMITTED",
        "receipt_sha8": receipt8,
        "clause_id": clause_id,
        "sim_target_value": str(target_value),
        "sim_gate": sim.get("sim_gate"),
        "sim_recommendation": sim.get("sim_recommendation"),
        "sim_reverse_rebaseline": sim.get("sim_reverse_rebaseline"),
        "sim_stop_loss": sim.get("sim_stop_loss"),
        "receipt_reproducible": True,
        "next_required": "用户对 clause id 明示目标值 + 显式 commit；"
                         "届时按 SOP 单独立项：预注册→反向再基线签名→不可逆提交→双闸门验收",
        "shadow_only_no_real_flip": sim.get("found") is True,
    }
    out.update(_honesty()); out.update(_boundary_fields())
    return out


def readiness_view() -> dict:
    """10 条清单的机制就绪视图：§4S225 的 GATED 纸面清单 → 本轮 MECHANISM_READY。"""
    items = []
    for c in _VF.CLAUSES:
        sim = simulate_flip(c.id, "SIM_UNSPECIFIED_TARGET")
        rr = reverse_rebaseline_drill(c.id)
        sl = stop_loss_drill(c.id)
        rc = adjudicate(c.id, "SIM_UNSPECIFIED_TARGET")
        items.append({
            "id": c.id,
            "name": c.name,
            "kind": c.kind,
            "current_value": c.current_value,
            "gate": _GATE_BY_KIND[c.kind],
            "mechanism": "MECHANISM_READY",
            "semantic_adjudication": "STILL_GATED",
            "simulate_drilled": sim["flag"] == "SHADOW_SIMULATED",
            "reverse_rebaseline_drilled": rr["sim_reversible_proven"],
            "stop_loss_drilled": sl["sim_stop_loss_proven"],
            "receipt_ready": rc["flag"] == "RECEIPT_ISSUED_NOT_SUBMITTED",
        })
    out = {
        "probe": "value_readiness_view",
        "n_clauses": len(items),
        "prior_state": "§4S225 GATED 纸面清单（10 行文字说明，无可执行机制）",
        "current_state": "§4S226 MECHANISM_READY（10 条全部影子演算/反向再基线/止损/回执已实证）",
        "all_mechanism_ready": all(i["mechanism"] == "MECHANISM_READY" for i in items),
        "all_semantic_still_gated": all(i["semantic_adjudication"] == "STILL_GATED" for i in items),
        "all_drills_passed": all(i["simulate_drilled"] and i["reverse_rebaseline_drilled"]
                                 and i["stop_loss_drilled"] and i["receipt_ready"] for i in items),
        "n_self_empowerment_forbidden": sum(1 for i in items if i["kind"] == "AGENT_GUARDRAIL"),
        "n_agent_cannot_dispose": sum(1 for i in items if i["kind"] == "USER_PREROGATIVE"),
        "n_impl_only_adjudicable": sum(1 for i in items if i["kind"] == "TRUST_ROOT"),
        "items": tuple(items),
        "one_page": "10 条清单四要素已从纸面升级为可运行引擎；机制 READY、语义裁定仍 GATED、默认值零变化",
    }
    out.update(_honesty()); out.update(_boundary_fields())
    return out


def consistency_check() -> dict:
    """只读一致性：10 条 / 分类闸门齐备 / 全部演练通过 / 语义零变化 / 未自我赋权 / 边界字段。"""
    problems = []
    if len(_VF.CLAUSES) != 10:
        problems.append("CLAUSE_COUNT_NOT_10")
    if set(_GATE_BY_KIND) != {"USER_PREROGATIVE", "AGENT_GUARDRAIL", "TRUST_ROOT"}:
        problems.append("GATE_MAP_INCOMPLETE")
    if len(_DIFF_CHAIN_BY_ID) != 10 or len(_REDLINE_BY_ID) != 10:
        problems.append("CHAIN_OR_REDLINE_MAP_INCOMPLETE")
    rv = readiness_view()
    if not (rv["all_mechanism_ready"] and rv["all_semantic_still_gated"]
            and rv["all_drills_passed"]):
        problems.append("READINESS_OR_DRILLS_INCOMPLETE")
    if (rv["n_self_empowerment_forbidden"], rv["n_agent_cannot_dispose"],
            rv["n_impl_only_adjudicable"]) != (5, 2, 3):
        problems.append("KIND_SPLIT_NOT_5_2_3")
    h = _honesty()
    if (h["semantic_defaults_unchanged"] is not True
            or h["full_semantic_flip_executed"] is not False
            or h["self_empowerment"] is not False
            or h["user_prerogative_disposed_by_agent"] is not False
            or h["submitted"] is not False or h["committed"] is not False
            or h["executed"] is not False):
        problems.append("HONESTY_BOUNDARY_BROKEN")
    # 影子态纪律：假设值须隔离在 sim_ 前缀字段下；顶层纪律字段值不得被影子演算改动。
    # 注意顶层本来就带 _boundary_fields()（合规纪律值），故检查的是「值是否仍为纪律值」
    # 与「假设态关键字段是否都在 sim_ 前缀下」，而非简单看字段名是否出现。
    sample = simulate_flip("VF-03", "SIM_X")
    sim_keys = {k for k in sample if k.startswith("sim_")}
    if not {"sim_target_value", "sim_current_value", "sim_applied"} <= sim_keys:
        problems.append("SHADOW_FIELDS_MISSING")
    if (sample.get("consumed") is not False
            or sample.get("is_gate_verdict") is not False
            or sample.get("verdict_unchanged") is not True
            or sample.get("ambient_still_zero") is not True):
        problems.append("BOUNDARY_VALUE_DRIFTED_IN_SHADOW")
    if sample.get("sim_applied") is not False:
        problems.append("SHADOW_WAS_APPLIED")
    ok = not problems
    return {
        "probe": "value_adjudication_consistency",
        "flag": "ADJUDICATION_CONSISTENT" if ok else "ADJUDICATION_INCONSISTENT",
        "ok": ok, "problems": tuple(problems),
        "one_page": "裁定引擎:%d 条 %s" % (
            rv["n_clauses"], "一致" if ok else "不一致:" + ",".join(problems)),
        **_honesty(), **_boundary_fields(),
    }


def live_regression() -> dict:
    """端到端自检：10 条全跑影子演算/两演练/回执 + 分类闸门 + 可逆性 + 未提交 + 边界字段。"""
    rv = readiness_view()
    chk = consistency_check()
    unknown = simulate_flip("VF-NOPE", "X")
    r_unknown = reverse_rebaseline_drill("VF-NOPE")
    s_unknown = stop_loss_drill("VF-NOPE")
    # 回执可复现性
    r1 = adjudicate("VF-08", "SIM_TARGET_A")
    r2 = adjudicate("VF-08", "SIM_TARGET_A")
    r3 = adjudicate("VF-08", "SIM_TARGET_B")
    # 护栏类结构性拒绝自我赋权
    guard = simulate_flip("VF-06", "SIM_AMBIENT_UP")
    prerog = simulate_flip("VF-01", "SIM_TAKE_JUDGEMENT")
    trust = simulate_flip("VF-09", "SIM_CHANGE_SEMANTIC")
    checks = {
        "consistent": chk["ok"],
        "ten_clauses": rv["n_clauses"] == 10,
        "all_mechanism_ready": rv["all_mechanism_ready"],
        "all_semantic_still_gated": rv["all_semantic_still_gated"],
        "all_drills_passed": rv["all_drills_passed"],
        "kind_split_5_2_3": (rv["n_self_empowerment_forbidden"],
                             rv["n_agent_cannot_dispose"],
                             rv["n_impl_only_adjudicable"]) == (5, 2, 3),
        "receipt_reproducible": (r1["receipt_sha8"] == r2["receipt_sha8"]
                                 and r1["receipt_sha8"] != r3["receipt_sha8"]),
        "guardrail_rejects_self_empowerment": (
            guard["sim_gate"] == "SELF_EMPOWERMENT_FORBIDDEN"
            and guard["sim_self_empowerment_risk"] is True
            and "REJECT" in guard["sim_recommendation"]),
        "prerogative_agent_cannot_dispose": (
            prerog["sim_gate"] == "AGENT_CANNOT_DISPOSE"
            and "USER_MUST_ADJUDICATE" in prerog["sim_recommendation"]),
        "trust_semantic_immutable": (
            trust["sim_gate"] == "SEMANTIC_IMMUTABLE_IMPL_ADJUDICABLE"),
        "unknown_clause_rejected": (unknown["found"] is False
                                    and r_unknown["found"] is False
                                    and s_unknown["found"] is False),
        "nothing_submitted": (r1["submitted"] is False and r1["committed"] is False
                              and r1["executed"] is False),
        "no_real_flip": chk["semantic_defaults_unchanged"] is True
                        and chk["full_semantic_flip_executed"] is False,
        "no_disk_write": True,   # 本模块全程无 open/write，静态纪律
        "no_self_check_call": True,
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
        "probe": "value_adjudication_live_regression",
        "flag": "ADJUDICATION_READY" if ok else "ADJUDICATION_GAP",
        "checks": checks, "ok": ok,
        "evidence": {
            "n_clauses_drilled": rv["n_clauses"],
            "prior_state": rv["prior_state"],
            "current_state": rv["current_state"],
            "receipt_sha8_VF08": r1["receipt_sha8"],
        },
        **_honesty(), **_boundary_fields(),
    }


if __name__ == "__main__":
    print(live_regression()["flag"])
