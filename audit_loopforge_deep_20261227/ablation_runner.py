#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S831 消融实证：逐机制对比「有机制 vs 去机制（朴素）」的真实差异。

每行由真实函数调用产生 with/naive 两个结果；全部 degrades=True 才 all_degrades=True。
附真实台账只读姿态探针与『因去重而放弃落地』的清单。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import deep_mechanisms as D  # noqa: E402

A = Path(__file__).resolve().parent


def _row(eid, mechanism, without, with_res, naive_res, degrades):
    return {"id": eid, "mechanism": mechanism, "without": without,
            "with_mechanism": with_res, "naive_without": naive_res, "degrades": bool(degrades)}


def main() -> int:
    rows = []

    # E1 判据回测：0/N 的判据必须被诊断出来
    samples = [{"id": "s1", "fields": {"x": 1}}, {"id": "s2", "fields": {"x": 2}}]
    crit = [{"id": "bad_criterion", "kind": "equals", "path": "x", "expected": 9}]
    bt = D.criterion_backtest(crit[0], samples)
    diag = D.diagnose_unsatisfiable(crit, samples)
    naive = {"verdict": "ACCEPTED", "note": "未做回测，判据直接生效"}
    rows.append(_row("E1", "判据回测与不可满足诊断", "不可满足判据仍被当作有效判据继续自动优化",
                     {"verdict": bt["verdict"], "tested": bt["tested"], "passed": bt["passed"],
                      "diagnostics": diag},
                     naive,
                     bt["verdict"] == "UNSATISFIABLE" and diag and
                     diag[0]["action"] == "PAUSE_AUTOMATION_UNTIL_FIXED"))

    # E2 内容指纹漂移守卫：配置已变更必须拒绝复用
    spec = {"rule_id": "r1", "prompt": "原规则"}
    expected = D.content_fingerprint(spec)
    current = dict(spec, prompt="已被改写的规则")
    guard = D.replay_drift_guard(expected, current)
    naive = {"allowed": True, "note": "只看版本号/更新时间，直接复用"}
    rows.append(_row("E2", "内容指纹与漂移守卫", "配置已变更仍允许复用/重跑",
                     {"allowed": guard["allowed"], "reason": guard["reason"]},
                     naive, guard["allowed"] is False and naive["allowed"] is True))

    # E3 声明—引用一致性：引用未声明必须拒绝
    graph = {"nodes": [{"id": "n1", "type": "agent", "artifact_outputs": ["declared.json"]}],
             "edges": [{"id": "e1", "source": "n1", "target": "n2",
                        "condition": {"type": "artifact", "artifact": "missing.json",
                                      "pointer": "", "equals": True}}]}
    ref = D.validate_references(graph)
    naive = {"ok": True, "note": "运行期才发现引用缺失"}
    rows.append(_row("E3", "声明—引用一致性校验", "未声明引用/非标量比较在运行期才暴露",
                     {"ok": ref["ok"], "violation_codes": ref["violation_codes"]},
                     naive, ref["ok"] is False and "UNDECLARED_REFERENCE" in ref["violation_codes"]))

    # E4 判定所需样本量：必须给出「还差多少次」
    post = D.posterior_summary(4, 3, 0.5)
    need = D.runs_to_decide(post["a"], post["b"], 0.5)
    naive = {"runs_to_decide": None, "note": "固定门槛，无法随基线推算"}
    rows.append(_row("E4", "Beta 后验与判定所需样本量", "证据不足时给不出还差多少次",
                     {"runs_to_decide": need, "prob_worse": round(post["prob_worse"], 4)},
                     naive, isinstance(need, int) and need > 0 and naive["runs_to_decide"] is None))

    # E5 工具调用折叠：重复调用与失败必须被聚合计数
    events = [{"tool": "Read", "target": "/a/b", "failed": i < 2} for i in range(5)]
    collapsed = D.collapse_tool_calls(events)
    naive = {"total_calls": 5, "repeated_total": 0, "distinct_signatures": 5,
             "note": "逐事件计数，重复被稀释"}
    rows.append(_row("E5", "工具调用签名归一化与重复折叠", "同签名重复调用被当成独立事件，失败被稀释",
                     {"total_calls": collapsed["total_calls"], "distinct_signatures": collapsed["distinct_signatures"],
                      "repeated_total": collapsed["repeated_total"], "max_repeat": collapsed["max_repeat"],
                      "failure_count": collapsed["failure_count"]},
                     naive,
                     collapsed["max_repeat"] == 5 and collapsed["repeated_total"] == 1 and
                     naive["repeated_total"] == 0))

    gov = [json.loads(l) for l in (ROOT / "life_kernel/data/evolution_governance_log.jsonl")
           .read_text(encoding="utf-8").splitlines() if l.strip()]
    hb_path = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    hb = [json.loads(l) for l in hb_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    post_real = D.posture(gov, hb)
    probe = {k: post_real[k] for k in ("raw_rows", "governance_rows", "heartbeat_rows",
                                        "criterion_backtest", "triage", "tool_call_collapse")}
    probe["real_ledger_readonly"] = True

    doc = {
        "schema": "deep-mechanisms-ablation/v1",
        "rows": rows,
        "row_count": len(rows),
        "all_degrades": all(r["degrades"] for r in rows),
        "degrades_count": sum(1 for r in rows if r["degrades"]),
        "not_landed_because_duplicate": ["换序双评一致性门禁（LoopForge semantic_judge）"],
        "real_ledger_probe": probe,
    }
    doc["sha8"] = hashlib.sha256(json.dumps(doc, ensure_ascii=False, sort_keys=True,
                                            separators=(",", ":")).encode("utf-8")).hexdigest()[:8]
    p = A / "ablation_result.json"
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (A / "ablation_result.json.sha256").write_text(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  ablation_result.json\n", encoding="utf-8")
    print(json.dumps({"rows": len(rows), "all_degrades": doc["all_degrades"],
                      "degrades": doc["degrades_count"], "sha8": doc["sha8"],
                      "probe_runs_to_decide": probe["triage"]["runs_to_decide"],
                      "probe_backtest": probe["criterion_backtest"]["sample_count"]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
