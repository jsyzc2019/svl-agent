"""CPS — Cache Prefix Stability 只读体检探针（Claude Code Prompt Cache 纪律借鉴）。

一手出处（详见 CLAUDE_CODE_SOURCE_DEEP_READ_20261205.md）：
- 溯源：v2.1.88 经 npm source map 泄露；原始 TS 源码因 DMCA 下架不可一手获取；
  机制来自 S2/S3 多源交叉印证（微信 rumor + 腾讯云术哥 + sanbuphy README），不采信数字。
- Prompt Cache 分段：静态段（身份/安全规则/风格/工具基础指南，会话内不变）与动态段
  （cwd/Git 状态/MCP 配置）用 SYSTEM_PROMPT_DYNAMIC_BOUNDARY 硬标记分离；
  工具描述按字母表确定性排序（内置前缀+MCP 后缀）防顺序抖动击穿缓存；
  配置路径内容哈希映射防路径串变化；状态外置（Agent 列表从工具描述剥离到 Attachments）
  防列表变化重建缓存。

为什么是新牙（严格去重）：
- 全仓 grep '确定性排序/状态外置/cache击穿/前缀稳定' 零命中；
- credential_boundary_integrity 命中'字节级'但那是凭证边界语义，非提示缓存前缀稳定；
- 本探针判'提示前缀是否静态/动态分段、工具/配置是否确定性排序、易变状态是否外置、
  是否无硬边界导致前缀抖动'，是 prompt 缓存前缀稳定性拦截面，不承诺真的有缓存在跑
  （存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 CPS.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CPS_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "CPS.INVALID_INPUT",
    "no_boundary": "CPS.NO_STATIC_DYNAMIC_BOUNDARY",
    "mutable_in_static": "CPS.MUTABLE_IN_STATIC_SEGMENT",
    "nondeterministic_order": "CPS.NONDETERMINISTIC_ORDER",
    "state_inline": "CPS.VOLATILE_STATE_INLINE",
    "prefix_ok": "CPS.PREFIX_STABLE",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "cps_code": code, **_boundary_fields()}


def check_segment_boundary(subject, *, has_hard_boundary: bool = True,
                           static_dynamic_split: bool = True) -> dict:
    """静态段/动态段须有硬边界标记，否则前缀分段失效。"""
    if _bad_bool(has_hard_boundary, static_dynamic_split):
        return _mk(subject, _A["invalid"])
    if not has_hard_boundary or not static_dynamic_split:
        return _mk(subject, _A["no_boundary"])
    return _mk(subject, _A["prefix_ok"])


def check_static_purity(subject, *, volatile_in_static: bool = False,
                        cwd_or_git_in_static: bool = False) -> dict:
    """静态段不得含易变内容（cwd/Git 状态/MCP 配置），否则前缀抖动。"""
    if _bad_bool(volatile_in_static, cwd_or_git_in_static):
        return _mk(subject, _A["invalid"])
    if volatile_in_static or cwd_or_git_in_static:
        return _mk(subject, _A["mutable_in_static"])
    return _mk(subject, _A["prefix_ok"])


def check_deterministic_order(subject, *,
                              tool_order: tuple = ("BashTool", "FileEditTool", "FileReadTool"),
                              sorted_alphabetically: bool = True) -> dict:
    """工具描述须确定性（字母表）排序，顺序抖动会击穿缓存。"""
    if not isinstance(tool_order, (tuple, list)):
        return _mk(subject, _A["invalid"])
    if any(type(x) is not str for x in tool_order):
        return _mk(subject, _A["invalid"])
    if type(sorted_alphabetically) is not bool:
        return _mk(subject, _A["invalid"])
    if sorted_alphabetically and list(tool_order) != sorted(tool_order):
        return _mk(subject, _A["nondeterministic_order"])
    if not sorted_alphabetically:
        return _mk(subject, _A["nondeterministic_order"])
    return _mk(subject, _A["prefix_ok"])


def check_state_externalized(subject, *, volatile_state_inline: bool = False,
                             moved_to_attachments: bool = True) -> dict:
    """易变状态（Agent 列表等）须外置到附件，不得内联在工具描述里。"""
    if _bad_bool(volatile_state_inline, moved_to_attachments):
        return _mk(subject, _A["invalid"])
    if volatile_state_inline or not moved_to_attachments:
        return _mk(subject, _A["state_inline"])
    return _mk(subject, _A["prefix_ok"])


def audit(subject, *, has_hard_boundary: bool = True, static_dynamic_split: bool = True,
          volatile_in_static: bool = False, cwd_or_git_in_static: bool = False,
          tool_order: tuple = ("BashTool", "FileEditTool", "FileReadTool"),
          sorted_alphabetically: bool = True, volatile_state_inline: bool = False,
          moved_to_attachments: bool = True) -> dict:
    """缓存前缀稳定全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_segment_boundary(subject, has_hard_boundary=has_hard_boundary,
                               static_dynamic_split=static_dynamic_split),
        check_static_purity(subject, volatile_in_static=volatile_in_static,
                            cwd_or_git_in_static=cwd_or_git_in_static),
        check_deterministic_order(subject, tool_order=tool_order,
                                  sorted_alphabetically=sorted_alphabetically),
        check_state_externalized(subject, volatile_state_inline=volatile_state_inline,
                                 moved_to_attachments=moved_to_attachments),
    ]
    for s in steps:
        if s["cps_code"] != _A["prefix_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["cps_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_boundary_detected": check_segment_boundary("c1", has_hard_boundary=False)["cps_code"] == _A["no_boundary"],
        "C1_no_split_detected": check_segment_boundary("c1b", static_dynamic_split=False)["cps_code"] == _A["no_boundary"],
        "C1_clean": check_segment_boundary("c1c")["cps_code"] == _A["prefix_ok"],
        "C2_volatile_detected": check_static_purity("c2", cwd_or_git_in_static=True)["cps_code"] == _A["mutable_in_static"],
        "C2_clean": check_static_purity("c2b")["cps_code"] == _A["prefix_ok"],
        "C3_unsorted_detected": check_deterministic_order("c3", tool_order=("FileReadTool", "BashTool"), sorted_alphabetically=True)["cps_code"] == _A["nondeterministic_order"],
        "C3_mode_off_detected": check_deterministic_order("c3b", tool_order=("BashTool", "FileReadTool"), sorted_alphabetically=False)["cps_code"] == _A["nondeterministic_order"],
        "C3_clean": check_deterministic_order("c3c")["cps_code"] == _A["prefix_ok"],
        "C4_inline_detected": check_state_externalized("c4", volatile_state_inline=True)["cps_code"] == _A["state_inline"],
        "C4_no_ext_detected": check_state_externalized("c4b", moved_to_attachments=False)["cps_code"] == _A["state_inline"],
        "C4_clean": check_state_externalized("c4c")["cps_code"] == _A["prefix_ok"],
        "enum_guard": check_deterministic_order("c5", tool_order="BashTool")["cps_code"] == _A["invalid"],
        "int_guard": check_segment_boundary("c6", has_hard_boundary=1)["cps_code"] == _A["invalid"],
        "audit_volatile_detected": audit("c7", cwd_or_git_in_static=True)["ok"] is False,
        "audit_unsorted_detected": audit("c8", tool_order=("FileReadTool", "BashTool"))["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "CPS_PROBE_SCORED" if ok else "CPS_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_boundary": audit("live_c1", has_hard_boundary=False)["ok"] is False,
        "mutable_static": audit("live_c2", cwd_or_git_in_static=True)["ok"] is False,
        "unsorted": audit("live_c3", tool_order=("FileReadTool", "BashTool"))["ok"] is False,
        "inline_state": audit("live_c4", volatile_state_inline=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "CPS_LIVE_GREEN" if ok else "CPS_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
