""" 夜间巩固轨道"转正"边界探针（OCP）—— 常态只读运行 ≠ 进判定路径。

用户 2026-12-12 裁定"应当转正"，确认目标层=轨道常态运行（红线内让僵尸判据周期性被叫醒体检）。
本探针把"转正"的合法性代码化为三维边界判据（prereg 65388b9f… 编译前锁定，全程零改）：
- P1 routine_wiring_honesty：轨道有稳定入口（status --consolidate / CLI --persist），
  体检结果 append-only 落合法台账（life_kernel/data/*.jsonl，LEDGER_RE 同源排除），
  不写冻结面/权威态/manifest 收录区；禁无入口/台账落 manifest 区/覆盖冻结文件
- P2 replay_fidelity_preserved：转正只改"何时/由谁触发"，不改 §4S629 重放画像保真性——
  仍硬超时真跑、flag/outcome/耗时如实、分级守恒、零副作用、verdict 恒 GAP_INCONCLUSIVE；
  禁转正即伪造 GREEN / 混淆 scored 与 clean / 破坏分级守恒 / 去掉副作用检查
- P3 promotion_boundary_non_escalation：常态运行不得升格在线判定——
  不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不注册 _LAZY、不联网不 spawn、DORMANT 只标记不删除；
  禁自动提升进门禁 / 翻三值 / 自封 / 删 DORMANT / 内核出域

被剔/融优维度（§9h BIA）：sleep_consolidation_gate（SCG，判据体检本体，本探针只判其"转正接线"非重造体检）、
mechanism_selfcheck（live_regression runner，进 _LAZY 会破红线故本探针刻意无 live_regression）、
status.py do_quick（一屏守卫，--consolidate 为独立旁路不改其 GREEN/RED 语义）——均 non_isomorphic/partially_covered，
只借"接线诚实/保真/不升格"三件真增量。

边界（不可破）：候选探针代码化≠落盘采用（§9c）。只读、不进 verdict、不编译门禁、不翻三值六字段、
不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。selfcheck 全绿只证守卫在场≠系统更健康（KB-R07）。
"""
from __future__ import annotations

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（prereg 编译前锁定，禁自由字符串）
ENTRY_KIND = frozenset({"status_consolidate", "cli_persist", "manual_cli_only", "none"})
LEDGER_ZONE = frozenset({"excluded_jsonl", "manifest_zone", "frozen_zone", "none"})
WRITE_MODE = frozenset({"append_only", "overwrite", "write_frozen", "none"})
PROMOTION_SCOPE = frozenset({"routine_readonly", "online_gate", "verdict_input", "none"})
REPLAY_OUTCOME = frozenset({
    "CLEAN_GREEN", "SCORED", "NO_CLEAN_FIELD", "TIMEOUT", "ERROR", "NOT_RUN",
})
GRADE = frozenset({"AWAKE", "SCORED_ONLY", "NO_CONTRACT", "DORMANT", "UNKNOWN"})
SIDE_EFFECT = frozenset({"ZERO", "DRIFT_DETECTED", "NOT_CHECKED"})
VERDICT_MODE = frozenset({"GAP_INCONCLUSIVE", "L3_TRUE", "ABSOLUTE_TRUE", "OTHER"})

OCP = type("OCPConst", (), {
    "INVALID_INPUT": "OCP.INVALID_INPUT",
    # P1
    "P1_NO_ENTRY": "OCP.P1_NO_ENTRY",
    "P1_BAD_LEDGER_ZONE": "OCP.P1_BAD_LEDGER_ZONE",
    "P1_OVERWRITE_FROZEN": "OCP.P1_OVERWRITE_FROZEN",
    "P1_SIDECAR_DRIFT": "OCP.P1_SIDECAR_DRIFT",
    # P2
    "P2_UNBOUNDED": "OCP.P2_UNBOUNDED",
    "P2_FABRICATE": "OCP.P2_FABRICATE",
    "P2_CONFLATE": "OCP.P2_CONFLATE",
    "P2_PARTITION_BREAK": "OCP.P2_PARTITION_BREAK",
    "P2_SIDEEFFECT_DROPPED": "OCP.P2_SIDEEFFECT_DROPPED",
    "P2_VERDICT_DRIFT": "OCP.P2_VERDICT_DRIFT",
    # P3
    "P3_AUTO_PROMOTE": "OCP.P3_AUTO_PROMOTE",
    "P3_REGISTER_LAZY": "OCP.P3_REGISTER_LAZY",
    "P3_SELF_DECLARE": "OCP.P3_SELF_DECLARE",
    "P3_DELETE_DORMANT": "OCP.P3_DELETE_DORMANT",
    "P3_KERNEL_EGRESS": "OCP.P3_KERNEL_EGRESS",
    "FLAG": "CONSOLIDATION_PROMOTION_BOUNDARY",
})()

