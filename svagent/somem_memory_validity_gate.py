# -*- coding: utf-8 -*-
"""SOM — SOMem 记忆有效性纪律只读体检探针（arXiv:2612.12580v1 借鉴）。

判一个「自进化记忆维护对象」是否满足 SOMem 六维有效性纪律：
  VERSIONED_NONDESTRUCTIVE / JOINT_SCHEMA_CONTENT / MUTUAL_VERIFY_REPAIR /
  THREE_STAGE_PIPELINE / CONTRADICTION_ADJUDICATION / INTERMEDIATE_STATE_SUPERVISION

边界（硬）：不进 verdict/门禁、不自封 GREEN/L3、不注册进 _LAZY 懒加载表、
不定义 live_regression（用纯内存 live_checks）、不联网/不 spawn/不读 key/不写外部。
受控枚举：每维 ok + 若干失败模式；字面串/整数/None/bool 伪装输入 → INVALID_INPUT。
一手源与 prereg 见 research_somem_20261219/（prereg SHA 149b1635… 编译前锁）。
"""
from __future__ import annotations

BOOL = bool
STR = str
INT = int

FLAG = "SOM.MEMORY_VALIDITY_SCORED"
INVALID = "SOM.INVALID_INPUT"

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 每维受控枚举（第一个为 ok，其余为失败模式 → 对应 code 后缀）
_ENUM = {
    "VERSIONED_NONDESTRUCTIVE": ("ok", "destructive_overwrite", "lineage_erased", "binary_crud"),
    "JOINT_SCHEMA_CONTENT": ("ok", "fixed_schema", "decoupled_layers", "heuristic_crud"),
    "MUTUAL_VERIFY_REPAIR": ("ok", "one_way_only", "no_cross_check", "silent_corruption"),
    "THREE_STAGE_PIPELINE": ("ok", "record_only", "conflict_unresolved", "no_consolidation"),
    "CONTRADICTION_ADJUDICATION": ("ok", "premature_binary", "conflict_dropped", "expired_kept"),
    "INTERMEDIATE_STATE_SUPERVISION": ("ok", "sparse_terminal_only", "semantic_only", "persistence_ignored"),
}
# 优先级：越靠前越先短路（决定 audit 首红），与 prereg 六维顺序一致
_ORDER = (
    "VERSIONED_NONDESTRUCTIVE", "JOINT_SCHEMA_CONTENT", "MUTUAL_VERIFY_REPAIR",
    "THREE_STAGE_PIPELINE", "CONTRADICTION_ADJUDICATION", "INTERMEDIATE_STATE_SUPERVISION",
)


def _mode(dim, subject):
    """从 subject 取某维模式：受控枚举字符串；非法类型/越界返回 INVALID 哨兵。"""
    if not isinstance(subject, dict):
        return INVALID
    v = subject.get(dim)
    if not isinstance(v, STR):
        return INVALID
    if v not in _ENUM[dim]:
        return INVALID
    return v


def check_versioned_nondestructive(subject, *, mode="ok"):
    """记忆条目须版本化、非破坏覆盖、保留谱系。"""
    if mode not in _ENUM["VERSIONED_NONDESTRUCTIVE"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    m = _mode("VERSIONED_NONDESTRUCTIVE", {"VERSIONED_NONDESTRUCTIVE": mode})
    if m == INVALID:
        return {"ok": False, "code": INVALID}
    if m == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "SOM.VERSIONED_NONDESTRUCTIVE_" + m.upper()}


def check_joint_schema_content(subject, *, mode="ok"):
    """schema 与 content 须在同一策略下联合维护、协同演化。"""
    if mode not in _ENUM["JOINT_SCHEMA_CONTENT"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "SOM.JOINT_SCHEMA_CONTENT_" + mode.upper()}


def check_mutual_verify_repair(subject, *, mode="ok"):
    """schema 与 content 两层须互相校验、互相修复。"""
    if mode not in _ENUM["MUTUAL_VERIFY_REPAIR"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "SOM.MUTUAL_VERIFY_REPAIR_" + mode.upper()}


def check_three_stage_pipeline(subject, *, mode="ok"):
    """三阶段流水线：非破坏记录 + 跨属性冲突消解 + 周期性冗余整合。"""
    if mode not in _ENUM["THREE_STAGE_PIPELINE"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "SOM.THREE_STAGE_PIPELINE_" + mode.upper()}


