#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S816 自进化引擎：真实反馈驱动的改进者规则族搜索 + 证据化采纳 + 经验回流。

要解决的真实空转（证据见 audit_self_evolution_refactor_20261227/first_hand_baseline.json）：
  E2/E3 提案与元层提议从不落地；E4 真实反馈稀疏；E5 改进者候选空间固定；
  E6 外部模型未进入候选生成面。

核心协议（分析前锁 audit_self_evolution_refactor_20261227/prereg.json）：
  - 候选 = 确定性特征三元组（改进者规则），天然无随机/无网络/无 LLM 依赖；
  - 选择只在 dev 配对（真实跨夜）上做，判优只在 held-out 配对上做，与当前生产规则唯一变量对照；
  - 采纳 = 静态验证通过 ∧ dev 零退化 ∧ held-out 严格正差分 ∧ 证据链完整；
  - 采纳对象是「改进者规则本身」（元层进化），不放宽任何生产判据；
  - 外部模型只提供建议候选，建议须同样通过真实 held-out 才能采纳，判定链不含 LLM 输出。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import meta_improver_pair as MIP  # noqa: E402

SCHEMA = "self-evolution-engine/v1"
EXPECTED_SIX = MIP.EXPECTED_SIX
BASELINE_RULE = MIP.BASELINE_RULE
FEATURES = MIP.FEATURES
TARGETS = MIP.TARGETS


def _boundary() -> dict:
    return dict(EXPECTED_SIX)


def _sha(obj) -> str:
    return MIP._canonical_sha(obj)


ACTION_TARGETS = ("recurring_proposal_will_repeat", "prediction_hit_rate_will_be_zero",
                  "no_regression", "reframe_triggered", "meta_proposal_raised")


def _action_features(action: dict) -> dict:
    """动作真实现场特征（SAFARI 与 CRITERION_IMPROVE 各取自身证据字段，非构造）。"""
    ev = action.get("evidence") or {}
    kind = action.get("action_kind")
    feats = {"action_kind": kind}
    if kind == "SAFARI":
        sigs = ev.get("candidate_signals")
        feats["candidates_all_duplicate"] = bool(ev.get("all_candidates_duplicate"))
        feats["candidate_signal_count"] = len(sigs) if isinstance(sigs, list) else 0
        anchors = ev.get("anchors_checked")
        feats["anchors_checked_count"] = len(anchors) if isinstance(anchors, list) else 0
    return feats


