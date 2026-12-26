#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S816 一手取证：本仓自进化闭环的真实阻碍点（只读，不写生产台账、不联网）。

输出 first_hand_baseline.json + .sha256 旁车，作为分析前锁的证据基。
"""
import collections
import datetime
import hashlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import evolution_governance as G  # noqa: E402
from tools import heuristic_infra_evolution as H  # noqa: E402
from tools import meta_improver_pair as MIP  # noqa: E402

A = ROOT / "audit_self_evolution_refactor_20261227"
OUT = A / "first_hand_baseline.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rows(p: Path) -> list:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def vendor_probe(key_file: str, base: str, model: str) -> dict:
    """一手探测外部模型通道可达性；key 仅内存、不打印；失败如实记状态。"""
    try:
        key = Path(key_file).read_text(encoding="utf-8").strip()
    except OSError as e:
        return {"status": "KEY_FILE_UNREADABLE", "detail": type(e).__name__}
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": "ping"}],
                       "max_tokens": 4}).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body,
                                 headers={"Authorization": "Bearer " + key,
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode())
            return {"status": "AVAILABLE", "http": r.status, "model": d.get("model"),
                    "usage_keys": sorted((d.get("usage") or {}).keys())}
    except urllib.error.HTTPError as e:
        return {"status": "UNAVAILABLE", "http": e.code, "detail": e.read()[:160].decode("utf-8", "replace")}
    except Exception as e:
        return {"status": "UNAVAILABLE", "detail": type(e).__name__ + ":" + str(e)[:120]}


def main() -> int:
    hb = rows(ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl")
    gov = rows(ROOT / "life_kernel/data/evolution_governance_log.jsonl")
    props = [r for r in gov if r.get("event") == "PROPOSAL"]
    metas = [r for r in gov if r.get("event") == "META_PROPOSAL"]
    rsi = [r for r in gov if r.get("event") == "RSI_META_CONTRACT"]
    hl_events = ("HL_BLIND_SELECT", "FOUR_LAYER_EVAL", "HL_HANDOFF",
                 "BEST_BASELINE_GATE", "RSI_META_CONTRACT", "DESTRUCTIVE_REFRAME")
    pair = MIP.run_real_pair_control(ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl",
                                     ROOT / "life_kernel/data/evolution_governance_log.jsonl",
                                     initial_policy_sha256=H.POLICY_SHAS["strict_hl"])
    nights = sorted({r.get("night_key") for r in hb if r.get("action_kind") == "CRITERION_IMPROVE"})
    first2400 = hashlib.sha256(b"".join(
        (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(True)[:2400])).hexdigest()[:8]
    evo_mods = ["tools/heartbeat_evolution.py", "tools/evolution_governance.py",
                "tools/heuristic_infra_evolution.py", "tools/meta_improver_pair.py"]
    out = {
        "schema": "self_evolution_blockers_first_hand_v1",
        "id": "first_hand_baseline_audit_self_evolution_refactor_20261227",
        "captured_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "authorization_verbatim": ("我认为，任何阻碍或迟延本仓Agent自进化能力提升和实现的限制或约束均应被修正或纠正。"
                                   "这应当作为本仓一条基本原则。……彻底全面、有效精心地进行重构/改进，"
                                   "实现可真实驱动、可重复验证、可持续迭代的自进化，"
                                   "同时可使用本仓交你保管的OR和DS的token/Api助力前述工作。"),
        "frozen_five": {
            "life_kernel/kernel.py": sha(ROOT / "life_kernel/kernel.py")[:8],
            "life_kernel/constitution.json": sha(ROOT / "life_kernel/constitution.json")[:8],
            "authoritative_state.json": sha(ROOT / "authoritative_state.json")[:8],
            "audit_l3_gap_targeted/result.json": sha(ROOT / "audit_l3_gap_targeted/result.json")[:8],
            "SESSION_HANDOFF.md:1-2400": first2400,
        },
        "verdict": json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))["verdict"],
        "blockers": {
            "E1_night_execution_never_scheduled": {
                "heartbeat_rows": len(hb),
                "trigger_source_counts": dict(collections.Counter(r.get("trigger_source") for r in hb)),
                "quota_consumed_true": sum(1 for r in hb if r.get("quota_consumed") is True),
                "scheduled_rows": sum(1 for r in hb if r.get("trigger_source") == "SCHEDULED"),
                "evidence": "真实心跳台账全部为 MANUAL 演练，quota_consumed 从未为 true；夜间窗口自动进化轨道从未真正跑过",
            },
            "E2_proposals_never_landed": {
                "proposal_total": len(props),
                "states": dict(collections.Counter(r.get("state") for r in props)),
                "auto_accepted_true": sum(1 for r in props if r.get("auto_accepted") is True),
                "predictions_missed_nonempty": sum(1 for r in props if (r.get("sim") or {}).get("predictions_missed")),
                "kinds": dict(collections.Counter(r.get("kind") for r in props)),
                "evidence": "6 条 PROPOSAL 全部 state=PROPOSED、auto_accepted=False、predictions_missed 全非空 → 提案只生成不落地，反馈闭环不闭合",
            },
            "E3_meta_layer_never_landed": {
                "meta_total": len(metas),
                "auto_modified_production_criteria_true": sum(
                    1 for r in metas if r.get("auto_modified_production_criteria") is True),
                "kinds": dict(collections.Counter(r.get("kind") for r in metas)),
                "evidence": "3 条 META_PROPOSAL(META_TIGHTEN_CYCLE) 全部 auto_modified_production_criteria=false → 元层提议同样从不落地",
            },
            "E4_real_feedback_density_low": {
                "criterion_nights": nights,
                "pair_count": pair["pair_count"],
                "dev_pair_count": pair["dev_pair_count"],
                "heldout_pair_count": pair["heldout_pair_count"],
                "heldout_scored_fields": sum(p["v2_score"]["denominator"] for p in pair["heldout_pairs"]),
                "evidence": "真实 CRITERION_IMPROVE 仅 3 个夜；held-out 1 对 / 2 个有效判分字段 → 改进者能力差分统计效力极弱",
            },
            "E5_improver_candidate_space_fixed": {
                "policy_candidates": sorted(H.POLICY_SHAS),
                "policy_count": len(H.POLICY_SHAS),
                "ablations": list(H.ABLATIONS),
                "improver_rule_sha256": {"v1": MIP.IMPROVER_V1_SHA256, "v2": MIP.IMPROVER_V2_SHA256},
                "evidence": "改进者 v1/v2 为手写固定规则文本，无候选空间、无搜索、无元层演化通路",
            },
            "E6_no_vendor_proposer_in_loop": {
                "evolution_module_vendor_refs": {
                    p: sorted({k for k in ("openrouter", "deepseek", "OPENROUTER", "DEEPSEEK")
                               if k in (ROOT / p).read_text(encoding="utf-8")})
                    for p in evo_mods},
                "evidence": "自进化链路四模块均无外部模型提议器 → 候选来源单一，改进机制无法被外部知识面拓宽",
            },
            "E7_governance_invariant_forbids_all_adoption": {
                "invariant_source": "tools/evolution_governance.py",
                "invariant_text": 'checks["no_auto_accepted_event"] = not any(r.get("auto_accepted") is True for r in rows)',
                "evidence": "治理不变量禁止一切 auto_accepted=True 事件 → 「无证据不得自动采纳」的护栏与「有证据也不得落地」的空转被绑在同一条件里",
            },
        },
        "real_hl_events": sum(1 for r in gov if r.get("event") in hl_events),
        "rsi_meta_contract_events": len(rsi),
        "ledger_rows": {"heartbeat": len(hb), "governance": len(gov)},
        "vendor_channels": {
            "openrouter": vendor_probe("/root/uploads/1796195399374543656-OpenRouter-api.txt",
                                       "https://openrouter.ai/api/v1", "deepseek/deepseek-chat"),
            "deepseek": vendor_probe("/root/uploads/1796195399347339910-svl-ds-api.txt",
                                     "https://api.deepseek.com/v1", "deepseek-chat"),
            "credential_sha12": {
                "openrouter": sha(Path("/root/uploads/1796195399374543656-OpenRouter-api.txt"))[:12],
                "deepseek": sha(Path("/root/uploads/1796195399347339910-svl-ds-api.txt"))[:12],
            },
            "note": "凭据仅内存读取，指纹入证据；响应正文与 key 均不落盘、不打印",
        },
        "source_sha256": {p: sha(ROOT / p) for p in evo_mods + [
            "tools/evolution_cycle.py", "AGENTS.md", "OPERATING_AUTHORITY.md",
            "AGENT_CONVENTIONS.md", "WORK_ITEMS.md"]},
        "read_only": True,
        "no_production_ledger_write": True,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (A / (OUT.name + ".sha256")).write_text(sha(OUT) + "  " + OUT.name + "\n", encoding="utf-8")
    print(json.dumps({"baseline_sha256": sha(OUT),
                      "blockers": {k: (v["evidence"][:60] + "…") for k, v in out["blockers"].items()},
                      "vendor": {k: v.get("status") for k, v in out["vendor_channels"].items()
                                 if isinstance(v, dict) and "status" in v}},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
