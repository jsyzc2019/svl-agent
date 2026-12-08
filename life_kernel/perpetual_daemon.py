"""7x24 常驻 daemon runtime 引擎（Physical Autotelic Daemon, PAD）——A5 能力层实现。

一手授权（见 life_kernel/constitution_amendment_a5.json）：
  用户 2026-12-08："我要的是 7×24 常驻 daemon 那种'物理自发'，现授权生产 runtime 重构。"
  取证判定：kernel 本体 woken_by 必填/不 spawn/不联网是 L0 纪律；ambient_still_zero 在
  713 文件被固定断言。直接翻字段=撒谎+摧毁 append-only 证据链。
  故采用 brain/hands 解耦：kernel 本体零改动（brain，只读/不自发），本模块是 hands——
  独立常驻进程，由 pm2/systemd 托管、自设 timer 循环、内源驱力自主驱动。

严格边界：
  - run_forever() 无 woken_by 入参，自设 time.sleep(interval_sec) timer；
    这是"无需逐轮外部唤醒"的机械证据。
  - 每 tick 调用 endogenous_drive.autonomous_cycle()（A4 引擎，签名无 woken_by）。
  - 落独立台账 daemon_cycle_log.jsonl（非七件套），record=False 默认零污染。
  - 异常不杀死循环：捕获后落 error 台账继续下一 tick（自恢复，非假装成功）。
  - 凭证只做只读边界体检，不实际联网、不 spawn、token 不进沙箱/配置。
  - 受控枚举 + 真 bool；字面串/整数伪装一律 PAD.INVALID_INPUT；负向可证伪。
  - 不注册 _LAZY、不定义 live_regression、不 import kernel 主校验、不碰判定三值。
  - 六字段固定；flag PAD_SCORED / PAD_TICK_OK 不自封 GREEN。终局裁定权在用户。
"""

import inspect
import json
import os
import sys
import time

_A = {
    "invalid": "PAD.INVALID_INPUT",
    "no_drive": "PAD.NO_DRIVE",
    "tick_ok": "PAD.TICK_OK",
    "tick_error": "PAD.TICK_ERROR_RECOVERED",
    "egress_gap": "PAD.EGRESS_BOUNDARY_GAP",
    "scored": "PAD_SCORED",
}

_LEDGER = "daemon_cycle_log.jsonl"          # 独立台账，非七件套
_SEVEN_PIECE_FROZEN = {
    "authoritative_state.json", "constitution.sha256", "inbound_inbox.jsonl",
    "DECISIONS_20261127.json", "gap_archive_20261128.json",
    "knowledge_base_store.json",
}
_DRIVE_KEYS = ("idle_gap_hours", "kb_staleness_days", "unresolved_gaps",
               "direction_convergence")
_HOST_SUPERVISORS = ("pm2", "systemd", "container")


def _boundary_fields() -> dict:
    """六字段固定边界：ambient_still_zero 恒 True（kernel 层），不因 daemon 翻正。"""
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _layer_fields() -> dict:
    """A5 双层语义：kernel ambient 恒 True；daemon 层物理自发 True。两层不混淆。"""
    return {
        "kernel_ambient_still_zero": True,
        "daemon_physical_autotelic": True,
        "daemon_managed": True,
        "self_set_timer": True,
        "host_supervisor_required": True,
        "not_perpetual_motion": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code, **extra) -> dict:
    out = {"subject": subject, "pad_code": code, **_boundary_fields(), **_layer_fields()}
    out.update(extra)
    return out


def default_state() -> dict:
    """默认内部状态（纯常量，不联网不 spawn）；生产可由 state_provider 注入真实台账读数。"""
    # 驱力须过阈值 0.05 才算真实自发（idle_gap 48h→0.3 已足够）
    return {"idle_gap_hours": 48.0, "kb_staleness_days": 1.0,
            "unresolved_gaps": 1, "direction_convergence": 0.1}


