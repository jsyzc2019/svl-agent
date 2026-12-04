"""生产级审计 P0-1/2/3/4 整改回归测试（2026-12-04）。

逐项锁定审计 C-01~C-04 的反例，确保真修复且不回归。
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parent.parent


# ---------------- P0-3 持久化原子 ----------------
def test_p03_atomic_save_preserves_old_state_on_crash():
    from svagent.autopoiesis import Environment
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "env.json"
        original = '{"version":1,"predicates":[],"regression":[],"meta":{},"metrics":[]}'
        p.write_text(original, encoding="utf-8")
        with patch("svagent.atomic_io.os.replace", side_effect=OSError("crash before replace")):
            with pytest.raises(OSError):
                Environment().save(p)
        assert p.read_text(encoding="utf-8") == original
        assert Environment.load(p).version == 1


def test_p03_atomic_save_new_state_complete():
    from svagent.autopoiesis import Environment
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "env.json"
        env = Environment(); env.version = 7; env.save(p)
        assert Environment.load(p).version == 7


def test_p03_jsonl_append_no_partial_line():
    from svagent.atomic_io import append_jsonl_record
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "log.jsonl"
        append_jsonl_record(p, {"k": 1})
        with patch("svagent.atomic_io.os.fsync", side_effect=OSError("crash")):
            with pytest.raises(OSError):
                append_jsonl_record(p, {"k": 2})
        lines = p.read_text(encoding="utf-8").splitlines()
        assert len(lines) == 2
        assert all(json.loads(x) for x in lines)


def test_p03_kernel_atomic_write_helper_exists():
    import sys
    sys.path.insert(0, str(ROOT / "life_kernel"))
    import kernel as K
    assert hasattr(K, "_atomic_write") and hasattr(K, "_atomic_write_json")


# ---------------- P0-2 三锁完整对拍 ----------------
def test_p02_three_locks_green_on_real_constitution():
    import sys
    sys.path.insert(0, str(ROOT / "life_kernel"))
    import kernel as K
    r = K.verify_three_locks()
    assert r["ok"] is True and r["broken"] == (), r


def test_p02_tampered_body_halts():
    """篡改宪法正文、保留锁文件 → 三锁必须失败（旧版只验前缀会误放行）。"""
    import sys
    import shutil
    sys.path.insert(0, str(ROOT / "life_kernel"))
    import kernel as K
    with tempfile.TemporaryDirectory() as td:
        snap = os.path.join(td, "life_kernel")
        shutil.copytree(ROOT / "life_kernel", snap)
        cf = os.path.join(snap, "constitution.json")
        d = json.loads(Path(cf).read_text(encoding="utf-8"))
        d["immutable"] = False
        Path(cf).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        with patch.object(K, "HERE", snap):
            r = K.verify_three_locks()
        assert r["ok"] is False and "body" in r["broken"], r


def test_p02_takeover_halts_on_broken_locks():
    import sys
    sys.path.insert(0, str(ROOT / "life_kernel"))
    import kernel as K
    out = K.execute_takeover(woken_by="TEST", three_lock_check=lambda: {
        "ok": False, "broken": ("body",), "detail": {}})
    assert out.get("halted") is True and out.get("executed") is False, out


# ---------------- P0-1 真值隔离与引用接地 ----------------
def test_p01_assistant_source_rejected_even_in_user_role():
    from svagent.core import GroundTruth, Message, Claim
    gt = GroundTruth()
    gt.add_message(Message(id="m", role="user", source="assistant", content="我有肺病"))
    diag = gt.ingest_claim(Claim(id="c", text="肺病", anchor="肺病",
                                 source_message_id="m", stage="s"))
    assert diag is not None and diag.code == "GT.SOURCE_UNTRUSTED"


def test_p01_genuine_user_source_accepted():
    from svagent.core import GroundTruth, Message, Claim
    gt = GroundTruth()
    gt.add_message(Message(id="m", role="user", source="user", content="我有肺病"))
    assert gt.ingest_claim(Claim(id="c", text="肺病", anchor="肺病",
                                 source_message_id="m", stage="s")) is None


def test_p01_cross_claim_detail_leak_blocked():
    from svagent.core import GroundTruth, Message, Claim, Sentence, Draft
    from svagent.verifiers import concrete_grounded
    gt = GroundTruth()
    gt.add_message(Message(id="m1", role="user", source="user", content="我爱做饭"))
    gt.add_message(Message(id="m2", role="user", source="user", content="我有肺病"))
    gt.ingest_claim(Claim(id="cook", text="爱做饭", anchor="做饭",
                          source_message_id="m1", stage="s"))
    gt.ingest_claim(Claim(id="lung", text="肺病", anchor="肺病",
                          source_message_id="m2", stage="s"))
    draft = Draft(chapters={"s": [Sentence(text="我妈妈有肺病", claim_ids=("cook",))]})
    diags = concrete_grounded(draft, gt)
    assert any(d.code == "EVIDENCE.DETAIL_LEAK" for d in diags), diags


# ---------------- P0-4 自进化证据链 ----------------
def test_p04_retention_drops_on_rollback_to_zero():
    from svagent.autopoiesis import Environment, CycleMetric, PredicateSpec
    e = Environment()
    p = PredicateSpec(name="p1", kind="token", params={"tokens": ["x"]}, strategy="s")
    e.metrics = [
        CycleMetric(cycle=1, version=1, predicates=1, acceptance=1, attack_success=0,
                    human_flags=0, rollback=False, capability_ids=(p.key(),)),
        CycleMetric(cycle=2, version=2, predicates=0, acceptance=1, attack_success=0,
                    human_flags=0, rollback=True, capability_ids=()),
    ]
    r = e.retention_report()
    assert r["predicate_retention"] == 0.0
    assert r["retention_basis"] == "capability_set_identity"


def test_p04_fingerprint_covers_params_and_is_seed_stable():
    import subprocess
    from svagent.autopoiesis import Environment, PredicateSpec
    e = Environment()
    p = PredicateSpec(name="p", kind="token", params={"tokens": ["a"]}, strategy="s")
    e.predicates = [p]
    f0 = e._state_fingerprint()
    e.predicates = [PredicateSpec(name="p", kind="token",
                                  params={"tokens": ["CHANGED"]}, strategy="s")]
    assert e._state_fingerprint() != f0
    code = ("from svagent.autopoiesis import Environment,PredicateSpec;"
            "e=Environment();e.predicates=[PredicateSpec(name='p',kind='token',"
            "params={'tokens':list('abcdef')},strategy='s')];print(e._state_fingerprint())")
    fps = {subprocess.check_output(
        [__import__("sys").executable, "-c", code],
        env=dict(os.environ, PYTHONHASHSEED=s, PYTHONDONTWRITEBYTECODE="1"),
        text=True, cwd=ROOT).strip() for s in ("0", "1", "42", "random")}
    assert len(fps) == 1, fps


def test_p04_ret_fingerprint_seed_stable_and_hashchain_checks_after():
    import subprocess
    from svagent.retention_quantification_probe import check_state_hashchain
    code = ("from svagent.retention_quantification_probe import fingerprint;"
            "print(fingerprint({'s':set('abcdefghijklmnop')}))")
    fps = {subprocess.check_output(
        [__import__("sys").executable, "-c", code],
        env=dict(os.environ, PYTHONHASHSEED=s, PYTHONDONTWRITEBYTECODE="1"),
        text=True, cwd=ROOT).strip() for s in ("0", "1", "2", "42", "random")}
    assert len(fps) == 1, fps
    fp = fps.pop()
    assert check_state_hashchain("x", before_fp=fp, after_fp=fp, load_fp=fp,
                                 full_state_hashed=True).ret_code == "RET.STATE_HASHCHAIN"
    assert check_state_hashchain("x", before_fp=fp, after_fp="0" * 64, load_fp=fp,
                                 full_state_hashed=True).ret_code == "RET.HASHCHAIN_BROKEN"


def test_p04_frozen_test_not_contaminated_by_training():
    from svagent.self_evolving import run_recursion, FROZEN_DETAIL_BANK, DETAIL_BANK
    assert not (set(FROZEN_DETAIL_BANK) & set(DETAIL_BANK))
    sub = run_recursion(rounds=3, seed=7)
    assert not (set(FROZEN_DETAIL_BANK) & sub.lexicon)


def test_p04_audit_ledger_accepts_unrecorded_without_invalid():
    from svagent.evolution_cost_accounting_probe import audit_ledger
    mixed = [
        {"event_id": "e1", "cost_status": "recorded", "token_in": 100, "token_out": 50,
         "wall_ms": 400, "human_decision": "auto"},
        {"event_id": "e2", "cost_status": "unrecorded", "token_in": None,
         "token_out": None, "wall_ms": None, "human_decision": None},
    ]
    r = audit_ledger("mixed", mixed)
    assert r["flag"] == "ECA_GAP" and "UNRECORDED_COST" in r["gaps"]
    allun = audit_ledger("allun", [{"cost_status": "unrecorded"},
                                   {"cost_status": "unrecorded_legacy"}])
    assert allun["flag"] == "ECA_GAP" and allun["unrecorded_ratio"] == 1.0
    fake = audit_ledger("fake", [{"cost_status": "recorded", "token_in": "100",
                                  "token_out": 50, "wall_ms": 400,
                                  "human_decision": "auto"}])
    assert fake["flag"] == "ECA.INVALID_INPUT"
