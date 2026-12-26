"""夜间巩固判读口径错配修复（§4S808）守卫测试。

根因：live_sweep 只看 selfcheck() 的 clean 字段，把 234 个 flag=*_SCORED +
passed==n 的一手评分型契约误判 NO_CLEAN_FIELD→NO_CONTRACT；check_g2 只守
"SCORED 冒充 CLEAN_GREEN"，未守镜像错配"评分型契约被误标无契约"。

本测试覆盖：前锁/一手取证、契约判读受控枚举与正反例、G2 双向错配反例、
现场 11 模块与全仓评分型契约判读、live() 双向 shot、CLI 报告口径、边界守恒。
"""
from __future__ import annotations

import ast
import glob
import hashlib
import importlib
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from svagent import sleep_consolidation_gate as g

ROOT = Path(__file__).resolve().parent.parent
AUD = ROOT / "audit_readout_contract_mismatch_20261226"
ELEVEN = (
    "adaptive_compute_routing_probe", "adoption_chain_probe", "affirmative_nudge_guard",
    "agent_report_diff_guard", "ai4ai_control_source_probe", "anchor_free_progress_probe",
    "anti_hallucination_grounding", "artifact_truth_gate", "authorization_drift_probe",
    "autopilot_regression_probe", "autotelic_capacity_probe",
)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ── 前锁与一手取证 ────────────────────────────────────────────────────
def test_prereg_and_anchors_locked_before_code():
    pre = json.loads((AUD / "prereg.json").read_text(encoding="utf-8"))
    anc = json.loads((AUD / "anchors.json").read_text(encoding="utf-8"))
    base = json.loads((AUD / "baseline.json").read_text(encoding="utf-8"))
    assert pre["locked_before_code"] if "locked_before_code" in pre else pre["probe_file_exists_at_lock"] is False
    assert pre["authorization_verbatim"] == "彻底解决判读口径错配问题。"
    assert pre["anchors_sha8"] == base["anchors_sha8"] == "17e875b4"
    assert anc["all_passed"] is True and anc["count"] == 60
    assert (AUD / "prereg.json.sha256").read_text().startswith(_sha(AUD / "prereg.json"))
    assert (AUD / "anchors.json.sha256").read_text().startswith(_sha(AUD / "anchors.json"))


def test_first_hand_evidence_records_mismatch():
    ev = json.loads((AUD / "first_hand_evidence.json").read_text(encoding="utf-8"))
    assert ev["n_scored_flag_contracts"] == 234
    assert ev["candidate_contract_distribution"]["SCORED_FLAG_PASSED_EQ"] == 234
    assert set(ELEVEN).issubset(set(ev["eleven_modules"]))
    for m in ELEVEN:
        assert ev["eleven_modules"][m]["kind"] == "SCORED_FLAG_PASSED_EQ"
    assert ev["live_sweep_before"]["n_scored"] == 0
    assert ev["live_sweep_before"]["n_no_contract"] == 10
    assert (AUD / "first_hand_evidence.json.sha256").read_text().startswith(
        _sha(AUD / "first_hand_evidence.json"))


# ── 契约判读受控枚举与正反例 ──────────────────────────────────────────
def test_contract_kind_closed_enum():
    assert "CLEAN_TRUE" in g.CONTRACT_KIND
    assert "SCORED_FLAG_PASS" in g.SCORED_CONTRACT_KINDS
    assert g.SCORED_CONTRACT_KINDS.issubset(g.CONTRACT_KIND)
    assert g.classify_selfcheck_contract({"clean": True})["contract_kind"] in g.CONTRACT_KIND


