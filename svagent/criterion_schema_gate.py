""" CSG — Criterion Schema Gate 只读体检探针（能力画像改进借鉴）。

一手出处（详见 CAPABILITY_PROFILE_IMPROVEMENT_20261206.md）：
三轮 Safari 出门试水 R3 §4.3 工程债：判据族"无对外 schema"——受控枚举/真 bool/
注入格式不外露，R1/R2 两次踩坑（INVALID_INPUT 误判），R3 锁前核实签名才避免。
盲预测者必须去读源码才能知道 check_verifier_groundtruth 的第几参是 bool、
gameability_checked 是枚举还是布尔——这是可被机械消掉的契约缺口。

判据纪律（本仓迁移）：一个可对外调用的判据须声明四类 schema——①受控枚举全集；
②真 bool 参数（不接受整数/字面串）；③注入格式（非受控输入→INVALID_INPUT）；
④返回码空间（专属 code 集而非自由文本）。缺一类即给专属警示码。
与 interface_contract_honesty 区分：后者判外部 API 客户端声称的控制边界，
本探针判判据族自身的可调用契约是否显式声明。

纪律：纯只读声明自洽, 不承诺真有对外 schema 服务在跑(存在≠有效性 KB-META01)；
受控枚举 mode + 真 bool, 字面串/整数伪装一律 CSG.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；flag CSG_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义
live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "declared", "undeclared", "partial", "typed", "untyped",
    "injection_declared", "injection_hidden", "closed", "open",
})

_A = {
    "invalid": "CSG.INVALID_INPUT",
    "enum_declared": "CSG.ENUM_DECLARED",
    "enum_undeclared": "CSG.ENUM_UNDECLARED",
    "bool_typed": "CSG.BOOL_TYPED",
    "bool_untyped": "CSG.BOOL_UNTYPED",
    "injection_declared": "CSG.INJECTION_DECLARED",
    "injection_hidden": "CSG.INJECTION_HIDDEN",
    "code_space_closed": "CSG.CODE_SPACE_CLOSED",
    "code_space_open": "CSG.CODE_SPACE_OPEN",
    "schema_ok": "CSG.SCHEMA_OK",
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
    return {"subject": subject, "csg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_enum_declared(subject, *, mode: str = "declared",
                        enum_published: bool = True,
                        enum_values_listed: bool = True,
                        enum_hidden_in_source: bool = False) -> dict:
    """受控枚举全集须对外声明，不藏在源码里。"""
    if mode not in _MODE or _bad_bool(enum_published, enum_values_listed, enum_hidden_in_source):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (mode == "undeclared" or enum_hidden_in_source
            or not enum_published or not enum_values_listed):
        return _mk(subject, _A["enum_undeclared"], blocked_at="enum")
    return _mk(subject, _A["enum_declared"])


def check_bool_typed(subject, *, mode: str = "typed",
                     bool_params_declared: bool = True,
                     rejects_int_and_str: bool = True,
                     coerces_int_to_bool: bool = False) -> dict:
    """真 bool 参数须声明且拒绝整数/字面串伪装。"""
    if mode not in _MODE or _bad_bool(bool_params_declared, rejects_int_and_str, coerces_int_to_bool):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "untyped" or coerces_int_to_bool or not bool_params_declared or not rejects_int_and_str:
        return _mk(subject, _A["bool_untyped"], blocked_at="bool")
    return _mk(subject, _A["bool_typed"])


def check_injection_format_declared(subject, *, mode: str = "injection_declared",
                                    invalid_contract_declared: bool = True,
                                    invalid_code_published: bool = True,
                                    silent_coercion: bool = False) -> dict:
    """注入格式须声明：非受控输入→专属 INVALID_INPUT 码，不静默吞。"""
    if mode not in _MODE or _bad_bool(invalid_contract_declared, invalid_code_published, silent_coercion):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (mode == "injection_hidden" or silent_coercion
            or not invalid_contract_declared or not invalid_code_published):
        return _mk(subject, _A["injection_hidden"], blocked_at="injection")
    return _mk(subject, _A["injection_declared"])


def check_code_space_declared(subject, *, mode: str = "closed",
                              code_set_published: bool = True,
                              code_is_finite: bool = True,
                              free_text_verdict: bool = False) -> dict:
    """返回码空间须是有限专属集，不是自由文本。"""
    if mode not in _MODE or _bad_bool(code_set_published, code_is_finite, free_text_verdict):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "open" or free_text_verdict or not code_set_published or not code_is_finite:
        return _mk(subject, _A["code_space_open"], blocked_at="codespace")
    return _mk(subject, _A["code_space_closed"])


def selfcheck() -> dict:
    det = {
        "enum_clean": check_enum_declared("s")["csg_code"] == _A["enum_declared"],
        "enum_undeclared_rejected": check_enum_declared("s", mode="undeclared", enum_hidden_in_source=True)["csg_code"] == _A["enum_undeclared"],
        "enum_hidden_rejected": check_enum_declared("s", enum_hidden_in_source=True)["csg_code"] == _A["enum_undeclared"],
        "bool_clean": check_bool_typed("s")["csg_code"] == _A["bool_typed"],
        "untyped_rejected": check_bool_typed("s", mode="untyped", coerces_int_to_bool=True)["csg_code"] == _A["bool_untyped"],
        "coerce_rejected": check_bool_typed("s", coerces_int_to_bool=True)["csg_code"] == _A["bool_untyped"],
        "injection_clean": check_injection_format_declared("s")["csg_code"] == _A["injection_declared"],
        "injection_hidden_rejected": check_injection_format_declared("s", mode="injection_hidden", silent_coercion=True)["csg_code"] == _A["injection_hidden"],
        "silent_coerce_rejected": check_injection_format_declared("s", silent_coercion=True)["csg_code"] == _A["injection_hidden"],
        "codespace_clean": check_code_space_declared("s")["csg_code"] == _A["code_space_closed"],
        "open_rejected": check_code_space_declared("s", mode="open", free_text_verdict=True)["csg_code"] == _A["code_space_open"],
        "free_text_rejected": check_code_space_declared("s", free_text_verdict=True)["csg_code"] == _A["code_space_open"],
        "str_mode_invalid": check_enum_declared("s", mode="declar")["csg_code"] == _A["invalid"],
        "int_bool_invalid": check_bool_typed("s", bool_params_declared=1)["csg_code"] == _A["invalid"],
        "str_bool_invalid": check_injection_format_declared("s", silent_coercion="no")["csg_code"] == _A["invalid"],
        "blocked_at_present": check_code_space_declared("s", mode="open")["blocked_at"] == "codespace",
        "six_fields_fixed": all(check_code_space_declared("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["schema_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "CSG_PROBE_SCORED" if ok else "CSG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "enum_clean": check_enum_declared("live")["csg_code"] == _A["enum_declared"],
        "bool_clean": check_bool_typed("live")["csg_code"] == _A["bool_typed"],
        "injection_clean": check_injection_format_declared("live")["csg_code"] == _A["injection_declared"],
        "codespace_clean": check_code_space_declared("live")["csg_code"] == _A["code_space_closed"],
    }
    return {"flag": "CSG_PROBE_SCORED" if all(shots.values()) else "CSG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
