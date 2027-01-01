from __future__ import annotations

"""ATTL — 历史旁车 attest 行 TTL 门禁（用户裁定 2026-12-31 G1，§4S897）。

来源：OpenFactory（github:AgentlyLabs/OpenFactory）answers 机制——团队答辩带
on 日期、180 天过期、到期自动回到 ask/fail（SPEC.md §5 一手）。
本仓对应物：audit_historical_sidecar_attestation_20261226/ 的事后字节见证
（ATTEST_BOUNDARY：post_hoc_sidecar_attestation_not_prelock_evidence）。
用户裁定：同意治理建议 G1——attest 行加 TTL，到期降级为「需复核」。

语义（诚实边界）：
- 只读评估，不改台账、不删条目、不回改历史行；
- 每条 attest 的生效日 = 条目 on（2026-12-31 后新补录条目携带），
  缺失时回退清单 captured_at（历史条目如实按批次日计）；
- ≤180 天 REAL；>180 天 EXPIRED_NEEDS_REATTEST（证据价值降级为待复核，
  不等于无效——旁车仍是当时的字节见证）；
- advisor-only：不进判定链，六字段恒定。
"""
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

SCHEMA = "attl-attest-ttl/v0"
TTL_DAYS = 180
DEFAULT_MANIFEST = "audit_historical_sidecar_attestation_20261226/sidecar_attestation_manifest.json"

SIX_FIELDS: Dict[str, Any] = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _parse_day(s: str) -> date | None:
    if not s or not _DATE_RE.match(s):
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def evaluate_attest_ttl(manifest: dict, now: date) -> Dict[str, Any]:
    """读时评估 attest 清单 TTL（确定性纯函数）。"""
    captured = _parse_day(str(manifest.get("captured_at", ""))[:10])
    entries = manifest.get("attested_files") or []
    out_entries: List[Dict[str, Any]] = []
    real = expired = invalid = 0
    for e in entries:
        if not isinstance(e, dict) or not e.get("target"):
            invalid += 1
            continue
        raw_on = str(e.get("on", ""))
        day = _parse_day(raw_on)
        if day is None and raw_on:
            # 明确携带但非法的 on → INVALID（OpenFactory 语义：假日期本身就是问题）
            invalid += 1
            out_entries.append({"target": e["target"], "status": "INVALID_DATE"})
            continue
        if day is None:
            day = captured  # 历史条目缺 on → 回退批次日（captured_at）
        if day is None:
            invalid += 1
            out_entries.append({"target": e["target"], "status": "INVALID_DATE"})
            continue
        age = (now - day).days
        status = "REAL" if age <= TTL_DAYS else "EXPIRED_NEEDS_REATTEST"
        if status == "REAL":
            real += 1
        else:
            expired += 1
        out_entries.append({"target": e["target"], "on": day.isoformat(),
                            "age_days": age, "status": status})
    return {
        "schema": SCHEMA,
        "ttl_days": TTL_DAYS,
        "now": now.isoformat(),
        "entries_total": len(out_entries),
        "real": real,
        "expired": expired,
        "invalid": invalid,
        "expired_targets": [e["target"] for e in out_entries if e["status"] == "EXPIRED_NEEDS_REATTEST"],
        "status": ("NO_ATTEST" if not out_entries else
                   "EXPIRED_PRESENT" if expired else "ALL_REAL"),
        "boundary": "post_hoc_sidecar_attestation_not_prelock_evidence；"
                    "EXPIRED=证据价值降级为需复核，非无效、不删条目",
        "six_fields": dict(SIX_FIELDS),
    }


def evaluate_file(manifest_rel: str = DEFAULT_MANIFEST,
                  root: Path | None = None,
                  now: date | None = None) -> Dict[str, Any]:
    r = root or Path(__file__).resolve().parents[1]
    mp = r / manifest_rel
    if not mp.is_file():
        return {"schema": SCHEMA, "status": "NO_ATTEST", "entries_total": 0,
                "real": 0, "expired": 0, "invalid": 0,
                "note": f"manifest 缺席: {manifest_rel}",
                "six_fields": dict(SIX_FIELDS)}
    manifest = json.loads(mp.read_text(encoding="utf-8"))
    if now is None:
        now = datetime.now(timezone.utc).date()
    return evaluate_attest_ttl(manifest, now)


def selfcheck() -> Dict[str, Any]:
    """可证伪自检：过期必检出、日期缺失回退 captured_at、无效条目如实计、六字段。"""
    today = date(2027, 6, 30)  # 固定时钟，确定性
    old = date(2026, 1, 1)
    recent = date(2027, 6, 1)
    m = {"captured_at": old.isoformat() + "T00:00:00Z", "attested_files": [
        {"target": "a/x.json", "on": recent.isoformat()},   # 新式带 on，REAL
        {"target": "b/y.json"},                              # 无 on → 回退 captured_at(old) → EXPIRED
        {"target": "c/z.json", "on": "not-a-date"},          # 非法 on → 回退失败 → INVALID
        "garbage",                                           # 非 dict → INVALID
    ]}
    r = evaluate_attest_ttl(m, today)
    det = {
        "counts": (r["real"], r["expired"], r["invalid"]) == (1, 1, 2),
        "expired_listed": r["expired_targets"] == ["b/y.json"],
        "status_flag": r["status"] == "EXPIRED_PRESENT",
        "ttl": r["ttl_days"] == 180,
        "six": all(r["six_fields"][k] is v for k, v in SIX_FIELDS.items()),
    }
    return {"flag": "ATTL_SELFCHECK_GREEN" if all(det.values()) else "ATTL_SELFCHECK_RED",
            "clean": all(det.values()), "detail": det, **SIX_FIELDS}


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--selfcheck":
        print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
        sys.exit(0 if selfcheck()["clean"] else 1)
    print(json.dumps(evaluate_file(), ensure_ascii=False, indent=2))