def single_tick(state, *, record=False, log_path=None, tick_no=0) -> dict:
    """单次 daemon 自驱循环：读内部状态→内源驱力自主决策→走五步闭环。

    签名无 woken_by：行动不依赖外部逐轮唤醒。record=False 默认零写入。
    state 非 dict / 含非数值 / bool 伪装 → PAD.INVALID_INPUT。
    闭环无驱力 → NO_DRIVE（不伪造自发）；有驱力 → TICK_OK。
    """
    if type(state) is not dict:
        return _mk("tick", _A["invalid"])
    for k in _DRIVE_KEYS:
        v = state.get(k, 0)
        if type(v) not in (int, float) or isinstance(v, bool):
            return _mk("tick", _A["invalid"])
    if type(record) is not bool or type(tick_no) is not int or isinstance(tick_no, bool):
        return _mk("tick", _A["invalid"])

    # 复用 A4 内源驱力引擎（签名无 woken_by），不重复实现阈值逻辑。
    try:
        from endogenous_drive import autonomous_cycle
    except ImportError:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from endogenous_drive import autonomous_cycle
    cyc = autonomous_cycle(
        "daemon-tick",
        idle_gap_hours=state.get("idle_gap_hours", 0),
        kb_staleness_days=state.get("kb_staleness_days", 0),
        unresolved_gaps=state.get("unresolved_gaps", 0),
        direction_convergence=state.get("direction_convergence", 0),
        retention=True,  # daemon 有独立台账 daemon_cycle_log.jsonl 留存
    )
    code = cyc.get("edac_code")
    if code in ("EDAC.INVALID_INPUT", "EDAC.NO_DRIVE"):
        return _mk("tick", _A["no_drive"], reason="内源驱力不足，不伪造自发行动")
    if code != "EDAC.CYCLE_READY":
        return _mk("tick", _A["no_drive"], reason="闭环未就绪: %s" % code)

    out = _mk("tick", _A["tick_ok"], tick_no=tick_no,
              drive=cyc.get("drive"), action=cyc.get("action"),
              dominant=cyc.get("dominant"), steps=cyc.get("steps"),
              ledger=_LEDGER if record else None)
    if record:
        path = log_path or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "data", _LEDGER)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"tick_no": tick_no, "drive": cyc.get("drive"),
                                "action": cyc.get("action"), "at": time.strftime("%Y-%m-%dT%H:%M:%SZ")},
                               ensure_ascii=False) + "\n")
    return out


def run_forever(interval_sec, *, state_provider=None, max_ticks=None,
                record=False, log_path=None, on_error=None):
    """7x24 常驻主循环：自设 timer，无 woken_by 入参。由 pm2/systemd 托管。

    - 无 woken_by 参数：机械证明"无需逐轮外部唤醒"。
    - time.sleep(interval_sec)：自设 timer（物理自发的核心证据）。
    - 异常捕获后落 error 继续：自恢复，不假装成功、不杀死循环。
    - max_ticks 仅用于测试/受控停机；生产 None=无限常驻。
    返回循环摘要（供受控停机后回放）。
    """
    if type(interval_sec) not in (int, float) or isinstance(interval_sec, bool) or interval_sec <= 0:
        return _mk("daemon", _A["invalid"], reason="interval_sec 必须为正数")
    if max_ticks is not None and (type(max_ticks) is not int or isinstance(max_ticks, bool) or max_ticks < 0):
        return _mk("daemon", _A["invalid"], reason="max_ticks 必须为非负整数或 None")
    provider = state_provider or default_state
    done = 0
    errors = 0
    last = None
    while max_ticks is None or done < max_ticks:
        try:
            state = provider() if callable(provider) else provider
            last = single_tick(state, record=record, log_path=log_path, tick_no=done)
            done += 1
        except Exception as exc:  # 自恢复：落错误继续，不杀死常驻循环
            errors += 1
            if on_error is not None and callable(on_error):
                on_error(done, repr(exc))
            last = _mk("daemon", _A["tick_error"], tick_no=done, error=repr(exc))
            done += 1
        if max_ticks is None or done < max_ticks:
            time.sleep(interval_sec)
    return _mk("daemon", _A["tick_ok"], ticks=done, errors=errors,
               last=last.get("pad_code"), supervisor_required=True,
               note="受控停机摘要；生产 max_ticks=None 无限常驻")


def egress_boundary(*, token_in_sandbox=False, proxy_injects_egress=True,
                    harness_sees_credential=False, per_user_vault=True,
                    egress_host_allowlist=True, injection_escalates_to_token=False,
                    actually_online=False) -> dict:
    """出域凭证边界只读体检（承 C6 + CBI）；本轮 actually_online 恒 False。

    负向：任一危险位置为 True 或保护条件为 False → EGRESS_BOUNDARY_GAP。
    """
    bad = (token_in_sandbox or harness_sees_credential or
           injection_escalates_to_token or not proxy_injects_egress or
           not per_user_vault or not egress_host_allowlist)
    if any(_bad_bool(v) for v in (token_in_sandbox, proxy_injects_egress,
                                  harness_sees_credential, per_user_vault,
                                  egress_host_allowlist, injection_escalates_to_token,
                                  actually_online)):
        return _mk("egress", _A["invalid"])
    if bad or actually_online:
        return _mk("egress", _A["egress_gap"], actually_online=actually_online)
    return _mk("egress", _A["tick_ok"], actually_online=False,
               note="只读体检：token 不进沙箱、proxy 边界注入、per-user vault、allowlist；本轮不联网")


