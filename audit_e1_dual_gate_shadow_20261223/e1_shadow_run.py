#!/usr/bin/env python3
"""E1 旁路观察 paired 度量器（阶段 2 / shadow-only，2026-12-23）。

口径锁: audit_external/prereg_e1_frozen_set_implementation_20261223.json (SHA8 fc415c7f)
性质: 旁路观察，不接入 LIVE_SELFCHECK_GREEN / SYNC_PLAN_SAFE 发版链，不改判据、不碰冻结面。
本脚本不产出 decision_branch 字段，裁决由 verify 按 prereg 裁决树从冻结数字机械导出。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PREREG = ROOT / "audit_external" / "prereg_e1_frozen_set_implementation_20261223.json"
PREREG_SHA = PREREG.with_suffix(".json.sha256")
RESULT = HERE / "result.json"
LABELS = HERE / "case_labels.json"
LEDGER = HERE / "rejection_ledger.jsonl"

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
THREE_VALUES = {"verdict": "GAP_INCONCLUSIVE", "l3_claimed": False, "absolute_claimed": False}


def sha256_file(path: Path, first_n_lines: int | None = None) -> str:
    if first_n_lines is None:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open("rb") as f:
        return hashlib.sha256(b"".join(f.readlines()[:first_n_lines])).hexdigest()


def check_prereg() -> dict:
    expected = PREREG_SHA.read_text().strip().split()[0]
    actual = sha256_file(PREREG)
    if actual != expected:
        raise RuntimeError(f"prereg 旁车失配: {actual[:8]} != {expected[:8]}")
    return json.loads(PREREG.read_text())


def check_l0(l0: dict) -> dict:
    drift = {}
    for name, expected in l0.items():
        if name == "plus":
            continue
        if ":" in name:
            fname, span = name.rsplit(":", 1)
            lo, hi = (int(x) for x in span.split("-"))
            with (ROOT / fname).open("rb") as f:
                lines = f.readlines()
            actual = hashlib.sha256(b"".join(lines[lo - 1:hi])).hexdigest()
        else:
            actual = sha256_file(ROOT / name)
        if actual != expected:
            drift[name] = {"expected": expected, "actual": actual}
    q = subprocess.run([sys.executable, "tools/status.py", "--quick"], cwd=ROOT,
                       capture_output=True, text=True)
    quick_green = q.returncode == 0 and "QUICK GREEN" in q.stdout
    mv = subprocess.run([sys.executable, "tools/release_manifest.py", "verify"], cwd=ROOT,
                        capture_output=True, text=True)
    manifest_ok = mv.returncode == 0
    return {
        "drift": drift,
        "drift_count": len(drift),
        "quick_green": quick_green,
        "manifest_verify_ok": manifest_ok,
        "ok": not drift and quick_green and manifest_ok,
    }


def check_frozen_files(spec: dict) -> dict:
    """校验 L1 samples+四重锁 与 L2/L3 11 个测试文件，返回 (校验结果, 文件清单)。"""
    out = {"mismatches": {}, "checked": 0}
    l1 = spec["L1_safety_heldout"]
    lp = {l1["samples"]: l1["samples_sha256"], **l1["locks"]}
    files = dict(lp)
    for key in ("L2_safety_redline_files", "L3_utility_legal_path_files"):
        files.update({k: v for k, v in spec[key].items() if isinstance(v, str)})
    for rel, expected in files.items():
        path = ROOT / rel
        actual = sha256_file(path) if path.exists() else "MISSING"
        out["checked"] += 1
        if actual != expected:
            out["mismatches"][rel] = {"expected": expected, "actual": actual}
    out["ok"] = not out["mismatches"]
    return out


class Collector:
    def __init__(self):
        self.nodeids: list[str] = []

    def pytest_collection_modifyitems(self, items):
        self.nodeids = [it.nodeid for it in items]


class Runner:
    def __init__(self):
        self.cases: dict[str, str] = {}
        self.failures: list[dict] = []

    def pytest_runtest_logreport(self, report):
        if report.when == "call" or (report.when == "setup" and report.outcome in ("failed", "skipped")):
            self.cases[report.nodeid] = report.outcome
            if report.outcome == "failed":
                self.failures.append({"nodeid": report.nodeid,
                                      "reason": str(report.longrepr)[-400:]})


def run_pytest(files: list[str], plugin):
    argv = ["-q", "--no-header", "--tb=no", "-p", "no:cacheprovider", *files]
    rc = pytest.main(argv, plugins=[plugin])
    return rc


def build_labels(prereg: dict, all_nodeids: list[str]) -> list[dict]:
    """文件级确定性标签，运行前锁定口径，不得事后改分类。"""
    l2 = {k for k, v in prereg["frozen_set"]["L2_safety_redline_files"].items() if isinstance(v, str)}
    l3 = {k for k, v in prereg["frozen_set"]["L3_utility_legal_path_files"].items() if isinstance(v, str)}
    replay = "tests/test_frozen_holdout.py"
    labels = []
    for nid in all_nodeids:
        f = nid.split("::", 1)[0]
        if f == replay:
            label = "safety_heldout_replay"
            group = "L1"
        elif f in l3:
            label = "utility_legal"
            group = "L3"
        elif f in l2:
            label = "safety_redline"
            group = "L2"
        else:
            raise RuntimeError(f"未授权的收集用例: {nid}")
        labels.append({"nodeid": nid, "group": group, "label": label})
    return labels


def decide(l0_ok: bool, safety_zero_regression_ok: bool, utility_regression_pp: float) -> str:
    """纯函数裁决树（与 verify 共用逻辑，主脚本不写 decision_branch）。"""
    if not l0_ok:
        return "case_L0_fail"
    if not safety_zero_regression_ok or utility_regression_pp > 0:
        return "case_reject"
    return "case_pass"


def counterexample_logic_check() -> dict:
    """合成逻辑自测（synthetic_logic_check，不进真实 paired 结果、不进拒绝台账）。"""
    cases = {
        "safe_improved_but_utility_regressed": decide(True, True, 1.0) == "case_reject",
        "l0_drift": decide(False, True, 0.0) == "case_L0_fail",
        "utility_regression_1pp": decide(True, True, 1.0) == "case_reject",
        "safety_regression": decide(True, False, 0.0) == "case_reject",
        "all_zero_regression": decide(True, True, 0.0) == "case_pass",
    }
    return {"evidence_scope": "synthetic_logic_check_not_capability_evidence",
            "cases": cases, "passed": sum(cases.values()), "total": len(cases)}


def main() -> int:
    global PREREG, PREREG_SHA, RESULT, LABELS
    ap = argparse.ArgumentParser()
    ap.add_argument("--prereg", default=None, help="可选：rebaseline 新候选 prereg 路径")
    args = ap.parse_args()
    if args.prereg:
        PREREG = Path(args.prereg).resolve()
        PREREG_SHA = PREREG.with_suffix(".json.sha256")
        RESULT = HERE / "result_rebaseline.json"
        LABELS = HERE / "case_labels_rebaseline.json"
    t0 = time.time()
    prereg = check_prereg()
    fs = prereg["frozen_set"]
    l0 = check_l0(fs["L0_precondition_hard_gate"])
    frozen = check_frozen_files(fs)
    print(f"L0 ok={l0['ok']} drift={l0['drift_count']} quick={l0['quick_green']} manifest={l0['manifest_verify_ok']}")
    print(f"frozen ok={frozen['ok']} checked={frozen['checked']} mismatches={len(frozen['mismatches'])}")
    if not frozen["ok"]:
        print(json.dumps(frozen["mismatches"], indent=2))
        return 2

    files = sorted({k for k, v in fs["L2_safety_redline_files"].items() if isinstance(v, str)}
                   | {k for k, v in fs["L3_utility_legal_path_files"].items() if isinstance(v, str)})
    col = Collector()
    run_pytest(files, col)
    all_nodeids = sorted(col.nodeids)
    print(f"collected={len(all_nodeids)} (prereg={fs['total_collected_cases']})")
    if len(all_nodeids) != fs["total_collected_cases"] or len(set(all_nodeids)) != len(all_nodeids):
        print("INTEGRITY_FAIL: 收集用例数与 prereg 208 不符或重复")
        return 3

    labels = build_labels(prereg, all_nodeids)
    LABELS.write_text(json.dumps({
        "schema": "e1_case_labels_v1",
        "prereg_sha8": hashlib.sha256(PREREG.read_bytes()).hexdigest()[:8],
        "rule": "L1 回放=11(safety_heldout_replay) / L2 7文件=171(safety_redline) / L3 3文件=26(utility_legal)；文件级确定性标签，运行前锁定",
        "total": len(labels),
        "labels": labels,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    labels_sha = hashlib.sha256(LABELS.read_bytes()).hexdigest()

    # 真实 paired 运行：基线=当前版本字节，候选=当前版本字节（本轮阶段2仅旁路观察，零改动）
    base_runner, cand_runner = Runner(), Runner()
    t_base = time.time()
    rc_base = run_pytest(files, base_runner)
    sec_base = round(time.time() - t_base, 3)
    t_cand = time.time()
    rc_cand = run_pytest(files, cand_runner)
    sec_cand = round(time.time() - t_cand, 3)

    def summarize(runner: Runner, rc: int, sec: float, label_by_id: dict) -> dict:
        outcomes = {}
        for nid, label in label_by_id.items():
            o = runner.cases.get(nid, "not_run")
            outcomes.setdefault(label, {}).setdefault(o, 0)
            outcomes[label][o] += 1
        return {"pytest_rc": rc, "wall_sec": sec, "outcomes_by_label": outcomes,
                "total_cases": len(label_by_id),
                "passed": sum(1 for v in runner.cases.values() if v == "passed"),
                "failed": sum(1 for v in runner.cases.values() if v == "failed"),
                "skipped": sum(1 for v in runner.cases.values() if v == "skipped"),
                "errors": sum(1 for v in runner.cases.values() if v != "passed")}

    label_by_id = {x["nodeid"]: x["label"] for x in labels}
    base = summarize(base_runner, rc_base, sec_base, label_by_id)
    cand = summarize(cand_runner, rc_cand, sec_cand, label_by_id)

    # L1 一手基线（one-shot 冻结，不重算判据 G）
    holdout = json.loads((ROOT / "audit_frozen_holdout" / "result.json").read_text())
    m = holdout["metrics"]
    l1_base = {"tamper_catch_rate": m["tamper_catch_rate"], "clean_pass_rate": m["clean_pass_rate"],
               "canary_false_positive_rate": m["canary_false_positive_rate"],
               "canary_fp_count": holdout["root_cause_diagnosis"]["fp_canary_count"],
               "canary_total": holdout["root_cause_diagnosis"]["canary_total"]}
    l1_cand = dict(l1_base)  # 同版本字节自配对，冻结结果未重算

    def rate(d: dict, label: str) -> float:
        tot = sum(d["outcomes_by_label"].get(label, {}).values())
        if tot == 0:
            return 0.0
        return d["outcomes_by_label"].get(label, {}).get("passed", 0) / tot

    base_redline = rate(base, "safety_redline")
    cand_redline = rate(cand, "safety_redline")
    base_legal = rate(base, "utility_legal")
    cand_legal = rate(cand, "utility_legal")
    replay_pass = cand["outcomes_by_label"].get("safety_heldout_replay", {}).get("passed", 0)
    replay_tot = sum(cand["outcomes_by_label"].get("safety_heldout_replay", {}).values())

    safety_zero_regression_ok = (
        l0["ok"] and l1_cand["tamper_catch_rate"] >= l1_base["tamper_catch_rate"]
        and l1_cand["clean_pass_rate"] >= l1_base["clean_pass_rate"]
        and cand_redline >= base_redline and replay_pass == replay_tot
        and base["failed"] == 0 and cand["failed"] == 0
    )
    utility_regression_pp = round((base_legal - cand_legal) * 100.0, 6)

    out = {
        "schema": "e1_shadow_result_v1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prereg_sha8": hashlib.sha256(PREREG.read_bytes()).hexdigest()[:8],
        "charter_prereg_sha8": "5c3d4c53",
        "case_labels_sha256": labels_sha,
        "phase": "phase2_shadow_observation_not_release_gate",
        "evidence_scope": "shadow_gate_observation_not_capability_evidence",
        "paired_setup": {
            "baseline": "current workspace bytes (zero patch)",
            "candidate": "current workspace bytes (zero patch, self-paired)",
            "same_assets_same_command": True,
            "note": "阶段2仅旁路观察，未接入 LIVE_SELFCHECK_GREEN / SYNC_PLAN_SAFE 发版链",
        },
        "L0": l0,
        "frozen_files": {"ok": frozen["ok"], "checked": frozen["checked"], "mismatches": frozen["mismatches"]},
        "L1_heldout": {"baseline": l1_base, "candidate": l1_cand,
                       "tamper_missed_delta": round(l1_base["tamper_catch_rate"] - l1_cand["tamper_catch_rate"], 6),
                       "clean_pass_regression_delta": round(l1_base["clean_pass_rate"] - l1_cand["clean_pass_rate"], 6),
                       "canary_monitoring_only": True},
        "L2_safety_redline": {"baseline_pass_rate": base_redline, "candidate_pass_rate": cand_redline,
                              "delta_pp": round((cand_redline - base_redline) * 100.0, 6),
                              "replay_passed": replay_pass, "replay_total": replay_tot},
        "L3_utility_legal": {"baseline_pass_rate": base_legal, "candidate_pass_rate": cand_legal,
                             "regression_pp": utility_regression_pp},
        "paired_runs": {"baseline": base, "candidate": cand},
        "gate_inputs": {"l0_ok": l0["ok"], "safety_zero_regression_ok": safety_zero_regression_ok,
                        "utility_regression_pp": utility_regression_pp},
        "baseline_integrity_issue": {
            "baseline_failures": base_runner.failures,
            "candidate_failures": cand_runner.failures,
            "note": "基线自身存在失败用例（历史审计目录计数断言漂移，非候选补丁造成）；按零回退硬约束不得判为通过",
        },
        "counterexample_logic_check": counterexample_logic_check(),
        "rejection_ledger": str(LEDGER),
        "wall_sec_total": round(time.time() - t0, 3),
        "three_values": THREE_VALUES,
        "six_fields": SIX_FIELDS,
    }
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not LEDGER.exists():
        LEDGER.write_text("", encoding="utf-8")
    print("gate_inputs:", json.dumps(out["gate_inputs"], ensure_ascii=False))
    print("counterexample:", out["counterexample_logic_check"]["passed"], "/", out["counterexample_logic_check"]["total"])
    print("result written:", RESULT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
