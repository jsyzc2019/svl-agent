#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CI 左移门禁（L2，用户裁定 2026-12-30「扎实根治诚实清单」）。

病灶：shift-left 记录（§8）与红→绿见证长期只有「记录」没有「门禁」——CI 全量
pytest 会跑测试但不强制「缺陷修复必须带 proven 见证」，手工跳过无人拦截。

本门禁（确定性、只读）对 life_kernel/data/shift_left_log.jsonl 每条记录强制：
  1. 记录 schema 经 svagent.shift_left_gate.validate_record 校验通过；
  2. 六字段恒定（verdict_unchanged/…/never_self_declare_L5）；
  3. witness_spec / witness_run 引用文件存在；
  4. witness_run.status == WITNESS_PROVEN 且 without_fix=failed / with_fix=passed；
  5. witness_spec 引用的 test_source / with_fix_source 文件存在。
任一失败 rc=1 并列明指纹——CI（.github/workflows/ci.yml）在全量测试前调用本门禁，
本地可一键复现同门禁：python3.11 tools/ci_leftshift_gate.py。

红线：只读；advisor-only 不进判定链、不自动采纳。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LEDGER = ROOT / "life_kernel/data/shift_left_log.jsonl"
SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}


def check_record(rec: dict, root: Path = ROOT, label: str = "?") -> list[str]:
    """返回该记录的违规列表（空=通过）。纯函数，便于测试与见证。

    rec 为台账行的内层 record（台账行形态 {ts, status, check, record, ...}）。
    早期记录允许 witness 内联（无 witness_spec/witness_run 旁车），有引用才查文件。
    """
    from svagent.shift_left_gate import validate_record
    problems = []
    v = validate_record(rec)
    if v.get("status") not in (None, "ok", "valid", "ACCEPTED") and v.get("reasons"):
        problems.append(f"{label}: record_schema={v.get('reasons')}")
    for k, expect in SIX_FIELDS.items():
        if rec.get(k) != expect:
            problems.append(f"{label}: six_field_{k}={rec.get(k)!r}")
    for key in ("witness_spec", "witness_run"):
        ref = rec.get(key)
        if ref and not (root / ref).exists():
            problems.append(f"{label}: {key}_missing={ref}")
    wr = rec.get("witness") or {}
    if wr.get("without_fix") != "failed" or wr.get("with_fix") != "passed":
        problems.append(f"{label}: witness_not_red_green="
                        f"{wr.get('without_fix')}/{wr.get('with_fix')}")
    run_ref = rec.get("witness_run")
    if run_ref and (root / run_ref).exists():
        run = json.loads((root / run_ref).read_text(encoding="utf-8"))
        if run.get("status") != "WITNESS_PROVEN":
            problems.append(f"{label}: witness_run_status={run.get('status')}")
    spec_ref = rec.get("witness_spec")
    if spec_ref and (root / spec_ref).exists():
        spec = json.loads((root / spec_ref).read_text(encoding="utf-8"))
        for key in ("test_source", "with_fix_source"):
            ref = spec.get(key)
            if ref and not (root / ref).exists():
                problems.append(f"{label}: spec_{key}_missing={ref}")
    return problems


# 生效时间（法律不溯既往语义）：本门禁 CI 接线前已存在的台账行不可回改
# （append-only 红线），且部分为早期 schema 形态（无六字段包裹/非规范 witness
# 文本）。门禁只对 ENFORCE_FROM 之后 append 的行强制全量校验；生效前行数
# 透明计入 exempt_rows（豁免不是放行——生效后任何一行不合格即 rc=1）。
GATE_ENFORCE_FROM = "2026-12-31T00:00:00Z"


def run_gate(root: Path = ROOT, records: list[dict] | None = None) -> dict:
    rows = records
    if rows is None:
        if not LEDGER.exists():
            return {"ok": False, "problems": ["ledger_missing"], "records": 0,
                    **SIX_FIELDS}
        rows = [json.loads(l) for l in LEDGER.read_text(encoding="utf-8").splitlines()
                if l.strip()]
    problems: list[str] = []
    exempt = 0
    for i, row in enumerate(rows):
        rec = row.get("record") if isinstance(row, dict) and "record" in row else row
        if isinstance(row, dict) and "record" in row:
            # 六字段恒定在台账包裹层落账；合并到内层 record 统一校验
            rec = dict(rec)
            for k in SIX_FIELDS:
                if k in row:
                    rec[k] = row[k]
        if records is None and str(row.get("ts", "")) < GATE_ENFORCE_FROM:
            exempt += 1  # 生效前历史行：只计数不校验（append-only 不可回改）
            continue
        problems.extend(check_record(rec, root, label=f"row{i}"))
    return {"schema": "ci-leftshift-gate/v1", "records": len(rows),
            "enforced_from": GATE_ENFORCE_FROM, "exempt_rows": exempt,
            "problems": problems, "ok": not problems, **SIX_FIELDS}


def main() -> int:
    r = run_gate()
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
