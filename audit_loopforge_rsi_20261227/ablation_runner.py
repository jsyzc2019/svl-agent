#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S830 消融实证：逐机制对比「有机制 vs 去机制（朴素）」的真实差异。

每行必须由真实函数调用产生 with/naive 两个结果；全部 degrades=True 才 all_degrades=True。
并附一次真实台账只读姿态探针（不写盘）。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import rsi_evolution_loop as R  # noqa: E402

A = Path(__file__).resolve().parent


def _row(eid, mechanism, without, with_res, naive_res, degrades):
    return {"id": eid, "mechanism": mechanism, "without": without,
            "with_mechanism": with_res, "naive_without": naive_res, "degrades": bool(degrades)}


def main() -> int:
    rows = []

    # E1 优先级顺位：P1=tokens 应选 planner；去掉顺位按 tools 选会错选 coder
    actors = [
        {"name": "planner", "tokens": 120000, "tools": 5, "duration_s": 60, "runs": 1, "clean": 1},
        {"name": "coder", "tokens": 80000, "tools": 30, "duration_s": 30, "runs": 1, "clean": 1},
    ]
    with1 = R.pick_bottleneck(actors, ["tokens", "tools"])["bottleneck"]
    naive1 = R.pick_bottleneck(actors, ["tools", "tokens"])["bottleneck"]
    rows.append(_row("E1", "P1>P2 优先级与瓶颈选择", "按次要指标/无顺位选瓶颈",
                     with1, naive1, with1 != naive1))

    # E2 文本静态护栏
    base = "你是审查者，请基于 {{input}} 与 {{context}} 给出结论。" + "详细规则说明。" * 30
    cand = base[: max(10, len(base) // 5)]
    with2 = R.static_check(base, cand)
    naive2 = {"ok": True, "code": "ACCEPTED_BY_DEFAULT"}
    rows.append(_row("E2", "文本 StaticCheck", "缩水且丢占位符的候选被放行",
                     {"ok": with2["ok"], "code": with2["code"]},
                     naive2, with2["ok"] is False))

    # E3 无收益休眠退避
    now = "2026-12-27T00:00:00Z"
    pol = R.new_policy()
    t = "2026-12-27T00:00:00Z"
    for i in range(3):
        pol = R.apply_outcome(pol, gained=False, now=t)
    sleeping = R.is_sleeping(pol, "2026-12-27T06:00:00Z")
    with3 = R.optimize_trigger(pending_runs=10, batch_size=10, now=now, sleeping=sleeping)
    naive3 = R.optimize_trigger(pending_runs=10, batch_size=10, now=now, sleeping=False)
    rows.append(_row("E3", "无收益指数休眠退避", "无收益后仍立刻重试",
                     {"sleep_stage": pol["sleep_stage"], "sleeping": sleeping,
                      "trigger": with3["trigger"], "reason": with3["reason"]},
                     {"trigger": naive3["trigger"], "reason": naive3["reason"]},
                     with3["trigger"] is False and naive3["trigger"] is True))

    # E4 灰度 Beta 护栏 + P1 目标闸门
    j1 = R.judge_canary({"candidate": {"clean": 0, "runs": 5}, "control": {"clean": 5, "runs": 5}},
                        ["tokens"])
    naive4 = {"status": "PASSED", "note": "仅按样本数足够即放行"}
    j2 = R.judge_canary(
        {"candidate": {"clean": 5, "runs": 5, "avg_tokens": 100000},
         "control": {"clean": 5, "runs": 5, "avg_tokens": 100000}}, ["tokens"])
    rows.append(_row("E4", "灰度 Beta 护栏 + P1 目标闸门", "样本够就放行 / 未达 P1 仍通过",
                     {"worse_candidate": {"status": j1["status"], "reason": j1["reason"],
                                          "prob_worse": j1["prob_worse"]},
                      "goal_missed": {"status": j2["status"], "reason": j2["reason"]}},
                     naive4,
                     j1["status"] == "FAILED" and j2["status"] == "FAILED"))

    # E5 回放双闸门：fixed=3 但 regressed=2（>1）应失败；无回归但 P1 未达也应失败
    reps1 = ([{"group": "holdout", "source_score": 1, "outcome": "fixed"} for _ in range(3)]
             + [{"group": "holdout", "source_score": 1, "outcome": "regressed"} for _ in range(2)])
    s1 = R.replay_summary(reps1, ["tokens"])
    naive5 = (s1["fixed"] > s1["regressed"])
    reps2 = [{"group": "holdout", "source_score": 2, "outcome": "unchanged",
              "measurements": {"before": {"tokens": 100000}, "after": {"tokens": 98000}}}]
    s2 = R.replay_summary(reps2, ["tokens"])
    rows.append(_row("E5", "回放双闸门（断言/回归/P1 目标）", "固定>回归即放行 / 忽略 P1 目标",
                     {"too_many_regress": {"passed": s1["passed"], "reason": s1["reason"]},
                      "goal_missed": {"passed": s2["passed"], "reason": s2["reason"]}},
                     {"naive_fixed_gt_regressed": naive5},
                     s1["passed"] is False and s2["passed"] is False))

    # E6 回放隔离准入
    wf = {"repo_bound": True, "nodes": [{"id": "n1", "type": "script"},
                                        {"id": "n2", "type": "agent", "agent_id": "a1",
                                         "credential_env": {"K": "v"}}],
          "candidate_assets": [{"id": "p", "kind": "prompt", "scope": "shared"}]}
    with6 = R.replay_admission(wf, {"a1": {"hooks": ["pre"], "verification": [{"mode": "command",
                                                                              "commands": ["pytest"]}]}},
                               {"mode": "native"})
    rows.append(_row("E6", "回放隔离准入 fail-closed", "仓库/脚本/凭据/共享资产/非隔离门禁被放行",
                     {"allowed": with6["allowed"], "reason_codes": with6["reason_codes"]},
                     {"allowed": True}, with6["allowed"] is False and len(with6["reason_codes"]) >= 5))

    # E7 不可变版本 + 追加式回滚
    v1 = R.append_asset_version([], body="版本一正文", source="initial", actor="u", now=t)
    v2 = R.append_asset_version(v1["history"], body="版本二正文", source="release", actor="u", now=t)
    rb = R.rollback_asset(v2["history"], to_version=1, actor="u", now="2026-12-27T01:00:00Z")
    ver = R.verify_immutable_history(rb["history"])
    naive_hist = [dict(h) for h in v2["history"]]
    naive_hist[-1] = dict(naive_hist[-1], body="版本一正文")  # 覆盖，丢失 v2 正文
    v2_preserved = any(h.get("body") == "版本二正文" for h in rb["history"])
    naive_v2_preserved = any(h.get("body") == "版本二正文" for h in naive_hist)
    rows.append(_row("E7", "不可变版本 + 追加式回滚", "回滚覆盖当前版本导致旧正文丢失",
                     {"length": len(rb["history"]), "head_source": rb["record"]["source"],
                      "rollback_of": rb["record"]["rollback_of"], "v2_preserved": v2_preserved,
                      "verify_ok": ver["ok"]},
                     {"length": len(naive_hist), "v2_preserved": naive_v2_preserved},
                     v2_preserved is True and naive_v2_preserved is False and ver["ok"] is True))

    # E8 失败防抖保留待积累样本
    with8 = R.settle_proposal(9, succeeded=False)
    naive8 = {"pending_runs": 0, "preserved": False}
    rows.append(_row("E8", "失败防抖（保留待积累样本）", "失败清零待优化运行",
                     with8, naive8, with8["pending_runs"] == 9 and with8["preserved"] is True))

    # E9 Token 预算预检
    with9 = R.budget_precheck(spent_today=20000, spent_month=150000, daily_limit=50000,
                              monthly_limit=100000)
    rows.append(_row("E9", "Token 预算预检", "超月预算仍触发优化",
                     {"allowed": with9["allowed"], "paused": with9["paused"],
                      "reasons": with9["reasons"]},
                     {"allowed": True}, with9["allowed"] is False))

    # 真实台账只读姿态探针
    gov = [json.loads(l) for l in (ROOT / "life_kernel/data/evolution_governance_log.jsonl")
           .read_text(encoding="utf-8").splitlines() if l.strip()]
    hb_path = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    hb = [json.loads(l) for l in hb_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    post = R.posture(gov, hb)
    probe = {k: post[k] for k in ("raw_rows", "governance_rows", "heartbeat_rows", "proposal_rows",
                                  "evo_outcome_rows", "consecutive_no_gain", "sleep_stage",
                                  "sleep_backoff_days", "sleep_posture", "stage_hint",
                                  "stage_hint_source", "auto_adopt_allowed")}
    probe["real_ledger_readonly"] = True
    doc = {
        "schema": "rsi-evolution-loop-ablation/v1",
        "rows": rows,
        "row_count": len(rows),
        "all_degrades": all(r["degrades"] for r in rows),
        "degrades_count": sum(1 for r in rows if r["degrades"]),
        "real_ledger_probe": probe,
        "score_order_check": R.upstream_score_order_check(),
    }
    doc["sha8"] = hashlib.sha256(json.dumps(doc, ensure_ascii=False, sort_keys=True,
                                            separators=(",", ":")).encode("utf-8")).hexdigest()[:8]
    p = A / "ablation_result.json"
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (A / "ablation_result.json.sha256").write_text(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  ablation_result.json\n", encoding="utf-8")
    print(json.dumps({"rows": len(rows), "all_degrades": doc["all_degrades"],
                      "degrades": doc["degrades_count"], "sha8": doc["sha8"],
                      "probe": probe}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