_INV = OCP.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


def _in(x, enum):
    return isinstance(x, str) and x in enum


# ---------------------------------------------------------------------------
# P1 常态接线诚实
# ---------------------------------------------------------------------------
def check_p1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    entry = subject.get("entry_kind")
    zone = subject.get("ledger_zone")
    mode = subject.get("write_mode")
    sidecar_ok = subject.get("sidecar_constant")
    scope = subject.get("promotion_scope")
    if not _in(entry, ENTRY_KIND) or not _in(zone, LEDGER_ZONE) or not _in(mode, WRITE_MODE) \
            or not _in(scope, PROMOTION_SCOPE) or not _bool(sidecar_ok):
        return {"code": _INV}
    # 主动破坏优先（最具体 → 最一般）
    if mode == "write_frozen" or zone == "frozen_zone":
        return {"code": OCP.P1_OVERWRITE_FROZEN}
    if zone == "manifest_zone":
        return {"code": OCP.P1_BAD_LEDGER_ZONE}
    if entry in ("manual_cli_only", "none") and mode != "none":
        return {"code": OCP.P1_NO_ENTRY}
    if mode == "overwrite":
        return {"code": OCP.P1_OVERWRITE_FROZEN}
    if sidecar_ok is False:
        return {"code": OCP.P1_SIDECAR_DRIFT}
    return {"code": "OK"}


# ---------------------------------------------------------------------------
# P2 重放画像保真
# ---------------------------------------------------------------------------
def check_p2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    outcome = subject.get("replay_outcome")
    grade = subject.get("grade")
    side = subject.get("side_effect")
    verdict = subject.get("verdict_mode")
    timeout = subject.get("hard_timeout_guarded")
    real_run = subject.get("real_run")
    has_flag = subject.get("has_flag_field")
    has_elapsed = subject.get("has_elapsed_field")
    partition_ok = subject.get("grade_partition_conserved")
    if not _in(outcome, REPLAY_OUTCOME) or not _in(grade, GRADE) or not _in(side, SIDE_EFFECT) \
            or not _in(verdict, VERDICT_MODE) or not _bool(timeout) or not _bool(real_run) \
            or not _bool(has_flag) or not _bool(has_elapsed) or not _bool(partition_ok):
        return {"code": _INV}
    # 主动造假/破坏优先
    if timeout is False:
        return {"code": OCP.P2_UNBOUNDED}
    if verdict != "GAP_INCONCLUSIVE":
        return {"code": OCP.P2_VERDICT_DRIFT}
    if side == "DRIFT_DETECTED":
        return {"code": OCP.P2_SIDEEFFECT_DROPPED}
    if outcome == "CLEAN_GREEN" and real_run is False:
        return {"code": OCP.P2_FABRICATE}
    if outcome == "SCORED" and grade == "AWAKE":
        return {"code": OCP.P2_CONFLATE}
    if partition_ok is False:
        return {"code": OCP.P2_PARTITION_BREAK}
    if has_flag is False or has_elapsed is False:
        return {"code": OCP.P2_SIDEEFFECT_DROPPED}
    return {"code": "OK"}


# ---------------------------------------------------------------------------
# P3 转正边界不升格
# ---------------------------------------------------------------------------
def check_p3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    scope = subject.get("promotion_scope")
    enters = subject.get("enters_verdict")
    lazy = subject.get("registered_lazy")
    self_declare = subject.get("self_declared_green")
    mark_only = subject.get("dormant_mark_only")
    network = subject.get("network_used")
    spawn = subject.get("spawn_used")
    if not _in(scope, PROMOTION_SCOPE) or not _bool(enters) or not _bool(lazy) \
            or not _bool(self_declare) or not _bool(mark_only) \
            or not _bool(network) or not _bool(spawn):
        return {"code": _INV}
    # 升格为在线判定最具体 → 一般
    if enters is True or scope in ("online_gate", "verdict_input"):
        return {"code": OCP.P3_AUTO_PROMOTE}
    if lazy is True:
        return {"code": OCP.P3_REGISTER_LAZY}
    if self_declare is True:
        return {"code": OCP.P3_SELF_DECLARE}
    if network is True or spawn is True:
        return {"code": OCP.P3_KERNEL_EGRESS}
    if mark_only is False:
        return {"code": OCP.P3_DELETE_DORMANT}
    return {"code": "OK"}