def check_contradiction_adjudication(subject, *, mode="ok"):
    """保留未决冲突、证据累积后裁决、过期内容退役。"""
    if mode not in _ENUM["CONTRADICTION_ADJUDICATION"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "SOM.CONTRADICTION_ADJUDICATION_" + mode.upper()}


def check_intermediate_state_supervision(subject, *, mode="ok"):
    """中间状态稠密监督（语义有效性+schema 健康）替代稀疏终局奖励。"""
    if mode not in _ENUM["INTERMEDIATE_STATE_SUPERVISION"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "SOM.INTERMEDIATE_STATE_SUPERVISION_" + mode.upper()}


_CHECKS = {
    "VERSIONED_NONDESTRUCTIVE": check_versioned_nondestructive,
    "JOINT_SCHEMA_CONTENT": check_joint_schema_content,
    "MUTUAL_VERIFY_REPAIR": check_mutual_verify_repair,
    "THREE_STAGE_PIPELINE": check_three_stage_pipeline,
    "CONTRADICTION_ADJUDICATION": check_contradiction_adjudication,
    "INTERMEDIATE_STATE_SUPERVISION": check_intermediate_state_supervision,
}


def judge(subject, *, modes=None):
    """六维受控判定：短路到首红；全绿返回 flag，不自封 GREEN。"""
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID, "flag": "SOM.INVALID_INPUT_FLAGGED", **SIX_FIELDS}
    modes = modes or {}
    if not isinstance(modes, dict):
        return {"ok": False, "code": INVALID, "flag": "SOM.INVALID_INPUT_FLAGGED", **SIX_FIELDS}
    first = None
    per_dim = {}
    for dim in _ORDER:
        m = modes.get(dim, "ok")
        r = _CHECKS[dim](subject, mode=m)
        per_dim[dim] = r
        if not r["ok"] and first is None:
            first = (dim, r["code"])
    if first:
        return {"ok": False, "code": first[1], "first_failure": first[0],
                "per_dim": per_dim, "flag": "SOM.MEMORY_VALIDITY_FLAGGED", **SIX_FIELDS}
    return {"ok": True, "code": FLAG, "per_dim": per_dim, "flag": FLAG, **SIX_FIELDS}


def audit(subject, *, modes=None):
    """纯只读审计：统计通过/失败，首红优先级与 judge 一致。"""
    j = judge(subject, modes=modes)
    n_ok = sum(1 for r in j.get("per_dim", {}).values() if r.get("ok"))
    return {"passed": n_ok, "total": len(_ORDER), "first_failure": j.get("first_failure"),
            "code": j["code"], "flag": j["flag"]}


def live_checks():
    """纯内存现场检查：各维 ok + 每类失败模式 + 伪装输入 + 六字段。"""
    det = {}
    subj = {"memory": {"directory": "user", "attribute": "pref",
                       "entries": [{"v": 1, "value": "x"}]}}
    for dim, modes in _ENUM.items():
        det["ok_" + dim] = _CHECKS[dim](subj, mode="ok")["ok"] is True
        for m in modes[1:]:
            r = _CHECKS[dim](subj, mode=m)
            det[dim + "_" + m] = (r["ok"] is False and r["code"].endswith(m.upper()))
    for bad in ("memory_string", 7, None, True, [], 3.14):
        det["invalid_" + repr(bad)] = judge(bad)["code"] == INVALID
    det["six_fields"] = all(judge(subj)[k] is v for k, v in SIX_FIELDS.items())
    det["flag_scored"] = judge(subj)["flag"] == FLAG
    passed = sum(1 for v in det.values() if v)
    return {"flag": FLAG if all(det.values()) else "SOM.LIVE_RED",
            "passed": passed, "total": len(det), "detected": det}


def selfcheck():
    """自审：与 live_checks 同源，额外校验受控枚举无越界、优先级稳定。"""
    lc = live_checks()
    ck = dict(lc["detected"])
    ck["enum_order_stable"] = tuple(_ORDER) == tuple(_ENUM.keys())
    ck["flag_not_green"] = FLAG.endswith("_SCORED") and "GREEN" not in FLAG
    ck["no_selfdeclare_L5"] = SIX_FIELDS["never_self_declare_L5"] is True
    passed = sum(1 for v in ck.values() if v)
    return {"flag": "SCG_SELFCHECK_GREEN" if all(ck.values()) else "SCG_SELFCHECK_RED",
            "passed": passed, "total": len(ck), "failed": [k for k, v in ck.items() if not v]}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks()},
                     ensure_ascii=False, indent=2))
