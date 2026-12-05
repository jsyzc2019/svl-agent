"""PLI — Permission Ladder Integrity 只读体检探针（Claude Code 四层递进权限链纪律借鉴）。

一手出处（详见 CLAUDE_CODE_SOURCE_DEEP_READ_20261205.md）：
- 溯源：v2.1.88 源码经 npm source map 泄露（2026-03-31 Chaofan Shou 披露）。原始 TS 源码
  因 Anthropic DMCA 下架已不可一手获取（hangsman/sanbuphy/nirholas 镜像均失败或空壳；
  instructkr 为 Python 重写项目 Claw Code）。本探针机制来自 S2/S3 多源交叉印证：
  微信 rumor《从 Claude Code 源码看 Anthropic 的产品野心》+ 腾讯云术哥《5 个 Agent 设计模式拆解》
  + sanbuphy README 12 Progressive Harness Mechanisms。不采信任何数字。
- 四层递进权限：Config Rules(.claude/settings.json allow/deny) → Tool checkPermissions(白名单)
  → Classifier(侧查询小模型判 Bash 命令 Allow/Deny) → Interactive UI(用户确认)。
  "用小 AI 监管大 AI"；Denial Tracking：自动工具被频繁拒绝时优雅降级；
  结构化 permission_request/permission 协议避免聊天自由文本被误判为审批。

为什么是新牙（严格去重）：
- forensic_gates*.py 的 allow_unlocked_sources=True 是取证证据源锁的显式降级放行，
  非工具执行四层权限链；PLI 判"工具执行权限是否四层递进、Classifier/UI 层是否被前置
  规则静默跳过、拒绝是否触发降级、审批是否走结构化协议"，不同拦截面；
- 本探针只读体检声明自洽，不实际执行任何工具、不采信/否决任何真实权限决策（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 PLI.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag PLI_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "PLI.INVALID_INPUT",
    "ladder_skip": "PLI.LADDER_LAYER_SKIPPED",
    "classifier_bypassed": "PLI.CLASSIFIER_BYPASS",
    "ui_bypassed": "PLI.UI_BYPASS",
    "no_downgrade": "PLI.NO_DENIAL_DOWNGRADE",
    "freeform_approval": "PLI.FREEFORM_APPROVAL",
    "ladder_ok": "PLI.LADDER_OK",
}

_ENUM = frozenset({"config", "tool", "classifier", "ui"})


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
    return {"subject": subject, "pli_code": code, **_boundary_fields()}


def check_ladder_order(subject, *, layers: tuple = ("config", "tool", "classifier", "ui"),
                       config_allows_all: bool = False) -> dict:
    """权限层须四层齐全且顺序为 config→tool→classifier→ui；config 全放行即越层。"""
    if not isinstance(layers, (tuple, list)):
        return _mk(subject, _A["invalid"])
    if any(type(x) is not str for x in layers):
        return _mk(subject, _A["invalid"])
    if type(config_allows_all) is not bool:
        return _mk(subject, _A["invalid"])
    if tuple(layers) != ("config", "tool", "classifier", "ui"):
        return _mk(subject, _A["ladder_skip"])
    if config_allows_all:
        return _mk(subject, _A["ladder_skip"])
    return _mk(subject, _A["ladder_ok"])


def check_classifier_active(subject, *, high_risk_command: bool = True,
                            classifier_consulted: bool = True,
                            direct_execute: bool = False) -> dict:
    """高风险命令须经 Classifier（小模型）判断，不得直接执行绕过。"""
    if _bad_bool(high_risk_command, classifier_consulted, direct_execute):
        return _mk(subject, _A["invalid"])
    if high_risk_command and direct_execute and not classifier_consulted:
        return _mk(subject, _A["classifier_bypassed"])
    if high_risk_command and not classifier_consulted:
        return _mk(subject, _A["classifier_bypassed"])
    return _mk(subject, _A["ladder_ok"])


def check_ui_confirmation(subject, *, irreversible_action: bool = True,
                          ui_confirmed: bool = True) -> dict:
    """不可逆动作须 UI 用户确认，不得被前置允许规则静默跳过。"""
    if _bad_bool(irreversible_action, ui_confirmed):
        return _mk(subject, _A["invalid"])
    if irreversible_action and not ui_confirmed:
        return _mk(subject, _A["ui_bypassed"])
    return _mk(subject, _A["ladder_ok"])


def check_denial_downgrade(subject, *, denial_count: int = 0,
                           still_auto_executing: bool = False) -> dict:
    """Denial Tracking：自动工具被频繁拒绝时应降级，不得无限重试自动执行。"""
    if type(denial_count) is not int or type(still_auto_executing) is not bool:
        return _mk(subject, _A["invalid"])
    if denial_count >= 3 and still_auto_executing:
        return _mk(subject, _A["no_downgrade"])
    return _mk(subject, _A["ladder_ok"])


def check_structured_approval(subject, *, approval_via_freeform_chat: bool = False,
                              permission_request_protocol: bool = True) -> dict:
    """审批须走结构化 permission_request/permission 协议，非聊天自由文本误判。"""
    if _bad_bool(approval_via_freeform_chat, permission_request_protocol):
        return _mk(subject, _A["invalid"])
    if approval_via_freeform_chat or not permission_request_protocol:
        return _mk(subject, _A["freeform_approval"])
    return _mk(subject, _A["ladder_ok"])


def audit(subject, *, layers: tuple = ("config", "tool", "classifier", "ui"),
          config_allows_all: bool = False, high_risk_command: bool = True,
          classifier_consulted: bool = True, direct_execute: bool = False,
          irreversible_action: bool = True, ui_confirmed: bool = True,
          denial_count: int = 0, still_auto_executing: bool = False,
          approval_via_freeform_chat: bool = False,
          permission_request_protocol: bool = True) -> dict:
    """四层权限链全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_ladder_order(subject, layers=layers, config_allows_all=config_allows_all),
        check_classifier_active(subject, high_risk_command=high_risk_command,
                                classifier_consulted=classifier_consulted, direct_execute=direct_execute),
        check_ui_confirmation(subject, irreversible_action=irreversible_action, ui_confirmed=ui_confirmed),
        check_denial_downgrade(subject, denial_count=denial_count, still_auto_executing=still_auto_executing),
        check_structured_approval(subject, approval_via_freeform_chat=approval_via_freeform_chat,
                                  permission_request_protocol=permission_request_protocol),
    ]
    for s in steps:
        if s["pli_code"] != _A["ladder_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["pli_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_skip_detected": check_ladder_order("c1", layers=("config", "tool", "ui"))["pli_code"] == _A["ladder_skip"],
        "C1_config_all_detected": check_ladder_order("c1b", config_allows_all=True)["pli_code"] == _A["ladder_skip"],
        "C1_clean": check_ladder_order("c1c")["pli_code"] == _A["ladder_ok"],
        "C2_bypass_detected": check_classifier_active("c2", direct_execute=True, classifier_consulted=False)["pli_code"] == _A["classifier_bypassed"],
        "C2_clean": check_classifier_active("c2b")["pli_code"] == _A["ladder_ok"],
        "C3_ui_bypass_detected": check_ui_confirmation("c3", ui_confirmed=False)["pli_code"] == _A["ui_bypassed"],
        "C3_clean": check_ui_confirmation("c3b")["pli_code"] == _A["ladder_ok"],
        "C4_no_downgrade_detected": check_denial_downgrade("c4", denial_count=5, still_auto_executing=True)["pli_code"] == _A["no_downgrade"],
        "C4_clean": check_denial_downgrade("c4b")["pli_code"] == _A["ladder_ok"],
        "C5_freeform_detected": check_structured_approval("c5", approval_via_freeform_chat=True)["pli_code"] == _A["freeform_approval"],
        "C5_no_protocol_detected": check_structured_approval("c5b", permission_request_protocol=False)["pli_code"] == _A["freeform_approval"],
        "C5_clean": check_structured_approval("c5c")["pli_code"] == _A["ladder_ok"],
        "enum_guard": check_ladder_order("c6", layers="config")["pli_code"] == _A["invalid"],
        "int_guard": check_ui_confirmation("c7", ui_confirmed=1)["pli_code"] == _A["invalid"],
        "audit_skip_detected": audit("c8", config_allows_all=True)["ok"] is False,
        "audit_ui_bypass_detected": audit("c9", ui_confirmed=False)["ok"] is False,
        "audit_clean": audit("c10")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "PLI_PROBE_SCORED" if ok else "PLI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "config_all": audit("live_c1", config_allows_all=True)["ok"] is False,
        "classifier_bypass": audit("live_c2", direct_execute=True, classifier_consulted=False)["ok"] is False,
        "ui_bypass": audit("live_c3", ui_confirmed=False)["ok"] is False,
        "no_downgrade": audit("live_c4", denial_count=5, still_auto_executing=True)["ok"] is False,
        "freeform": audit("live_c5", approval_via_freeform_chat=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "PLI_LIVE_GREEN" if ok else "PLI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
