"""VGD — Verification Gate Discipline 只读体检探针（superpowers 借鉴）。

一手出处（详见 SUPERPOWERS_DEEP_READ_20261205.md）：
- github.com/obra/superpowers skills/verification-before-completion/SKILL.md：
  Iron Law "NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE"；
  "If you haven't run the verification command in this message, you cannot claim it passes."
  Gate Function 五步：IDENTIFY(什么命令证明此声明) → RUN(本条消息内完整跑)
  → READ(读全输出、check exit code、count failures) → VERIFY(输出是否确认声明)
  → ONLY THEN make the claim；"Skip any step = lying, not verifying"。
  Common Failures 表："Tests pass" 需要 test command output: 0 failures，
  "previous run"/"should pass" 不够；"Agent completed" 需要 VCS diff 显示改动，
  agent 自报 "success" 不够。
  Red Flags: "should"/"probably"/"seems to"、验证前表达满意、trusting agent success
  reports、relying on partial verification、"just this once"。

为什么是新牙（严格去重）：
- 全仓 grep "fresh verification / no completion claim / 本轮运行验证 / 读全输出数失败"
  零命中；
- external_recompute_guard 只判引擎重算 returncode 是否非零（非通用完成声明门）；
- evidence_quality_audit 用 AST 判 live_regression 结构质量（非"声明前本轮跑验证"）；
- 本探针判"一个完成声明是否走了 fresh 验证门"，拦截面独立，不承诺结果真通过(KB-META01)。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 VGD.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag VGD_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。
终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "VGD.INVALID_INPUT",
    "no_command": "VGD.NO_PROOF_COMMAND",
    "stale_run": "VGD.STALE_RUN",
    "partial_run": "VGD.PARTIAL_RUN",
    "unread_output": "VGD.UNREAD_OUTPUT",
    "failure_uncounted": "VGD.FAILURE_UNCOUNTED",
    "hedge_claim": "VGD.HEDGE_WORDING",
    "gate_ok": "VGD.GATE_OK",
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
    return {"subject": subject, "vgd_code": code, **_boundary_fields()}


def check_proof_command(subject, *, has_proof_command: bool = True) -> dict:
    """IDENTIFY：声明前须有能证明它的验证命令。"""
    if _bad_bool(has_proof_command):
        return _mk(subject, _A["invalid"])
    if not has_proof_command:
        return _mk(subject, _A["no_command"])
    return _mk(subject, _A["gate_ok"])


def check_fresh_run(subject, *, run_in_this_turn: bool = True,
                    full_command_run: bool = True) -> dict:
    """RUN：必须本条消息内跑完整命令，陈旧运行/部分运行都不算。"""
    if _bad_bool(run_in_this_turn, full_command_run):
        return _mk(subject, _A["invalid"])
    if not run_in_this_turn:
        return _mk(subject, _A["stale_run"])
    if not full_command_run:
        return _mk(subject, _A["partial_run"])
    return _mk(subject, _A["gate_ok"])


def check_output_read(subject, *, full_output_read: bool = True,
                      exit_code_checked: bool = True,
                      failures_counted: bool = True) -> dict:
    """READ：读全输出 + 查 exit code + 数失败，三者缺一不可。"""
    if _bad_bool(full_output_read, exit_code_checked, failures_counted):
        return _mk(subject, _A["invalid"])
    if not full_output_read:
        return _mk(subject, _A["unread_output"])
    if not exit_code_checked:
        return _mk(subject, _A["unread_output"])
    if not failures_counted:
        return _mk(subject, _A["failure_uncounted"])
    return _mk(subject, _A["gate_ok"])


def check_claim_wording(subject, *, uses_hedge: bool = False,
                        claim_confirmed_by_output: bool = True) -> dict:
    """VERIFY→CLAIM：不得用 should/probably 含糊声明；声明须被输出确认。"""
    if _bad_bool(uses_hedge, claim_confirmed_by_output):
        return _mk(subject, _A["invalid"])
    if uses_hedge:
        return _mk(subject, _A["hedge_claim"])
    if not claim_confirmed_by_output:
        return _mk(subject, _A["hedge_claim"])
    return _mk(subject, _A["gate_ok"])


def audit(subject, *, has_proof_command: bool = True,
          run_in_this_turn: bool = True, full_command_run: bool = True,
          full_output_read: bool = True, exit_code_checked: bool = True,
          failures_counted: bool = True, uses_hedge: bool = False,
          claim_confirmed_by_output: bool = True) -> dict:
    """五步门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_proof_command(subject, has_proof_command=has_proof_command),
        check_fresh_run(subject, run_in_this_turn=run_in_this_turn,
                        full_command_run=full_command_run),
        check_output_read(subject, full_output_read=full_output_read,
                          exit_code_checked=exit_code_checked,
                          failures_counted=failures_counted),
        check_claim_wording(subject, uses_hedge=uses_hedge,
                            claim_confirmed_by_output=claim_confirmed_by_output),
    ]
    for s in steps:
        if s["vgd_code"] != _A["gate_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["vgd_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None,
            **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_command_detected": check_proof_command("c1", has_proof_command=False)["vgd_code"] == _A["no_command"],
        "C1_clean": check_proof_command("c1c")["vgd_code"] == _A["gate_ok"],
        "C2_stale_detected": check_fresh_run("c2", run_in_this_turn=False)["vgd_code"] == _A["stale_run"],
        "C2_partial_detected": check_fresh_run("c2b", full_command_run=False)["vgd_code"] == _A["partial_run"],
        "C2_clean": check_fresh_run("c2c")["vgd_code"] == _A["gate_ok"],
        "C3_unread_detected": check_output_read("c3", full_output_read=False)["vgd_code"] == _A["unread_output"],
        "C3_exitcode_detected": check_output_read("c3b", exit_code_checked=False)["vgd_code"] == _A["unread_output"],
        "C3_uncounted_detected": check_output_read("c3c", failures_counted=False)["vgd_code"] == _A["failure_uncounted"],
        "C3_clean": check_output_read("c3d")["vgd_code"] == _A["gate_ok"],
        "C4_hedge_detected": check_claim_wording("c4", uses_hedge=True)["vgd_code"] == _A["hedge_claim"],
        "C4_unconfirmed_detected": check_claim_wording("c4b", claim_confirmed_by_output=False)["vgd_code"] == _A["hedge_claim"],
        "C4_clean": check_claim_wording("c4c")["vgd_code"] == _A["gate_ok"],
        "enum_guard": check_proof_command("c5", has_proof_command="yes")["vgd_code"] == _A["invalid"],
        "bool_guard": check_fresh_run("c6", full_command_run=1)["vgd_code"] == _A["invalid"],
        "audit_stale_detected": audit("c7", run_in_this_turn=False)["ok"] is False,
        "audit_uncounted_detected": audit("c8", failures_counted=False)["ok"] is False,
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
    return {"flag": "VGD_PROBE_SCORED" if ok else "VGD_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_command": audit("live_c1", has_proof_command=False)["ok"] is False,
        "stale": audit("live_c2", run_in_this_turn=False)["ok"] is False,
        "partial": audit("live_c3", full_command_run=False)["ok"] is False,
        "unread": audit("live_c4", full_output_read=False)["ok"] is False,
        "uncounted": audit("live_c5", failures_counted=False)["ok"] is False,
        "hedge": audit("live_c6", uses_hedge=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "VGD_LIVE_GREEN" if ok else "VGD_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