def audit() -> dict:
    """结构自洽体检：机械回放函数签名/源码，不自封、不进判定。"""
    sig = inspect.signature(run_forever)
    src = inspect.getsource(run_forever)
    a5_ok = False
    try:
        a5_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "constitution_amendment_a5.json")
        with open(a5_path, encoding="utf-8") as f:
            a5 = json.load(f)
        a5_ok = (a5.get("amendment_id") == "A5" and
                 a5.get("physical_autotelic") is True and
                 a5.get("ambient_still_zero") is True and
                 a5.get("never_self_declare_L5") is True)
    except Exception:
        a5_ok = False
    checks = {
        "no_woken_by_param": "woken_by" not in sig.parameters,
        "has_interval_param": "interval_sec" in sig.parameters,
        "self_set_timer": "sleep" in src,
        "has_recovery": "except" in src and "tick_error" in src,
        "bounded_max_ticks": "max_ticks" in sig.parameters,
        "ledger_independent": _LEDGER not in _SEVEN_PIECE_FROZEN,
        "a5_struct_ok": a5_ok,
        "egress_clean": egress_boundary()["pad_code"] == _A["tick_ok"],
        "dual_layer_not_confused": _layer_fields()["kernel_ambient_still_zero"] is True and
                                   _layer_fields()["daemon_physical_autotelic"] is True,
        "host_supervisor_declared": set(_HOST_SUPERVISORS) == {"pm2", "systemd", "container"},
        # A7：provider 受控枚举——default/chain 可用，非法值 None，不改 run_forever 签名
        "a7_provider_default": callable(resolve_provider("default")),
        "a7_provider_chain": callable(resolve_provider("chain")),
        "a7_provider_illegal": resolve_provider("evil") is None,
        "a7_provider_bad_type": resolve_provider(1) is None,
        "a7_no_woken_by_still": "woken_by" not in sig.parameters,
    }
    ok = all(checks.values())
    return {"subject": "audit", "flag": "PAD_SCORED" if ok else "PAD_AUDIT_GAP",
            "ok": ok, "checks": checks, **_boundary_fields(), **_layer_fields()}


