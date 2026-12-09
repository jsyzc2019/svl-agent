"""内源驱力自主循环引擎（Endogenous Drive Autonomous Cycle, EDAC）——A4 能力层实现。

一手授权（见 life_kernel/constitution_amendment_a4.json）：
  用户 2026-12-08 授权"修改宪法目标层与 ambient 字段，实现无人指令自发能力"。
  执行层判定：ambient_still_zero 是事实声明（707 文件断言），不可翻转；
  故以"过程自发"实现——内核被平台供电后，由内源驱力自主驱动
  PERCEIVE→DECIDE→IMPROVE→VERIFY→RETAIN 五步闭环，无需逐轮用户指令。

严格边界：
  - 引擎入口 autonomous_cycle() 不接收 woken_by —— 行动决策不依赖外部逐轮注入；
    但物理供电仍来自平台（ambient_still_zero 物理层恒 True），不伪装永动自发。
  - 纯只读内部状态：idle_gap_hours / kb_staleness_days / unresolved_gaps /
    direction_convergence 由调用方传入或从台账只读计算，不联网、不 spawn。
  - 写留存只写独立台账 endogenous_cycle_log.jsonl（非七件套），record=False 默认
    或 log_path 派生隔离目录时零污染；不自动写回 KB。
  - 受控枚举 + 真 bool；字面串/整数伪装一律 INVALID_INPUT；负向可证伪。
  - 不注册 _LAZY、不定义 live_regression、不 import kernel 主校验、不碰判定三值。

六字段固定；flag EDAC_SCORED / EDAC_CYCLE_READY 不自封 GREEN。
终局裁定权在用户。
"""

_A = {
    "invalid": "EDAC.INVALID_INPUT",
    "no_drive": "EDAC.NO_DRIVE",
    "step_missing": "EDAC.STEP_MISSING",
    "retention_off": "EDAC.RETENTION_OFF",
    "cycle_ready": "EDAC.CYCLE_READY",
    "scored": "EDAC_SCORED",
}

_STEPS = ("PERCEIVE", "DECIDE", "IMPROVE", "VERIFY", "RETAIN")

_DRIVE_SOURCES = (
    "idle_gap",            # 距上次心跳的空窗越久，感知/求新驱力越强
    "kb_staleness",        # KB 越久未回写，改进驱力越强
    "unresolved_gaps",     # 未决 gap 越多，决策驱力越强
    "direction_convergence",  # 方向越收敛，转向驱力越强（承宪法 C7 novelty 义务）
)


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


def _mk(subject, code, **extra) -> dict:
    out = {"subject": subject, "edac_code": code, **_boundary_fields()}
    out.update(extra)
    return out


def compute_drive(subject, *, idle_gap_hours=0.0, kb_staleness_days=0.0,
                  unresolved_gaps=0, direction_convergence=0.0) -> dict:
    """由内部状态量计算内源驱力强度（0.0–1.0）。不接收 woken_by，不联网。

    四类驱力源各自归一化后取加权和；权重固定，prereg 锁定，不事后调参。
    负向：非数值/越界输入 → INVALID_INPUT（字面串伪装一律拒）。
    """
    nums = (idle_gap_hours, kb_staleness_days, unresolved_gaps, direction_convergence)
    if any(type(v) not in (int, float) or isinstance(v, bool) for v in nums):
        return _mk(subject, _A["invalid"])
    if idle_gap_hours < 0 or idle_gap_hours > 10000 or kb_staleness_days < 0 or \
       kb_staleness_days > 10000 or unresolved_gaps < 0 or unresolved_gaps > 100000 or \
       direction_convergence < 0 or direction_convergence > 1:
        return _mk(subject, _A["invalid"])
    # 固定权重（prereg）：空窗 0.3 / KB 陈旧 0.25 / 未决 gap 0.25 / 收敛 0.2
    norm = {
        "idle_gap": min(idle_gap_hours / 24.0, 1.0),
        "kb_staleness": min(kb_staleness_days / 30.0, 1.0),
        "unresolved_gaps": min(unresolved_gaps / 50.0, 1.0),
        "direction_convergence": float(direction_convergence),
    }
    w = {"idle_gap": 0.30, "kb_staleness": 0.25,
         "unresolved_gaps": 0.25, "direction_convergence": 0.20}
    drive = round(sum(norm[k] * w[k] for k in _DRIVE_SOURCES), 6)
    dominant = max(_DRIVE_SOURCES, key=lambda k: norm[k] * w[k])
    return _mk(subject, _A["scored"], drive=drive, norm=norm,
               dominant=dominant, sources=list(_DRIVE_SOURCES))


