#!/usr/bin/env python3
"""确定性裁决引擎·代码化验证（§4S586）：artifact SHA 防掉包 + 探针可运行可证伪。

只读核验：补充 prereg SHA 自洽、两份 artifact SHA 一致、selfcheck/live 全绿、
守卫测试 26 项过、_LAZY=279、loading=22、冻结面 5 项零漂移。不联网、不进 verdict。
"""
from __future__ import annotations
import hashlib, json, subprocess, sys
from pathlib import Path

D = Path(__file__).resolve().parent
ROOT = D.parent.parent


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def sha_json(d):
    return hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


def main():
    supp = load(D / "prereg_code_supplement.json")
    checks = {}

    # C0 补充 prereg SHA 自洽
    sl = {k: v for k, v in supp.items() if k != "sha256"}
    checks["supp_prereg_sha_selfconsistent"] = sha_json(sl) == supp["sha256"]

    # C1 artifact SHA 与锁定一致（防掉包）
    for a in supp["code_artifacts"]:
        rel = a["path"]
        actual = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        checks["artifact_sha_" + Path(rel).stem] = (actual == a["sha256"])

    # C2 探针 selfcheck / live 可运行可证伪
    sys.path.insert(0, str(ROOT))
    from svagent import self_verification_audit as sva
    s = sva.selfcheck(); l = sva.live_shots()
    checks["selfcheck_18_18"] = (s["flag"] == "SVA_PROBE_SCORED" and s["passed"] == s["n"] == 18)
    checks["live_green"] = (l["flag"] == "SVA_LIVE_GREEN" and l["clean"] is True and all(l["shots"].values()))

    # C3 守卫测试 26 项过（稳健判定：returncode==0 + 26 passed 或 26 点）
    tp = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--override-ini=addopts=",
         "tests/test_self_verification_audit_20261210.py"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=180,
    )
    checks["guard_tests_26_passed"] = (
        tp.returncode == 0 and "26 passed" in tp.stdout
    )

    # C4 守恒：_LAZY / loading / 冻结面 5 项
    import svagent
    checks["lazy_279"] = (len(svagent._LAZY) == 279)
    import svagent.remediation_convergence as rc
    checks["loading_22"] = (len(rc._loading_tests_recomputed()) == 22)
    frozen = {
        "kernel": (sha8("life_kernel/kernel.py"), "b030e858"),
        "constitution": (sha8("life_kernel/constitution.json"), "fe56291b"),
        "authoritative_state": (sha8("authoritative_state.json"), "5f7a2584"),
        "result": (sha8("audit_l3_gap_targeted/result.json"), "0f3ccb13"),
    }
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    frozen["ledger_2400"] = (hashlib.sha256(head).hexdigest()[:8], "b7a34ffd")
    checks["frozen_5_ok"] = all(a == b for a, b in frozen.values())

    allpass = all(checks.values())
    result = {
        "schema": "safari-code-verdict/v1", "round": "§4S586",
        "checks": checks, "frozen": frozen,
        "selfcheck_passed": s["passed"], "selfcheck_n": s["n"],
        "all_pass": allpass,
        "verdict": "CODE_INTEGRATED" if allpass else "REFINE",
    }
    (D / "result_code.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("VERDICT", result["verdict"])
    for k, v in checks.items():
        print(" ", k, v)


if __name__ == "__main__":
    main()