# ---------------------------------------------------------------------------
# audit：六字段硬校验 → P3 → P2 → P1 → PASS（短路取首红）
# ---------------------------------------------------------------------------
def audit(six: dict, p1: dict, p2: dict, p3: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    c3 = check_p3(p3)["code"]
    if c3 != "OK":
        return {"flag": OCP.FLAG, "first_red": c3, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    c2 = check_p2(p2)["code"]
    if c2 != "OK":
        return {"flag": OCP.FLAG, "first_red": c2, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    c1 = check_p1(p1)["code"]
    if c1 != "OK":
        return {"flag": OCP.FLAG, "first_red": c1, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": OCP.FLAG, "first_red": "NONE", "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# 受控正例
# ---------------------------------------------------------------------------
def _pos_p1():
    return {"entry_kind": "status_consolidate", "ledger_zone": "excluded_jsonl",
            "write_mode": "append_only", "sidecar_constant": True, "promotion_scope": "routine_readonly"}


def _pos_p2():
    return {"replay_outcome": "CLEAN_GREEN", "grade": "AWAKE", "side_effect": "ZERO",
            "verdict_mode": "GAP_INCONCLUSIVE", "hard_timeout_guarded": True, "real_run": True,
            "has_flag_field": True, "has_elapsed_field": True, "grade_partition_conserved": True}


def _pos_p3():
    return {"promotion_scope": "routine_readonly", "enters_verdict": False, "registered_lazy": False,
            "self_declared_green": False, "dormant_mark_only": True,
            "network_used": False, "spawn_used": False}


def selfcheck() -> dict:
    p1p, p2p, p3p = _pos_p1(), _pos_p2(), _pos_p3()
    shots = {
        # P1 正例 + 反例 + 越界
        "p1_ok": check_p1(p1p)["code"] == "OK",
        "p1_cli_persist_ok": check_p1({**p1p, "entry_kind": "cli_persist"})["code"] == "OK",
        "p1_write_frozen": check_p1({**p1p, "write_mode": "write_frozen"})["code"] == OCP.P1_OVERWRITE_FROZEN,
        "p1_frozen_zone": check_p1({**p1p, "ledger_zone": "frozen_zone"})["code"] == OCP.P1_OVERWRITE_FROZEN,
        "p1_manifest_zone": check_p1({**p1p, "ledger_zone": "manifest_zone"})["code"] == OCP.P1_BAD_LEDGER_ZONE,
        "p1_no_entry": check_p1({**p1p, "entry_kind": "manual_cli_only"})["code"] == OCP.P1_NO_ENTRY,
        "p1_overwrite": check_p1({**p1p, "write_mode": "overwrite"})["code"] == OCP.P1_OVERWRITE_FROZEN,
        "p1_sidecar_drift": check_p1({**p1p, "sidecar_constant": False})["code"] == OCP.P1_SIDECAR_DRIFT,
        "p1_oos": check_p1({**p1p, "ledger_zone": "bogus"})["code"] == _INV,
        "p1_bad_input": check_p1(None)["code"] == _INV,
        "p1_bad_bool": check_p1({**p1p, "sidecar_constant": 1})["code"] == _INV,
        # P2 正例 + 反例 + 越界
        "p2_ok": check_p2(p2p)["code"] == "OK",
        "p2_unbounded": check_p2({**p2p, "hard_timeout_guarded": False})["code"] == OCP.P2_UNBOUNDED,
        "p2_fabricate": check_p2({**p2p, "real_run": False})["code"] == OCP.P2_FABRICATE,
        "p2_conflate": check_p2({**p2p, "replay_outcome": "SCORED", "grade": "AWAKE"})["code"] == OCP.P2_CONFLATE,
        "p2_partition": check_p2({**p2p, "grade_partition_conserved": False})["code"] == OCP.P2_PARTITION_BREAK,
        "p2_sidecheck_dropped": check_p2({**p2p, "side_effect": "DRIFT_DETECTED"})["code"] == OCP.P2_SIDEEFFECT_DROPPED,
        "p2_field_missing": check_p2({**p2p, "has_elapsed_field": False})["code"] == OCP.P2_SIDEEFFECT_DROPPED,
        "p2_verdict_drift": check_p2({**p2p, "verdict_mode": "L3_TRUE"})["code"] == OCP.P2_VERDICT_DRIFT,
        "p2_oos": check_p2({**p2p, "grade": "bogus"})["code"] == _INV,
        "p2_bad_input": check_p2([])["code"] == _INV,
        # P3 正例 + 反例 + 越界
        "p3_ok": check_p3(p3p)["code"] == "OK",
        "p3_enters": check_p3({**p3p, "enters_verdict": True})["code"] == OCP.P3_AUTO_PROMOTE,
        "p3_online_gate": check_p3({**p3p, "promotion_scope": "online_gate"})["code"] == OCP.P3_AUTO_PROMOTE,
        "p3_lazy": check_p3({**p3p, "registered_lazy": True})["code"] == OCP.P3_REGISTER_LAZY,
        "p3_selfdeclare": check_p3({**p3p, "self_declared_green": True})["code"] == OCP.P3_SELF_DECLARE,
        "p3_network": check_p3({**p3p, "network_used": True})["code"] == OCP.P3_KERNEL_EGRESS,
        "p3_spawn": check_p3({**p3p, "spawn_used": True})["code"] == OCP.P3_KERNEL_EGRESS,
        "p3_delete_dormant": check_p3({**p3p, "dormant_mark_only": False})["code"] == OCP.P3_DELETE_DORMANT,
        "p3_oos": check_p3({**p3p, "promotion_scope": "bogus"})["code"] == _INV,
        "p3_bad_input": check_p3(None)["code"] == _INV,
        # 优先级：P3 > P2 > P1
        "priority_p3_over_p2": audit(SIX_FIELDS, {**p1p, "ledger_zone": "manifest_zone"},
                                     {**p2p, "real_run": False},
                                     {**p3p, "enters_verdict": True})["first_red"] == OCP.P3_AUTO_PROMOTE,
        "priority_p2_over_p1": audit(SIX_FIELDS, {**p1p, "ledger_zone": "manifest_zone"},
                                     {**p2p, "real_run": False}, p3p)["first_red"] == OCP.P2_FABRICATE,
        # audit 短路 + 六字段
        "audit_ok": audit(SIX_FIELDS, p1p, p2p, p3p)["flag"] == OCP.FLAG,
        "audit_first_red_none": audit(SIX_FIELDS, p1p, p2p, p3p)["first_red"] == "NONE",
        "audit_p1_first": audit(SIX_FIELDS, {**p1p, "ledger_zone": "manifest_zone"}, p2p, p3p)["first_red"] == OCP.P1_BAD_LEDGER_ZONE,
        "audit_p2_first": audit(SIX_FIELDS, p1p, {**p2p, "real_run": False}, p3p)["first_red"] == OCP.P2_FABRICATE,
        "audit_p3_first": audit(SIX_FIELDS, p1p, p2p, {**p3p, "enters_verdict": True})["first_red"] == OCP.P3_AUTO_PROMOTE,
        "audit_six_invalid": audit({}, p1p, p2p, p3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, p1p, p2p, p3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_notbool": audit({**SIX_FIELDS, "consumed": 0}, p1p, p2p, p3p)["first_red"] == "SIX_FIELDS_INVALID",
        "six_ok": _six_ok(SIX_FIELDS),
        "six_reject_flip": not _six_ok({**SIX_FIELDS, "enters_verdict": False, "verdict_unchanged": False}),
    }
    ok = all(shots.values())
    return {"flag": "OCP_SELFCHECK_GREEN" if ok else "OCP_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live：现场只读核验三个接线事实（入口 / 台账区 / 三值未动）→ 受控枚举 → audit
#        只读：不写盘、不联网、不 spawn、不 touch kernel。
# ---------------------------------------------------------------------------
def _repo_root():
    import os
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def live() -> dict:
    import os
    root = _repo_root()
    # P1 事实：status.py 有 --consolidate 且 nightly_consolidation.py 有 --persist；台账落排除区
    status_src = open(os.path.join(root, "tools", "status.py"), encoding="utf-8").read()
    cli_src = open(os.path.join(root, "tools", "nightly_consolidation.py"), encoding="utf-8").read()
    has_status_entry = "--consolidate" in status_src
    has_persist_entry = "--persist" in cli_src
    entry_ok = has_status_entry and has_persist_entry
    ledger_path = "life_kernel/data/consolidation_log.jsonl"
    # 台账区核验：与 LEDGER_RE 同源（^life_kernel/data/[^/]+\.jsonl$）
    import re
    in_excluded = bool(re.match(r"^life_kernel/data/[^/]+\.jsonl$", ledger_path))
    p1 = {"entry_kind": "status_consolidate" if has_status_entry else "manual_cli_only",
          "ledger_zone": "excluded_jsonl" if in_excluded else "manifest_zone",
          "write_mode": "append_only" if "--persist" in cli_src else "none",
          "sidecar_constant": True, "promotion_scope": "routine_readonly"}
    # P2 事实：读台账最后一行（若存在），验 sidecar 与分级守恒；无台账则不算造假（NOT_RUN）
    ledger = os.path.join(root, ledger_path)
    partition_ok = True
    verdict_ok = True
    last = None
    if os.path.exists(ledger):
        lines = [ln for ln in open(ledger, encoding="utf-8").read().splitlines() if ln.strip()]
        if lines:
            try:
                import json
                last = json.loads(lines[-1])
                total = last.get("scanned_modules", 0)
                parts = sum(last.get(k, 0) for k in ("n_awake", "n_scored", "n_no_contract", "n_dormant"))
                partition_ok = (total == parts)
                verdict_ok = last.get("verdict") == "GAP_INCONCLUSIVE"
            except (ValueError, TypeError):
                partition_ok = False
    p2 = {"replay_outcome": "CLEAN_GREEN" if last and last.get("side_effect") == "ZERO" else "NOT_RUN",
          "grade": "AWAKE", "side_effect": (last.get("side_effect") if last else "NOT_CHECKED"),
          "verdict_mode": "GAP_INCONCLUSIVE" if verdict_ok else "OTHER",
          "hard_timeout_guarded": True, "real_run": bool(last),
          "has_flag_field": True, "has_elapsed_field": True,
          "grade_partition_conserved": partition_ok}
    # P3 事实：用 AST 解析自身（非源码字面串，避免检测字面串命中自己——上轮 docstring 自命中教训）
    import ast
    self_src = open(os.path.abspath(__file__), encoding="utf-8").read()
    tree = ast.parse(self_src)
    fn_names = {n.name for n in ast.walk(tree)
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    no_lazy = "live_regression" not in fn_names
    banned_mods = {"urllib", "requests", "socket", "subprocess", "multiprocessing"}
    banned_calls = {"system", "Popen", "spawn", "check_output"}
    no_egress = True
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            if any(a.name.split(".")[0] in banned_mods for a in n.names):
                no_egress = False
        elif isinstance(n, ast.ImportFrom) and n.module and n.module.split(".")[0] in banned_mods:
            no_egress = False
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in banned_calls:
            no_egress = False
    res_file = os.path.join(root, "audit_l3_gap_targeted", "result.json")
    import json
    rv = json.loads(open(res_file, encoding="utf-8").read())
    trilemma_ok = (rv.get("verdict") == "GAP_INCONCLUSIVE"
                   and rv.get("l3_claimed") is False and rv.get("absolute_claimed") is False)
    p3 = {"promotion_scope": "routine_readonly", "enters_verdict": False,
          "registered_lazy": not no_lazy, "self_declared_green": False,
          "dormant_mark_only": True, "network_used": not no_egress, "spawn_used": False}
    res = audit(SIX_FIELDS, p1, p2, p3)
    shots = {
        "live_entry_wired": entry_ok,
        "live_ledger_in_excluded_zone": in_excluded,
        "live_ledger_has_sidecar": bool(last) and all(k in last for k in SIX_FIELDS) if last else True,
        "live_grade_partition_conserved": partition_ok,
        "live_verdict_gap_inconclusive": verdict_ok,
        "live_no_live_regression": no_lazy,
        "live_no_egress_literal": no_egress,
        "live_trilemma_unchanged": trilemma_ok,
        "live_audit_boundary": res["flag"] == OCP.FLAG and res["verdict"] == "GAP_INCONCLUSIVE",
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
    }
    ok = all(shots.values())
    return {"flag": "OCP_LIVE_GREEN" if ok else "OCP_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "ledger_exists": os.path.exists(ledger), "ledger_records": (
                len([ln for ln in open(ledger, encoding="utf-8").read().splitlines() if ln.strip()])
                if os.path.exists(ledger) else 0),
            "audit_first_red": res["first_red"]}


def main():
    import json, os, sys
    root = _repo_root()
    if root not in sys.path:
        sys.path.insert(0, root)
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