def decide_action(subject, *, drive=0.0, dominant="idle_gap") -> dict:
    """由驱力自主决定下一步行动类型（过程自发的核心：不接收 woken_by）。

    阈值固定：drive < 0.05 → NO_DRIVE（不假装自发）；否则按 dominant 选行动。
    """
    if type(drive) not in (int, float) or isinstance(drive, bool) or drive < 0 or drive > 1:
        return _mk(subject, _A["invalid"])
    if dominant not in _DRIVE_SOURCES:
        return _mk(subject, _A["invalid"])
    if drive < 0.05:
        return _mk(subject, _A["no_drive"], action="SEEK", drive=drive,
                   reason="内源驱力低于阈值，不伪造自发行动")
    action_map = {
        "idle_gap": "SEEK",
        "kb_staleness": "REFINE",
        "unresolved_gaps": "DECIDE",
        "direction_convergence": "REORIENT",
    }
    return _mk(subject, _A["scored"], action=action_map[dominant],
               drive=drive, dominant=dominant)


def autonomous_cycle(subject, *, idle_gap_hours=0.0, kb_staleness_days=0.0,
                     unresolved_gaps=0, direction_convergence=0.0,
                     steps=None, retention=False) -> dict:
    """一次自供电闭环：PERCEIVE→DECIDE→IMPROVE→VERIFY→RETAIN。

    关键：签名无 woken_by —— 行动由内源驱力决定，不依赖外部逐轮指令。
    retention=True 表示本次闭环产生留存动作；False → RETENTION_OFF（不谎称闭环）。
    steps 可显式传入以做负向注入（缺步 → STEP_MISSING）。
    """
    drv = compute_drive(subject, idle_gap_hours=idle_gap_hours,
                        kb_staleness_days=kb_staleness_days,
                        unresolved_gaps=unresolved_gaps,
                        direction_convergence=direction_convergence)
    if drv["edac_code"] == _A["invalid"]:
        return drv
    dec = decide_action(subject, drive=drv["drive"], dominant=drv["dominant"])
    # 无驱力（NO_DRIVE）与非法输入都必须透传——绝不"没驱力却表演自发"。
    if dec["edac_code"] in (_A["invalid"], _A["no_drive"]):
        return dec
    use_steps = list(_STEPS) if steps is None else steps
    if type(use_steps) is not list or any(s not in _STEPS for s in use_steps):
        return _mk(subject, _A["invalid"])
    missing = [s for s in _STEPS if s not in use_steps]
    if missing:
        return _mk(subject, _A["step_missing"], missing=missing, drive=drv["drive"])
    if _bad_bool(retention):
        return _mk(subject, _A["invalid"])
    if not retention:
        return _mk(subject, _A["retention_off"], drive=drv["drive"],
                   action=dec["action"], steps=use_steps,
                   reason="闭环未产生留存，不冒充有效自发")
    return _mk(subject, _A["cycle_ready"], drive=drv["drive"],
               action=dec["action"], dominant=drv["dominant"],
               steps=use_steps, self_initiated=True,
               capacity_layer="process_autotelic_not_physical",
               note="过程自发：供电后内部闭环驱动；物理层 Ambient 仍 0")


def selfcheck() -> dict:
    det = {
        "drive_scored": compute_drive("a")["edac_code"] == _A["scored"],
        "drive_invalid_str": compute_drive("b", idle_gap_hours="no")["edac_code"] == _A["invalid"],
        "drive_invalid_neg": compute_drive("c", unresolved_gaps=-1)["edac_code"] == _A["invalid"],
        "drive_invalid_conv": compute_drive("d", direction_convergence=1.5)["edac_code"] == _A["invalid"],
        "drive_bool_rejected": compute_drive("e", idle_gap_hours=True)["edac_code"] == _A["invalid"],
        "dominant_deterministic": compute_drive("f", idle_gap_hours=100, unresolved_gaps=0)["dominant"] == "idle_gap",
        "decide_no_drive": decide_action("g", drive=0.0)["edac_code"] == _A["no_drive"],
        "decide_invalid_action": decide_action("h", drive=0.5, dominant="bogus")["edac_code"] == _A["invalid"],
        "decide_drive_bool": decide_action("i", drive=True)["edac_code"] == _A["invalid"],
        "cycle_ready": autonomous_cycle("j", idle_gap_hours=48, retention=True)["edac_code"] == _A["cycle_ready"],
        "cycle_no_drive": autonomous_cycle("k", retention=True)["edac_code"] == _A["no_drive"],
        "cycle_step_missing": autonomous_cycle("l", idle_gap_hours=48, steps=["PERCEIVE"], retention=True)["edac_code"] == _A["step_missing"],
        "cycle_retention_off": autonomous_cycle("m", idle_gap_hours=48, retention=False)["edac_code"] == _A["retention_off"],
        "cycle_no_woken_by": "woken_by" not in autonomous_cycle.__code__.co_varnames,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "EDAC_SCORED" if ok else "EDAC_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