@pytest.mark.parametrize("sample,kind,outcome,healthy,scored", [
    ({"clean": True, "flag": "X_GREEN"}, "CLEAN_TRUE", "CLEAN_GREEN", True, False),
    ({"clean": False}, "CLEAN_FIELD_OTHER", "ERROR", False, False),
    ({"clean": None}, "CLEAN_FIELD_OTHER", "SCORED", None, False),
    ({"flag": "ACR_PROBE_SCORED", "n": 15, "passed": 15, "consumed": False},
     "SCORED_FLAG_PASS", "SCORED", True, True),
    ({"flag": "ACR_PROBE_SCORED", "n": 15, "passed": 14},
     "SCORED_FLAG_FAIL", "ERROR", False, True),
    ({"all_passed": True}, "ALL_PASSED_TRUE", "SCORED", True, True),
    ({"all_pass": False}, "ALL_PASSED_FALSE", "ERROR", False, True),
    ({"passed": 26, "total": 26, "failed": []}, "PASSED_TOTAL_PASS", "SCORED", True, True),
    ({"passed": 3, "total": 3, "failed": 1}, "PASSED_TOTAL_FAIL", "ERROR", False, True),
    ({"passed": 25, "total": 26, "failed": ["x"]}, "PASSED_TOTAL_FAIL", "ERROR", False, True),
    ({"ok": True}, "BOOL_HEALTH_TRUE", "SCORED", True, True),
    ({"all_ok": False}, "BOOL_HEALTH_FALSE", "ERROR", False, True),
    ({"flag": "X", "consumed": False, "enters_verdict": False},
     "NO_HEALTH_FIELD", "NO_CLEAN_FIELD", None, False),
    (None, "NON_DICT_RETURN", "NO_CLEAN_FIELD", None, False),
])
def test_classify_contract_exact(sample, kind, outcome, healthy, scored):
    assert g.classify_selfcheck_contract(sample) == {
        "contract_kind": kind, "replay_outcome": outcome,
        "contract_healthy": healthy, "scored_contract_present": scored,
    }


def test_classify_does_not_bare_scan_bools():
    # consumed=False / enters_verdict=False / is_gate_verdict=False 是纪律值，不得当健康失败
    c = g.classify_selfcheck_contract({
        "flag": "ACR_PROBE_SCORED", "n": 15, "passed": 15,
        "consumed": False, "is_gate_verdict": False, "enters_verdict": False,
        "verdict_unchanged": True, "ambient_still_zero": True, "never_self_declare_L5": True,
    })
    assert c["replay_outcome"] == "SCORED" and c["contract_healthy"] is True


# ── G2 双向口径错配反例 ───────────────────────────────────────────────
@pytest.mark.parametrize("changes,code", [
    ({"replay_outcome": "SCORED", "clean_claimed": True}, g.SCG.G2_CONFLATE),
    ({"replay_outcome": "NO_CLEAN_FIELD", "scored_contract_present": True}, g.SCG.G2_CONFLATE),
    ({"scored_contract_present": 1}, g._INV),
])
def test_g2_bidirectional_mismatch_negatives(changes, code):
    assert g.check_g2({**g._pos_g2(), **changes})["code"] == code


def test_g2_legal_outcomes_with_scored_contract_flag():
    for oc in ("CLEAN_GREEN", "SCORED", "NO_CLEAN_FIELD", "TIMEOUT", "ERROR"):
        assert g.check_g2({**g._pos_g2(), "replay_outcome": oc,
                           "scored_contract_present": False})["code"] == "OK"


def test_selfcheck_covers_both_mismatch_directions():
    sc = g.selfcheck()
    assert sc["flag"] == "SCG_SELFCHECK_GREEN" and sc["clean"] is True
    assert sc["shots"] >= 50
    assert sc["detail"]["g2_conflate"] is True
    assert sc["detail"]["g2_scored_as_no_contract"] is True
    assert sc["detail"]["contract_scored_flag_pass"] is True
    assert sc["detail"]["contract_total_failed_list_empty"] is True


# ── 现场 11 模块与全仓评分型契约判读 ──────────────────────────────────
def test_eleven_modules_live_sweep_classified_scored_only():
    # 用 roster_plan 把 11 个模块提到真跑名额内；forced 白名单仍最前占 1 名额
    roster = list(ELEVEN) + ["adversarial_admission_gate"]
    sw = g.live_sweep(max_replay=12, timeout_sec=5.0, roster_plan=roster)
    assert sw["side_effect"] == "ZERO"
    run = {p["module"]: p for p in sw["portraits"] if p["real_run"]}
    for m in ELEVEN:
        p = run[m]
        assert p["replay_outcome"] == "SCORED"
        assert p["grade"] == "SCORED_ONLY"
        assert p["contract_kind"] == "SCORED_FLAG_PASS"
        assert p["contract_healthy"] is True
        assert p["scored_contract_present"] is True
    # 唯一 AWAKE 只能来自 forced 白名单（clean=True）；绝不把这 11 个升格为 CLEAN_GREEN
    awake = [p["module"] for p in sw["portraits"] if p["grade"] == "AWAKE"]
    assert awake == sorted(g.FORCED_REPLAY_WHITELIST)
    assert sw["n_scored_contract_recognized"] >= 11


