#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S818 落用户裁定「保留积累再判」为 append-only 治理事实（prereg_v4 锁定字段）。"""
import datetime
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import evolution_governance as G  # noqa: E402
from tools import meta_improver_pair as MIP  # noqa: E402
from tools import self_evolution_engine as SE  # noqa: E402


def rows(rel):
    p = ROOT / rel
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    hb = rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    gov = rows("life_kernel/data/evolution_governance_log.jsonl")
    rule = MIP.current_rule(gov)
    pairs = SE.build_action_pairs(hb, gov)
    perf = SE.production_rule_performance(rule, pairs)
    now = datetime.datetime.now(datetime.timezone.utc)
    ts = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    check = SE.rejudge_due(pairs, gov, night_key=None)
    ev = {
        "event": "EVO_RULE_RETAIN_DECISION",
        "ts": ts,
        "ruling": "RETAIN_AND_REJUDGE_LATER",
        "ruling_verbatim": "保留积累再判",
        "rule_id": rule.get("rule_id"),
        "rule_spec": {k: rule.get(k) for k in ("recurring", "hit_zero", "no_regression")},
        "production_rule_full_correct": perf["correct"],
        "production_rule_full_scored": perf["scored"],
        "production_rule_accuracy": perf["accuracy"],
        "rejudge_conditions": check["conditions"],
        "rejudge_actual": check["actual"],
        "rejudge_missing_conditions": check["missing_conditions"],
        "decided_by": "user",
        "decided_at": "2026-12-27 08:08 GMT+8",
        "auto_adopt_allowed": False,
        "auto_rollback": False,
        "no_automatic_rollback": True,
        "note": ("用户裁定：保留现生产改进者规则，不回滚；继续积累真实样本后再判。"
                 "机制侧：到期（三项条件同时满足）自动执行一次完整判定并落 EVO_JUDGEMENT(rejudge=true)；"
                 "复判不通过亦不得自动回滚，回滚仍属用户裁定"),
        **G._boundary(),
    }
    ev["signal_sha"] = MIP._canonical_sha({k: v for k, v in ev.items() if k != "signal_sha"})
    added = G.append_events([ev])
    print(json.dumps({"event": ev["event"], "ts": ts, "rule_spec": ev["rule_spec"],
                      "production_rule_performance": perf,
                      "rejudge_conditions": check["conditions"],
                      "rejudge_actual": check["actual"],
                      "rejudge_missing_conditions": check["missing_conditions"],
                      "events_appended": added}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
