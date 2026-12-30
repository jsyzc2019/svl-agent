"""L3 派生文档租约与写事务守卫（用户裁定 2026-12-30「扎实根治诚实清单」）。

竞态根因：整点调度 build_readme_stats --write 只重写 4 文档+快照、不重建
RELEASE_MANIFEST，全量 pytest 期间命中即 manifest 中途失配假红。
修复：--write 全程持租约 + 同事务重建 manifest（红→绿见证见
audit_constraint_weekly_20261228/l3_doc_transaction/）。
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import derived_doc_lease as L  # noqa: E402


def test_01_lease_mutual_exclusion():
    with L.lease("t") as _:
        assert L.held() is True
        try:
            with L.lease("t2"):
                raise AssertionError("第二个租约不应获得")
        except L.LeaseHeld:
            pass
    assert L.held() is False  # 释放后应清锁


def test_02_stale_lease_takeover():
    L.LEASE_PATH.write_text(json.dumps({"label": "dead", "pid": 999999,
                                        "ts": time.time() - L.STALE_SECONDS - 5}))
    assert L.held() is False  # 过期租约不算持有
    with L.lease("takeover"):
        assert L.held() is True
    L.LEASE_PATH.unlink(missing_ok=True)


def test_03_write_transaction_rebuilds_manifest(tmp_path):
    r = subprocess.run([sys.executable, "build_readme_stats.py", "--write"],
                       cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, f"--write 事务失败：{r.stdout[-400:]}{r.stderr[-400:]}"
    assert "MANIFEST_REBUILD: OK" in r.stdout, "事务未重建 manifest"
    v = subprocess.run([sys.executable, "tools/release_manifest.py", "verify"],
                       cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert v.returncode == 0, "事务后 manifest verify 未全等"


def test_04_write_skips_when_lease_held_elsewhere():
    holder = {"label": "other", "pid": 999999, "ts": time.time()}
    L.LEASE_PATH.write_text(json.dumps(holder))
    try:
        r = subprocess.run([sys.executable, "build_readme_stats.py", "--write"],
                           cwd=ROOT, capture_output=True, text=True, timeout=120)
        assert r.returncode == L.SKIP_EXIT, f"应 SKIP(75) 而非 {r.returncode}"
        assert "SKIP_LEASE" in r.stdout
    finally:
        L.LEASE_PATH.unlink(missing_ok=True)