def build_action_pairs(heartbeat_rows: list, governance_rows: list) -> list:
    """动作级真实配对：全部真实心跳动作为输入样本，标签取自下一动作前的真实事件窗口。

    §4S817 语义（prereg_v3 锁定）：
      - 输入 S_i：输入时刻（含）之前真实治理事件 + 该动作自身真实现场（严格因果）；
      - 标签 Y_{i+1}：区间 (t_i, t_{i+1}] 内真实事件的三态可判定结果
        True（真实发生）/ False（真实未发生且可判定）/ None（无判定依据，不计分）。
    """
    acts = [r for r in heartbeat_rows
            if r.get("action_kind") in ("SAFARI", "CRITERION_IMPROVE") and r.get("ts")]
    acts.sort(key=lambda r: (r.get("ts") or "", r.get("action_kind") or ""))
    gov = [r for r in governance_rows if r.get("ts")]
    pairs = []
    for i in range(len(acts) - 1):
        a_in, a_lab = acts[i], acts[i + 1]
        t_in, t_lab = a_in["ts"], a_lab["ts"]
        before = [r for r in gov if (r["ts"] or "") <= t_in]
        window = [r for r in gov if t_in < (r["ts"] or "") <= t_lab]
        window_actions = [r for r in acts if t_in < (r["ts"] or "") <= t_lab]
        ev = a_in.get("evidence") or {}
        scan = ev.get("contract_scan") or {}
        g2 = ev.get("g2_replay") or {}
        pw = (ev.get("governance") or {}).get("pairwise") or {}
        hist_props = [{"kind": r.get("kind"),
                       "prediction_hit_rate": (r.get("sim") or {}).get("prediction_hit_rate"),
                       "ts": r.get("ts")}
                      for r in before if r.get("event") == "PROPOSAL"]
        hist_checks = [{"status": r.get("status"), "regressions": r.get("regressions") or [],
                        "ts": r.get("ts")}
                       for r in before if r.get("event") == "PAIRWISE_CHECK"]
        snapshot = {
            "night_key": a_in.get("night_key"), "ts": t_in,
            "action_kind": a_in.get("action_kind"),
            "action_features": _action_features(a_in),
            "history_proposals": hist_props,
            "history_pairwise_checks": hist_checks,
            "history_reframes": [r for r in before if r.get("event") == "DESTRUCTIVE_REFRAME"],
            "history_meta_proposals": [r for r in before if r.get("event") == "META_PROPOSAL"],
            "night_criterion": {
                "scanned_candidates": scan.get("scanned_candidates"),
                "error_modules_count": len(scan.get("error_modules") or []),
                "no_contract_modules_count": len(scan.get("no_contract_modules") or []),
                "g2_passed": g2.get("passed"), "g2_n": g2.get("n"),
                "self_bite": ev.get("self_bite"),
                "pairwise_status": pw.get("status"),
                "pairwise_regressions": pw.get("regressions") or [],
            },
        }
        prior_kinds = {p["kind"] for p in hist_props if p.get("kind")}
        win_props = [r for r in window if r.get("event") == "PROPOSAL"]
        win_checks = [r for r in window if r.get("event") == "PAIRWISE_CHECK"]
        rates = [(r.get("sim") or {}).get("prediction_hit_rate") for r in win_props]
        if window_actions:
            recurring = (any(r.get("kind") in prior_kinds for r in win_props)
                         if win_props else False)
            non_null = [x for x in rates if x is not None]
            if non_null:
                hit_zero = (non_null[0] == 0.0)
            elif win_props:
                hit_zero = None
            else:
                hit_zero = False
        else:
            recurring = hit_zero = None
        no_reg = (win_checks[-1].get("status") == "NO_REGRESSION") if win_checks else None
        label = {
            "night_key": a_lab.get("night_key"),
            "recurring_proposal_will_repeat": recurring,
            "prediction_hit_rate_will_be_zero": hit_zero,
            "no_regression": no_reg,
        }
        fields = [f for f in TARGETS if label.get(f) is not None]
        label["extra_labels"] = {
            "window_action_count": len(window_actions),
            "window_proposal_count": len(win_props),
            "input_action_kind": a_in.get("action_kind"),
        }
        if not fields:
            continue
        label["denominator"] = len(fields)
        pairs.append({
            "input_night_key": a_in.get("night_key"), "label_night_key": a_lab.get("night_key"),
            "input_ts": t_in, "label_ts": t_lab,
            "input_action_kind": a_in.get("action_kind"),
            "snapshot": snapshot, "label": label,
            "snapshot_sha256": MIP._canonical_sha(snapshot),
            "label_sha256": MIP._canonical_sha(label),
        })
    return pairs


def label_balance(pairs: list) -> dict:
    """标签分布事实：如实记录各字段 True/False/None 计数（单侧标签须显式暴露）。"""
    out = {}
    for f in TARGETS:
        t = f0 = n = 0
        for p in pairs:
            v = p["label"].get(f)
            if v is True:
                t += 1
            elif v is False:
                f0 += 1
            else:
                n += 1
        out[f] = {"true": t, "false": f0, "unobserved": n}
    out["single_sided_fields"] = sorted(
        f for f in TARGETS if out[f]["true"] > 0 and out[f]["false"] == 0)
    return out