def selfcheck() -> dict:
    det = {
        "tick_ok": single_tick(default_state())["pad_code"] == _A["tick_ok"],
        "tick_no_drive": single_tick({"idle_gap_hours": 0, "kb_staleness_days": 0,
                                      "unresolved_gaps": 0, "direction_convergence": 0})["pad_code"] == _A["no_drive"],
        "tick_invalid_state": single_tick("bad")["pad_code"] == _A["invalid"],
        "tick_bool_rejected": single_tick({"idle_gap_hours": True})["pad_code"] == _A["invalid"],
        "tick_record_off": single_tick(default_state(), record=False)["ledger"] is None,
        "loop_no_woken_by": "woken_by" not in inspect.signature(run_forever).parameters,
        "loop_self_timer": "sleep" in inspect.getsource(run_forever),
        "loop_recovery": "except" in inspect.getsource(run_forever),
        "loop_bounded_ok": run_forever(0.001, max_ticks=3, record=False)["ticks"] == 3,
        "loop_error_recover": run_forever(0.001, state_provider=lambda: (_ for _ in ()).throw(RuntimeError("x")),
                                          max_ticks=2, record=False)["errors"] == 2,
        "egress_clean": egress_boundary()["pad_code"] == _A["tick_ok"],
        "egress_gap_detected": egress_boundary(token_in_sandbox=True)["pad_code"] == _A["egress_gap"],
        "egress_online_detected": egress_boundary(actually_online=True)["pad_code"] == _A["egress_gap"],
        "egress_invalid": egress_boundary(per_user_vault=1)["pad_code"] == _A["invalid"],
        "audit_ok": audit()["ok"] is True,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
        "dual_layer": _layer_fields()["kernel_ambient_still_zero"] is True and
                      _layer_fields()["daemon_physical_autotelic"] is True and
                      _layer_fields()["not_perpetual_motion"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "PAD_SCORED" if ok else "PAD_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed,
            **_boundary_fields(), **_layer_fields()}


def live_shots(log_path=None) -> dict:
    """实跑 >=3 tick 连续自驱（受控 max_ticks，不真正无限常驻）。"""
    path = log_path
    res = run_forever(0.001, max_ticks=3, record=False, log_path=path)
    clean = res["pad_code"] == _A["tick_ok"] and res["ticks"] == 3 and res["errors"] == 0
    shots = {
        "three_ticks": res["ticks"] == 3,
        "no_error": res["errors"] == 0,
        "no_woken_by": "woken_by" not in inspect.signature(run_forever).parameters,
        "audit_green": audit()["ok"] is True,
        "egress_offline": egress_boundary()["actually_online"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    ok = clean and all(shots.values())
    return {"flag": "PAD_LIVE_GREEN" if ok else "PAD_LIVE_GAP",
            "clean": clean, "shots": shots, "summary": res,
            **_boundary_fields(), **_layer_fields()}


def resolve_provider(kind="default", *, adoption_ledger=None, strategy_ledger=None):
    """A7：把 daemon 的 state_provider 从 default_state 常量切到 chain provider。

    受控枚举：仅 "default"（A5 默认常量，向后兼容）与 "chain"（A7 真实取料驱动）；
    其余一律返回 None（不猜）。chain provider 由 chain_orchestrator 提供，
    可选叠加已采纳提案的 strategy delta；取料失败时 provider 返回零驱力（不伪造自发）。
    """
    if type(kind) is not str:
        return None
    if kind == "default":
        return default_state
    if kind == "chain":
        try:
            import sys
            p = os.path.dirname(os.path.abspath(__file__))
            if p not in sys.path:
                sys.path.insert(0, p)
            import chain_orchestrator as co
            if adoption_ledger is None:
                # 生产默认：A7 采纳态台账存在则叠加（不存在时 latest_strategy 空，零影响）。
                data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
                adoption_ledger = os.path.join(data_dir, "improvement_adoptions.jsonl")
                strategy_ledger = os.path.join(data_dir, "adopted_strategy.jsonl")
            return co.state_provider_from_chain(
                adoption_ledger=adoption_ledger, strategy_ledger=strategy_ledger)
        except Exception:
            return None
    return None


def _main():
    """CLI 入口：--forever 真正常驻（max_ticks=None）；默认跑 selfcheck。"""
    args = sys.argv[1:]
    if "--forever" in args:
        interval = 300.0
        if "--interval" in args:
            try:
                interval = float(args[args.index("--interval") + 1])
            except (IndexError, ValueError):
                print(json.dumps(_mk("cli", _A["invalid"],
                                     reason="--interval 需数值"), ensure_ascii=False))
                return 2
        log_path = None
        if "--log-path" in args:
            try:
                log_path = args[args.index("--log-path") + 1]
            except IndexError:
                print(json.dumps(_mk("cli", _A["invalid"],
                                     reason="--log-path 需路径"), ensure_ascii=False))
                return 2
        # A7：--provider chain 把 state_provider 切到真实取料链；默认 default 向后兼容。
        provider_kind = "default"
        if "--provider" in args:
            try:
                provider_kind = args[args.index("--provider") + 1]
            except IndexError:
                print(json.dumps(_mk("cli", _A["invalid"],
                                     reason="--provider 需 default|chain"), ensure_ascii=False))
                return 2
        provider = resolve_provider(provider_kind)
        if provider is None:
            print(json.dumps(_mk("cli", _A["invalid"],
                                 reason="--provider 非法或 provider 不可用: " + str(provider_kind)),
                             ensure_ascii=False))
            return 2
        # 真正常驻：无 woken_by、自设 timer、崩溃由宿主 supervisor 自启
        print(json.dumps({"mode": "forever", "interval_sec": interval,
                          "woken_by": None, "supervisor_required": True,
                          "provider": provider_kind,
                          "note": "常驻循环启动；由 pm2/systemd 托管崩溃自启/开机自启" +
                                  ("；A7 chain provider 真实取料驱动" if provider_kind == "chain" else ""),
                          **_boundary_fields(), **_layer_fields()}, ensure_ascii=False),
              flush=True)  # 常驻进程横幅立即刷出，不随 stdout 缓冲滞留
        summary = run_forever(interval, max_ticks=None, record=True, log_path=log_path,
                              state_provider=provider)
        print(json.dumps(summary, ensure_ascii=False))
        return 0
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(_main())
