""" ARP — Autopilot Regression Probe 只读体检探针（InfoQ PR 重构文章借鉴）。

一手出处（详见 INFOQ_PR_REBUILD_DEEP_READ_20261206.md）：
InfoQ《GitHub 能流畅打开百万行 PR 了，但人类审查 200 行就开始掉质量》：
- '该界面内置了用于检查自身不变量的永久结构化探针，并以一个合成的超大型
  Pull Request 固定样本为基础，在 CI 中作为性能预算运行'；
- '一个自动化程序还会按照预设流程驱动真实的桌面应用，分别进行冷启动和
  热启动测试，使智能体能够读取保存在磁盘上的日志，在无须任何人操作键盘的
  情况下发现性能回退'。

为什么是新牙（严格去重）：mechanism_selfcheck/secondary_contract/ci.yml 有永久自检、
固定活体样本与 CI 全量测试，但 TIMEOUT 是活性门限非性能预算；brain_e2e/
heartbeat_observable_crosscheck/circadian_beat.yml 有自动真跑+重放+日志三源对拍，
但无冷/热启动驱动，判的是账本丢失而非性能回退。全仓无 '性能预算≠活性 + 合成固定
样本 + 冷/热启动双跑 + agent 读磁盘日志发现回退' 的判据。

纪律：纯只读声明自洽，不承诺真有 autopilot/CI 性能预算在跑（存在≠有效性
KB-META01/KB-RSI07）；self-reported 数字不采信为普遍规律，仅作锚点。
受控枚举 mode + 真 bool，字面串/整数伪装一律 ARP.INVALID_INPUT；短路返回不事后加权；
中文锚点集中 _A；六字段边界固定；flag ARP_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"budget", "liveness", "synthetic", "live", "cold", "warm", "replay", "no_log"})

_A = {
    "invalid": "ARP.INVALID_INPUT",
    "liveness_only": "ARP.LIVENESS_ONLY",
    "unstable_fixture": "ARP.UNSTABLE_FIXTURE",
    "single_boot": "ARP.SINGLE_BOOT",
    "no_log_replay": "ARP.NO_LOG_REPLAY",
    "autopilot_ok": "ARP.AUTOPILOT_OK",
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
    return {"subject": subject, "arp_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_performance_budget_distinct_from_liveness(subject, *, mode: str = "budget",
                                                    has_performance_budget: bool = True,
                                                    only_liveness_timeout: bool = False) -> dict:
    """须有性能预算门限；仅有活性 TIMEOUT 拦截。"""
    if mode not in _MODE or _bad_bool(has_performance_budget, only_liveness_timeout):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "liveness" or only_liveness_timeout or not has_performance_budget:
        return _mk(subject, _A["liveness_only"], blocked_at="budget")
    return _mk(subject, _A["autopilot_ok"])


def check_synthetic_fixture_stable(subject, *, mode: str = "synthetic",
                                   fixture_fixed: bool = True,
                                   fixture_regenerated_each_run: bool = False) -> dict:
    """固定样本作预算基线；每次重生成导致基线漂移拦截。"""
    if mode not in _MODE or _bad_bool(fixture_fixed, fixture_regenerated_each_run):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "live" or fixture_regenerated_each_run or not fixture_fixed:
        return _mk(subject, _A["unstable_fixture"], blocked_at="fixture")
    return _mk(subject, _A["autopilot_ok"])


def check_cold_warm_log_replay(subject, *, mode: str = "replay",
                               cold_run: bool = True, warm_run: bool = True,
                               log_persisted_to_disk: bool = True,
                               agent_reads_log: bool = True,
                               human_at_keyboard_required: bool = False) -> dict:
    """冷/热双跑 + 日志落盘 + agent 读日志无人值守；单跑/无日志/需人工拦截。"""
    if mode not in _MODE or _bad_bool(cold_run, warm_run, log_persisted_to_disk,
                                      agent_reads_log, human_at_keyboard_required):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if not (cold_run and warm_run) or mode in ("cold", "warm"):
        return _mk(subject, _A["single_boot"], blocked_at="cold_warm")
    if mode == "no_log" or not log_persisted_to_disk or not agent_reads_log or human_at_keyboard_required:
        return _mk(subject, _A["no_log_replay"], blocked_at="log_replay")
    return _mk(subject, _A["autopilot_ok"])


def selfcheck() -> dict:
    det = {
        "budget_clean": check_performance_budget_distinct_from_liveness("s")["arp_code"] == _A["autopilot_ok"],
        "liveness_only_rejected": check_performance_budget_distinct_from_liveness("s", mode="liveness", only_liveness_timeout=True)["arp_code"] == _A["liveness_only"],
        "no_budget_rejected": check_performance_budget_distinct_from_liveness("s", has_performance_budget=False)["arp_code"] == _A["liveness_only"],
        "fixture_clean": check_synthetic_fixture_stable("s")["arp_code"] == _A["autopilot_ok"],
        "regen_rejected": check_synthetic_fixture_stable("s", fixture_regenerated_each_run=True)["arp_code"] == _A["unstable_fixture"],
        "live_fixture_rejected": check_synthetic_fixture_stable("s", mode="live")["arp_code"] == _A["unstable_fixture"],
        "cold_warm_clean": check_cold_warm_log_replay("s")["arp_code"] == _A["autopilot_ok"],
        "cold_only_rejected": check_cold_warm_log_replay("s", mode="cold", warm_run=False)["arp_code"] == _A["single_boot"],
        "warm_only_rejected": check_cold_warm_log_replay("s", mode="warm", cold_run=False)["arp_code"] == _A["single_boot"],
        "no_log_rejected": check_cold_warm_log_replay("s", mode="no_log", log_persisted_to_disk=False)["arp_code"] == _A["no_log_replay"],
        "human_required_rejected": check_cold_warm_log_replay("s", human_at_keyboard_required=True)["arp_code"] == _A["no_log_replay"],
        "str_mode_invalid": check_synthetic_fixture_stable("s", mode="synthetic_fixed")["arp_code"] == _A["invalid"],
        "int_bool_invalid": check_performance_budget_distinct_from_liveness("s", has_performance_budget=1)["arp_code"] == _A["invalid"],
        "str_bool_invalid": check_cold_warm_log_replay("s", log_persisted_to_disk="yes")["arp_code"] == _A["invalid"],
        "blocked_at_present": check_performance_budget_distinct_from_liveness("s", only_liveness_timeout=True)["blocked_at"] == "budget",
        "six_fields_fixed": all(check_performance_budget_distinct_from_liveness("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["autopilot_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "ARP_PROBE_SCORED" if ok else "ARP_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "budget_clean": check_performance_budget_distinct_from_liveness("live")["arp_code"] == _A["autopilot_ok"],
        "fixture_clean": check_synthetic_fixture_stable("live")["arp_code"] == _A["autopilot_ok"],
        "cold_warm_clean": check_cold_warm_log_replay("live")["arp_code"] == _A["autopilot_ok"],
    }
    return {"flag": "ARP_PROBE_SCORED" if all(shots.values()) else "ARP_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
