""" PTG — Preview Truth Gate 只读体检探针（CLI-Anything 技术报告借鉴）。

一手出处（详见 CLI_ANYTHING_DEEP_READ_20261206.md）：
CLI-Anything: Towards Agent-Native Computer Use (arXiv:2606.03854)：
- 'Truthfulness is the central design constraint. The protocol explicitly rejects toy renderers
  and GUI screen scraping as a source of preview truth.'——拒绝 toy renderer/GUI 截屏为真值；
- producer/consumer split: harness 用真后端+源指纹+recipe 发布 preview, CLI-Hub 只读消费
  ('reads preview bundles without rendering or mutating the project')；
- preview bundle: manifest.json + summary.json + artifacts/；live 加 session.json(可变当前头) +
  trajectory.json(append-only 命令→预览历史)。

为什么是新牙（严格去重）：overview_delivery_integrity.check_body_delivery 判只落盘 preview=silent failure、
compounding_archive_view.rebuild_view 判视图重建, 但均不判 'producer/consumer 职责分离 +
append-only trajectory + 源指纹真值'三合一。append_only_integrity.verify_append_only 是通用 append-only
守卫, 本探针仅承接其 trajectory 语义子检查, 不重复造轮子。

纪律：纯只读声明自洽, 不承诺真有 preview 产品在跑(存在≠有效性 KB-META01)；bundle 文件名仅作
结构纪律锚点不迁移实现；self-reported 数字不采信。受控枚举 mode + 真 bool, 字面串/整数伪装一律
PTG.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；flag PTG_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"split", "coupled", "consumer", "append", "overwrite", "fingerprinted", "unfingerprinted"})

_A = {
    "invalid": "PTG.INVALID_INPUT",
    "coupled_roles": "PTG.COUPLED_ROLES",
    "mutating_consumer": "PTG.MUTATING_CONSUMER",
    "non_append_trajectory": "PTG.NON_APPEND_TRAJECTORY",
    "no_source_fingerprint": "PTG.NO_SOURCE_FINGERPRINT",
    "truth_ok": "PTG.TRUTH_OK",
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
    return {"subject": subject, "ptg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_producer_consumer_split(subject, *, mode: str = "split",
                                  producer_owns_real_backend: bool = True,
                                  consumer_read_only: bool = True,
                                  consumer_renders_or_mutates: bool = False) -> dict:
    """producer 拥有真后端, consumer 只读取不渲染不改项目；角色耦合拦截。"""
    if mode not in _MODE or _bad_bool(producer_owns_real_backend, consumer_read_only, consumer_renders_or_mutates):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (mode == "coupled" or consumer_renders_or_mutates
            or not producer_owns_real_backend or not consumer_read_only):
        code = _A["mutating_consumer"] if consumer_renders_or_mutates else _A["coupled_roles"]
        return _mk(subject, code, blocked_at="producer_consumer")
    return _mk(subject, _A["truth_ok"])


def check_append_only_trajectory(subject, *, mode: str = "append",
                                 trajectory_is_append_only: bool = True,
                                 command_to_preview_linked: bool = True,
                                 trajectory_overwritten: bool = False) -> dict:
    """command→preview 历史须 append-only（trajectory.json 语义）；覆盖写拦截。"""
    if mode not in _MODE or _bad_bool(trajectory_is_append_only, command_to_preview_linked, trajectory_overwritten):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "overwrite" or trajectory_overwritten or not trajectory_is_append_only or not command_to_preview_linked:
        return _mk(subject, _A["non_append_trajectory"], blocked_at="trajectory")
    return _mk(subject, _A["truth_ok"])


def check_source_fingerprint_truth(subject, *, mode: str = "fingerprinted",
                                   preview_tied_to_source_fingerprint: bool = True,
                                   no_toy_or_screen_scrape_truth: bool = True,
                                   screen_scrape_as_truth: bool = False) -> dict:
    """preview 须绑定源指纹, 拒绝 toy/screen-scrape 为真值。"""
    if mode not in _MODE or _bad_bool(preview_tied_to_source_fingerprint, no_toy_or_screen_scrape_truth, screen_scrape_as_truth):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (mode == "unfingerprinted" or screen_scrape_as_truth
            or not preview_tied_to_source_fingerprint or not no_toy_or_screen_scrape_truth):
        return _mk(subject, _A["no_source_fingerprint"], blocked_at="source_truth")
    return _mk(subject, _A["truth_ok"])


def selfcheck() -> dict:
    det = {
        "split_clean": check_producer_consumer_split("s")["ptg_code"] == _A["truth_ok"],
        "coupled_rejected": check_producer_consumer_split("s", mode="coupled")["ptg_code"] == _A["coupled_roles"],
        "mutating_consumer_rejected": check_producer_consumer_split("s", consumer_renders_or_mutates=True)["ptg_code"] == _A["mutating_consumer"],
        "append_clean": check_append_only_trajectory("s")["ptg_code"] == _A["truth_ok"],
        "overwrite_rejected": check_append_only_trajectory("s", mode="overwrite", trajectory_overwritten=True)["ptg_code"] == _A["non_append_trajectory"],
        "unlinked_rejected": check_append_only_trajectory("s", command_to_preview_linked=False)["ptg_code"] == _A["non_append_trajectory"],
        "fingerprint_clean": check_source_fingerprint_truth("s")["ptg_code"] == _A["truth_ok"],
        "unfingerprinted_rejected": check_source_fingerprint_truth("s", mode="unfingerprinted")["ptg_code"] == _A["no_source_fingerprint"],
        "scrape_rejected": check_source_fingerprint_truth("s", screen_scrape_as_truth=True)["ptg_code"] == _A["no_source_fingerprint"],
        "str_mode_invalid": check_append_only_trajectory("s", mode="appendx")["ptg_code"] == _A["invalid"],
        "int_bool_invalid": check_producer_consumer_split("s", consumer_read_only=1)["ptg_code"] == _A["invalid"],
        "str_bool_invalid": check_source_fingerprint_truth("s", screen_scrape_as_truth="no")["ptg_code"] == _A["invalid"],
        "blocked_at_present": check_append_only_trajectory("s", mode="overwrite")["blocked_at"] == "trajectory",
        "six_fields_fixed": all(check_append_only_trajectory("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["truth_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "PTG_PROBE_SCORED" if ok else "PTG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "split_clean": check_producer_consumer_split("live")["ptg_code"] == _A["truth_ok"],
        "append_clean": check_append_only_trajectory("live")["ptg_code"] == _A["truth_ok"],
        "fingerprint_clean": check_source_fingerprint_truth("live")["ptg_code"] == _A["truth_ok"],
    }
    return {"flag": "PTG_PROBE_SCORED" if all(shots.values()) else "PTG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
