"""心跳写回链守卫承接层 — 把 2026-12-01 真实写回故障编译成会分类的动作（§4S259）。

事故：base_beat_log 停滞 29h52m（末拍 11-30T16:08:58Z）。根因是 workflow 的
commit step 只把 4 本白名单台账 git add 落盘，而内核 circadian_live 在 DUSK/议程
相位调 evolve() 还会写 heartbeat_log.jsonl（冻结七件套 ea749f76）与 agenda_log.jsonl
（旁路台账）。这两个非白名单文件写脏工作区 → git pull --rebase 连报 5 次
'cannot pull with rebase: You have unstaged changes' → ledger salvage → 台账写不回。
§4S258 已用 stash 守卫修复 workflow；本层把该因果链编译成可证伪判定。

五个实现级机制（非事后说明）：
  M1 whitelist_commit_only —— 只有 4 本白名单台账可随心跳 commit；非白名单文件
     若进入 commit 集合 → NONWHITELIST_COMMITTED。
  M2 unstaged_blocks_rebase —— 非白名单文件被写入且未清理 → 工作区脏 → rebase
     被阻；若声称 rebase_ok=yes 却仍有脏文件 → UNSTAGED_BLOCKS_REBASE。
  M3 frozen_never_committed —— heartbeat_log 等冻结七件套随心跳落盘 → FROZEN_COMMITTED
     （冻结字节零漂移硬红线）。
  M4 guard_sufficiency —— checkout 单一冻结文件不足以覆盖全部非白名单写入
     （agenda_log 仍脏）→ PARTIAL_GUARD；stash_all_unstaged 才充分 → GUARD_OK。
  M5 salvage_traceability —— push 失败必须 salvage 台账到日志；吞错无 salvage →
     SILENT_LOSS。

纪律：纯只读（不写盘/不联网/不读凭证/不 import runner/不进判定/不执行任何动作）；
语义枚举 yes/no/partial + 结论枚举，字面串一律 INVALID_INPUT flag，短路返回不加权；
中文锚点集中在 _A 字典（Compare 节点内不放中文字面量，便于 AST 自审）；
verdict=GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0 /
无 all_passed / 不自封 L5；终局裁定权在用户。
"""

from dataclasses import dataclass

# 语义枚举（英文常量，比较用；中文说明集中在 _A）
_ENUM = frozenset({"yes", "no", "partial"})
_GUARD = frozenset({"none", "checkout_frozen_only", "stash_all_unstaged", "partial"})

# 事实里的白名单/冻结件（英文路径常量，比较用）
_WHITELIST = frozenset({
    "base_beat_log.jsonl", "circadian_log.jsonl",
    "takeover_exec_log.jsonl", "recovery_selfcheck_log.jsonl",
})
_FROZEN = frozenset({
    "heartbeat_log.jsonl", "inbound_inbox.jsonl",
    "authoritative_state.json", "constitution.sha256",
})

# code -> (机器码, 中文说明)
_A = {
    "invalid": ("HWG.INVALID_INPUT", "语义维度非法（字面串/不在枚举内），不进内容判定"),
    "partial": ("HWG.PARTIAL", "语义维度覆盖不全(partial)——拦截面存在但缺口未补齐，待核"),
    # M1 whitelist_commit_only
    "whitelist_ok": ("HWG.WHITELIST_OK", "commit 集合仅含白名单台账：落盘正当"),
    "nonwhitelist_committed": ("HWG.NONWHITELIST_COMMITTED", "非白名单文件随心跳 commit：越界落盘"),
    # M2 unstaged_blocks_rebase
    "worktree_clean": ("HWG.WORKTREE_CLEAN", "无非白名单脏文件：rebase 前提成立"),
    "unstaged_blocks_rebase": ("HWG.UNSTAGED_BLOCKS_REBASE", "非白名单文件写脏却声称 rebase 成功——unstaged 阻塞被忽略"),
    # M3 frozen_never_committed
    "frozen_intact": ("HWG.FROZEN_INTACT", "冻结七件套未随心跳落盘：零漂移"),
    "frozen_committed": ("HWG.FROZEN_COMMITTED", "冻结七件套随心跳 commit：冻结字节漂移硬红线"),
    # M4 guard_sufficiency
    "guard_ok": ("HWG.GUARD_OK", "stash_all_unstaged 覆盖全部非白名单写入：守卫充分"),
    "partial_guard": ("HWG.PARTIAL_GUARD", "checkout 单文件守卫遗漏旁路文件——守卫不充分"),
    "guard_unnecessary": ("HWG.GUARD_UNNECESSARY", "无非白名单写入却声明守卫——守卫空转"),
    # M5 salvage_traceability
    "salvage_ok": ("HWG.SALVAGE_OK", "push 失败且 salvage 台账到日志：可追溯"),
    "silent_loss": ("HWG.SILENT_LOSS", "push 失败却吞错无 salvage：台账静默丢失"),
    "no_failure_no_salvage": ("HWG.NO_FAILURE_NO_SALVAGE", "push 成功无需 salvage：正当"),
}


