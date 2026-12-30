# -*- coding: utf-8 -*-
"""全量 pytest 提速守卫测试（2026-12-10）。

约束：提速补丁只在 conftest.py 进程内打补丁，不改任何生产模块字节；
被缓存函数结果与首次真跑逐字段一致；注入/自定义参数绕过缓存；未碰冻结面/判定三值。
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def test_01_production_bytes_unchanged():
    """被提速的两个生产模块字节必须与锚点一致（零生产改动）。"""
    import hashlib
    def sha8(rel):
        return hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"
    # build_readme_stats 未被锚定，但记录当前值防漂移
    # （§4S858：L3 派生文档事务化改造 --write——持租约+同事务重建 manifest，590276b0）
    assert sha8("build_readme_stats.py") == "590276b0"


def test_02_conftest_cache_installed():
    """conftest 补丁在本 pytest 会话内已生效。"""
    import svagent.mechanism_selfcheck as M
    import build_readme_stats as BRS
    assert getattr(M.run_mechanism_selfcheck, "_svl_cached", False)
    assert getattr(BRS.collect, "_svl_cached", False)


def test_03_selfcheck_cache_result_identical():
    """缓存结果与真跑逐字段一致（flag/total/n_pass/边界字段）。"""
    from svagent.mechanism_selfcheck import run_mechanism_selfcheck
    a = run_mechanism_selfcheck()
    b = run_mechanism_selfcheck()
    assert a.flag == b.flag == "LIVE_SELFCHECK_GREEN"
    assert a.total == b.total and a.n_pass == b.n_pass
    assert a.verdict_unchanged is True and a.ambient_still_zero is True
    assert a.consumed is False and a.is_gate_verdict is False


def test_04_injected_registry_bypasses_cache():
    """注入 registry / 自定义 timeout 必须真跑（异常/超时测试语义不变）。"""
    from svagent.mechanism_selfcheck import run_mechanism_selfcheck
    cached = run_mechanism_selfcheck()
    # 空 registry -> 无 live_regression cases，total=0，与缓存的 100 不同
    injected = run_mechanism_selfcheck(registry={})
    assert injected.total != cached.total, "注入 registry 未绕过缓存"


def test_05_frozen_and_verdict_intact():
    """冻结面 5 项 + 判定三值未因提速改动。"""
    import hashlib
    def sha8(rel):
        return hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/constitution.json") == "fe56291b"
    assert sha8("authoritative_state.json") == "5f7a2584"
    assert sha8("audit_l3_gap_targeted/result.json") == "0f3ccb13"
    with open(os.path.join(ROOT, "SESSION_HANDOFF.md"), "rb") as f:
        head = b"".join(f.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"


def test_06_conftest_readonly_no_network():
    """conftest.py 源码级只读、不联网、不改生产文件。"""
    src = open(os.path.join(ROOT, "conftest.py"), encoding="utf-8").read()
    for banned in ("urlopen", "requests.", "socket", "write_text", "os.system"):
        assert banned not in src, f"conftest.py 不应含 {banned}"


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__]))
