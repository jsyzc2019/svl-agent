"""代码化验证引擎：核验 artifact SHA 一致、探针可运行、守卫测试、守恒。

只读；不改判据；token/网络不涉及。补充 prereg 锁两份 artifact SHA 防掉包。
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]

SUPP = json.loads((BASE / "prereg_code_supplement.json").read_text(encoding="utf-8"))


def _sha256(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def _sha8(rel: str) -> str:
    return _sha256(rel)[:8]


def _frozen_head_sha8() -> str:
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    return hashlib.sha256(head).hexdigest()[:8]


def supp_sha_ok() -> bool:
    h = hashlib.sha256(json.dumps({k: v for k, v in SUPP.items() if k != "sha256"},
                                  ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return h == SUPP["sha256"]


def artifact_sha_ok() -> bool:
    return all(_sha256(a["path"]) == a["sha256"] for a in SUPP["code_artifacts"])


def probe_selfcheck_live() -> tuple:
    sys.path.insert(0, str(ROOT))
    from svagent import epistemic_humility_gate as p
    import svagent.remediation_convergence as rc
    import svagent
    s = p.selfcheck()
    l = p.live_shots()
    return (s["flag"] == "EHG_PROBE_SCORED" and s["passed"] == s["n"] == 18,
            l["flag"] == "EHG_LIVE_GREEN" and all(l["shots"].values()),
            len(svagent._LAZY) == 279,
            len(rc._loading_tests_recomputed()) == 22)


def guard_tests_ok() -> bool:
    tp = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--override-ini=addopts=",
         "tests/test_epistemic_humility_gate_20261210.py"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=180,
    )
    return tp.returncode == 0 and "42 passed" in tp.stdout


frozen = {
    "kernel": _sha8("life_kernel/kernel.py") == "b030e858",
    "constitution": _sha8("life_kernel/constitution.json") == "fe56291b",
    "authoritative_state": _sha8("authoritative_state.json") == "5f7a2584",
    "result": _sha8("audit_l3_gap_targeted/result.json") == "0f3ccb13",
    "ledger_2400": _frozen_head_sha8() == "b7a34ffd",
}

sc, lv, lazy, loading = probe_selfcheck_live()
checks = {
    "supplement_sha_selfconsistent": supp_sha_ok(),
    "artifact_sha_match": artifact_sha_ok(),
    "probe_selfcheck_18_18": sc,
    "probe_live_green": lv,
    "guard_tests_42_passed": guard_tests_ok(),
    "_LAZY_279": lazy,
    "loading_22": loading,
    "frozen_5": all(frozen.values()),
}
all_pass = all(checks.values())
result = {
    "engine": "code-integration",
    "verdict": "CODE_INTEGRATED" if all_pass else "REFINE",
    "all_pass": all_pass,
    "checks": checks,
    "frozen_detail": frozen,
    "supplement_sha256": SUPP["sha256"][:16],
    "artifacts": [{"path": a["path"], "sha256": a["sha256"][:12]} for a in SUPP["code_artifacts"]],
    "boundaries": ["代码化≠落盘采用", "候选机制明示不进门禁/verdict/判据",
                   "不碰冻结面不翻三值", "publisher数字不采信", "终裁权在用户"],
}
(BASE / "result_code.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"verdict": result["verdict"], "all_pass": all_pass,
                  "checks": checks}, ensure_ascii=False))