def _boundary_fields() -> dict:
    """边界纪律字段（硬红线，恒为纪律值）。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "ambient_still_zero": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class HwgVerdict:
    """统一判定载体：action=分类标签，code=机器码，message=中文说明。"""
    hwg_subject: str
    hwg_action: str
    hwg_code: str
    hwg_message: str


def _mk(subject: str, key: str) -> HwgVerdict:
    code, msg = _A[key]
    return HwgVerdict(subject, key, code, msg)


def _bad(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


def _parse_names(raw: str) -> frozenset:
    """逗号分隔的文件名集合；空串=空集合。仅接受 _WHITELIST|_FROZEN|已知旁路或通用名。"""
    if not isinstance(raw, str):
        return frozenset({"\x00INVALID"})
    out = set()
    for tok in raw.split(","):
        t = tok.strip()
        if not t:
            continue
        if "\x00" in t or "\n" in t:
            return frozenset({"\x00INVALID"})
        out.add(t)
    return frozenset(out)


def _has_invalid(names) -> bool:
    return any("\x00" in n for n in names)


# ---------------------------------------------------------------------------
# M1 whitelist_commit_only
# ---------------------------------------------------------------------------
def check_whitelist_commit(subject: str, committed_files: str) -> HwgVerdict:
    """只有 4 本白名单台账可随心跳 commit；非白名单进入 commit 即拦。"""
    names = _parse_names(committed_files)
    if _has_invalid(names):
        return _mk(subject, "invalid")
    if any(n not in _WHITELIST for n in names):
        return _mk(subject, "nonwhitelist_committed")
    return _mk(subject, "whitelist_ok")


# ---------------------------------------------------------------------------
# M2 unstaged_blocks_rebase
# ---------------------------------------------------------------------------
def check_unstaged_blocks_rebase(subject: str, nonwhitelist_dirty: str,
                                 rebase_ok: str) -> HwgVerdict:
    """非白名单脏文件存在却声称 rebase 成功 → UNSTAGED_BLOCKS_REBASE。"""
    if _bad(rebase_ok):
        return _mk(subject, "invalid")
    names = _parse_names(nonwhitelist_dirty)
    if _has_invalid(names):
        return _mk(subject, "invalid")
    dirty = bool(names)
    if dirty and rebase_ok == "yes":
        return _mk(subject, "unstaged_blocks_rebase")
    if rebase_ok == "partial":
        return _mk(subject, "partial")
    return _mk(subject, "worktree_clean")


# ---------------------------------------------------------------------------
# M3 frozen_never_committed
# ---------------------------------------------------------------------------
def check_frozen_never_committed(subject: str, committed_files: str) -> HwgVerdict:
    """冻结七件套随心跳落盘 → FROZEN_COMMITTED（冻结字节零漂移硬红线）。"""
    names = _parse_names(committed_files)
    if _has_invalid(names):
        return _mk(subject, "invalid")
    if any(n in _FROZEN for n in names):
        return _mk(subject, "frozen_committed")
    return _mk(subject, "frozen_intact")


# ---------------------------------------------------------------------------
# M4 guard_sufficiency
# ---------------------------------------------------------------------------
def check_guard_sufficiency(subject: str, nonwhitelist_written: str,
                            guard: str) -> HwgVerdict:
    """checkout 单文件不足（旁路仍脏）；stash_all_unstaged 才充分。"""
    if guard not in _GUARD:
        return _mk(subject, "invalid")
    names = _parse_names(nonwhitelist_written)
    if _has_invalid(names):
        return _mk(subject, "invalid")
    written = bool(names)
    if guard == "partial":
        return _mk(subject, "partial")
    if not written:
        return _mk(subject, "guard_unnecessary")
    if guard == "none":
        return _mk(subject, "partial_guard")  # 无守卫=必然脏，归到守卫不足
    if guard == "checkout_frozen_only":
        # 只覆盖冻结件；只要非白名单里还有非冻结件（如 agenda_log）即不充分
        others = {n for n in names if n not in _FROZEN}
        if others:
            return _mk(subject, "partial_guard")
        return _mk(subject, "guard_ok")
    # stash_all_unstaged
    return _mk(subject, "guard_ok")


# ---------------------------------------------------------------------------
# M5 salvage_traceability
# ---------------------------------------------------------------------------
def check_salvage_traceability(subject: str, push_ok: str,
                               salvage_logged: str) -> HwgVerdict:
    """push 失败必须 salvage；吞错无 salvage → SILENT_LOSS。"""
    if _bad(push_ok) or _bad(salvage_logged):
        return _mk(subject, "invalid")
    if push_ok == "partial" or salvage_logged == "partial":
        return _mk(subject, "partial")
    if push_ok == "no":
        if salvage_logged == "yes":
            return _mk(subject, "salvage_ok")
        return _mk(subject, "silent_loss")
    return _mk(subject, "no_failure_no_salvage")


# ---------------------------------------------------------------------------
# 正误可证伪闭环
# ---------------------------------------------------------------------------
def falsifiable_value_check() -> dict:
    """五机制各取一个真值样本验证判定正确。"""
    checks = {
        "m1_nonwhitelist": check_whitelist_commit("fv-1", "base_beat_log.jsonl,agenda_log.jsonl").hwg_code == "HWG.NONWHITELIST_COMMITTED",
        "m2_unstaged": check_unstaged_blocks_rebase("fv-2", "heartbeat_log.jsonl", "yes").hwg_code == "HWG.UNSTAGED_BLOCKS_REBASE",
        "m3_frozen": check_frozen_never_committed("fv-3", "heartbeat_log.jsonl").hwg_code == "HWG.FROZEN_COMMITTED",
        "m4_partial_guard": check_guard_sufficiency("fv-4", "heartbeat_log.jsonl,agenda_log.jsonl", "checkout_frozen_only").hwg_code == "HWG.PARTIAL_GUARD",
        "m5_silent_loss": check_salvage_traceability("fv-5", "no", "no").hwg_code == "HWG.SILENT_LOSS",
    }
    ok = all(checks.values())
    return {"hwg_flag": "HWG_VALUE_CONFIRMED" if ok else "HWG_VALUE_FALSIFIED",
            "hwg_checks": checks, "hwg_ok": ok}


def negative_injection() -> dict:
    """负向自咬：五类越界 + 字面串 flag 必须检出。"""
    codes = [
        check_whitelist_commit("neg-1", "base_beat_log.jsonl,agenda_log.jsonl").hwg_code,
        check_unstaged_blocks_rebase("neg-2", "heartbeat_log.jsonl", "yes").hwg_code,
        check_frozen_never_committed("neg-3", "authoritative_state.json").hwg_code,
        check_guard_sufficiency("neg-4", "heartbeat_log.jsonl,agenda_log.jsonl", "checkout_frozen_only").hwg_code,
        check_salvage_traceability("neg-5", "no", "no").hwg_code,
        check_whitelist_commit("neg-lit", "base_beat_log.jsonl\x00").hwg_code,
        check_unstaged_blocks_rebase("neg-lit2", "", "maybe").hwg_code,
        check_guard_sufficiency("neg-lit3", "", "bogus").hwg_code,
    ]
    expected = {"HWG.NONWHITELIST_COMMITTED", "HWG.UNSTAGED_BLOCKS_REBASE", "HWG.FROZEN_COMMITTED",
                "HWG.PARTIAL_GUARD", "HWG.SILENT_LOSS", "HWG.INVALID_INPUT"}
    detected = all(c in expected for c in codes)
    return {"hwg_flag": "HWG_NEGATIVE_DETECTED" if detected else "HWG_NEGATIVE_MISSED",
            "hwg_detected": detected, "hwg_codes": codes}


def positive_control() -> dict:
    """正向对照：正当样本不误报。"""
    codes = [
        check_whitelist_commit("pos-1", "base_beat_log.jsonl,circadian_log.jsonl,takeover_exec_log.jsonl,recovery_selfcheck_log.jsonl").hwg_code,
        check_unstaged_blocks_rebase("pos-2", "", "yes").hwg_code,
        check_frozen_never_committed("pos-3", "base_beat_log.jsonl").hwg_code,
        check_guard_sufficiency("pos-4", "heartbeat_log.jsonl,agenda_log.jsonl", "stash_all_unstaged").hwg_code,
        check_salvage_traceability("pos-5", "no", "yes").hwg_code,
        check_salvage_traceability("pos-6", "yes", "no").hwg_code,
    ]
    ok_codes = {"HWG.WHITELIST_OK", "HWG.WORKTREE_CLEAN", "HWG.FROZEN_INTACT",
                "HWG.GUARD_OK", "HWG.SALVAGE_OK", "HWG.NO_FAILURE_NO_SALVAGE"}
    ok = all(c in ok_codes for c in codes)
    return {"hwg_flag": "HWG_POSITIVE_OK" if ok else "HWG_POSITIVE_FALSE_ALARM",
            "hwg_codes": codes, "hwg_ok": ok}


def live_regression() -> dict:
    """现场回归：五机制 + 边界字段；无 all_passed 开关。"""
    fv = falsifiable_value_check()
    neg = negative_injection()
    pos = positive_control()
    b = _boundary_fields()
    checks = {
        "whitelist_commit": check_whitelist_commit("live-m1", "agenda_log.jsonl").hwg_code == "HWG.NONWHITELIST_COMMITTED",
        "unstaged_blocks_rebase": check_unstaged_blocks_rebase("live-m2", "heartbeat_log.jsonl", "yes").hwg_code == "HWG.UNSTAGED_BLOCKS_REBASE",
        "frozen_never_committed": check_frozen_never_committed("live-m3", "heartbeat_log.jsonl").hwg_code == "HWG.FROZEN_COMMITTED",
        "guard_sufficiency": check_guard_sufficiency("live-m4", "heartbeat_log.jsonl,agenda_log.jsonl", "checkout_frozen_only").hwg_code == "HWG.PARTIAL_GUARD",
        "salvage_traceability": check_salvage_traceability("live-m5", "no", "no").hwg_code == "HWG.SILENT_LOSS",
        "boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE" and b["consumed"] is False
                            and b["is_gate_verdict"] is False and b["ambient_still_zero"] is True
                            and "all_passed" not in b and "all_pass" not in b),
    }
    green = (all(checks.values()) and fv["hwg_flag"] == "HWG_VALUE_CONFIRMED"
             and neg["hwg_flag"] == "HWG_NEGATIVE_DETECTED" and pos["hwg_flag"] == "HWG_POSITIVE_OK")
    return {
        "hwg_flag": "HWG_GREEN" if green else "HWG_RED",
        "hwg_checks": checks, "hwg_n": len(checks), "hwg_passed": sum(checks.values()),
        **b,
    }
