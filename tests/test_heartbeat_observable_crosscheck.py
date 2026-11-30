"""L2 心跳可观测性交叉对账探针测试（§4S167+，prereg SHA 0aeb0b02… 编译产物）。"""
import pytest

from svagent.heartbeat_observable_crosscheck import (
    check_heartbeat_observable_crosscheck, live_regression,
)
import svagent


RUNS = [
    {"id": 100, "event": "schedule", "conclusion": "success", "created_at": "2026-11-29T00:00:00Z"},
    {"id": 101, "event": "schedule", "conclusion": "success", "created_at": "2026-11-29T01:00:00Z"},
]
BEATS = [
    {"at": "x", "woken_by": "github_actions:run=100:utc=x"},
    {"at": "y", "woken_by": "github_actions:run=101:utc=y"},
]


def test_live_regression_matches_locked_expectation():
    r = live_regression()
    assert r["flag"] == "L2_HEARTBEAT_OBSERVABLE"
    assert r["paired_ok"] == 9
    assert r["runner_fault"] == 0
    assert r["run_no_heartbeat"] == 3
    assert r["orphan"] == 0
    assert r["runner_fault_hypothesis"] == "EXCLUDED"
    assert r["schedule_gap_cause"] == "UNDETERMINED_BY_THIS_CROSSCHECK"


def test_live_regression_boundary_fields():
    r = live_regression()
    assert r["verdict_unchanged"] is True and r["ambient_still_zero"] is True
    assert r["consumed"] is False and r["is_gate_verdict"] is False


def test_failed_run_is_runner_fault_not_schedule_skip():
    runs = [{"id": 100, "conclusion": "failure", "created_at": "2026-11-29T00:00:00Z"}]
    beats = [{"at": "x", "woken_by": "github_actions:run=100:utc=x"}]
    v = check_heartbeat_observable_crosscheck(runs, beats)
    assert v.counts["RUNNER_FAULT"] == 1
    assert v.runner_fault_hypothesis == "CONFIRMED"
    # 故障run的心跳被吸收，不误判为孤儿
    assert v.counts["ORPHAN_HEARTBEAT"] == 0
    assert v.counts["ABSORBED_BY_FAULT"] == 1


def test_orphan_heartbeat_flagged():
    v = check_heartbeat_observable_crosscheck(RUNS, BEATS + [
        {"at": "z", "woken_by": "github_actions:run=999:utc=z"}])
    assert v.counts["ORPHAN_HEARTBEAT"] == 1
    # 守恒被孤儿心跳打破 → 仍守恒(孤儿也是心跳侧一类)，flag 仍可观测
    assert v.flag == "L2_HEARTBEAT_OBSERVABLE"


def test_anchor_missing_degrades():
    v = check_heartbeat_observable_crosscheck(RUNS, BEATS + [
        {"at": "z", "woken_by": "manual:no-run-anchor"}])
    assert v.counts["ANCHOR_MISSING"] == 1
    # 锚提取率仍>0，守恒成立 → 可观测但记录了缺失
    assert v.flag == "L2_HEARTBEAT_OBSERVABLE"


def test_all_anchors_missing_is_incomplete():
    v = check_heartbeat_observable_crosscheck(RUNS, [
        {"at": "x", "woken_by": "manual:no-anchor"},
        {"at": "y", "woken_by": "manual:no-anchor"},
    ])
    assert v.flag == "L2_INCOMPLETE"


def test_empty_signals_incomplete():
    v = check_heartbeat_observable_crosscheck([], [])
    assert v.flag == "L2_INCOMPLETE"
    assert v.counts["PAIRED_OK"] == 0


def test_run_no_heartbeat_is_gap_not_fault():
    v = check_heartbeat_observable_crosscheck(RUNS, BEATS[:1])
    assert v.counts["RUN_NO_HEARTBEAT"] == 1
    assert v.counts["RUNNER_FAULT"] == 0
    assert v.runner_fault_hypothesis == "EXCLUDED"


def test_count_conservation():
    v = check_heartbeat_observable_crosscheck(RUNS, BEATS)
    hb = (v.counts["PAIRED_OK"] + v.counts["ORPHAN_HEARTBEAT"]
          + v.counts["ANCHOR_MISSING"] + v.counts["ABSORBED_BY_FAULT"])
    assert hb == 2  # 每条心跳恰好落一类


def test_lazy_import():
    assert callable(svagent.check_heartbeat_observable_crosscheck)
    assert callable(svagent.heartbeat_observable_crosscheck_live_regression)


# ============================================================
# L3 三源台账分类测试（prereg 09d02835…）
# ============================================================
from svagent.heartbeat_observable_crosscheck import classify_ledger_loss

# 真实固化数据的三源分类预期（预注册锁存）
_CMT_MSGS = [
    "Base beat §4ba run 45943557778: external woken_by",
    "Base beat §4ba run 46095065825: external woken_by",
] + ["Base beat §4ba run %s: x" % i for i in
     ["45974067856", "46051863629", "46132952191", "46174214866",
      "46205687908", "46242704582", "46289993552"]]