def test_full_candidate_corpus_no_scored_mislabeled_no_contract():
    """一手全仓候选判读：无评分型契约被误标 NO_CLEAN_FIELD、无失败被掩盖成 AWAKE。"""
    class _TO(Exception):
        pass

    old = signal.signal(signal.SIGALRM, lambda s, f: (_ for _ in ()).throw(_TO()))
    counts = {"SCORED": 0, "CLEAN_GREEN": 0, "NO_CLEAN_FIELD": 0, "ERROR": 0}
    try:
        for fp in sorted(glob.glob(str(ROOT / "svagent" / "*.py"))):
            base = os.path.basename(fp)[:-3]
            try:
                tree = ast.parse(open(fp, encoding="utf-8").read())
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue
            fns = {n.name for n in ast.walk(tree)
                   if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
            if not ("selfcheck" in fns or "_selfcheck" in fns) or "live_regression" in fns:
                continue
            try:
                signal.alarm(3)
                fn = getattr(importlib.import_module("svagent." + base), "selfcheck", None)
                v = fn() if callable(fn) else None
                signal.alarm(0)
            except Exception:
                signal.alarm(0)
                continue
            c = g.classify_selfcheck_contract(v)
            assert c["contract_kind"] in g.CONTRACT_KIND
            assert c["replay_outcome"] in g.REPLAY_OUTCOME
            if c["scored_contract_present"]:
                assert c["replay_outcome"] != "NO_CLEAN_FIELD"
            if c["replay_outcome"] == "CLEAN_GREEN":
                assert c["contract_kind"] == "CLEAN_TRUE"
            counts[c["replay_outcome"]] += 1
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)
    assert counts["SCORED"] >= 308
    assert counts["CLEAN_GREEN"] >= 25
    assert counts["ERROR"] == 0


def test_live_shots_guard_both_directions():
    lv = g.live()
    assert lv["flag"] == "SCG_LIVE_GREEN" and lv["clean"] is True
    assert lv["detail"]["live_no_scored_mislabeled_no_contract"] is True
    assert lv["detail"]["live_no_conflate_scored_as_awake"] is True


def test_cli_json_reports_recognized_scored_contracts():
    r = subprocess.run(
        [sys.executable, str(ROOT / "tools/nightly_consolidation.py"), "--json", "--max", "12"],
        capture_output=True, text=True, cwd=str(ROOT), timeout=90,
    )
    assert r.returncode == 0, (r.returncode, r.stderr[:300])
    d = json.loads(r.stdout)
    sw = d["sweep"]
    assert sw["side_effect"] == "ZERO" and sw["verdict"] == "GAP_INCONCLUSIVE"
    assert sw["n_scored_contract_recognized"] >= 10
    assert not any(p.get("scored_contract_present") is True
                   and p["replay_outcome"] == "NO_CLEAN_FIELD" for p in sw["portraits"])


# ── 边界守恒 ──────────────────────────────────────────────────────────
def test_frozen_and_six_fields_unchanged():
    assert g.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        assert _sha(ROOT / rel).startswith(prefix), rel
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")


def test_no_network_no_spawn_and_no_lazy_registration():
    tree = ast.parse((ROOT / "svagent/sleep_consolidation_gate.py").read_text(encoding="utf-8"))
    banned = {"urllib", "requests", "socket", "subprocess", "multiprocessing", "Popen"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                assert n.name.split(".")[0] not in banned
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned
    import svagent as S
    assert not any("sleep_consolidation" in str(v).lower() for v in S._LAZY.values())
