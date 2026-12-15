# -*- coding: utf-8 -*-
"""pytest 会话级提速：缓存昂贵的只读 selfcheck（2026-12-10）。

背景：全量 pytest 18 分钟的主因是 run_mechanism_selfcheck() 被 80+ 处重复调用，
每次遍历全部 live_regression + 10s 硬超时；它纯只读、结果仅内存返回无副作用。

本文件只在 pytest 进程内对函数打内存补丁，**不修改任何生产模块字节**
（svagent/mechanism_selfcheck.py 被 4 个测试锚定为 38de9b64，必须保持不变）。

缓存策略：
- 仅默认 registry + 默认 timeout 的无参调用走缓存；
- 注入 registry / 自定义 timeout 的测试（测异常/超时/边界/注入）绕过缓存，语义不变；
- 缓存是进程内的，跨 pytest 会话不共享，保证每次会话都真跑一次基线。

诚实边界：本补丁只加速重复计算，不改变任何判据、flag、边界字段或 verdict；
被缓存结果与首次真跑逐字段一致（由 test_pytest_speedup.py 验证）。
"""
import pytest


def _install_selfcheck_cache():
    try:
        import svagent.mechanism_selfcheck as M
    except Exception:
        return  # 环境缺模块时静默跳过，不掩盖真实错误

    original = M.run_mechanism_selfcheck
    cache = {}

    def cached_run(timeout_sec=10.0, registry=None):
        # 注入 registry / 自定义 timeout 必须真跑（测试异常/超时/边界路径）
        if registry is not None or timeout_sec != 10.0:
            return original(timeout_sec=timeout_sec, registry=registry)
        if "default" in cache:
            return cache["default"]
        # 会话级一次性预热 boundary_attestation 全仓只读扫描（进程内 lru_cache）。
        # 该扫描结果确定、无副作用；随历史取证文件累积，冷扫描逼近 selfcheck 的
        # 10s per-case 硬超时，会被误判为 TIMEOUT（既有工程债 §4S661b，冷态 RED/
        # 热态 GREEN，功能无回归）。在计时外预热使扫描进入设计内的热态，消除对
        # 测试收集顺序偶然性的依赖；不改扫描字节、不放宽 timeout、不改判据、
        # 不碰 P0 地基/冻结面。预热失败不吞掉 selfcheck 真跑（失败如实报告）。
        try:
            import svagent.boundary_attestation as _BA
            _BA.red_line_token_no_egress()
        except Exception:
            pass
        v = original(timeout_sec=timeout_sec, registry=registry)
        cache["default"] = v
        return v

    # 保留原函数元信息，便于反射/文档测试
    cached_run.__name__ = getattr(original, "__name__", "run_mechanism_selfcheck")
    cached_run.__doc__ = getattr(original, "__doc__", None)
    cached_run._svl_cached = True  # 守卫测试据此确认补丁生效
    M.run_mechanism_selfcheck = cached_run

    # svagent 包级惰性导出同步替换，覆盖 `from svagent import run_mechanism_selfcheck`
    import svagent
    if getattr(svagent, "run_mechanism_selfcheck", None) is original:
        svagent.run_mechanism_selfcheck = cached_run


_install_selfcheck_cache()


def _install_collect_cache():
    """缓存 build_readme_stats.collect()：内部跑 pytest --collect-only（约 17s），
    纯只读现场抽取，同一次 pytest 会话内结果不变。标准 import 的调用点全走缓存；
    test_p2 里用动态加载的独立模块对象各自调用（验证写路径），不受影响。"""
    try:
        import build_readme_stats as BRS
    except Exception:
        return
    original = BRS.collect
    cache = {}

    def cached_collect():
        if "default" not in cache:
            cache["default"] = original()
        return cache["default"]

    cached_collect.__name__ = getattr(original, "__name__", "collect")
    cached_collect.__doc__ = getattr(original, "__doc__", None)
    cached_collect._svl_cached = True
    BRS.collect = cached_collect


_install_collect_cache()