_LOG = [{"woken_by": "github_actions:run=%s:utc=x" % i} for i in
        ["45520646785", "45759372757", "45974067856", "46051863629",
         "46132952191", "46174214866", "46205687908", "46242704582", "46289993552"]]
_PLAT = [{"id": i} for i in
         ["45520294972", "45520646785", "45759372757", "45943557778", "45974067856",
          "46051863629", "46095065825", "46132952191", "46174214866",
          "46205687908", "46242704582", "46289993552"]]


def test_l3_live_classification_matches_locked_expectation():
    v = classify_ledger_loss(_CMT_MSGS, _LOG, _PLAT)
    assert v.flag == "L3_LEDGER_CLASSIFIED"
    assert v.counts["BOTH"] == 7
    assert v.counts["LOG_LOST"] == 2
    assert v.counts["LOG_ONLY"] == 2
    assert v.counts["FIRST_RUN"] == 1
    assert set(v.log_lost_ids) == {"45943557778", "46095065825"}
    assert set(v.log_only_ids) == {"45520646785", "45759372757"}
    assert set(v.first_run_ids) == {"45520294972"}


def test_l3_log_lost_not_misjudged_as_runner_fault():
    # LOG_LOST 是台账写后丢失,不是 runner 故障;分类函数不含 fault 判定
    v = classify_ledger_loss(_CMT_MSGS, _LOG, _PLAT)
    assert "RUNNER_FAULT" not in v.counts
    assert v.counts["LOG_LOST"] == 2


def test_l3_first_run_classified():
    v = classify_ledger_loss(["Base beat run 100: x"],
                             [{"woken_by": "run=100"}],
                             [{"id": "100"}, {"id": "200"}])
    assert v.counts["FIRST_RUN"] == 1
    assert v.first_run_ids == ("200",)


def test_l3_empty_platform_incomplete():
    v = classify_ledger_loss([], [], [])
    assert v.flag == "L3_INCOMPLETE"


def test_l3_boundary_fields():
    v = classify_ledger_loss(_CMT_MSGS, _LOG, _PLAT)
    assert v.verdict_unchanged is True and v.ambient_still_zero is True
    assert v.consumed is False and v.is_gate_verdict is False


def test_l3_lazy_import():
    assert callable(svagent.classify_ledger_loss)


# ============================================================
# 同步覆盖守卫测试（prereg 5622d2a9…）
# ============================================================
from svagent.heartbeat_observable_crosscheck import (
    check_sync_ledger_overwrite_guard, sync_overwrite_guard_live_regression,
)


def _ledger(*run_ids):
    return "\n".join('{"woken_by": "github_actions:run=%s:utc=x"}' % r for r in run_ids)


def test_guard_live_would_lose_5():
    # 取证固化样本:本地4行覆盖远端9行 → 丢5行,命中预注册锁存
    d = sync_overwrite_guard_live_regression()
    assert d["flag"] == "SYNC_OVERWRITE_WOULD_LOSE"
    assert d["counts"]["WOULD_LOSE"] == 5
    assert d["counts"]["COMMON"] == 4
    assert d["would_lose_ids"] == ["46132952191", "46174214866", "46205687908",
                                    "46242704582", "46289993552"]
    assert d["local_only_ids"] == []


def test_guard_equal_safe():
    # 本地=远端 → 覆盖安全
    v = check_sync_ledger_overwrite_guard(_ledger("1", "2"), _ledger("1", "2"))
    assert v.flag == "SYNC_OVERWRITE_GUARD_OK"
    assert v.counts["WOULD_LOSE"] == 0


def test_guard_local_superset_safe():
    # 本地是远端超集 → 不丢远端行
    v = check_sync_ledger_overwrite_guard(_ledger("1", "2", "3"), _ledger("1", "2"))
    assert v.flag == "SYNC_OVERWRITE_GUARD_OK"
    assert v.counts["WOULD_LOSE"] == 0
    assert v.local_only_ids == ("3",)


def test_guard_empty_remote_incomplete():
    v = check_sync_ledger_overwrite_guard(_ledger("1"), "")
    assert v.flag == "SYNC_GUARD_INCOMPLETE"


def test_guard_empty_local_loses_all():
    v = check_sync_ledger_overwrite_guard("", _ledger("1", "2", "3"))
    assert v.flag == "SYNC_OVERWRITE_WOULD_LOSE"
    assert v.counts["WOULD_LOSE"] == 3


def test_guard_conservation():
    v = check_sync_ledger_overwrite_guard(_ledger("1", "2", "4"), _ledger("2", "3", "4"))
    # common={2,4}, would_lose={3}, local_only={1}
    assert v.common_ids == ("2", "4")
    assert v.would_lose_ids == ("3",)
    assert v.local_only_ids == ("1",)