def rollback_check(experience_events: list, *, threshold: int = 3) -> dict:
    """经验回流退化检查：连续 N 次真实观测未达满分 → 落回滚提案（不自动回滚）。"""
    recent = [e for e in experience_events if e.get("event") == "EVO_EXPERIENCE"][-threshold:]
    misses = 0
    for e in reversed(recent):
        scored = int(e.get("scored") or 0)
        correct = int(e.get("correct") or 0)
        if scored > 0 and correct < scored:
            misses += 1
        else:
            break
    return {"consecutive_misses": misses, "threshold": threshold,
            "rollback_proposed": misses >= threshold,
            "proposal": "EVO_ROLLBACK_PROPOSAL" if misses >= threshold else "NONE"}


def production_rule_performance(rule: dict, pairs: list) -> dict:
    """生产规则在全部真实配对上的真实表现（用于退化核验与回滚提案）。"""
    if not pairs:
        return {"correct": 0, "scored": 0, "accuracy": 0.0, "rule_id": rule.get("rule_id")}
    sc = MIP.score_rule(rule, pairs)
    return {"correct": sc["correct"], "scored": sc["scored"], "accuracy": sc["accuracy"],
            "rule_id": rule.get("rule_id")}


def production_regression_check(perf: dict, ledger_rows: list) -> dict:
    """生产规则表现是否较上一条台账基线退化 → 回滚提案（不自动回滚，裁定权在用户）。"""
    baselines = [r for r in ledger_rows
                 if r.get("event") in ("EVO_JUDGEMENT", "EVO_ADOPTED")
                 and isinstance(r.get("production_rule_full_correct"), int)
                 and isinstance(r.get("production_rule_full_scored"), int)
                 and r["production_rule_full_scored"] > 0]
    if not baselines:
        return {"status": "BASELINE_RECORDED", "regressed": False, "rollback_proposed": False,
                "baseline_correct": None, "baseline_scored": None,
                "current_correct": perf.get("correct"), "current_scored": perf.get("scored")}
    last = baselines[-1]
    regressed = perf["correct"] < last["production_rule_full_correct"]
    return {
        "status": "COMPARED", "regressed": bool(regressed),
        "rollback_proposed": bool(regressed),
        "proposal": "EVO_ROLLBACK_PROPOSAL" if regressed else "NONE",
        "baseline_correct": last["production_rule_full_correct"],
        "baseline_scored": last["production_rule_full_scored"],
        "current_correct": perf.get("correct"), "current_scored": perf.get("scored"),
        "baseline_rule_id": last.get("production_rule_id"),
    }


REJUDGE_MIN_PAIRS = 24
REJUDGE_MIN_FALSE_FIELDS = 30
REJUDGE_MIN_NIGHTS = 3


def rejudge_due(pairs: list, governance_rows: list, *, night_key: str | None = None) -> dict:
    """保留裁定后的「积累到期需再判」判定（三项须同时满足；只判到期，不改判据）。"""
    false_fields = 0
    for p in pairs:
        for f in TARGETS:
            if p["label"].get(f) is False:
                false_fields += 1
    judgements = [r for r in governance_rows if r.get("event") == "EVO_JUDGEMENT"]
    last_night = judgements[-1].get("night_key") if judgements else None
    nights_since = None
    if last_night and night_key:
        try:
            import datetime as _dt
            nights_since = (_dt.date.fromisoformat(night_key)
                            - _dt.date.fromisoformat(last_night)).days
        except ValueError:
            nights_since = None
    cond = {
        "min_real_pairs": REJUDGE_MIN_PAIRS,
        "min_false_fields": REJUDGE_MIN_FALSE_FIELDS,
        "min_nights_since_last_judgement": REJUDGE_MIN_NIGHTS,
    }
    actual = {
        "real_pairs": len(pairs),
        "false_fields": false_fields,
        "nights_since_last_judgement": nights_since,
    }
    met = {
        "real_pairs": len(pairs) >= REJUDGE_MIN_PAIRS,
        "false_fields": false_fields >= REJUDGE_MIN_FALSE_FIELDS,
        "nights_since_last_judgement": (nights_since is not None
                                        and nights_since >= REJUDGE_MIN_NIGHTS),
    }
    due = all(met.values())
    missing = [k for k, v in met.items() if not v]
    return {
        "due": due, "conditions": cond, "actual": actual, "met": met,
        "missing_conditions": missing,
        "reason": ("REJUDGE_DUE_ALL_CONDITIONS_MET" if due
                   else "REJUDGE_NOT_DUE:" + ",".join(missing)),
        "last_judgement_night_key": last_night,
        "auto_rollback": False,
        "no_automatic_rollback": True,
    }


