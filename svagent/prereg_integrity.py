"""预注册完整性守卫（§4S214 / 安全档 S2）。

只读扫描仓库根目录所有 prereg_*.sha256 与 prereg_*.json.sha256 锁，
逐一校验声明哈希与源文件实算是否一致，输出结构化结果。

历史成因（一手核实 2026-11-30）：
- 44 个锁分两种命名：*.sha256（28 个带"哈希 + 源文件名"正文，
  其余为裸哈希）与 *.json.sha256（裸哈希）。
- 哈希口径分两种：
  ① 原始字节 sha256（如 prereg_constitution_advancement）；
  ② JSON 规范化 sha256：pop("sha256") 后 json.dumps(sort_keys=True)
     （如 prereg_affect_budget，其测试 test_01 即用此口径，56/56 绿）。
- 声明值可能是完整 64 位，也可能是前缀（如 prereg_audit_remediation
  存 12 位 2e4f8351bc89）——匹配判据为「声明值 == 实算值[:len(声明)]」。
- 守卫必须同时支持两种口径 + 前缀，否则会误报 DRIFT。

诚实边界：
- 本守卫只证「当前锁声明与源文件一致」，不证预注册先于实现，
  也不是外部时间锚（无第三方时间戳，无法自证未事后调参）。
- verdict 恒 GAP_INCONCLUSIVE/consumed=False/is_gate_verdict=False，
  不进任何门禁判定；Ambient=0；只读零出域。
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

VERDICT = "GAP_INCONCLUSIVE"


@dataclass
class LockCheck:
    lock: str
    source: str
    declared: str
    actual: str | None
    method: str          # raw | normalized | missing_source | no_match
    ok: bool


@dataclass
class PreregIntegrityVerdict:
    flag: str                       # PREREG_INTEGRITY_OK / PREREG_INTEGRITY_DRIFT
    total: int
    ok: int
    drift: int
    missing_source: int
    checks: list[LockCheck] = field(default_factory=list)
    verdict: str = VERDICT
    consumed: bool = False
    is_gate_verdict: bool = False
    ambient_still_zero: bool = True
    one_page: str = ""


def _candidate_sources(lock_name: str, embedded: str | None) -> list[str]:
    """推断锁对应的源文件候选路径。"""
    out: list[str] = []
    if embedded:
        out.append(embedded)
    if lock_name.endswith(".json.sha256"):
        out.append(lock_name[:-len(".sha256")])
    elif lock_name.endswith(".sha256"):
        stem = lock_name[:-len(".sha256")]
        out.append(stem)
        out.append(stem + ".json")
    return [p for p in dict.fromkeys(out)]


def _digests(path: Path) -> list[tuple[str, str]]:
    """返回 (口径, 哈希) 列表：原始字节 + （若 JSON）规范化。"""
    raw = hashlib.sha256(path.read_bytes()).hexdigest()
    result = [("raw", raw)]
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return result
    if isinstance(obj, dict):
        clone = dict(obj)
        clone.pop("sha256", None)
        norm = hashlib.sha256(
            json.dumps(clone, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest()
        result.append(("normalized", norm))
    return result


def check_prereg_integrity(root: str | os.PathLike | None = None) -> PreregIntegrityVerdict:
    base = Path(root) if root is not None else ROOT
    locks = sorted({p.name for p in base.glob("prereg_*.sha256")})
    checks: list[LockCheck] = []
    for name in locks:
        text = (base / name).read_text(encoding="utf-8").strip().split()
        if not text:
            checks.append(LockCheck(name, "", "", None, "no_match", False))
            continue
        declared = text[0]
        embedded = text[1] if len(text) > 1 else None
        if len(text) > 1:
            declared = text[0]
        src_name = None
        for cand in _candidate_sources(name, embedded):
            if (base / cand).is_file():
                src_name = cand
                break
        if src_name is None:
            checks.append(LockCheck(name, embedded or "", declared, None,
                                    "missing_source", False))
            continue
        matched_method = "no_match"
        digests = _digests(base / src_name)
        for method, digest in digests:
            if digest.startswith(declared):
                matched_method = method
                break
        checks.append(LockCheck(name, src_name, declared, digests[0][1],
                                matched_method, matched_method in ("raw", "normalized")))

    ok = sum(1 for c in checks if c.ok)
    drift = sum(1 for c in checks if c.method == "no_match")
    missing = sum(1 for c in checks if c.method == "missing_source")
    flag = "PREREG_INTEGRITY_OK" if (drift == 0 and missing == 0) else "PREREG_INTEGRITY_DRIFT"
    return PreregIntegrityVerdict(
        flag=flag, total=len(checks), ok=ok, drift=drift,
        missing_source=missing, checks=checks,
        one_page=("PREREG_INTEGRITY:total=%d/ok=%d/drift=%d/missing=%d/flag=%s"
                  % (len(checks), ok, drift, missing, flag)),
    )


if __name__ == "__main__":
    v = check_prereg_integrity()
    print(v.one_page)
    for c in v.checks:
        if not c.ok:
            print("  FAIL", c.lock, c.method, c.source)