def test_guard_boundary_fields():
    v = check_sync_ledger_overwrite_guard(_ledger("1"), _ledger("1", "2"))
    assert v.verdict_unchanged is True and v.ambient_still_zero is True
    assert v.consumed is False and v.is_gate_verdict is False


def test_guard_lazy_import():
    assert callable(svagent.check_sync_ledger_overwrite_guard)
    assert callable(svagent.sync_overwrite_guard_live_regression)


# ============================================================
# 同步计划守卫测试（prereg 21c76c14…）
# ============================================================
from svagent.heartbeat_observable_crosscheck import (
    check_sync_plan_guard, sync_plan_guard_live_regression,
    _REMOTE_LEDGERS_SAMPLE,
)


def test_plan_guard_live_A_real_push_safe():
    # 真实7文件待推零台账→SAFE,would_lose天然为空
    d = sync_plan_guard_live_regression()
    a = d["case_A"]
    assert a["flag"] == "SYNC_PLAN_SAFE"
    assert a["counts"]["LEDGERS_IN_PUSH"] == 0
    assert a["counts"]["WOULD_LOSE_TOTAL"] == 0
    assert a["counts"]["PUSH_TOTAL"] == 7


def test_plan_guard_live_B_negative_would_lose():
    # 负例:旧4行台账塞进待推 vs 远端9行→would_lose=5
    d = sync_plan_guard_live_regression()
    b = d["case_B"]
    assert b["flag"] == "SYNC_PLAN_WOULD_LOSE"
    assert b["counts"]["WOULD_LOSE_TOTAL"] == 5
    wl = b["would_lose_by_path"]["life_kernel/data/base_beat_log.jsonl"]
    assert wl == ["46132952191", "46174214866", "46205687908", "46242704582", "46289993552"]


def test_plan_guard_ledger_equal_remote_safe():
    entries = [{"path": "life_kernel/data/base_beat_log.jsonl", "content": _ledger("1", "2")}]
    v = check_sync_plan_guard(entries, {"life_kernel/data/base_beat_log.jsonl": _ledger("1", "2")})
    assert v.flag == "SYNC_PLAN_SAFE"
    assert v.counts["WOULD_LOSE_TOTAL"] == 0
    assert v.counts["LEDGERS_CHECKED"] == 1


def test_plan_guard_local_superset_safe():
    # 待推台账是远端超集→不丢远端行,local_only不拦
    entries = [{"path": "life_kernel/data/base_beat_log.jsonl", "content": _ledger("1", "2", "3")}]
    v = check_sync_plan_guard(entries, {"life_kernel/data/base_beat_log.jsonl": _ledger("1", "2")})
    assert v.flag == "SYNC_PLAN_SAFE"
    assert v.local_only_by_path["life_kernel/data/base_beat_log.jsonl"] == ("3",)


def test_plan_guard_push_empty_incomplete():
    v = check_sync_plan_guard([], _REMOTE_LEDGERS_SAMPLE)
    assert v.flag == "SYNC_PLAN_INCOMPLETE"


def test_plan_guard_remote_empty_incomplete():
    v = check_sync_plan_guard([{"path": "x.py", "content": "x"}], {})
    assert v.flag == "SYNC_PLAN_INCOMPLETE"


def test_plan_guard_remote_missing_count():
    entries = [
        {"path": "life_kernel/data/base_beat_log.jsonl", "content": _ledger("1")},
        {"path": "life_kernel/data/unknown_log.jsonl", "content": _ledger("9")},
    ]
    v = check_sync_plan_guard(entries, {"life_kernel/data/base_beat_log.jsonl": _ledger("1")})
    assert v.counts["REMOTE_MISSING"] == 1
    assert v.counts["LEDGERS_CHECKED"] == 1
    # 守恒 LEDGERS_IN_PUSH = checked + missing
    assert v.counts["LEDGERS_IN_PUSH"] == v.counts["LEDGERS_CHECKED"] + v.counts["REMOTE_MISSING"]


def test_plan_guard_non_ledger_ignored():
    # 非 data/*.jsonl 路径不视为台账
    entries = [{"path": "knowledge_base_store.json", "content": _ledger("1")}]
    v = check_sync_plan_guard(entries, _REMOTE_LEDGERS_SAMPLE)
    assert v.counts["LEDGERS_IN_PUSH"] == 0
    assert v.flag == "SYNC_PLAN_SAFE"


def test_plan_guard_boundary_fields():
    v = check_sync_plan_guard([{"path": "x.py", "content": "x"}], _REMOTE_LEDGERS_SAMPLE)
    assert v.verdict_unchanged is True and v.ambient_still_zero is True
    assert v.consumed is False and v.is_gate_verdict is False


def test_plan_guard_lazy_import():
    assert callable(svagent.check_sync_plan_guard)
    assert callable(svagent.sync_plan_guard_live_regression)
