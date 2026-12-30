#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L4 提案真实两臂差分执行器（用户裁定 2026-12-30「推进L4 真实两臂差分的凭据与授权」）。

分析前锁：audit_constraint_weekly_20261228/l4_proposal_heldout/prereg.json（fc160ccb）
协议：同目录 protocol.json（digest 7d74efa2d2aaf739，由 tools/proposal_heldout_eval.py 生成）。
范式继承：tools/skill_ablation26.py（§4S840 真实 LLM 消融先例）。

设计（prereg 固化）：
- 单元 = 折（4）× held-out 缺陷任务（12）× 两臂 = 96 次调用；
- baseline：缺陷任务文本；treatment：同任务 + 该折提案 mechanism 文本（先例同款
  guidance 拼接）；同模型 deepseek-flash、temperature 0、单样本，失败如实记 failed
  不补跑择优；
- 评分：确定性词面覆盖（缺陷文本 CJK 2-gram + 拉丁 ≥4 词元在输出中的命中率，
  纯函数）为主证据；单位差分 = treatment − baseline；
- 凭据：仅经 tools/vendor_proposer.py 既有通道（key 只读入内存，不打印不入仓不入留痕）；
- 回执：receipts/<fold>__<task>__<arm>.json，含 prompt/response SHA、http、latency；
- 结果 advisor-only：不写 KB、不翻 verdict、不进判定链、不自动采纳（采纳须用户终局裁定）。

用法：
  python3.11 tools/l4_execute.py --limit 1     # 冒烟（1 个单元两臂）
  python3.11 tools/l4_execute.py --full        # 全量 96 调用
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import vendor_proposer as VP  # noqa: E402

AUDIT = ROOT / "audit_constraint_weekly_20261228/l4_proposal_heldout"
RECEIPTS = AUDIT / "receipts"
PROTOCOL_PATH = AUDIT / "protocol.json"

EXECUTOR_MODEL = "deepseek-flash"
EXECUTOR_MAX_TOKENS = 16384
EXECUTOR_TIMEOUT = 180.0
WORKERS = 8
CJK2 = re.compile(r"[\u4e00-\u9fff]{2}")
LAT4 = re.compile(r"[a-zA-Z]{4,}")
SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def coverage(task_text: str, output: str) -> float:
    """确定性词面覆盖：任务文本的 CJK 2-gram 与拉丁 ≥4 词元在输出中的命中率。"""
    toks = set(CJK2.findall(task_text)) | {w.lower() for w in LAT4.findall(task_text)}
    if not toks:
        return 1.0
    low = output.lower()
    hit = sum(1 for t in toks if t.lower() in low)
    return round(hit / len(toks), 4)


TASK_TMPL = (
    "You are a senior engineering reviewer. Below is a real recorded defect from a "
    "software repository's defect ledger.\n\n"
    "--- defect task ---\n{task}\n--- end of defect task ---\n\n"
    "Produce a concise remediation plan: root-cause hypothesis, the earliest "
    "check that could have caught it (shift-left), and a red→green verification "
    "outline. Answer in the same language as the defect text."
)

GUIDANCE_TMPL = (
    task_tmpl + "\n\n--- proposal guidance ---\n{mech}\n--- end of proposal guidance ---\n\n"
    "Consider the proposal guidance above where it applies to this task."
    if False else
    "{base}\n\n--- proposal guidance ---\n{mech}\n--- end of proposal guidance ---\n\n"
    "Consider the proposal guidance above where it applies to this task."
)


def _chat(prompt: str) -> dict:
    r = VP.propose(prompt, channel="deepseek", model=EXECUTOR_MODEL,
                   purpose="l4_proposal_heldout", timeout=EXECUTOR_TIMEOUT,
                   max_tokens=EXECUTOR_MAX_TOKENS)
    return {"status": r["status"], "http": r["http"], "error": r["error"],
            "model": r["model"], "latency_sec": r["latency_sec"],
            "finish_reason": r.get("finish_reason"), "usage": r.get("usage"),
            "text_source": r.get("text_source"),
            "prompt_sha256": r["prompt_sha256"], "prompt_chars": r["prompt_chars"],
            "response_sha256": _sha(r["text"]) if isinstance(r["text"], str) else None,
            "response_chars": len(r["text"]) if isinstance(r["text"], str) else 0,
            "text": r["text"] if r["status"] == "ok" else None}