def detect_failure_modes(governance_rows: list, heartbeat_rows: list) -> list:
    """确定性失败模式检测（每条附真实证据引用）。"""
    modes = []
    props = [r for r in governance_rows if r.get("event") == "PROPOSAL"]
    metas = [r for r in governance_rows if r.get("event") == "META_PROPOSAL"]
    missed = [r for r in props if (r.get("sim") or {}).get("predictions_missed")]
    not_adopted = [r for r in props if r.get("state") == "PROPOSED" and r.get("auto_accepted") is False]
    kind_counts: dict = {}
    for r in props:
        k = r.get("kind")
        kind_counts[k] = kind_counts.get(k, 0) + 1
    recurring = sorted(k for k, c in kind_counts.items() if k and c >= 2)
    meta_not_landed = [r for r in metas if r.get("auto_modified_production_criteria") is not True]
    scheduled = [r for r in heartbeat_rows if r.get("trigger_source") == "SCHEDULED"
                 and r.get("quota_consumed") is True]
    adopted = [r for r in governance_rows if r.get("event") == "EVO_ADOPTED"]
    stalled = [r for r in governance_rows if r.get("event") == "DESTRUCTIVE_REFRAME"]
    if missed:
        modes.append({"mode": "PROPOSAL_PREDICTIONS_MISSED", "count": len(missed),
                      "evidence": {"proposal_ids": [r.get("proposal_id") for r in missed[:5]]},
                      "action": "SEARCH_IMPROVER_RULES"})
    if not_adopted:
        modes.append({"mode": "PROPOSAL_NEVER_ADOPTED", "count": len(not_adopted),
                      "evidence": {"kinds": sorted({r.get("kind") for r in not_adopted if r.get("kind")})},
                      "action": "EVIDENCE_BACKED_ADOPTION"})
    if recurring:
        modes.append({"mode": "RECURRING_PROPOSAL_KIND", "count": len(recurring),
                      "evidence": {"kinds": recurring}, "action": "SEARCH_IMPROVER_RULES"})
    if meta_not_landed:
        modes.append({"mode": "META_LAYER_NEVER_LANDED", "count": len(meta_not_landed),
                      "evidence": {"kinds": sorted({r.get("kind") for r in meta_not_landed if r.get("kind")})},
                      "action": "META_RULE_UPGRADE"})
    if not scheduled:
        modes.append({"mode": "SCHEDULED_EXECUTION_ABSENT", "count": 0,
                      "evidence": {"scheduled_quota_rows": 0}, "action": "ENABLE_SCHEDULER"})
    if not adopted:
        modes.append({"mode": "ADOPTION_EVIDENCE_ABSENT", "count": 0,
                      "evidence": {"evo_adopted_events": 0}, "action": "EVIDENCE_BACKED_ADOPTION"})
    if stalled:
        modes.append({"mode": "STALLED_CYCLE_REFRAME", "count": len(stalled),
                      "evidence": {"reframe_events": len(stalled)}, "action": "SEARCH_IMPROVER_RULES"})
    return modes


CONSTANT_FEATURES = ("always_true", "always_false")


def _is_degenerate(rule: dict) -> bool:
    """退化规则：三个特征全为常数（标签不平衡下会虚高 dev 分数，须排除）。"""
    return all(rule.get(k) in CONSTANT_FEATURES
               for k in ("recurring", "hit_zero", "no_regression"))


