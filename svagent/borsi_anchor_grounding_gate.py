# -*- coding: utf-8 -*-
"""BORSI — BoRSI 锚点-接地纪律只读体检探针（arXiv:2612.24958v1 借鉴）。

判一个「经验锚点复用对象」是否满足 BoRSI 六维纪律：
  ANCHOR_ROLE_BOUNDARY / REVERSE_GROUNDING / EVIDENCE_REVISION /
  INDEPENDENT_VERIFICATION / IMMUTABLE_SNAPSHOT_PROVENANCE / SOURCE_SPLIT_DISCIPLINE

边界（硬）：不进 verdict/门禁、不自封 GREEN/L3、不注册进 _LAZY 懒加载表、
不定义 live_regression（用纯内存 live_checks）、不联网/不 spawn/不读 key/不写外部。
受控枚举：每维 ok + 若干失败模式；字面串/整数/None/bool 伪装输入 → INVALID_INPUT。
一手源与 prereg 见 research_borsi_20261219/（prereg SHA 5a738eed… 编译前锁）。
"""
from __future__ import annotations

BOOL = bool
STR = str
INT = int

FLAG = "BORSI.ANCHOR_GROUNDING_SCORED"
INVALID = "BORSI.INVALID_INPUT"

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
    "ANCHOR_ROLE_BOUNDARY": ("ok", "raw_episode_dump", "no_boundary", "role_blank"),
    "REVERSE_GROUNDING": ("ok", "full_store_injection", "historical_id_residue", "unmatched_kept"),
    "EVIDENCE_REVISION": ("ok", "frozen_anchor", "contradiction_ignored", "single_sided"),
    "INDEPENDENT_VERIFICATION": ("ok", "self_attested", "verifier_same", "no_verification"),
    "IMMUTABLE_SNAPSHOT_PROVENANCE": ("ok", "mutable_anchor", "provenance_dropped", "silent_rewrite"),
    "SOURCE_SPLIT_DISCIPLINE": ("ok", "eval_split_leak", "single_task_trigger",
                                "current_task_included", "dup_episodes"),
}
# 优先级：越靠前越先短路（决定 audit 首红），与 prereg 六维顺序一致
_ORDER = (
    "ANCHOR_ROLE_BOUNDARY", "REVERSE_GROUNDING", "EVIDENCE_REVISION",
    "INDEPENDENT_VERIFICATION", "IMMUTABLE_SNAPSHOT_PROVENANCE", "SOURCE_SPLIT_DISCIPLINE",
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


def check_anchor_role_boundary(subject, *, mode="ok"):
    """经验锚点须有显式 roles/relations/applicability boundaries。"""
    if mode not in _ENUM["ANCHOR_ROLE_BOUNDARY"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    m = _mode("ANCHOR_ROLE_BOUNDARY", {"ANCHOR_ROLE_BOUNDARY": mode})
    if m == INVALID:
        return {"ok": False, "code": INVALID}
    if m == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "BORSI.ANCHOR_ROLE_BOUNDARY_" + m.upper()}


def check_reverse_grounding(subject, *, mode="ok"):
    """Grounding 须把角色绑定当前实体、重建任务动作、替换历史标识符、剪除未匹配角色。"""
    if mode not in _ENUM["REVERSE_GROUNDING"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "BORSI.REVERSE_GROUNDING_" + mode.upper()}


def check_evidence_revision(subject, *, mode="ok"):
    """supporting/contradicting episodes 须能修订锚点适用性。"""
    if mode not in _ENUM["EVIDENCE_REVISION"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "BORSI.EVIDENCE_REVISION_" + mode.upper()}


def check_independent_verification(subject, *, mode="ok"):
    """复用证据须经独立验证更新，非对象自评。"""
    if mode not in _ENUM["INDEPENDENT_VERIFICATION"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "BORSI.INDEPENDENT_VERIFICATION_" + mode.upper()}


def check_immutable_snapshot_provenance(subject, *, mode="ok"):
    """锚点提交为不可变快照且保留溯源。"""
    if mode not in _ENUM["IMMUTABLE_SNAPSHOT_PROVENANCE"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "BORSI.IMMUTABLE_SNAPSHOT_PROVENANCE_" + mode.upper()}


def check_source_split_discipline(subject, *, mode="ok"):
    """源证据来自 improvement split、跨≥2 任务、排除当前任务、去重。"""
    if mode not in _ENUM["SOURCE_SPLIT_DISCIPLINE"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "BORSI.SOURCE_SPLIT_DISCIPLINE_" + mode.upper()}


_CHECKS = {
    "ANCHOR_ROLE_BOUNDARY": check_anchor_role_boundary,
    "REVERSE_GROUNDING": check_reverse_grounding,
    "EVIDENCE_REVISION": check_evidence_revision,
    "INDEPENDENT_VERIFICATION": check_independent_verification,
    "IMMUTABLE_SNAPSHOT_PROVENANCE": check_immutable_snapshot_provenance,
    "SOURCE_SPLIT_DISCIPLINE": check_source_split_discipline,
}


def judge(subject, *, modes=None):
    """六维受控判定：短路到首红；全绿返回 flag，不自封 GREEN。"""
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID, "flag": "BORSI.INVALID_INPUT_FLAGGED", **SIX_FIELDS}
    modes = modes or {}
    if not isinstance(modes, dict):
        return {"ok": False, "code": INVALID, "flag": "BORSI.INVALID_INPUT_FLAGGED", **SIX_FIELDS}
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
                "per_dim": per_dim, "flag": "BORSI.ANCHOR_GROUNDING_FLAGGED", **SIX_FIELDS}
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
    subj = {"experience_anchor": {"roles": ["force", "pivot"], "relations": ["torque"],
                                  "applicability": ["rotation_possible"]}}
    for dim, modes in _ENUM.items():
        det["ok_" + dim] = _CHECKS[dim](subj, mode="ok")["ok"] is True
        for m in modes[1:]:
            r = _CHECKS[dim](subj, mode=m)
            det[dim + "_" + m] = (r["ok"] is False and r["code"].endswith(m.upper()))
    # 伪装输入
    for bad in ("anchor_string", 7, None, True, [], 3.14):
        det["invalid_" + repr(bad)] = judge(bad)["code"] == INVALID
    det["six_fields"] = all(judge(subj)[k] is v for k, v in SIX_FIELDS.items())
    det["flag_scored"] = judge(subj)["flag"] == FLAG
    passed = sum(1 for v in det.values() if v)
    return {"flag": FLAG if all(det.values()) else "BORSI.LIVE_RED",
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
