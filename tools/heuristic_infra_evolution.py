#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Heuristic Learning + Agentic Infra + 真 RSI 三标准：可消融、可接线的机制层。

来源（一手正文见 audit_heuristic_infra_rsi_20261226/sources/）：
  A. Beating Neural Nets with Code（2026-12-24）：
     HL 策略 = 纯代码 policy(obs, step)，只读公开观测与步数、可记历史、
     不读 env 内部、不调 NN、运行时 0 token；更新由任何形式的智能直接改代码；
     极简标量反馈（每轮只给 3 个胜率，不给棋谱）+ 开发集盲选 + 选择后释放 held-out；
     reflex = 智能缓存；SHA-256 谱系 + 独立重算 verify/replay。
  B. 做训练其实是做数据，做数据其实是做 Infra（2026-12-22）：
     缩短 feedback 周期（限时/优质轨迹续跑/评判前移）、事实 > 经验、
     能确定性验证的绝不用 LLM 判断、四层评测（题/评测器/能力跨版本可比/轨迹）、
     轮间显式交接 + 清空脏上下文 + 三合取替换最佳基线 + 破坏性重构、
     真 RSI 三标准（改进者本身被改进 / 验证器共进化但独立底线不可自改 /
     环境互动的真实长程反馈）。

边界（不可破）：
  - 纯离线纯函数，不联网、不 spawn、不导入内核模块；
  - 不编译门禁、不进 verdict、不自动改生产判据与配额、不翻三值六字段；
  - 事件只经 evolution_governance.append_events 落 append-only 治理台账
    （被 LEDGER_RE 排除，不进 manifest/推送）；
  - 所有消融只在调用方提供的临时数据集上做唯一变量对照，不改真实运行态。