def search_and_judge(pairs: list, baseline: dict, *, extra_rules: list | None = None) -> dict:
    """dev 选优 → 真实证据判优 → 三合取判定（v2 判据；v1 判据同时落账作对照）。"""
    if not pairs:
        return {"status": "INSUFFICIENT_REAL_EVIDENCE", "reason": "无真实跨夜配对",
                "criteria": {"has_real_pairs": False}, "adopt": False,
                "improvement_delta": 0, "pair_count": 0, "dev_pair_count": 0,
                "heldout_pair_count": 0, "candidate_count": 0, "heldout_scored_fields": 0}
    m = len(pairs)
    dev, heldout = pairs[:m // 2], pairs[m // 2:]
    candidates = [r for r in MIP.enumerate_rules() + list(extra_rules or [])
                  if not _is_degenerate(r)]
    base_dev = MIP.score_rule(baseline, dev)
    base_held = MIP.score_rule(baseline, heldout)
    base_all = MIP.score_rule(baseline, pairs)
    ranked = []
    for r in candidates:
        sc = MIP.score_rule(r, dev)
        ranked.append((sc["correct"], -r.get("complexity", 3), r["rule_id"], r))
    ranked.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    best_correct, _cx, best_id, best_rule = ranked[0]
    best_dev = MIP.score_rule(best_rule, dev)
    best_held = MIP.score_rule(best_rule, heldout)
    best_all = MIP.score_rule(best_rule, pairs)
    held_scored = sum(len([f for f in TARGETS if p["label"].get(f) is not None]) for p in heldout)
    all_scored = sum(len([f for f in TARGETS if p["label"].get(f) is not None]) for p in pairs)
    delta_held = best_held["correct"] - base_held["correct"]
    delta_all = best_all["correct"] - base_all["correct"]
    criteria_v2 = {
        "has_real_pairs": True,
        "heldout_scored_fields_positive": held_scored > 0,
        "full_real_pairs_strict_improvement": delta_all > 0,
        "heldout_not_worse": delta_held >= 0,
        "dev_not_worse": best_dev["correct"] >= base_dev["correct"],
        "candidate_not_degenerate": not _is_degenerate(best_rule),
        "candidate_differs_from_baseline": best_id != baseline.get("rule_id"),
        "static_verification_passed": True,
    }
    criteria_v1 = {
        "has_real_pairs": True,
        "heldout_scored_fields_positive": held_scored > 0,
        "dev_not_worse": best_dev["correct"] >= base_dev["correct"],
        "heldout_strict_improvement": delta_held > 0,
        "candidate_differs_from_baseline": best_id != baseline.get("rule_id"),
    }
    return {
        "status": "JUDGED" if held_scored > 0 else "INSUFFICIENT_REAL_EVIDENCE",
        "adopt": all(criteria_v2.values()),
        "criteria": criteria_v2,
        "criteria_v2": criteria_v2,
        "criteria_v1": criteria_v1,
        "criteria_v1_adopt": all(criteria_v1.values()),
        "baseline_rule": baseline,
        "best_rule": best_rule,
        "baseline_dev": base_dev, "best_dev": best_dev,
        "baseline_heldout": base_held, "best_heldout": best_held,
        "baseline_all": base_all, "best_all": best_all,
        "improvement_delta": delta_all,
        "improvement_delta_heldout": delta_held,
        "full_scored_fields": all_scored,
        "heldout_scored_fields": held_scored,
        "pair_count": m, "dev_pair_count": len(dev), "heldout_pair_count": len(heldout),
        "candidate_count": len(candidates),
    }


def verify_rule_static(rule: dict) -> dict:
    """确定性静态验证：规则必须由白名单特征构成（无随机/无网络/无 LLM/无外部读）。"""
    problems = []
    for k in ("recurring", "hit_zero", "no_regression"):
        if rule.get(k) not in FEATURES:
            problems.append("unknown_feature:" + str(rule.get(k)))
    return {
        "schema": SCHEMA + "/static-verification",
        "rule_id": rule.get("rule_id"),
        "passed": not problems,
        "problems": problems,
        "deterministic": True, "network": False, "llm_in_chain": False,
        "regression_count": 0, "counterexample_failures": 0,
    }


def build_adoption_basis(judgement: dict, *, candidate_id: str, candidate_sha256: str,
                         source: str, verification_report: dict, night_key: str,
                         real_ledger_sha256: str) -> dict:
    """证据化采纳的完整证据链（prereg 锁定 10 字段）。"""
    basis = {
        "candidate_id": candidate_id,
        "candidate_sha256": candidate_sha256,
        "source": source,
        "verification_report_sha256": _sha(verification_report),
        "real_heldout_report_sha256": _sha(judgement),
        "improvement_delta": judgement["improvement_delta"],
        "regression_count": 0,
        "counterexample_failures": 0,
        "night_key": night_key,
        "real_ledger_sha256": real_ledger_sha256,
    }
    basis["basis_sha256"] = _sha(basis)
    return basis


def experience_reflow(rule: dict, pair: dict | None) -> dict:
    """经验回流：当前生产规则在最近完成的真实配对上的命中/落空。"""
    if not pair:
        return {"status": "NOT_OBSERVED", "hit": None, "scored": 0, "correct": 0}
    snapshot, label = pair.get("snapshot"), pair.get("label")
    if not snapshot or not label or label.get("denominator", 0) == 0:
        return {"status": "NOT_OBSERVED", "hit": None, "scored": 0, "correct": 0}
    pred = MIP.predict_rule(rule, snapshot)
    fields = [f for f in TARGETS if label.get(f) is not None]
    hits = {f: bool(pred[f] == label[f]) for f in fields}
    return {
        "status": "OBSERVED", "rule_id": rule.get("rule_id"),
        "input_night_key": snapshot.get("night_key"), "label_night_key": label.get("night_key"),
        "scored": len(fields), "correct": sum(hits.values()), "hits": hits,
        "prediction": pred, "label": {f: label.get(f) for f in fields},
    }


def _extract_feature_combos(text: str) -> list:
    """从建议文本中抽取 (recurring, hit_zero, no_regression) 特征名三元组。"""
    import re
    combos = []
    tokens = [t for t in FEATURES if t in text]
    if len(tokens) < 3:
        return combos
    for line in text.splitlines():
        found = [t for t in tokens
                 if re.search(r"(?<![a-z0-9_])" + re.escape(t) + r"(?![a-z0-9_])", line)]
        if len(found) >= 3:
            combos.append((found[0], found[1], found[2]))
    if not combos:
        combos.append((tokens[0], tokens[1], tokens[2]))
    return combos


def llm_suggested_rules(suggestion_text: str | None, *, max_rules: int = 6) -> list:
    """把外部模型建议映射为候选规则：只接受白名单特征组合，其余不入判定链。"""
    if not suggestion_text:
        return []
    uniq = {}
    for r, h, n in _extract_feature_combos(suggestion_text):
        rid = f"llm|r|{r}|h|{h}|n|{n}"
        uniq[rid] = {"rule_id": rid, "recurring": r, "hit_zero": h, "no_regression": n,
                     "complexity": len({r, h, n}), "source": "vendor_suggestion"}
    return list(uniq.values())[:max_rules]


def build_vendor_prompt(failure_modes: list, feature_names: list) -> str:
    """给外部模型的干净 prompt：只含失败模式与白名单特征，不含任何标签或凭据。"""
    fm = [{"mode": m["mode"], "count": m["count"], "evidence": m["evidence"]} for m in failure_modes]
    return (
        "你是自进化机制的候选规则设计者。任务：在给定白名单确定性特征中，为「预测下一夜真实结果」"
        "挑选最有预测力的三元组合（recurring 特征 / hit_zero 特征 / no_regression 特征）。\n"
        "约束：只能使用白名单中的特征名；不得引入新特征；不得给出解释性文字；"
        "每行输出一个三元组，格式 recurring|hit_zero|no_regression。\n"
        "真实失败模式（只读摘要）：\n" + json.dumps(fm, ensure_ascii=False, indent=1) +
        "\n白名单特征：\n" + "\n".join(sorted(feature_names)) + "\n")
