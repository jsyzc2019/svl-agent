from __future__ import annotations

"""G2 守卫清单在位检查（用户裁定 2026-12-31，§4S897）。

来源：OpenFactory safety 行——「A setup file or permission rule that is gone
since the last commit fails too, until a person commits that」（一手 STANDARD.md
sha256 836675a6…）。清单在 tools/guard_manifest.json；本模块是可注入
exists_fn 的确定性纯函数，tests/test_guard_manifest.py 消费。

advisor-only：不进判定链，六字段恒定。
"""
import json
from pathlib import Path
from typing import Any, Callable, Dict, List

SCHEMA = "guard-manifest-check/v0"
MANIFEST_REL = "tools/guard_manifest.json"

SIX_FIELDS: Dict[str, Any] = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 冻结面五件套由 status.py --quick 字节锁另行把守，清单不得重复（职责分离）
FROZEN_MEMBERSHIP_FORBIDDEN = {
    "life_kernel/kernel.py",
    "knowledge_base_store.json",
    "authoritative_state.json",
    "audit_l3_gap_targeted/result.json",
}


def check_guards(manifest: dict, root: Path,
                 exists_fn: Callable[[Path], bool] = Path.exists) -> Dict[str, Any]:
    """清单内守卫文件逐一验证在位；缺席即 SILENT_DELETION 检出。"""
    guards = manifest.get("guards") or []
    if not isinstance(guards, list):
        return {"schema": SCHEMA, "status": "INVALID_MANIFEST",
                "missing": [], "reason": "guards_not_list", **SIX_FIELDS}
    frozen_overlap = sorted(FROZEN_MEMBERSHIP_FORBIDDEN & set(guards))
    missing: List[str] = []
    for g in guards:
        if not isinstance(g, str) or not g.strip():
            continue
        if not exists_fn(root / g):
            missing.append(g)
    declared = manifest.get("count")
    count_ok = (declared is None) or (declared == len(guards))
    status = ("INVALID_MANIFEST" if frozen_overlap or not count_ok
              else "SILENT_DELETION" if missing else "ALL_PRESENT")
    return {
        "schema": SCHEMA,
        "status": status,
        "guards_total": len(guards),
        "missing": missing,
        "frozen_overlap": frozen_overlap,
        "count_declared_ok": count_ok,
        "six_fields": dict(SIX_FIELDS),
    }


def check_file(manifest_rel: str = MANIFEST_REL,
               root: Path | None = None) -> Dict[str, Any]:
    r = root or Path(__file__).resolve().parents[1]
    mp = r / manifest_rel
    if not mp.is_file():
        return {"schema": SCHEMA, "status": "MANIFEST_MISSING",
                "missing": [], "reason": manifest_rel, **SIX_FIELDS}
    manifest = json.loads(mp.read_text(encoding="utf-8"))
    return check_guards(manifest, r)


def selfcheck() -> Dict[str, Any]:
    """可证伪自检：全在位零误报、删一守卫必检出、冻结面混入必拒、count 失配必拒。"""
    import tempfile
    root = Path(tempfile.mkdtemp(prefix="gm-selfcheck-"))
    for f in ("tools/status.py", "conftest.py"):
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_text("# ok\n", encoding="utf-8")
    m_ok = {"guards": ["tools/status.py", "conftest.py"], "count": 2}
    r_ok = check_guards(m_ok, root)
    (root / "conftest.py").unlink()  # 模拟静默删除
    r_del = check_guards(m_ok, root)
    r_frozen = check_guards({"guards": ["life_kernel/kernel.py"], "count": 1}, root)
    r_cnt = check_guards({"guards": ["tools/status.py"], "count": 2}, root)
    det = {
        "ok_clean": r_ok["status"] == "ALL_PRESENT" and r_ok["missing"] == [],
        "deletion_detected": (r_del["status"] == "SILENT_DELETION"
                              and r_del["missing"] == ["conftest.py"]),
        "frozen_rejected": r_frozen["status"] == "INVALID_MANIFEST",
        "count_mismatch_rejected": r_cnt["status"] == "INVALID_MANIFEST",
        "six": all(r_ok["six_fields"][k] is v for k, v in SIX_FIELDS.items()),
    }
    return {"flag": "GM_SELFCHECK_GREEN" if all(det.values()) else "GM_SELFCHECK_RED",
            "clean": all(det.values()), "detail": det, **SIX_FIELDS}


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--selfcheck":
        print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
        sys.exit(0 if selfcheck()["clean"] else 1)
    print(json.dumps(check_file(), ensure_ascii=False, indent=2))