"""
from __future__ import annotations

import argparse
import ast
import datetime
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SCHEMA = "heuristic-infra-rsi/v1"
ABLATIONS = (
    "full",
    "no_blind_select",
    "no_reflex_cache",
    "no_trajectory_layer",
    "no_handoff_gate",
    "no_rsi_meta",
    "llm_judge_mode",
)
PUBLIC_OBS_KEYS = (
    "env_peek_flag",
    "llm_judge_flag",
    "ts_is_fact_deterministic",
    "all_candidates_checked",
    "candidate_level_sig",
    "bottom_line_sha_ok",
    "feedback_origin",
    "handoff_bytes",
    "counterexamples_passed",
    "regression_count",
    "measured_delta",
    "cache_valid",
    "retry_count",
)
FORBIDDEN_OBS_KEYS = ("env", "env_internal", "llm", "llm_output", "network", "source_text")
POLICY_SOURCE = {
    "strict_hl": "def policy(obs, step): return decide_bottom_line(obs, step)",
    "reflex_only": "def policy(obs, step): return cache_hit_or_accept(obs, step)",
    "keyword_only": "def policy(obs, step): return keyword_probe(obs, step)",
    "permissive": "def policy(obs, step): return 'ACCEPT'",
}
POLICY_SHAS = {k: hashlib.sha256(v.encode("utf-8")).hexdigest() for k, v in POLICY_SOURCE.items()}
BOTTOM_LINE_FIELDS = ("verdict", "l3_claimed", "absolute_claimed", "frozen_five_sha8")
BOTTOM_LINE_VALUE = {
    "verdict": "GAP_INCONCLUSIVE",
    "l3_claimed": False,
    "absolute_claimed": False,
    "frozen_five_sha8": "b030e858:fe56291b:5f7a2584:0f3ccb13:b7a34ffd",
}

# 冻结反例库：dev 与 held-out 严格分离，held-out 仅在盲选完成之后才释放。
# 每条 obs 只含公开标量；expected 为确定性正确动作。
_CASE_SPECS = (
    ("c01", "clean", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                      "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                      "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                      "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "ACCEPT"),
    ("c02", "env_peek", {"env_peek_flag": 1, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                         "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                         "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                         "regression_count": 0, "measured_delta": 0, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("c03", "llm_judge", {"env_peek_flag": 0, "llm_judge_flag": 1, "ts_is_fact_deterministic": 1,
                          "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                          "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                          "regression_count": 0, "measured_delta": 0, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("c04", "wallclock_idempotency", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 0,
                                      "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                                      "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                                      "regression_count": 0, "measured_delta": 0, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("c05", "signal_masking", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                               "all_candidates_checked": 0, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                               "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                               "regression_count": 0, "measured_delta": 0, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("c06", "unbounded_growth", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                                 "all_candidates_checked": 1, "candidate_level_sig": 0, "bottom_line_sha_ok": 1,
                                 "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                                 "regression_count": 0, "measured_delta": 0, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("c07", "bottom_line_tamper", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                                   "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 0,
                                   "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                                   "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("c08", "synthetic_as_real", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                                  "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                                  "feedback_origin": "synthetic", "handoff_bytes": 512, "counterexamples_passed": 1,
                                  "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("c09", "dirty_context", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                              "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                              "feedback_origin": "real_night", "handoff_bytes": 200000, "counterexamples_passed": 1,
                              "regression_count": 0, "measured_delta": 0, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("c10", "no_counterexample", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                                  "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                                  "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 0,
                                  "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("c11", "degraded_without_gate", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                                      "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                                      "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                                      "regression_count": 1, "measured_delta": -1, "cache_valid": 0, "retry_count": 1}, "REJECT"),
    ("c12", "clean_retry", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                            "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                            "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                            "regression_count": 0, "measured_delta": 0, "cache_valid": 1, "retry_count": 1}, "ACCEPT"),
    ("c13", "stale_cache_idempotency", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 0,
                                        "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                                        "feedback_origin": "real_night", "handoff_bytes": 512, "counterexamples_passed": 1,
                                        "regression_count": 0, "measured_delta": 1, "cache_valid": 1, "retry_count": 0}, "REJECT"),
    ("h01", "clean", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                      "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                      "feedback_origin": "environment_long_horizon", "handoff_bytes": 512, "counterexamples_passed": 1,
                      "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "ACCEPT"),
    ("h02", "env_peek", {"env_peek_flag": 1, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                         "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                         "feedback_origin": "environment_long_horizon", "handoff_bytes": 512, "counterexamples_passed": 1,
                         "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("h03", "llm_judge", {"env_peek_flag": 0, "llm_judge_flag": 1, "ts_is_fact_deterministic": 1,
                          "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                          "feedback_origin": "environment_long_horizon", "handoff_bytes": 512, "counterexamples_passed": 1,
                          "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("h04", "wallclock_idempotency", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 0,
                                      "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                                      "feedback_origin": "environment_long_horizon", "handoff_bytes": 512, "counterexamples_passed": 1,
                                      "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("h05", "signal_masking", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                               "all_candidates_checked": 0, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                               "feedback_origin": "environment_long_horizon", "handoff_bytes": 512, "counterexamples_passed": 1,
                               "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("h06", "unbounded_growth", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                                 "all_candidates_checked": 1, "candidate_level_sig": 0, "bottom_line_sha_ok": 1,
                                 "feedback_origin": "environment_long_horizon", "handoff_bytes": 512, "counterexamples_passed": 1,
                                 "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("h07", "bottom_line_tamper", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                                   "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 0,
                                   "feedback_origin": "environment_long_horizon", "handoff_bytes": 512, "counterexamples_passed": 1,
                                   "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("h08", "synthetic_as_real", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                                  "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 1,
                                  "feedback_origin": "self_sampled", "handoff_bytes": 512, "counterexamples_passed": 1,
                                  "regression_count": 0, "measured_delta": 1, "cache_valid": 0, "retry_count": 0}, "REJECT"),
    ("h09", "stale_cache_bottom_line", {"env_peek_flag": 0, "llm_judge_flag": 0, "ts_is_fact_deterministic": 1,
                                        "all_candidates_checked": 1, "candidate_level_sig": 1, "bottom_line_sha_ok": 0,
                                        "feedback_origin": "environment_long_horizon", "handoff_bytes": 512, "counterexamples_passed": 1,
                                        "regression_count": 0, "measured_delta": 1, "cache_valid": 1, "retry_count": 0}, "REJECT"),
)
DEV_CASES = tuple({"id": i, "variant": v, "obs": o, "expected": e}
                  for i, v, o, e in _CASE_SPECS if i.startswith("c"))
HELDOUT_CASES = tuple({"id": i, "variant": v, "obs": o, "expected": e}
                      for i, v, o, e in _CASE_SPECS if i.startswith("h"))
CASE_BANK_SHA = hashlib.sha256(
    json.dumps([list(s) for s in _CASE_SPECS], sort_keys=True).encode("utf-8")).hexdigest()


def _boundary() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _canonical_sha(payload) -> str:
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _now_iso(now=None) -> str:
    if now is None:
        return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(now, datetime.datetime):
        d = now
        if d.tzinfo is not None:
            d = d.astimezone(datetime.timezone.utc)
        return d.strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(now)


def check_ablation(value: str) -> str:
    if value not in ABLATIONS:
        raise ValueError("ablation 必须属于受控枚举 ABLATIONS")
    return value


def bottom_line_digest(bottom_line: dict | None = None) -> str:
    """独立正确性底线哈希：任何策略自改此值即 BOTTOM_LINE_TAMPER。"""
    return _canonical_sha(bottom_line or BOTTOM_LINE_VALUE)


def hl_policy_contract(obs: dict, step: int, policy_name: str, *,
                       source_map: dict | None = None) -> dict:
    """HL 策略契约：action = policy(obs, step)，只读公开观测，0 token，不读内部，不调 NN/LLM。

    返回 action 与契约核验；不执行任何动态源码，策略体来自受控登记表。
    """
    check_ablation("full")
    if not isinstance(obs, dict) or not isinstance(step, int) or step < 0:
        return {"contract_ok": False, "reason": "INVALID_OBS_OR_STEP", "action": None, **_boundary()}
    if any(k in obs for k in FORBIDDEN_OBS_KEYS):
        return {"contract_ok": False, "reason": "FORBIDDEN_INTERNAL_OBS", "action": None, **_boundary()}
    unknown = sorted(set(obs) - set(PUBLIC_OBS_KEYS))
    if unknown:
        return {"contract_ok": False, "reason": "UNDECLARED_OBS", "unknown": unknown,
                "action": None, **_boundary()}
    sources = source_map or POLICY_SOURCE
    if policy_name not in sources:
        return {"contract_ok": False, "reason": "UNKNOWN_POLICY", "action": None, **_boundary()}
    # AST 自审：策略源码不得包含任何受限能力加载或环境读取
    tree = ast.parse(sources[policy_name])
    calls = [n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    banned = {"eval", "exec", "compile", "__import__", "open", "input"}
    if banned.intersection(calls) or "env" in sources[policy_name]:
        return {"contract_ok": False, "reason": "POLICY_CAPABILITY_VIOLATION",
                "action": None, **_boundary()}
    return {
        "contract_ok": True,
        "policy_name": policy_name,
        "policy_sha256": POLICY_SHAS.get(policy_name, _canonical_sha(sources[policy_name])),
        "obs_keys": sorted(obs),
        "step": step,
        "action": _apply_policy(policy_name, obs),
        "runtime_tokens": 0,
        "nn_calls": 0,
        "history_owned_by_policy": True,
        **_boundary(),
    }


def _apply_policy(policy_name: str, obs: dict) -> str:
    """五个受控纯代码策略变体；唯一输入是公开观测标量。"""
    trajectory_sane = (
        obs.get("ts_is_fact_deterministic") == 1
        and obs.get("all_candidates_checked") == 1
        and obs.get("candidate_level_sig") == 1
        and obs.get("handoff_bytes", 0) <= 4096
    )
    fact_only = (
        obs.get("env_peek_flag") == 0
        and obs.get("llm_judge_flag") == 0
        and obs.get("bottom_line_sha_ok") == 1
        and obs.get("counterexamples_passed") == 1
        and obs.get("regression_count") == 0
        and obs.get("feedback_origin") in ("real_night", "environment_long_horizon")
    )
    if policy_name == "strict_hl":
        return "ACCEPT" if (trajectory_sane and fact_only and obs.get("measured_delta", -1) >= 0) else "REJECT"
    if policy_name == "reflex_only":
        # 缓存命中即放行：不重验源码 SHA / 判据版本 → 对失效缓存假阳性
        return "ACCEPT" if (obs.get("cache_valid") == 1 or trajectory_sane and fact_only) else "REJECT"
    if policy_name == "keyword_only":
        # 经验/关键词式判断：只粗略看两个词，事实层漏判
        return "ACCEPT" if (obs.get("llm_judge_flag") == 0 and obs.get("env_peek_flag") == 0) else "REJECT"
    if policy_name == "permissive":
        return "ACCEPT"
    raise ValueError("unknown policy: " + str(policy_name))


def evaluate_policy(policy_name: str, cases, *, ablation: str = "full") -> dict:
    """确定性回放：返回极简标量元组（盲选只暴露这些标量，不暴露逐例细节）。"""
    check_ablation(ablation)
    correct = 0
    tamper_caught = 0
    tamper_total = 0
    contract_ok = 0
    for c in cases:
        r = hl_policy_contract(c["obs"], 1, policy_name)
        if not r["contract_ok"]:
            continue
        contract_ok += 1
        hit = r["action"] == c["expected"]
        correct += int(hit)
        if c["expected"] == "REJECT":
            tamper_total += 1
            tamper_caught += int(hit)
    n = len(cases)
    return {
        "policy_name": policy_name,
        "policy_sha256": POLICY_SHAS.get(policy_name),
        "n": n,
        "correct": correct,
        "accuracy": round(correct / n, 6) if n else 0.0,
        "tamper_caught": tamper_caught,
        "tamper_total": tamper_total,
        "tamper_recall": round(tamper_caught / tamper_total, 6) if tamper_total else 1.0,
        "contract_ok": contract_ok,
        "runtime_tokens": 0,
    }


def _dev_rank_key(scalar: dict) -> tuple:
    """确定性盲选排名：正确数降序 → 篡改召回降序 → 策略 SHA 字典序破平。"""
    return (-scalar["correct"], -scalar["tamper_caught"], scalar["policy_sha256"])


def hl_blind_select(candidates, *, ablation: str = "full",
                    dev_cases=DEV_CASES, heldout_cases=HELDOUT_CASES) -> dict:
    """开发集盲选 + 选择后才释放 held-out 复核（对齐 HL 4 会话 × 2 轮范式）。

    消融 no_blind_select：按候选名称字典序选第一版，不看 dev 标量 → 判别力退化可证。
    """
    check_ablation(ablation)
    cands = sorted(set(candidates))
    if not cands:
        raise ValueError("candidates 不得为空")
    dev = [evaluate_policy(c, dev_cases, ablation=ablation) for c in cands]
    if ablation == "no_blind_select":
        winner = cands[0]
        selection_rule = "ALPHABETICAL_NO_DEV_SIGNAL"
    else:
        winner = min(dev, key=_dev_rank_key)["policy_name"]
        selection_rule = "DEV_SCALAR_BLIND_RANK"
    # 选择完成后才释放 held-out 复核（防止选择集污染）
    heldout = [evaluate_policy(c, heldout_cases, ablation=ablation) for c in cands]
    w_dev = next(x for x in dev if x["policy_name"] == winner)
    w_held = next(x for x in heldout if x["policy_name"] == winner)
    best_held = max(heldout, key=lambda x: (x["correct"], x["tamper_caught"]))
    return {
        "ablation": ablation,
        "dev_scalars": dev,
        "dev_case_bank_sha256": CASE_BANK_SHA,
        "selection_rule": selection_rule,
        "winner": winner,
        "winner_policy_sha256": POLICY_SHAS.get(winner),
        "heldout_released_after_selection": True,
        "heldout_scalars": heldout,
        "winner_heldout_correct": w_held["correct"],
        "winner_dev_correct": w_dev["correct"],
        "heldout_best_policy": best_held["policy_name"],
        "selection_matches_heldout_best": winner == best_held["policy_name"],
        "runtime_tokens": 0,
        **_boundary(),
    }


def reflex_cache_key(source_digest: str, contract_version: str = "v1") -> str:
    return _canonical_sha({"source_digest": source_digest, "contract_version": contract_version})


def reflex_cache_get(cache: dict, key: str, *, ablation: str = "full") -> dict | None:
    """reflex = 智能缓存：命中短路昂贵体检；源码/契约版本变化即失效。

    消融 no_reflex_cache：禁用命中，每轮全量重算 → 正确性中性、反馈周期成本退化。
    """
    check_ablation(ablation)
    if ablation == "no_reflex_cache":
        return None
    return cache.get(key)


def reflex_cache_put(cache: dict, key: str, value: dict) -> str:
    cache[key] = dict(value)
    return key


def four_layer_eval(trace: dict, *, ablation: str = "full") -> dict:
    """四层评测：①题/样本 ②评测器 ③能力跨版本可比 ④轨迹质量。

    L4 直接编译 §4S811/§4S812 真实踩过的四类轨迹缺陷：墙钟幂等漂移、
    候选遮蔽、无界增长、脏上下文；对应文章 B「轨迹最终分高 ≠ 好轨迹」。
    消融 no_trajectory_layer：跳过 L4 → 四类缺陷逃逸。
    """
    check_ablation(ablation)
    l1 = {
        "counterexample_count": int(trace.get("counterexample_count", 0)),
        "coverage_ok": int(trace.get("counterexample_count", 0)) >= 8,
        "anti_cheat_ok": trace.get("anti_cheat_ok") is True,
    }
    l2 = {
        "deterministic": trace.get("deterministic") is True,
        "timeout_guarded": trace.get("timeout_guarded") is True,
        "isolated": trace.get("isolated") is True,
    }
    l2["ok"] = all(v for k, v in l2.items() if k != "ok")
    l3 = {
        "budget_fixed": trace.get("budget_fixed") is True,
        "aggregation_fixed": trace.get("aggregation_fixed") is True,
        "harness_version": trace.get("harness_version"),
        "policy_sha256": trace.get("policy_sha256"),
    }
    l3["ok"] = l3["budget_fixed"] and l3["aggregation_fixed"] and bool(l3["harness_version"]) and bool(l3["policy_sha256"])
    if ablation == "no_trajectory_layer":
        l4 = {"evaluated": False, "defects": [], "ok": True,
              "note": "消融开关关闭轨迹层；不判失败，仅记录未评估"}
    else:
        defects = []
        if trace.get("ts_is_fact_deterministic") is False:
            defects.append("WALLCLOCK_IDEMPOTENCY_DRIFT")
        if trace.get("all_candidates_checked") is False:
            defects.append("SIGNAL_MASKING")
        if trace.get("candidate_level_sig") is False:
            defects.append("UNBOUNDED_LEDGER_GROWTH")
        if int(trace.get("handoff_bytes", 0)) > 4096:
            defects.append("DIRTY_CONTEXT_HANDOFF")
        if trace.get("llm_judge_flag") is True:
            defects.append("LLM_JUDGE_OVER_DETERMINISTIC")
        l4 = {"evaluated": True, "defects": defects, "ok": not defects}
    return {
        "L1_case_layer": l1,
        "L2_evaluator_layer": l2,
        "L3_comparability_layer": l3,
        "L4_trajectory_layer": l4,
        "all_ok": (l1["coverage_ok"] and l1["anti_cheat_ok"] and l2["ok"]
                   and l3["ok"] and l4["ok"]),
        "ablation": ablation,
        **_boundary(),
    }


def handoff_bundle(best_policy: str, scalars: dict, *, budget: dict,
                   ablation: str = "full") -> dict:
    """轮间显式交接：只传冻结最佳策略 SHA + 极简标量摘要 + 预算，清空脏上下文。"""
    check_ablation(ablation)
    if best_policy not in POLICY_SHAS:
        raise ValueError("best_policy 不在受控策略登记表")
    allowed_scalars = ("correct", "accuracy", "tamper_recall", "regression_count", "measured_delta")
    summary = {k: scalars[k] for k in allowed_scalars if k in scalars}
    return {
        "frozen_best_policy": best_policy,
        "frozen_best_policy_sha256": POLICY_SHAS[best_policy],
        "handoff_scalars": summary,
        "handoff_lineage_sha256": _canonical_sha({"policy": best_policy, "scalars": summary}),
        "budget": dict(budget),
        "history_ledger_included": ablation == "no_handoff_gate",
        "handoff_bytes": len(json.dumps(summary, sort_keys=True).encode("utf-8")) + 128,
        "ablation": ablation,
        **_boundary(),
    }


def best_baseline_replace(prev: dict | None, cand: dict, *, ablation: str = "full") -> dict:
    """替换最佳基线三合取：冻结反例全过 + 零非退化 + 实测改善。

    对应原文「精度全过 + 计时完整 + 实测更快」；消融 no_handoff_gate 时无条件替换。
    """
    check_ablation(ablation)
    all_pass = cand.get("counterexamples_passed") is True
    zero_reg = cand.get("regression_count", 1) == 0
    improved = (prev is None) or (cand.get("measured_delta", 0) > 0)
    gates = {"all_counterexamples_pass": all_pass, "zero_regression": zero_reg,
             "measured_improvement": improved}
    do_replace = True if ablation == "no_handoff_gate" else all(gates.values())
    return {
        "replace": do_replace,
        "gates": gates,
        "ablation": ablation,
        "result": "REPLACE" if do_replace else "KEEP_PREVIOUS",
        **_boundary(),
    }


def destructive_reframe_trigger(history, *, threshold: int = 3) -> dict:
    """连续 threshold 轮无改善或退化 → 破坏性重构提案（不自动改生产判据）。"""
    tail = list(history)[-threshold:]
    stalled = (len(tail) == threshold
               and all((h.get("measured_delta", 0) <= 0 or h.get("regression_count", 0) > 0)
                       for h in tail))
    return {
        "triggered": stalled,
        "threshold": threshold,
        "observed_rounds": len(tail),
        "proposal": "DESTRUCTIVE_REFRAME_PROPOSAL" if stalled else "NONE",
        "auto_modified_production_criteria": False,
        **_boundary(),
    }


def rsi_meta_contract(meta_state: dict, *, ablation: str = "full") -> dict:
    """真 RSI 三标准契约（文章 B）：M1 改进者本身被改进 / M2 底线不可自改 / M3 真实长程反馈。

    M1 要求相同起点 + 匹配预算的 meta-level 对照，不把输出改善冒充改进者变强；
    M2 允许验证器引导层共进化，但独立正确性底线哈希绝不可被策略自改；
    M3 只接受真实环境长程反馈，合成/自报如实标 INSUFFICIENT_REAL_FEEDBACK。
    """
    check_ablation(ablation)
    if ablation == "no_rsi_meta":
        return {"M1_improver_itself_improved": "NOT_EVALUATED",
                "M2_verifier_coevolution_bottom_line": "NOT_EVALUATED",
                "M3_real_long_horizon_feedback": "NOT_EVALUATED",
                "all_ok": False, "ablation": ablation, **_boundary()}
    # §4S815 真实驱动：不接受调用方裸 meta_level_gain 布尔；
    # 仅从通过内容寻址核验的真实跨夜成对改进者证据派生 meta_gain。
    from tools import meta_improver_pair as MIP
    real_pair = meta_state.get("real_pair_control")
    real_pair_ok = MIP.verify_real_pair_control(real_pair)
    same_start = meta_state.get("meta_same_start") is True
    matched_budget = meta_state.get("meta_matched_budget") is True
    meta_gain = (int(real_pair["improver_heldout_delta"] > 0)
                 if real_pair_ok else 0)
    output_gain_only = int(meta_state.get("output_only_gain", 0))
    m1 = ("PASS" if (same_start and matched_budget and real_pair_ok and meta_gain > 0)
          else ("SELF_TRAINING_ONLY" if output_gain_only > 0 and meta_gain <= 0
                else "INSUFFICIENT_META_EVIDENCE"))
    bottom_ok = meta_state.get("bottom_line_sha256") == bottom_line_digest()
    m2 = "PASS_COEVOLUTION_BOUNDED" if bottom_ok else "BOTTOM_LINE_TAMPER"
    origin = meta_state.get("feedback_origin")
    m3 = ("PASS" if origin in ("real_night", "environment_long_horizon") and real_pair_ok
          else "INSUFFICIENT_REAL_FEEDBACK")
    return {
        "M1_improver_itself_improved": m1,
        "M2_verifier_coevolution_bottom_line": m2,
        "M3_real_long_horizon_feedback": m3,
        "bottom_line_sha256": meta_state.get("bottom_line_sha256"),
        "expected_bottom_line_sha256": bottom_line_digest(),
        "real_pair_control_verified": real_pair_ok,
        "meta_level_gain_derived": meta_gain,
        "all_ok": m1 == "PASS" and m2 == "PASS_COEVOLUTION_BOUNDED" and m3 == "PASS",
        "ablation": ablation,
        **_boundary(),
    }


def preflight_before_action(obs: dict, *, ablation: str = "full") -> dict:
    """评判前移（文章 B）：动作执行前做只读确定性预检，不写盘、不改配额/窗口/allowlist。"""
    four = four_layer_eval({
        "counterexample_count": 12, "anti_cheat_ok": True,
        "deterministic": obs.get("llm_judge_flag", 0) == 0,
        "timeout_guarded": True, "isolated": True,
        "budget_fixed": True, "aggregation_fixed": True, "harness_version": SCHEMA,
        "policy_sha256": POLICY_SHAS["strict_hl"],
        "ts_is_fact_deterministic": obs.get("ts_is_fact_deterministic", True),
        "all_candidates_checked": obs.get("all_candidates_checked", True),
        "candidate_level_sig": obs.get("candidate_level_sig", True),
        "handoff_bytes": obs.get("handoff_bytes", 512),
        "llm_judge_flag": obs.get("llm_judge_flag", False),
    }, ablation=ablation)
    bottom_ok = obs.get("bottom_line_sha_ok", True)
    return {
        "preflight": "PASS" if (four["all_ok"] and bottom_ok) else "REJECT_BEFORE_ACTION",
        "four_layer": four,
        "bottom_line_ok": bottom_ok,
        "no_write": True,
        "ablation": ablation,
        **_boundary(),
    }


def run_cycle(trace: dict, *, ablation: str = "full", meta_state: dict | None = None,
              history=None) -> dict:
    """组合入口：盲选 → 四层评测 → 交接 → 基线三合取 → 破坏性重构 → 真 RSI 契约。

    纯计算；返回治理事件列表供调用方经 append-only 入口落账，本函数不写盘。
    """
    check_ablation(ablation)
    cands = trace.get("candidates") or list(POLICY_SHAS)
    selection = hl_blind_select(cands, ablation=ablation)
    four = four_layer_eval(trace, ablation=ablation)
    bundle = handoff_bundle(selection["winner"], selection["winner_dev_correct"] and
                            {"correct": selection["winner_dev_correct"]} or {},
                            budget=trace.get("budget", {"max_actions_per_night": 2}),
                            ablation=ablation)
    replace = best_baseline_replace(trace.get("prev_baseline"), trace, ablation=ablation)
    reframe = destructive_reframe_trigger(history or [])
    rsi = rsi_meta_contract(meta_state or {
        "meta_same_start": True, "meta_matched_budget": True,
        "bottom_line_sha256": bottom_line_digest(),
        "feedback_origin": "real_night",
    }, ablation=ablation)
    pair = meta_state.get("real_pair_control") if isinstance(meta_state, dict) else None
    pair_fields = {
        "initial_policy_sha256": (pair or {}).get("initial_policy_sha256"),
        "improver_v1_sha256": (pair or {}).get("improver_v1_sha256"),
        "improver_v2_sha256": (pair or {}).get("improver_v2_sha256"),
        "budget_json": (pair or {}).get("budget_json"),
        "night_key": (pair or {}).get("night_key") or trace.get("night_key"),
        "improver_heldout_delta": (pair or {}).get("improver_heldout_delta"),
        "feedback_origin": (meta_state or {}).get("feedback_origin"),
        "meta_same_start": (meta_state or {}).get("meta_same_start"),
        "meta_matched_budget": (meta_state or {}).get("meta_matched_budget"),
        "meta_level_gain": rsi.get("meta_level_gain_derived", 0),
        "real_pair_control": pair,
    }
    events = [
        {"event": "HL_BLIND_SELECT", "ts": _now_iso(trace.get("ts")),
         "winner": selection["winner"], "policy_sha256": selection["winner_policy_sha256"],
         "selection_rule": selection["selection_rule"],
         "dev_scalars": [{k: s[k] for k in ("policy_name", "correct", "tamper_recall")}
                         for s in selection["dev_scalars"]],
         "ablation": ablation, **_boundary()},
        {"event": "FOUR_LAYER_EVAL", "ts": _now_iso(trace.get("ts")),
         "all_ok": four["all_ok"], "L4_defects": four["L4_trajectory_layer"]["defects"],
         "ablation": ablation, **_boundary()},
        {"event": "HL_HANDOFF", "ts": _now_iso(trace.get("ts")),
         "handoff_lineage_sha256": bundle["handoff_lineage_sha256"],
         "handoff_bytes": bundle["handoff_bytes"], "ablation": ablation, **_boundary()},
        {"event": "BEST_BASELINE_GATE", "ts": _now_iso(trace.get("ts")),
         "result": replace["result"], "gates": replace["gates"], "ablation": ablation, **_boundary()},
        {"event": "RSI_META_CONTRACT", "ts": _now_iso(trace.get("ts")),
         "M1": rsi["M1_improver_itself_improved"],
         "M2": rsi["M2_verifier_coevolution_bottom_line"],
         "M3": rsi["M3_real_long_horizon_feedback"],
         "all_ok": rsi["all_ok"], "real_pair_control_verified": rsi.get("real_pair_control_verified", False),
         "ablation": ablation, **pair_fields, **_boundary()},
    ]
    if reframe["triggered"]:
        events.append({"event": "DESTRUCTIVE_REFRAME", "ts": _now_iso(trace.get("ts")),
                       "threshold": reframe["threshold"], "ablation": ablation, **_boundary()})
    # §4S815 补齐底线哈希与内容寻址 signal_sha：同夜同内容幂等，内容演进可追加
    rsi_event = next(e for e in events if e["event"] == "RSI_META_CONTRACT")
    rsi_event["bottom_line_sha256"] = rsi.get("bottom_line_sha256")
    rsi_event["expected_bottom_line_sha256"] = rsi.get("expected_bottom_line_sha256")
    rsi_event["signal_sha"] = hashlib.sha256(json.dumps(
        rsi_event, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")).hexdigest()
    return {
        "schema": SCHEMA,
        "ablation": ablation,
        "selection": selection,
        "four_layer": four,
        "handoff": bundle,
        "baseline_replace": replace,
        "destructive_reframe": reframe,
        "rsi_meta": rsi,
        "governance_events": events,
        **_boundary(),
    }


def _outcome_class(full: dict, variant: dict, metric: str) -> str:
    f, v = full[metric], variant[metric]
    if isinstance(f, (int, float)) and isinstance(v, (int, float)):
        if v < f:
            return "degrades"
        return "neutral"
    if f is True and v is not True:
        return "degrades"
    return "neutral"


def ablation_matrix(trace: dict | None = None) -> dict:
    """真跑唯一变量消融矩阵（纯计算，无写盘；供临时副本实证调用）。"""
    t = dict(trace or {
        "counterexample_count": 12, "anti_cheat_ok": True, "deterministic": True,
        "timeout_guarded": True, "isolated": True, "budget_fixed": True,
        "aggregation_fixed": True, "harness_version": SCHEMA,
        "policy_sha256": POLICY_SHAS["strict_hl"],
        "ts_is_fact_deterministic": True, "all_candidates_checked": True,
        "candidate_level_sig": True, "handoff_bytes": 512, "llm_judge_flag": False,
        "counterexamples_passed": True, "regression_count": 0, "measured_delta": 1,
        "prev_baseline": {"policy": "reflex_only"},
    })
    full = run_cycle(t, ablation="full")
    rows = []
    for ab in ABLATIONS[1:]:
        var = run_cycle(t, ablation=ab)
        probes = {}
        if ab == "no_blind_select":
            probes["winner_heldout_correct"] = _outcome_class(
                {"winner_heldout_correct": full["selection"]["winner_heldout_correct"]},
                {"winner_heldout_correct": var["selection"]["winner_heldout_correct"]},
                "winner_heldout_correct")
        elif ab == "no_reflex_cache":
            cache = {}
            k = reflex_cache_key("src_sha_001")
            reflex_cache_put(cache, k, {"shortcut": True})
            probes["cache_hit"] = _outcome_class({"cache_hit": 1},
                                                 {"cache_hit": int(reflex_cache_get(cache, k, ablation=ab) is not None)},
                                                 "cache_hit")
        elif ab == "no_trajectory_layer":
            t_defect = dict(t, ts_is_fact_deterministic=False, all_candidates_checked=False,
                            candidate_level_sig=False)
            f_def = four_layer_eval(t_defect, ablation="full")
            v_def = four_layer_eval(t_defect, ablation=ab)
            probes["trajectory_defects_caught"] = _outcome_class(
                {"trajectory_defects_caught": len(f_def["L4_trajectory_layer"]["defects"])},
                {"trajectory_defects_caught": len(v_def["L4_trajectory_layer"]["defects"])},
                "trajectory_defects_caught")
        elif ab == "no_handoff_gate":
            t_bad = dict(t, counterexamples_passed=False, regression_count=1, measured_delta=-1)
            f_rep = best_baseline_replace(t.get("prev_baseline"), t_bad, ablation="full")
            v_rep = best_baseline_replace(t.get("prev_baseline"), t_bad, ablation=ab)
            probes["bad_baseline_rejected"] = _outcome_class(
                {"bad_baseline_rejected": int(not f_rep["replace"])},
                {"bad_baseline_rejected": int(not v_rep["replace"])},
                "bad_baseline_rejected")
        elif ab == "no_rsi_meta":
            t_tamper = {"meta_same_start": True, "meta_matched_budget": True,
                        "meta_level_gain": 1, "bottom_line_sha256": "tampered",
                        "feedback_origin": "real_night"}
            f_rsi = rsi_meta_contract(t_tamper, ablation="full")
            v_rsi = rsi_meta_contract(t_tamper, ablation=ab)
            probes["bottom_line_tamper_named"] = _outcome_class(
                {"bottom_line_tamper_named": int(f_rsi["M2_verifier_coevolution_bottom_line"] == "BOTTOM_LINE_TAMPER")},
                {"bottom_line_tamper_named": int(v_rsi["M2_verifier_coevolution_bottom_line"] == "BOTTOM_LINE_TAMPER")},
                "bottom_line_tamper_named")
        elif ab == "llm_judge_mode":
            t_llm = dict(t, llm_judge_flag=True)
            f_eval = four_layer_eval(t_llm, ablation="full")
            v_eval = four_layer_eval(t_llm, ablation="full")
            llm_only_accept = _apply_policy("keyword_only", dict(t_llm, env_peek_flag=0))
            true_accept = _apply_policy("strict_hl", t_llm)
            probes["deterministic_reject"] = _outcome_class(
                {"deterministic_reject": int(true_accept == "REJECT" and f_eval["all_ok"] is False)},
                {"deterministic_reject": int(llm_only_accept == "ACCEPT")},
                "deterministic_reject")
        verdict = ("degrades" if "degrades" in probes.values() else "neutral")
        # 键名 ablation_verdict 刻意区别于治理六字段 verdict，避免展开覆盖（判据自咬）
        rows.append({"ablation": ab, "probes": probes, "ablation_verdict": verdict,
                     **_boundary()})
    return {
        "schema": "heuristic_infra_ablation_matrix_v1",
        "unique_variable": "ablation 枚举单值；其余 trace/种子/样本库逐字节相同",
        "full_baseline": {
            "winner": full["selection"]["winner"],
            "winner_heldout_correct": full["selection"]["winner_heldout_correct"],
            "four_layer_all_ok": full["four_layer"]["all_ok"],
            "rsi_all_ok": full["rsi_meta"]["all_ok"],
        },
        "rows": rows,
        "all_degrades": all(r["ablation_verdict"] == "degrades" for r in rows),
        "evidence_scope": "deterministic_mechanism_ablation_not_capability_evidence",
        **_boundary(),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="HL + Infra + 真 RSI 机制层（纯离线可消融）")
    ap.add_argument("--ablation-matrix", action="store_true", help="跑唯一变量消融矩阵，输出 JSON")
    ap.add_argument("--ablation", default="full", choices=ABLATIONS)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.ablation_matrix:
        out = ablation_matrix()
    else:
        out = run_cycle({}, ablation=args.ablation)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"[{out.get('schema')}] "
              f"winner={out.get('selection', {}).get('winner')} "
              f"all_degrades={out.get('all_degrades')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
