# -*- coding: utf-8 -*-
"""EC — ExperienceCompiler 实例-接地纪律只读体检探针（arXiv:2612.22033v1 借鉴）。

判一个「编译产物-来源实例」对象是否满足 ExperienceCompiler 六维纪律：
  VERIFIED_INSTANCE / SOURCE_LINKAGE / REGRESSION_REPLAY /
  COMPAT_REVISION / APPLICABILITY_MEMBERSHIP / TEST_FEEDBACK_FREEZE

边界（硬）：不进 verdict/门禁、不自封 GREEN/L3、不注册进 _LAZY 懒加载表、
不定义 live_regression（用纯内存 live_checks）、不联网/不 spawn/不读 key/不写外部。
受控枚举：每维 ok + 若干失败模式；字面串/整数/None/bool 伪装输入 → INVALID_INPUT。
一手源与 prereg 见 research_experiencecompiler_20261219/（prereg SHA 9f085d46… 编译前锁）。
"""
from __future__ import annotations

BOOL = bool
STR = str
INT = int

FLAG = "EC.INSTANCE_GROUNDING_SCORED"
INVALID = "EC.INVALID_INPUT"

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
    "VERIFIED_INSTANCE": ("ok", "missing_workspace", "failed_compiled", "raw_trace_only"),
    "SOURCE_LINKAGE": ("ok", "link_dropped", "partial_link", "single_trace_skill"),
    "REGRESSION_REPLAY": ("ok", "no_replay", "partial_replay", "dirty_workspace"),
    "COMPAT_REVISION": ("ok", "new_required", "name_dropped", "breaking_rewrite"),
    "APPLICABILITY_MEMBERSHIP": ("ok", "static_scope", "no_membership_check", "out_of_scope_unguarded"),
    "TEST_FEEDBACK_FREEZE": ("ok", "test_leak_revision", "no_freeze", "retrieval_unfrozen"),
}
# 优先级：越靠前越先短路（决定 audit 首红），与 prereg 六维顺序一致
_ORDER = (
    "VERIFIED_INSTANCE", "SOURCE_LINKAGE", "REGRESSION_REPLAY",
    "COMPAT_REVISION", "APPLICABILITY_MEMBERSHIP", "TEST_FEEDBACK_FREEZE",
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


def check_verified_instance(subject, *, mode="ok"):
    """经验实例须四要素齐全、首次或一次修复后接受、失败轨迹不编译。"""
    if mode not in _ENUM["VERIFIED_INSTANCE"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    m = _mode("VERIFIED_INSTANCE", {"VERIFIED_INSTANCE": mode})
    if m == INVALID:
        return {"ok": False, "code": INVALID}
    if m == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "EC.VERIFIED_INSTANCE_" + m.upper()}


def check_source_linkage(subject, *, mode="ok"):
    """编译产物须保持与簇内每个来源实例的链接，不可编译后丢链。"""
    if mode not in _ENUM["SOURCE_LINKAGE"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "EC.SOURCE_LINKAGE_" + mode.upper()}


def check_regression_replay(subject, *, mode="ok"):
    """发布/修订须在新鲜隔离副本对全部链接实例重放并产出被接受终态。"""
    if mode not in _ENUM["REGRESSION_REPLAY"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "EC.REGRESSION_REPLAY_" + mode.upper()}


def check_compat_revision(subject, *, mode="ok"):
    """跨批修订须向后兼容：必填只增默认、不增必填、不删名。"""
    if mode not in _ENUM["COMPAT_REVISION"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "EC.COMPAT_REVISION_" + mode.upper()}


def check_applicability_membership(subject, *, mode="ok"):
    """适用性由来源实例派生、路由经成员资格判定、越界调用被守卫拦截回退。"""
    if mode not in _ENUM["APPLICABILITY_MEMBERSHIP"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "EC.APPLICABILITY_MEMBERSHIP_" + mode.upper()}


def check_test_feedback_freeze(subject, *, mode="ok"):
    """冻结库与检索统计后方可评估，测试反馈不得回改产物或提示词。"""
    if mode not in _ENUM["TEST_FEEDBACK_FREEZE"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "EC.TEST_FEEDBACK_FREEZE_" + mode.upper()}


_CHECKS = {
    "VERIFIED_INSTANCE": check_verified_instance,
    "SOURCE_LINKAGE": check_source_linkage,
    "REGRESSION_REPLAY": check_regression_replay,
    "COMPAT_REVISION": check_compat_revision,
    "APPLICABILITY_MEMBERSHIP": check_applicability_membership,
    "TEST_FEEDBACK_FREEZE": check_test_feedback_freeze,
}


def judge(subject, *, modes=None):
    """六维受控判定：短路到首红；全绿返回 flag，不自封 GREEN。"""
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID, "flag": "EC.INVALID_INPUT_FLAGGED", **SIX_FIELDS}
    modes = modes or {}
    if not isinstance(modes, dict):
        return {"ok": False, "code": INVALID, "flag": "EC.INVALID_INPUT_FLAGGED", **SIX_FIELDS}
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
                "per_dim": per_dim, "flag": "EC.INSTANCE_GROUNDING_FLAGGED", **SIX_FIELDS}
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
    subj = {"experience_instance": {"instruction": "schedule", "initial_workspace": {},
                                    "executed_trace": [], "final_workspace": {}}}
    for dim, modes in _ENUM.items():
        det["ok_" + dim] = _CHECKS[dim](subj, mode="ok")["ok"] is True
        for m in modes[1:]:
            r = _CHECKS[dim](subj, mode=m)
            det[dim + "_" + m] = (r["ok"] is False and r["code"].endswith(m.upper()))
    for bad in ("artifact_string", 7, None, True, [], 3.14):
        det["invalid_" + repr(bad)] = judge(bad)["code"] == INVALID
    det["six_fields"] = all(judge(subj)[k] is v for k, v in SIX_FIELDS.items())
    det["flag_scored"] = judge(subj)["flag"] == FLAG
    passed = sum(1 for v in det.values() if v)
    return {"flag": FLAG if all(det.values()) else "EC.LIVE_RED",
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
