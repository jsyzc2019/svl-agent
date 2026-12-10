#!/usr/bin/env python3
"""机制代码化验证引擎（只读/不进判定/不编译门禁）。

核验 §4S583 借鉴项已从纸面落成可运行代码：
- 探针 selfcheck/live 全绿
- artifact SHA 与补充 prereg 锁定一致（防事后掉包）
- _LAZY=279 未变、不注册 live_regression
- 冻结面 5 项字节不变
- 六字段边界固定
prereg_code_supplement SHA 6355a41e… 已锁定。
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))


def sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


def sha256(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def main():
    from svagent import paired_release_gate as prg
    import svagent

    supp = json.loads((HERE / "prereg_code_supplement.json").read_text(encoding="utf-8"))
    d = dict(supp); d.pop("sha256", None)
    supp_ok = hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest() == supp["sha256"]

    artifact_ok = all(sha256(a["path"]) == a["sha256"] for a in supp["code_artifacts"])

    s = prg.selfcheck()
    live = prg.live_shots()
    selfcheck_ok = s["flag"] == "PRG_PROBE_SCORED" and s["passed"] == s["n"] == 20
    live_ok = live["flag"] == "PRG_LIVE_GREEN" and live["clean"] and all(live["shots"].values())

    lazy_ok = (len(svagent._LAZY) == 279 and "paired_release_gate" not in svagent._LAZY
               and not hasattr(prg, "live_regression"))

    six = {"verdict_unchanged": True, "consumed": False,
           "is_gate_verdict": False, "ambient_still_zero": True,
           "enters_verdict": False, "never_self_declare_L5": True}
    boundary_ok = all(live[k] is v and s[k] is v for k, v in six.items())

    frozen = {
        "kernel": sha8("life_kernel/kernel.py") == "b030e858",
        "constitution": sha8("life_kernel/constitution.json") == "fe56291b",
        "authoritative_state": sha8("authoritative_state.json") == "5f7a2584",
        "result": sha8("audit_l3_gap_targeted/result.json") == "0f3ccb13",
    }
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    frozen["handoff_2400"] = hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"

    # 守卫测试实跑
    tp = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--override-ini=addopts=",
         "tests/test_paired_release_gate_20261210.py"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=180,
    )
    # 不同 pytest 配置下汇总行格式不一：接受 "21 passed" 或 21 个点 + 100%
    import re
    summary_ok = bool(re.search(r"21 passed", tp.stdout))
    dots_ok = bool(re.search(r"\.{21}\s*\[100%\]", tp.stdout))
    test_ok = tp.returncode == 0 and (summary_ok or dots_ok)

    checks = {
        "prereg_supplement_sha_ok": supp_ok,
        "artifact_sha_match": artifact_ok,
        "selfcheck_20_20": selfcheck_ok,
        "live_shots_green": live_ok,
        "lazy_279_no_regression": lazy_ok,
        "six_fields_fixed": boundary_ok,
        "frozen_5_ok": all(frozen.values()),
        "guard_tests_21_passed": test_ok,
    }
    all_pass = all(checks.values())
    result = {
        "schema": "safari-code-integration-result/v1",
        "checks": checks, "frozen_detail": frozen,
        "prereg_supplement_sha": supp["sha256"][:12],
        "artifact_sha": [a["sha256"][:12] for a in supp["code_artifacts"]],
        "all_pass": all_pass,
        "verdict": "CODE_INTEGRATED" if all_pass else "REFINE",
        "honest_note": "机制代码化为候选探针明示，不编译进生产门禁、不进 verdict、不改判据；探针自洽与守卫测试通过≠真实任务有效；终裁权在用户。",
    }
    (HERE / "result_code.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
