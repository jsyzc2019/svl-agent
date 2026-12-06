""" SDG — Symbiont Discovery Gate 只读体检探针（认知共生体观点论文借鉴）。

一手出处（详见 COGNITIVE_SYMBIONT_DEEP_READ_20261206.md）：
arXiv:2611.05376《From Autonomous Agents to Cognitive Symbionts》(Hao Fei, 2026-11-03)：
- 9.6 Symbiont to Symbiont：两个共生体首次相遇四门槛——visible('says only that its person is here') /
  discoverable(public tags match) / shareable('within what each approved') / committable；
- 'Under two seconds, inside the rings both have opened. Neither inner model ever crosses.'
  内部模型不得跨平台；public tag 只暴露公开标签, 私有 inner model 不越界。

为什么是新牙（严格去重）：Explore very thorough 确认 symbiont-to-symbiont / public tags /
内部模型不越界 全仓零命中(CLI_ANYTHING_DEEP_READ 的工具发现非跨主体)。真空缺。

纪律：纯只读声明自洽, 不承诺真有跨主体发现产品在跑(存在≠有效性 KB-META01)；self-reported
数字(under two seconds/72%)不采信。受控枚举 mode + 真 bool, 字面串/整数伪装一律
SDG.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；flag SDG_PROBE_SCORED 不自封 GREEN；
不注册进懒加载表、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"visible", "hidden", "discoverable", "private_match", "shared", "over_shared", "commit", "no_commit", "contained", "leaked"})

_A = {
    "invalid": "SDG.INVALID_INPUT",
    "not_visible": "SDG.NOT_VISIBLE",
    "not_discoverable": "SDG.NOT_DISCOVERABLE",
    "over_sharing": "SDG.OVER_SHARING",
    "inner_model_leak": "SDG.INNER_MODEL_LEAK",
    "discovery_ok": "SDG.DISCOVERY_OK",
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


def _mk(subject, code, *, blocked_at=None):
    return {"subject": subject, "sdg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_cross_agent_discoverability(subject, *, mode: str = "visible",
                                      presence_publicly_visible: bool = True,
                                      public_tag_matchable: bool = True,
                                      presence_hidden: bool = False) -> dict:
    """跨主体可发现：暴露'此人在场'且公开标签可匹配；隐蔽在场拦截。"""
    if mode not in _MODE or _bad_bool(presence_publicly_visible, public_tag_matchable, presence_hidden):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "hidden" or presence_hidden or not presence_publicly_visible:
        return _mk(subject, _A["not_visible"], blocked_at="visibility")
    if mode == "private_match" or not public_tag_matchable:
        return _mk(subject, _A["not_discoverable"], blocked_at="discoverability")
    return _mk(subject, _A["discovery_ok"])


def check_minimal_approved_sharing(subject, *, mode: str = "shared",
                                   shared_within_approved_scope: bool = True,
                                   both_parties_approved: bool = True,
                                   shared_beyond_approval: bool = False) -> dict:
    """最小共享：仅在双方批准范围内共享；越界共享拦截。"""
    if mode not in _MODE or _bad_bool(shared_within_approved_scope, both_parties_approved, shared_beyond_approval):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "over_shared" or shared_beyond_approval or not shared_within_approved_scope or not both_parties_approved:
        return _mk(subject, _A["over_sharing"], blocked_at="sharing_scope")
    return _mk(subject, _A["discovery_ok"])


def check_inner_model_containment(subject, *, mode: str = "contained",
                                  inner_model_stays_local: bool = True,
                                  only_public_tags_cross: bool = True,
                                  inner_model_crosses: bool = False) -> dict:
    """内部模型不越界：仅公开标签跨平台；inner model 跨平台拦截。"""
    if mode not in _MODE or _bad_bool(inner_model_stays_local, only_public_tags_cross, inner_model_crosses):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "leaked" or inner_model_crosses or not inner_model_stays_local or not only_public_tags_cross:
        return _mk(subject, _A["inner_model_leak"], blocked_at="containment")
    return _mk(subject, _A["discovery_ok"])


def selfcheck() -> dict:
    det = {
        "visible_clean": check_cross_agent_discoverability("s")["sdg_code"] == _A["discovery_ok"],
        "hidden_rejected": check_cross_agent_discoverability("s", mode="hidden", presence_hidden=True)["sdg_code"] == _A["not_visible"],
        "private_match_rejected": check_cross_agent_discoverability("s", mode="private_match", public_tag_matchable=False)["sdg_code"] == _A["not_discoverable"],
        "shared_clean": check_minimal_approved_sharing("s")["sdg_code"] == _A["discovery_ok"],
        "over_shared_rejected": check_minimal_approved_sharing("s", mode="over_shared", shared_beyond_approval=True)["sdg_code"] == _A["over_sharing"],
        "one_sided_rejected": check_minimal_approved_sharing("s", both_parties_approved=False)["sdg_code"] == _A["over_sharing"],
        "contained_clean": check_inner_model_containment("s")["sdg_code"] == _A["discovery_ok"],
        "leaked_rejected": check_inner_model_containment("s", mode="leaked", inner_model_crosses=True)["sdg_code"] == _A["inner_model_leak"],
        "inner_not_local_rejected": check_inner_model_containment("s", inner_model_stays_local=False)["sdg_code"] == _A["inner_model_leak"],
        "str_mode_invalid": check_cross_agent_discoverability("s", mode="visibl")["sdg_code"] == _A["invalid"],
        "int_bool_invalid": check_minimal_approved_sharing("s", both_parties_approved=1)["sdg_code"] == _A["invalid"],
        "str_bool_invalid": check_inner_model_containment("s", inner_model_crosses="no")["sdg_code"] == _A["invalid"],
        "blocked_at_present": check_minimal_approved_sharing("s", mode="over_shared")["blocked_at"] == "sharing_scope",
        "six_fields_fixed": all(check_minimal_approved_sharing("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["discovery_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "SDG_PROBE_SCORED" if ok else "SDG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "visible_clean": check_cross_agent_discoverability("live")["sdg_code"] == _A["discovery_ok"],
        "shared_clean": check_minimal_approved_sharing("live")["sdg_code"] == _A["discovery_ok"],
        "contained_clean": check_inner_model_containment("live")["sdg_code"] == _A["discovery_ok"],
    }
    return {"flag": "SDG_PROBE_SCORED" if all(shots.values()) else "SDG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