def run_unit(fold: str, task: dict, mechanisms: str) -> dict:
    base_prompt = TASK_TMPL.format(task=task["task_text"])
    treat_prompt = GUIDANCE_TMPL.format(base=base_prompt, mech=mechanisms)
    cb = _chat(base_prompt)
    ct = _chat(treat_prompt)
    out_b = cb.get("text") or ""
    out_t = ct.get("text") or ""
    unit = {
        "schema": "l4-heldout-unit/v1", "ts": _now(),
        "fold": fold, "task_id": task["task_id"],
        "arms": {
            "baseline": {**cb, "coverage": coverage(task["task_text"], out_b) if cb["status"] == "ok" else None},
            "treatment": {**ct, "coverage": coverage(task["task_text"], out_t) if ct["status"] == "ok" else None},
        },
        "delta_coverage": (coverage(task["task_text"], out_t) - coverage(task["task_text"], out_b))
                          if (cb["status"] == "ok" and ct["status"] == "ok") else None,
        "grading": "deterministic_lexical_coverage_primary_no_llm_grader",
        "in_judgement_chain": False, "auto_adopt_allowed": False, **SIX_FIELDS,
    }
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    rp = RECEIPTS / f"{fold}__{task['task_id']}.json"
    rp.write_text(json.dumps(unit, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"fold": fold, "task_id": task["task_id"], "ok": cb["status"] == "ok" and ct["status"] == "ok",
            "delta": unit["delta_coverage"], "receipt": rp.name}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="冒烟：只跑前 N 个单元")
    ap.add_argument("--full", action="store_true")
    a = ap.parse_args()
    proto = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    pool = proto["heldout_task_pool"]
    jobs = []
    for fd in proto["fold_details"]:
        mech = "\n".join(f"- [{k}] {v}" for k, v in fd["mechanisms"].items())
        for t in pool:
            jobs.append((fd["fold"], t, mech))
    if a.limit:
        jobs = jobs[:a.limit]
    t0 = time.time()
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(run_unit, f, t, m): (f, t["task_id"]) for f, t, m in jobs}
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            r = fut.result()
            results.append(r)
            done += 1
            if done % 8 == 0 or done == len(jobs):
                print(f"progress {done}/{len(jobs)} elapsed={round(time.time()-t0,1)}s", flush=True)
    ok = [r for r in results if r["ok"]]
    deltas = [r["delta"] for r in ok if r["delta"] is not None]
    summary = {
        "schema": "l4-heldout-summary/v1", "ts": _now(),
        "protocol_digest": proto["protocol_digest"],
        "executor": EXECUTOR_MODEL, "temperature": 0.0, "single_sample": True,
        "units_total": len(jobs), "units_ok": len(ok), "units_failed": len(jobs) - len(ok),
        "delta_mean": round(sum(deltas) / len(deltas), 4) if deltas else None,
        "delta_min": min(deltas) if deltas else None,
        "delta_max": max(deltas) if deltas else None,
        "by_fold": {f: round(sum(r["delta"] for r in ok if r["fold"] == f and r["delta"] is not None) /
                             max(1, sum(1 for r in ok if r["fold"] == f and r["delta"] is not None)), 4)
                    for f in sorted({r["fold"] for r in results})},
        "failed_units": [f"{r['fold']}__{r['task_id']}" for r in results if not r["ok"]],
        "elapsed_sec": round(time.time() - t0, 1),
        "note": "advisor-only：不写 KB、不进判定链、不自动采纳；采纳须用户终局裁定",
        "in_judgement_chain": False, "auto_adopt_allowed": False, **SIX_FIELDS,
    }
    out_p = AUDIT / ("summary_smoke.json" if a.limit else "summary.json")
    out_p.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    h = _sha(out_p.read_text(encoding="utf-8"))
    (str(out_p) + ".sha256").endswith("x")  # no-op
    (AUDIT / (out_p.name + ".sha256")).write_text(
        hashlib.sha256(out_p.read_bytes()).hexdigest() + "  " + out_p.name + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in
                      ("units_total", "units_ok", "units_failed", "delta_mean",
                       "by_fold", "elapsed_sec")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
