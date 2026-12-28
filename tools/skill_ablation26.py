#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S840 addyosmani/agent-skills 26 个 skill 的真实 LLM 行为消融实验。

分析前锁：audit_skill_ablation26_20261228/prereg.json（SHA256 62cd6227…）。
一手材料：audit_skill_ablation26_20261228/agent_skills_evidence/（193+ 份 skills/、
evals/cases、evals/fixtures，逐文件 .sha256 旁车）。

设计（prereg 固化）：
- 全部 45 条 eval × 两臂：baseline（任务+fixture，无 skill 文本）vs treatment
  （baseline + 完整 SKILL.md + 遵循指示）；同一模型 deepseek-flash、temperature 0、
  单样本，失败如实记 failed 不补跑择优。
- 评分：确定性词面覆盖（expectation ≥4 字母词元命中率，纯函数）为主证据；
  deepseek-chat 逐 expectation pass/partial/fail 评级仅作 advisor，不进判定链。
- 凭据：仅经 tools/vendor_proposer.py 既有通道（key 只读入内存，不打印不入仓）。
- 回执：每单元 receipts/*.json，含 prompt_sha256/response_sha256/http/latency/status。

诚实边界：单轮 chat completion，无工具执行、无容器、无多轮 agent 循环，与上游
Tier-3 全 agent 运行不同；grader 与 executor 同厂商（异版本），独立性有限，如实披露。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import vendor_proposer as VP  # noqa: E402

AUDIT = ROOT / "audit_skill_ablation26_20261228"
EVIDENCE = AUDIT / "agent_skills_evidence"
RECEIPTS = AUDIT / "receipts"

EXECUTOR_MODEL = "deepseek-flash"
GRADER_MODEL = "deepseek-chat"
EXECUTOR_MAX_TOKENS = 16384  # deepseek-flash 为推理型：reasoning_content 先耗 token，预算须覆盖完整思考+成品
GRADER_MAX_TOKENS = 2048
EXECUTOR_TIMEOUT = 180.0
GRADER_TIMEOUT = 120.0

STOPWORDS = frozenset("""
the a an and or of to in on for with by is are be been was were that this these those
it its as at from into than then so such not no nor but if when while can could should
would may might must will shall do does did done has have had having you your we our
they their he she his her them us each other any all some every which who whom whose
what where why how also more most less least very just only even still yet about
""".split())


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _lexical_coverage(expectation: str, output: str) -> float:
    """确定性词面覆盖：expectation 的 ≥4 字母词元（去停用词）在输出中的命中率。"""
    words = {w for w in re.findall(r"[a-z]{4,}", expectation.lower()) if w not in STOPWORDS}
    if not words:
        return 1.0
    out_low = output.lower()
    hit = sum(1 for w in words if w in out_low)
    return round(hit / len(words), 4)


def _load_case(name: str) -> dict:
    p = EVIDENCE / f"evals__cases__{name}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def _load_skill_text(skill: str) -> str:
    p = EVIDENCE / f"skills__{skill}__SKILL.md"
    if not p.is_file():
        raise FileNotFoundError(str(p))
    return p.read_text(encoding="utf-8")


def _fixture_files(entry: str) -> list[tuple[str, Path]]:
    """eval.files 条目是 fixture 路径或 fixture 目录名（上游 evals/fixtures/<entry>）。

    证据目录中路径已被压平为 evals__fixtures__<a>__<b>__…；目录条目展开为其中全部文件，
    返回 (相对路径, Path) 列表，相对路径用 '/' 还原真实层级。
    """
    flat = entry.replace("/", "__")
    exact = EVIDENCE / f"evals__fixtures__{flat}"
    if exact.is_file():
        return [(entry, exact)]
    prefix = f"evals__fixtures__{flat}__"
    out = []
    for p in sorted(EVIDENCE.glob(prefix + "*")):
        if p.name.endswith(".sha256") or not p.is_file():
            continue
        rel_parts = p.name[len(prefix):].split("__")
        out.append((entry + "/" + "/".join(rel_parts), p))
    if not out:
        raise FileNotFoundError(f"no fixture matched entry: {entry!r}")
    return out


def _build_task_prompt(eval_item: dict) -> str:
    parts = [eval_item["prompt"], ""]
    for i, entry in enumerate(eval_item.get("files") or [], 1):
        for j, (rel, path) in enumerate(_fixture_files(entry), 1):
            text = path.read_text(encoding="utf-8", errors="replace")
            label = f"project file {i}.{j}: {rel}" if _is_dir_entry(entry, len(_fixture_files(entry))) else f"project file {i}: {rel}"
            parts.append(f"--- {label} ---")
            parts.append(text)
            parts.append("")
    parts.append("Produce your complete work product for the task above.")
    return "\n".join(parts)


def _is_dir_entry(entry: str, n: int) -> bool:
    return n > 1


def _build_arm_prompt(task_prompt: str, skill_text: str | None) -> str:
    if skill_text is None:
        return task_prompt
    return (task_prompt.rstrip()
            + "\n\n--- skill guidance (SKILL.md) ---\n\n"
            + skill_text.strip()
            + "\n\n--- end of skill guidance ---\n\n"
              "Follow the skill guidance above where it applies to this task.")


def _chat(channel: str, model: str, prompt: str, *, max_tokens: int,
          timeout: float) -> dict:
    """经 vendor_proposer 通道调用；返回收窄后的回执（不含 key）。"""
    r = VP.propose(prompt, channel=channel, model=model,
                   purpose="skill_ablation26", timeout=timeout, max_tokens=max_tokens)
    return {
        "status": r["status"], "http": r["http"], "error": r["error"],
        "model": r["model"], "latency_sec": r["latency_sec"],
        "finish_reason": r.get("finish_reason"),
        "usage": r.get("usage"),
        "text_source": r.get("text_source"),
        "prompt_sha256": r["prompt_sha256"], "prompt_chars": r["prompt_chars"],
        "response_sha256": _sha(r["text"]) if isinstance(r["text"], str) else None,
        "response_chars": len(r["text"]) if isinstance(r["text"], str) else 0,
        "text": r["text"] if r["status"] == "ok" else None,
    }


def _grade(expectations: list[str], output: str) -> dict:
    """advisor 评分：deepseek-chat 逐 expectation pass/partial/fail；解析失败如实记录。"""
    rubric = "\n".join(f"{i}. {e}" for i, e in enumerate(expectations, 1))
    prompt = (
        "You are grading an AI assistant's work product against an official rubric.\n"
        "For EACH rubric item, output one JSON object in a JSON array:\n"
        '{"index": <1-based>, "verdict": "pass"|"partial"|"fail", "reason": "<=12 words"}\n'
        "Grade strictly on the rubric text. Output ONLY the JSON array.\n\n"
        f"RUBRIC:\n{rubric}\n\nWORK PRODUCT:\n{output[:16000]}")
    call = _chat("deepseek", GRADER_MODEL, prompt,
                 max_tokens=GRADER_MAX_TOKENS, timeout=GRADER_TIMEOUT)
    out = {
        "advisor_model": GRADER_MODEL,
        "advisor_role": "advisor_only_not_in_judgement_chain",
        "http": call["http"], "latency_sec": call["latency_sec"],
        "prompt_sha256": call["prompt_sha256"],
        "status": call["status"], "error": call["error"],
    }
    if call["status"] != "ok" or not isinstance(call["text"], str):
        out["verdicts"] = None
        out["parse"] = "grader_failed"
        return out
    m = re.search(r"\[.*\]", call["text"], re.S)
    if not m:
        out["verdicts"] = None
        out["parse"] = "no_json_array"
        return out
    try:
        arr = json.loads(m.group(0))
    except json.JSONDecodeError:
        out["verdicts"] = None
        out["parse"] = "invalid_json"
        return out
    verdicts = {}
    ok = True
    for item in arr if isinstance(arr, list) else []:
        if (isinstance(item, dict) and isinstance(item.get("index"), int)
                and item.get("verdict") in ("pass", "partial", "fail")):
            verdicts[item["index"]] = item["verdict"]
        else:
            ok = False
    if not ok or len(verdicts) != len(expectations):
        out["verdicts"] = verdicts or None
        out["parse"] = "incomplete"
        return out
    out["verdicts"] = verdicts
    out["parse"] = "ok"
    return out


def _score(verdicts: dict | None, n: int) -> float | None:
    if not verdicts:
        return None
    weight = {"pass": 1.0, "partial": 0.5, "fail": 0.0}
    return round(sum(weight[v] for v in verdicts.values()) / max(n, 1), 4)


def run_unit(skill: str, eval_item: dict) -> dict:
    """单个 eval 单元：两臂执行 + 两臂评分 + 词面覆盖。"""
    expectations = eval_item["expectations"]
    task_prompt = _build_task_prompt(eval_item)
    skill_text = _load_skill_text(skill)
    unit = {
        "schema": "skill-ablation-unit/v1",
        "ts": _now(), "skill": skill, "eval_id": eval_item["id"],
        "kind": eval_item.get("kind", "execution"),
        "n_expectations": len(expectations),
        "arms": {},
    }
    for arm, skill_payload in (("baseline", None), ("treatment", skill_text)):
        prompt = _build_arm_prompt(task_prompt, skill_payload)
        call = _chat("deepseek", EXECUTOR_MODEL, prompt,
                     max_tokens=EXECUTOR_MAX_TOKENS, timeout=EXECUTOR_TIMEOUT)
        output = call["text"] or ""
        lex = [_lexical_coverage(e, output) for e in expectations]
        grade = _grade(expectations, output) if output else {
            "advisor_model": GRADER_MODEL, "advisor_role": "advisor_only_not_in_judgement_chain",
            "verdicts": None, "parse": "no_output", "status": call["status"]}
        unit["arms"][arm] = {
            "call": {k: call[k] for k in ("status", "http", "error", "model",
                                          "latency_sec", "finish_reason", "usage",
                                          "text_source", "prompt_sha256",
                                          "prompt_chars", "response_sha256",
                                          "response_chars")},
            "output": output,
            "lexical_coverage_mean": round(sum(lex) / len(lex), 4) if lex else None,
            "lexical_coverage_per_expectation": lex,
            "judge_pass_rate": _score(grade.get("verdicts"), len(expectations)),
            "grade": grade,
        }
    b, t = unit["arms"]["baseline"], unit["arms"]["treatment"]
    unit["delta"] = {
        "judge_pass_rate": (None if t["judge_pass_rate"] is None or b["judge_pass_rate"] is None
                            else round(t["judge_pass_rate"] - b["judge_pass_rate"], 4)),
        "lexical_coverage_mean": (None if t["lexical_coverage_mean"] is None
                                  or b["lexical_coverage_mean"] is None
                                  else round(t["lexical_coverage_mean"] - b["lexical_coverage_mean"], 4)),
    }
    unit["unit_status"] = ("ok" if all(unit["arms"][a]["call"]["status"] == "ok"
                                       for a in ("baseline", "treatment"))
                           else "failed")
    return unit


def _plan() -> list[dict]:
    plan = []
    for p in sorted(EVIDENCE.glob("evals__cases__*.json")):
        skill = json.loads(p.read_text(encoding="utf-8"))["skill_name"]
        case = _load_case(skill)
        for ev in case["evals"]:
            plan.append((skill, ev))
    return plan


def run(workers: int = 5, limit: int | None = None) -> dict:
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    plan = _plan()
    if limit:
        plan = plan[:limit]
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(run_unit, s, e): (s, e) for s, e in plan}
        for fut in concurrent.futures.as_completed(futs):
            s, e = futs[fut]
            key = f"{s}__eval{e['id']}"
            try:
                unit = fut.result()
            except Exception as exc:  # 不伪造：异常如实落盘
                unit = {"schema": "skill-ablation-unit/v1", "ts": _now(),
                        "skill": s, "eval_id": e["id"], "unit_status": "exception",
                        "error": type(exc).__name__ + ":" + str(exc)[:200],
                        "verdict_unchanged": True, "consumed": False,
                        "is_gate_verdict": False, "ambient_still_zero": True,
                        "enters_verdict": False, "never_self_declare_L5": True,
                        "auto_accepted": False, "auto_adopt_allowed": False}
            (RECEIPTS / f"{key}.json").write_text(
                json.dumps(unit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            results[key] = unit["unit_status"]
            print("UNIT", key, unit["unit_status"], flush=True)
    return results


def summarize() -> dict:
    """读回执构建汇总（确定性纯函数）。"""
    rows = []
    for p in sorted(RECEIPTS.glob("*.json")):
        u = json.loads(p.read_text(encoding="utf-8"))
        if u.get("schema") != "skill-ablation-unit/v1" or u.get("unit_status") not in ("ok", "failed"):
            continue
        b, t = u["arms"]["baseline"], u["arms"]["treatment"]
        rows.append({
            "skill": u["skill"], "eval_id": u["eval_id"], "kind": u["kind"],
            "status": u["unit_status"],
            "baseline_judge": b["judge_pass_rate"], "treatment_judge": t["judge_pass_rate"],
            "baseline_lex": b["lexical_coverage_mean"], "treatment_lex": t["lexical_coverage_mean"],
            "delta_judge": u["delta"]["judge_pass_rate"],
            "delta_lex": u["delta"]["lexical_coverage_mean"],
        })
    ok = [r for r in rows if r["status"] == "ok"]

    def _mean(vals):
        vals = [v for v in vals if v is not None]
        return round(sum(vals) / len(vals), 4) if vals else None

    per_skill = {}
    for r in ok:
        per_skill.setdefault(r["skill"], []).append(r)
    skill_summary = {}
    for s, rs in sorted(per_skill.items()):
        dj = [r["delta_judge"] for r in rs if r["delta_judge"] is not None]
        dl = [r["delta_lex"] for r in rs if r["delta_lex"] is not None]
        skill_summary[s] = {
            "evals": len(rs),
            "delta_judge_mean": _mean(dj), "delta_lex_mean": _mean(dl),
            "wins": sum(1 for x in dj if x > 0), "ties": sum(1 for x in dj if x == 0),
            "losses": sum(1 for x in dj if x < 0),
        }
    dj_all = [r["delta_judge"] for r in ok if r["delta_judge"] is not None]
    summary = {
        "schema": "skill-ablation26-summary/v1",
        "ts": _now(),
        "units_total": len(rows),
        "units_ok": len(ok),
        "units_failed": len(rows) - len(ok),
        "aggregate": {
            "baseline_judge_mean": _mean([r["baseline_judge"] for r in ok]),
            "treatment_judge_mean": _mean([r["treatment_judge"] for r in ok]),
            "baseline_lex_mean": _mean([r["baseline_lex"] for r in ok]),
            "treatment_lex_mean": _mean([r["treatment_lex"] for r in ok]),
            "delta_judge_mean": _mean(dj_all),
            "evals_with_treatment_win": sum(1 for x in dj_all if x > 0),
            "evals_tie": sum(1 for x in dj_all if x == 0),
            "evals_with_treatment_loss": sum(1 for x in dj_all if x < 0),
        },
        "per_skill": skill_summary,
        "rows": rows,
        "honest_limits": [
            "单轮 chat completion，无工具执行/无容器/无多轮 agent 循环，与上游 Tier-3 全 agent 运行不同",
            "executor=deepseek-flash、grader=deepseek-chat 同厂商异版本，评分独立性有限，grader 仅 advisor",
            "temperature=0 单样本，无重复采样方差估计",
            "failed/exception 单元如实计数，不补跑择优",
            "结果不进判定链、不自动采纳，终局裁定权归用户",
        ],
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
        "auto_accepted": False, "auto_adopt_allowed": False,
    }
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="agent-skills 26 skill 真实 LLM 行为消融")
    ap.add_argument("--run", action="store_true", help="执行实验（真实调用大模型）")
    ap.add_argument("--summarize", action="store_true", help="读回执构建汇总")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--limit", type=int, default=None, help="只跑前 N 个单元（冒烟）")
    ap.add_argument("--out", default=str(AUDIT / "summary_20261228.json"))
    args = ap.parse_args(argv)
    if args.run:
        run(workers=args.workers, limit=args.limit)
    if args.summarize:
        s = summarize()
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        agg = s["aggregate"]
        print("SUMMARY units_ok=", s["units_ok"], "failed=", s["units_failed"])
        print("judge base/treat=", agg["baseline_judge_mean"], agg["treatment_judge_mean"],
              "delta=", agg["delta_judge_mean"])
        print("win/tie/loss=", agg["evals_with_treatment_win"], agg["evals_tie"],
              agg["evals_with_treatment_loss"])
    if not (args.run or args.summarize):
        ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
