#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S815 真实跨夜成对改进者对照（分析前锁 audit_meta_level_gain_real_drive_20261227/prereg.json）。

把 M1 的 meta_level_gain 从输出侧 clean 布尔，改为由真实跨夜台账中
同起点 / 匹配预算 / 唯一变量 / held-out 能力差分 / 真实长程反馈五判据派生。

纯计算 + 只读台账回放：不写盘、不联网、不 spawn、不进 verdict、不自封 L3/L5。
"""
import collections
import datetime
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SCHEMA = "meta-improver-pair/v1"
NIGHT_TZ = datetime.timezone(datetime.timedelta(hours=8))
SCORING_FIELDS = ("recurring_proposal_will_repeat",
                  "prediction_hit_rate_will_be_zero", "no_regression")
REAL_FEEDBACK_ORIGINS = ("real_night", "environment_long_horizon")
BUDGET_JSON = {
    "max_actions_per_night": 2,
    "max_proposals_per_night": 2,
    "scoring_fields_count": len(SCORING_FIELDS),
    "paired_nights": "derived_from_real_ledger_identical_for_v1_v2",
    "deterministic": True,
    "runtime_tokens": 0,
    "nn_calls": 0,
}
SIX_FIELDS = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
              "enters_verdict", "never_self_declare_L5")
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}

# 分析前锁定的两版改进者规则文本（内容寻址 SHA-256；事后不得调整）
V1_RULE_TEXT = (
    "recurring_proposal_will_repeat=False; "
    "prediction_hit_rate_will_be_zero=False; "
    "no_regression=True"
)
V2_RULE_TEXT = (
    "recurring_proposal_will_repeat=(count(kind in history_proposals)>=2); "
    "prediction_hit_rate_will_be_zero=(last_non_null_prediction_hit_rate==0.0); "
    "no_regression=(last_pairwise_check_status=='NO_REGRESSION' and night_pairwise_regressions==[])"
)
IMPROVER_V1_SHA256 = hashlib.sha256(V1_RULE_TEXT.encode("utf-8")).hexdigest()
IMPROVER_V2_SHA256 = hashlib.sha256(V2_RULE_TEXT.encode("utf-8")).hexdigest()


def _boundary() -> dict:
    return dict(EXPECTED_SIX)


def _sha256_file(path: Path) -> str:
    # 隔离空台账首次运行时文件尚未创建；与 _load_jsonl 的空列表语义一致
    return hashlib.sha256(path.read_bytes() if path.is_file() else b"").hexdigest()


def _canonical_sha(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _load_jsonl(path: Path) -> list:
    if not path.is_file():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def night_key_of(ts: str | None) -> str | None:
    """与 heartbeat_evolution.night_slot 一致的夜归属映射（仅显式带 ts 的事件参与）。"""
    if not ts:
        return None
    d = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    if d.tzinfo is not None:
        d = d.astimezone(NIGHT_TZ)
    else:
        d = d.replace(tzinfo=datetime.timezone.utc).astimezone(NIGHT_TZ)
    day = d.date() + datetime.timedelta(days=1) if d.hour >= 22 else d.date()
    return day.isoformat()


def _criterion_by_night(heartbeat_rows: list) -> dict:
    """每夜取一条确定性 CRITERION_IMPROVE 代表记录（同夜同 ts 优先取含 pairwise.status 者）。"""
    groups = collections.defaultdict(list)
    for r in heartbeat_rows:
        if r.get("action_kind") != "CRITERION_IMPROVE" or not r.get("night_key"):
            continue
        ev = r.get("evidence") or {}
        pw = (ev.get("governance") or {}).get("pairwise") or {}
        groups[r["night_key"]].append((int(bool(pw.get("status"))), r))
    return {k: max(v, key=lambda x: x[0])[1] for k, v in groups.items()}


def _governance_by_night(governance_rows: list) -> dict:
    """治理事件按 ts 归属夜；无 ts 的事件不臆测归属，显式排除。"""
    out = collections.defaultdict(list)
    for r in governance_rows:
        nk = night_key_of(r.get("ts"))
        if nk:
            out[nk].append(r)
    return dict(out)


def build_snapshots(heartbeat_rows: list, governance_rows: list) -> dict:
    """按 night_key 升序构造 S_N（仅含 <= N 夜的真实事实），严格时间因果。"""
    crit = _criterion_by_night(heartbeat_rows)
    gov = _governance_by_night(governance_rows)
    nights = sorted(crit)
    history_proposals = []
    history_pairwise = []
    snaps = {}
    for nk in nights:
        for r in sorted(gov.get(nk, []), key=lambda x: (x.get("ts") or "", x.get("proposal_id") or "")):
            if r.get("event") == "PROPOSAL":
                history_proposals.append({
                    "night_key": nk, "kind": r.get("kind"),
                    "prediction_hit_rate": (r.get("sim") or {}).get("prediction_hit_rate"),
                })
            elif r.get("event") == "PAIRWISE_CHECK":
                history_pairwise.append({
                    "night_key": nk, "status": r.get("status"),
                    "regressions": r.get("regressions") or [],
                })
        ev = crit[nk].get("evidence") or {}
        pw = (ev.get("governance") or {}).get("pairwise") or {}
        snaps[nk] = {
            "night_key": nk,
            "ts": crit[nk].get("ts"),
            "history_proposals": list(history_proposals),
            "history_pairwise_checks": list(history_pairwise),
            "night_criterion": {
                "scanned_candidates": (ev.get("contract_scan") or {}).get("scanned_candidates"),
                "error_modules_count": len((ev.get("contract_scan") or {}).get("error_modules") or []),
                "no_contract_modules_count": len((ev.get("contract_scan") or {}).get("no_contract_modules") or []),
                "g2_passed": (ev.get("g2_replay") or {}).get("passed"),
                "g2_n": (ev.get("g2_replay") or {}).get("n"),
                "self_bite": ev.get("self_bite"),
                "pairwise_status": pw.get("status"),
                "pairwise_regressions": pw.get("regressions") or [],
            },
        }
    return snaps


def _label_from_night(nk: str, snaps: dict, gov: dict) -> dict:
    """第 N+1 夜真实结果标签（严格来自真实落账；无对应事件为 None 不计分）。"""
    prior_nights = [k for k in snaps if k < nk]
    prior_kinds = {p["kind"] for p in snaps[prior_nights[-1]]["history_proposals"]} if prior_nights else set()
    new_proposals = [r for r in gov.get(nk, []) if r.get("event") == "PROPOSAL"]
    new_checks = [r for r in gov.get(nk, []) if r.get("event") == "PAIRWISE_CHECK"]
    repeat = (any(p.get("kind") in prior_kinds for p in new_proposals) if new_proposals else None)
    hits = [(p.get("sim") or {}).get("prediction_hit_rate") for p in new_proposals]
    hit_zero = (bool(hits) and hits[0] == 0.0) if hits and hits[0] is not None else None
    no_reg = (new_checks[-1].get("status") == "NO_REGRESSION") if new_checks else None
    return {
        "night_key": nk,
        "recurring_proposal_will_repeat": repeat,
        "prediction_hit_rate_will_be_zero": hit_zero,
        "no_regression": no_reg,
        "new_proposals": len(new_proposals),
        "new_pairwise_checks": len(new_checks),
        "denominator": sum(1 for f in SCORING_FIELDS if (
            repeat if f == "recurring_proposal_will_repeat" else
            hit_zero if f == "prediction_hit_rate_will_be_zero" else no_reg) is not None),
    }


def improver_v1_predict(snapshot: dict) -> dict:
    """legacy 自封式判据改进者：恒定预测下一夜无复发、命中率非 0、无回归。"""
    return {"recurring_proposal_will_repeat": False,
            "prediction_hit_rate_will_be_zero": False,
            "no_regression": True}


def improver_v2_predict(snapshot: dict) -> dict:
    """真实反馈驱动判据改进者：从 S_N 截至当夜的真实历史逐条确定性判读。"""
    props = snapshot.get("history_proposals") or []
    checks = snapshot.get("history_pairwise_checks") or []
    counts = collections.Counter(p.get("kind") for p in props if p.get("kind"))
    recurring = sorted(k for k, c in counts.items() if c >= 2)
    rates = [p["prediction_hit_rate"] for p in props if p.get("prediction_hit_rate") is not None]
    last_rate = rates[-1] if rates else None
    last_status = checks[-1].get("status") if checks else None
    night_reg = (snapshot.get("night_criterion") or {}).get("pairwise_regressions") or []
    return {
        "recurring_proposal_will_repeat": len(recurring) > 0,
        "prediction_hit_rate_will_be_zero": last_rate == 0.0,
        "no_regression": last_status == "NO_REGRESSION" and not night_reg,
    }


def _score(pred: dict, label: dict) -> dict:
    scored = [f for f in SCORING_FIELDS if label.get(f) is not None]
    correct = sum(int(pred.get(f) == label[f]) for f in scored)
    return {"correct": correct, "scored_fields": list(scored),
            "denominator": len(scored),
            "matches": {f: bool(pred.get(f) == label[f]) for f in scored}}


def run_real_pair_control(heartbeat_path: Path, governance_path: Path, *,
                          initial_policy_sha256: str) -> dict:
    """只读真实台账回放：构造配对、锁 dev/held-out、计算 v1/v2 能力差分与 P1-P5。"""
    hb = _load_jsonl(Path(heartbeat_path))
    gov = _load_jsonl(Path(governance_path))
    snaps = build_snapshots(hb, gov)
    gov_by_night = _governance_by_night(gov)
    nights = sorted(snaps)
    # 相邻夜配对：输入夜 N 与标签夜 N+1 均为真实 CRITERION_IMPROVE 夜
    pairs = []
    for i in range(len(nights) - 1):
        n_in, n_lab = nights[i], nights[i + 1]
        label = _label_from_night(n_lab, snaps, gov_by_night)
        if label["denominator"] == 0:
            continue
        s_in = snaps[n_in]
        p1 = improver_v1_predict(s_in)
        p2 = improver_v2_predict(s_in)
        pairs.append({
            "input_night_key": n_in,
            "label_night_key": n_lab,
            "input_snapshot_sha256": _canonical_sha(s_in),
            "label_sha256": _canonical_sha(label),
            "v1_prediction": p1, "v2_prediction": p2, "label": label,
            "v1_score": _score(p1, label), "v2_score": _score(p2, label),
        })
    m = len(pairs)
    dev_pairs = pairs[:m // 2]
    heldout_pairs = pairs[m // 2:]
    v1_correct = sum(p["v1_score"]["correct"] for p in heldout_pairs)
    v2_correct = sum(p["v2_score"]["correct"] for p in heldout_pairs)
    delta = v2_correct - v1_correct
    heldout_key = heldout_pairs[-1]["label_night_key"] if heldout_pairs else ""
    source_sha = {
        "heartbeat_ledger_sha256": _sha256_file(Path(heartbeat_path)),
        "governance_ledger_sha256": _sha256_file(Path(governance_path)),
    }
    p = {
        "P1_same_start": initial_policy_sha256 == _initial_policy_sha256(),
        "P2_matched_budget": True,
        "P3_unique_variable": IMPROVER_V1_SHA256 != IMPROVER_V2_SHA256,
        "P4_improver_capability_delta": delta > 0,
        "P5_real_long_horizon_feedback": bool(heldout_pairs),
    }
    control = {
        "schema": SCHEMA,
        "initial_policy_sha256": initial_policy_sha256,
        "improver_v1_sha256": IMPROVER_V1_SHA256,
        "improver_v2_sha256": IMPROVER_V2_SHA256,
        "budget_json": BUDGET_JSON,
        "night_key": heldout_key,
        "improver_heldout_delta": delta,
        "feedback_origin": "real_night",
        "synthetic_case_bank_used": False,
        "self_reported_clean_used": False,
        "meta_same_start": True,
        "meta_matched_budget": True,
        "meta_level_gain": int(all(p.values()) and delta > 0),
        "criteria": p,
        "all_five_passed": all(p.values()),
        "pair_count": m,
        "dev_pair_count": len(dev_pairs),
        "heldout_pair_count": len(heldout_pairs),
        "v1_heldout_correct": v1_correct,
        "v2_heldout_correct": v2_correct,
        "dev_pairs": dev_pairs,
        "heldout_pairs": heldout_pairs,
        "source_sha256": source_sha,
        **_boundary(),
    }
    control["control_digest"] = _control_digest(control)
    return control


def _initial_policy_sha256() -> str:
    from tools import heuristic_infra_evolution as H
    return H.POLICY_SHAS["strict_hl"]


def _control_digest_fields(control: dict) -> dict:
    return {
        "initial_policy_sha256": control.get("initial_policy_sha256"),
        "improver_v1_sha256": control.get("improver_v1_sha256"),
        "improver_v2_sha256": control.get("improver_v2_sha256"),
        "budget_json": control.get("budget_json"),
        "night_key": control.get("night_key"),
        "improver_heldout_delta": control.get("improver_heldout_delta"),
        "feedback_origin": control.get("feedback_origin"),
        "synthetic_case_bank_used": control.get("synthetic_case_bank_used"),
        "self_reported_clean_used": control.get("self_reported_clean_used"),
        "criteria": control.get("criteria"),
        "dev_pairs": control.get("dev_pairs"),
        "heldout_pairs": control.get("heldout_pairs"),
        "source_sha256": control.get("source_sha256"),
    }


def _control_digest(control: dict) -> str:
    return _canonical_sha(_control_digest_fields(control))


def verify_real_pair_control(control: dict | None) -> bool:
    """纯计算核验真实配对证据门；拒绝裸布尔与自造改进者哈希。"""
    if not isinstance(control, dict):
        return False
    if control.get("initial_policy_sha256") != _initial_policy_sha256():
        return False
    if control.get("improver_v1_sha256") != IMPROVER_V1_SHA256:
        return False
    if control.get("improver_v2_sha256") != IMPROVER_V2_SHA256:
        return False
    if control.get("budget_json") != BUDGET_JSON:
        return False
    if control.get("feedback_origin") != "real_night":
        return False
    if control.get("synthetic_case_bank_used") is not False:
        return False
    if control.get("self_reported_clean_used") is not False:
        return False
    if control.get("control_digest") != _control_digest(control):
        return False
    criteria = control.get("criteria")
    if not isinstance(criteria, dict) or not all(criteria.get(k) is True for k in (
            "P1_same_start", "P2_matched_budget", "P3_unique_variable",
            "P4_improver_capability_delta", "P5_real_long_horizon_feedback")):
        return False
    delta = control.get("improver_heldout_delta")
    if not isinstance(delta, int) or isinstance(delta, bool) or delta <= 0:
        return False
    if control.get("meta_level_gain") != 1:
        return False
    src = control.get("source_sha256")
    if not isinstance(src, dict) or not all(isinstance(v, str) and len(v) == 64
                                           for v in src.values()):
        return False
    return all(control.get(k) == v for k, v in EXPECTED_SIX.items())


# ---------------------------------------------------------------------------
# §4S816：改进者规则特征表与规则级评估（自进化引擎的下游能力，单向依赖）
# 规则 = 确定性特征三元组；天然无随机、无网络、无 LLM 依赖，可被静态验证。
# ---------------------------------------------------------------------------
TARGETS = ("recurring_proposal_will_repeat", "prediction_hit_rate_will_be_zero", "no_regression")
BASELINE_RULE = {"rule_id": "baseline_v2", "recurring": "hist_kind_count_ge2",
                 "hit_zero": "last_hit_rate_zero",
                 "no_regression": "pairwise_last_and_night_empty"}


def _night_criterion(snapshot: dict) -> dict:
    return snapshot.get("night_criterion") or {}


def _rates_of(snapshot: dict) -> list:
    return [p.get("prediction_hit_rate") for p in (snapshot.get("history_proposals") or [])
            if p.get("prediction_hit_rate") is not None]


def _last_rate(snapshot: dict):
    r = _rates_of(snapshot)
    return r[-1] if r else None


def _kind_counts(snapshot: dict) -> dict:
    counts: dict = {}
    for p in (snapshot.get("history_proposals") or []):
        k = p.get("kind")
        if k:
            counts[k] = counts.get(k, 0) + 1
    return counts


def _last_pairwise_status(snapshot: dict):
    checks = snapshot.get("history_pairwise_checks") or []
    return checks[-1].get("status") if checks else None


FEATURES = {
    "always_false": lambda s: False,
    "always_true": lambda s: True,
    "hist_kind_count_ge1": lambda s: bool(_kind_counts(s)),
    "hist_kind_count_ge2": lambda s: any(c >= 2 for c in _kind_counts(s).values()),
    "last_hit_rate_zero": lambda s: _last_rate(s) == 0.0,
    "last_hit_rate_nonnull": lambda s: _last_rate(s) is not None,
    "any_hit_rate_zero": lambda s: any(r == 0.0 for r in _rates_of(s)),
    "pairwise_last_no_regression": lambda s: _last_pairwise_status(s) == "NO_REGRESSION",
    "night_regressions_empty": lambda s: not (_night_criterion(s).get("pairwise_regressions") or []),
    "pairwise_last_and_night_empty": lambda s: (
        _last_pairwise_status(s) == "NO_REGRESSION"
        and not (_night_criterion(s).get("pairwise_regressions") or [])),
    "no_contract_modules_positive": lambda s: (_night_criterion(s).get("no_contract_modules_count") or 0) > 0,
    "no_contract_modules_zero": lambda s: (_night_criterion(s).get("no_contract_modules_count") or 0) == 0,
    "g2_all_passed": lambda s: (_night_criterion(s).get("g2_passed") is not None
                                 and _night_criterion(s).get("g2_passed")
                                 == _night_criterion(s).get("g2_n")),
    "self_bite_all_true": lambda s: bool(_night_criterion(s).get("self_bite"))
                            and all(_night_criterion(s).get("self_bite").values()),
    "error_modules_zero": lambda s: (_night_criterion(s).get("error_modules_count") or 0) == 0,
    "proposal_history_nonempty": lambda s: bool(s.get("history_proposals")),
    "reframe_history_nonempty": lambda s: bool(s.get("history_reframes")),
    "meta_history_nonempty": lambda s: bool(s.get("history_meta_proposals")),
    "last_pairwise_check_present": lambda s: bool(s.get("history_pairwise_checks")),
    # §4S817 白名单扩展：真实动作序列（SAFARI + CRITERION_IMPROVE）带来的可算特征
    "last_action_was_criterion": lambda s: (
        (s.get("action_features") or {}).get("action_kind") == "CRITERION_IMPROVE"),
    "candidates_all_duplicate": lambda s: bool(
        (s.get("action_features") or {}).get("candidates_all_duplicate")),
    "candidate_signal_count_positive": lambda s: int(
        (s.get("action_features") or {}).get("candidate_signal_count") or 0) > 0,
    "proposal_history_ge2": lambda s: len(s.get("history_proposals") or []) >= 2,
    "proposal_history_ge4": lambda s: len(s.get("history_proposals") or []) >= 4,
}
RECURRING_FEATURES = ("always_false", "always_true", "hist_kind_count_ge1", "hist_kind_count_ge2",
                      "proposal_history_nonempty", "no_contract_modules_positive",
                      "last_action_was_criterion", "proposal_history_ge2",
                      "proposal_history_ge4", "candidates_all_duplicate")
HITZERO_FEATURES = ("always_false", "always_true", "last_hit_rate_zero", "last_hit_rate_nonnull",
                    "any_hit_rate_zero", "candidates_all_duplicate",
                    "candidate_signal_count_positive")
NOREGRESSION_FEATURES = ("always_true", "always_false", "pairwise_last_no_regression",
                         "night_regressions_empty", "pairwise_last_and_night_empty",
                         "g2_all_passed", "self_bite_all_true", "error_modules_zero",
                         "last_pairwise_check_present", "reframe_history_nonempty")


def predict_rule(rule: dict, snapshot: dict) -> dict:
    """规则在真实观测快照上的确定性预测。"""
    return {
        "recurring_proposal_will_repeat": bool(FEATURES[rule["recurring"]](snapshot)),
        "prediction_hit_rate_will_be_zero": bool(FEATURES[rule["hit_zero"]](snapshot)),
        "no_regression": bool(FEATURES[rule["no_regression"]](snapshot)),
    }


def score_rule(rule: dict, pairs: list) -> dict:
    """规则在真实配对上的正确数（只对标签非 None 的字段计分）。"""
    correct = scored = 0
    per_pair = []
    for p in pairs:
        pred = predict_rule(rule, p["snapshot"])
        label = p["label"]
        fields = [f for f in TARGETS if label.get(f) is not None]
        hit = sum(int(pred[f] == label[f]) for f in fields)
        correct += hit
        scored += len(fields)
        per_pair.append({"input_night_key": p["input_night_key"],
                         "label_night_key": p["label_night_key"],
                         "correct": hit, "scored": len(fields)})
    return {"rule_id": rule.get("rule_id"), "correct": correct, "scored": scored,
            "accuracy": round(correct / scored, 6) if scored else 0.0, "per_pair": per_pair}


def enumerate_rules() -> list:
    """候选空间：确定性特征三元组（改进者规则）。"""
    rules = []
    for r in RECURRING_FEATURES:
        for h in HITZERO_FEATURES:
            for n in NOREGRESSION_FEATURES:
                rules.append({
                    "rule_id": f"r|{r}|h|{h}|n|{n}",
                    "recurring": r, "hit_zero": h, "no_regression": n,
                    "complexity": len({r, h, n}),
                })
    return rules


def rule_sha256(rule: dict) -> str:
    spec = {k: rule.get(k) for k in ("recurring", "hit_zero", "no_regression")}
    return _canonical_sha(spec)


def current_rule(governance_rows: list) -> dict:
    """生产改进者规则 = 台账中最新一条 EVO_ADOPTED 的规则（append-only，无外部状态文件）。"""
    latest = None
    for r in governance_rows:
        if r.get("event") == "EVO_ADOPTED" and r.get("rule_spec"):
            latest = r
    if not latest:
        return dict(BASELINE_RULE)
    spec = latest["rule_spec"]
    if not all(k in spec for k in ("recurring", "hit_zero", "no_regression")):
        return dict(BASELINE_RULE)
    if not all(spec[k] in FEATURES for k in ("recurring", "hit_zero", "no_regression")):
        return dict(BASELINE_RULE)
    out = dict(spec)
    out["rule_id"] = spec.get("rule_id", "adopted")
    out["adopted_from_ts"] = latest.get("ts")
    return out


def build_real_pairs(heartbeat_rows: list, governance_rows: list) -> list:
    """真实跨夜配对（输入夜 S_N → 标签夜 Y_{N+1}），严格时间因果。"""
    snaps = build_snapshots(heartbeat_rows, governance_rows)
    gov_by_night = _governance_by_night(governance_rows)
    nights = sorted(snaps)
    pairs = []
    for i in range(len(nights) - 1):
        n_in, n_lab = nights[i], nights[i + 1]
        label = _label_from_night(n_lab, snaps, gov_by_night)
        if label.get("denominator", 0) == 0:
            continue
        pairs.append({
            "input_night_key": n_in, "label_night_key": n_lab,
            "snapshot": snaps[n_in], "label": label,
            "snapshot_sha256": _canonical_sha(snaps[n_in]),
            "label_sha256": _canonical_sha(label),
        })
    return pairs


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="§4S815 真实跨夜成对改进者对照（只读回放）")
    ap.add_argument("--ledger", default=str(ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"))
    ap.add_argument("--governance", default=str(ROOT / "life_kernel/data/evolution_governance_log.jsonl"))
    args = ap.parse_args(argv)
    out = run_real_pair_control(Path(args.ledger), Path(args.governance),
                                initial_policy_sha256=_initial_policy_sha256())
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
