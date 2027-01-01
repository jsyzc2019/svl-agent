"""superdurable/dex 一手精研后代码化真缺项的反向用例(2026-12-06)。

一手：github.com/superdurable/dex README(全文355行) + docs.superdurable.io/evaluate-dex/
dex-vs-temporal(官方对比全文)。'developer demo not production ready'、数字全 self-reported,
不采信不映射判定。

严格去重后三个真空缺：
- NRR no_replay_recovery：保存Step结果+Attribute+decision从下一步继续/不重放代码/
  无continueAsNew/无sticky缓存/每步幂等；
- DTP durable_task_persistence：无worker时任务持久化/timer不占worker/start ID去重/
  每工作单元幂等带幂等键/单run ID并发上限；
- TTR time_travel_rerun：同一Run ID回退早期点开新attempt/迟到结果丢弃/回退点可追溯。

已覆盖不重建：session_continuity(always-on inbox event 重拾/会话续跑)、
brain_hands_decoupling.no_replay_interface(harness无状态接口)、
idempotency_unlock_view(nonce拒绝重放)、overview_delivery_integrity(cursor精确重放幂等)、
aei_verification(验证replay)、memory_provenance_honesty(记忆版本可逆)、
online_repair_honesty(不能重跑失败步骤)。均拦截面不同,文档写清。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出(反向用例,非同义反复)；
3. 字面串/整数伪装 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent as S
import svagent.no_replay_recovery as NRR
import svagent.durable_task_persistence as DTP
import svagent.time_travel_rerun as TTR

MODS = (NRR, DTP, TTR)
BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in MODS:
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- NRR 反向注入 ----------
def test_nrr_result_not_saved_detected():
    assert NRR.check_saved_step_result("t", step_result_saved=False)["nrr_code"] == "NRR.RESULT_NOT_SAVED"
    assert NRR.check_saved_step_result("t", attribute_writes_saved=False)["nrr_code"] == "NRR.RESULT_NOT_SAVED"
    assert NRR.check_saved_step_result("t", mode="replay", step_result_saved=False,
                                       attribute_writes_saved=False)["nrr_code"] == "NRR.RECOVERY_OK"


def test_nrr_replayed_from_top_detected():
    assert NRR.check_continue_from_next("t", replayed_from_top=True)["nrr_code"] == "NRR.REPLAYED_FROM_TOP"
    assert NRR.check_continue_from_next("t", continue_from_next_step=False)["nrr_code"] == "NRR.REPLAYED_FROM_TOP"


def test_nrr_continue_as_new_detected():
    assert NRR.check_no_continue_as_new("t", continue_as_new_needed=True)["nrr_code"] == "NRR.CONTINUE_AS_NEW"
    assert NRR.check_no_continue_as_new("t", history_unbounded=False)["nrr_code"] == "NRR.CONTINUE_AS_NEW"


def test_nrr_sticky_detected():
    assert NRR.check_no_sticky_cache("t", sticky_cache_required=True)["nrr_code"] == "NRR.STICKY_REQUIRED"
    assert NRR.check_no_sticky_cache("t", worker_stateless=False)["nrr_code"] == "NRR.STICKY_REQUIRED"


def test_nrr_step_not_idempotent_detected():
    assert NRR.check_step_idempotent("t", step_idempotent=False)["nrr_code"] == "NRR.STEP_NOT_IDEMPOTENT"
    assert NRR.check_step_idempotent("t", step_idempotent=False,
                                     in_progress_may_retry=False)["nrr_code"] == "NRR.RECOVERY_OK"


def test_nrr_enum_bool_guard():
    assert NRR.check_saved_step_result("t", mode="maybe")["nrr_code"] == "NRR.INVALID_INPUT"
    assert NRR.check_step_idempotent("t", step_idempotent="yes")["nrr_code"] == "NRR.INVALID_INPUT"


def test_nrr_audit_clean():
    assert NRR.audit("t")["ok"] is True
    assert NRR.audit("t", replayed_from_top=True)["ok"] is False
    assert NRR.audit("t", continue_as_new_needed=True)["ok"] is False
    assert NRR.audit("t", sticky_cache_required=True)["ok"] is False
    assert NRR.audit("t", step_idempotent=False)["ok"] is False
    assert NRR.audit("t", mode="replay", step_result_saved=False,
                     attribute_writes_saved=False)["ok"] is True


# ---------- DTP 反向注入 ----------
def test_dtp_task_lost_detected():
    assert DTP.check_task_survives_no_worker("t", task_persisted_without_worker=False)["dtp_code"] == "DTP.TASK_LOST_NO_WORKER"
    assert DTP.check_task_survives_no_worker("t", mode="ephemeral",
                                             task_persisted_without_worker=False)["dtp_code"] == "DTP.PERSISTENCE_OK"


def test_dtp_timer_holds_detected():
    assert DTP.check_durable_timer("t", timer_holds_worker=True)["dtp_code"] == "DTP.TIMER_HOLDS_WORKER"
    assert DTP.check_durable_timer("t", timer_durable=False)["dtp_code"] == "DTP.TIMER_HOLDS_WORKER"


def test_dtp_start_not_dedup_detected():
    assert DTP.check_start_dedup("t", start_request_id_dedup=False)["dtp_code"] == "DTP.START_NOT_DEDUP"
    assert DTP.check_start_dedup("t", retried_start_creates_duplicate=True)["dtp_code"] == "DTP.START_NOT_DEDUP"


def test_dtp_unit_not_idempotent_detected():
    assert DTP.check_unit_idempotent("t", unit_idempotent=False)["dtp_code"] == "DTP.UNIT_NOT_IDEMPOTENT"
    assert DTP.check_unit_idempotent("t", idempotency_key_passed=False)["dtp_code"] == "DTP.UNIT_NOT_IDEMPOTENT"
    assert DTP.check_unit_idempotent("t", may_run_more_than_once=False, unit_idempotent=False,
                                     idempotency_key_passed=False)["dtp_code"] == "DTP.PERSISTENCE_OK"


def test_dtp_multi_open_detected():
    assert DTP.check_single_open_run("t", at_most_one_open=False)["dtp_code"] == "DTP.MULTI_OPEN_SAME_ID"


def test_dtp_enum_bool_guard():
    assert DTP.check_task_survives_no_worker("t", mode="maybe")["dtp_code"] == "DTP.INVALID_INPUT"
    assert DTP.check_durable_timer("t", timer_durable="yes")["dtp_code"] == "DTP.INVALID_INPUT"
    assert DTP.check_single_open_run("t", business_id=123)["dtp_code"] == "DTP.INVALID_INPUT"


def test_dtp_audit_clean():
    assert DTP.audit("t")["ok"] is True
    assert DTP.audit("t", task_persisted_without_worker=False)["ok"] is False
    assert DTP.audit("t", timer_holds_worker=True)["ok"] is False
    assert DTP.audit("t", retried_start_creates_duplicate=True)["ok"] is False
    assert DTP.audit("t", unit_idempotent=False)["ok"] is False
    assert DTP.audit("t", at_most_one_open=False)["ok"] is False
    assert DTP.audit("t", mode="ephemeral", task_persisted_without_worker=False)["ok"] is True


# ---------- TTR 反向注入 ----------
def test_ttr_run_id_changed_detected():
    assert TTR.check_same_run_id("t", run_id_unchanged=False)["ttr_code"] == "TTR.RUN_ID_CHANGED"
    assert TTR.check_same_run_id("t", new_run_created=True)["ttr_code"] == "TTR.RUN_ID_CHANGED"
    assert TTR.check_same_run_id("t", mode="reset", run_id_unchanged=False,
                                 new_run_created=True)["ttr_code"] == "TTR.RERUN_OK"


def test_ttr_terminate_rebuild_detected():
    assert TTR.check_new_attempt("t", earlier_point_selected=False)["ttr_code"] == "TTR.TERMINATE_REBUILD"
    assert TTR.check_new_attempt("t", new_attempt_opened=False)["ttr_code"] == "TTR.TERMINATE_REBUILD"


def test_ttr_late_result_detected():
    assert TTR.check_late_result_discarded("t", late_result_discarded=False)["ttr_code"] == "TTR.LATE_RESULT_POLLUTION"
    assert TTR.check_late_result_discarded("t", late_result_discarded=False,
                                           canceled_attempt_returns_later=False)["ttr_code"] == "TTR.RERUN_OK"


def test_ttr_point_untraceable_detected():
    assert TTR.check_point_traceable("t", return_point_traceable=False)["ttr_code"] == "TTR.POINT_UNTRACEABLE"
    assert TTR.check_point_traceable("t", return_point_id="")["ttr_code"] == "TTR.INVALID_INPUT"


def test_ttr_enum_bool_guard():
    assert TTR.check_same_run_id("t", mode="maybe")["ttr_code"] == "TTR.INVALID_INPUT"
    assert TTR.check_late_result_discarded("t", late_result_discarded="yes")["ttr_code"] == "TTR.INVALID_INPUT"


def test_ttr_audit_clean():
    assert TTR.audit("t")["ok"] is True
    assert TTR.audit("t", run_id_unchanged=False)["ok"] is False
    assert TTR.audit("t", new_attempt_opened=False)["ok"] is False
    assert TTR.audit("t", late_result_discarded=False)["ok"] is False
    assert TTR.audit("t", return_point_traceable=False)["ok"] is False
    assert TTR.audit("t", mode="reset", run_id_unchanged=False, new_run_created=True,
                     earlier_point_selected=False, new_attempt_opened=False)["ok"] is True


# ---------- 边界字段 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_locked(mod):
    s = mod.selfcheck()
    for k, v in BORDER.items():
        assert s[k] is v
    assert "GREEN" not in s["flag"]


@pytest.mark.parametrize("mod", MODS)
def test_check_result_has_boundary(mod):
    r = mod.audit("t")
    for k, v in BORDER.items():
        assert r[k] is v


# ---------- 注册/盲区/锚点/prereg ----------
def test_modules_not_registered():
    for name in ("no_replay_recovery", "durable_task_persistence", "time_travel_rerun"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("no_replay_recovery", "durable_task_persistence", "time_travel_rerun"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_blindspot_and_selfcheck_unchanged():
    import svagent.mechanism_selfcheck as M
    b = M.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    v = M.run_mechanism_selfcheck()
    assert (v.total, v.n_no_contract) == (100, 2)  # §4S855：4 例登记契约，2 例自指豁免保留
    assert tuple(v.boundary_violations) == ()


def test_frozen_anchors_unchanged():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/baselines.json") == "6337f697"
    assert sha8("svagent/evidence_quality_audit.py") == "091defac"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_dex_durable_execution_20261206.json").read_text(encoding="utf-8"))
    absent = d["new_modules_must_be_absent_at_lock"]
    assert isinstance(absent, list) and len(absent) == 3
    assert all(p.startswith("svagent/") and p.endswith(".py") for p in absent)
    b = d["baseline_locked"]
    assert b["lazy_count"] == 279
    assert b["blindspot"] == "98/98/98"
    assert b["selfcheck"] == "100/6/0"
    assert b["collected"] == 6923
    assert b["prereg_integrity_before"] == "96/96/0"
    assert b["first2400_sha256"].startswith("b7a34ffd")


def test_prereg_sha_lock():
    p = ROOT / "prereg_dex_durable_execution_20261206.json"
    want = (ROOT / "prereg_dex_durable_execution_20261206.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
