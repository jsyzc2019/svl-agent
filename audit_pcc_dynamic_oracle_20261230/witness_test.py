"""Shift-left 红→绿见证测试：合法仓库增长下旧快照必红、动态口径必绿。"""
import target_gate as T

CHALLENGE = {
    "formal_nodes": 239,
    "unique_ids": 238,
    "with_parent": 22,
    "roots": 217,
    "self_refs": 0,
    "duplicate_ids": {"§4S84": 2},
    "readme_stats_tests": 1773,
    "ledger_max_passed": 2770,
}


def grown_solution():
    """合法仓库增长后的 Solution 侧观测值（不需要同步任何硬编码期望）。"""
    return {
        "formal_nodes": 840,
        "unique_ids": 824,
        "with_parent": 30,
        "roots": 810,
        "self_refs": 0,
        "duplicate_ids": {"§4S84": 2, "§4S854": 2, "§4S855": 15},
        "readme_stats_tests": 1790,  # 本轮新增测试文件导致统计漂移（旧快照硬编码为等价）
        "ledger_max_passed": 13420,
    }


def test_dynamic_survives_legitimate_growth():
    ok, cv, part = T.live_regression(CHALLENGE, grown_solution())
    assert ok, f"dynamic oracle failed: cv={cv}, part={part}"
    assert cv["drift"] == part["drift"]
    assert "duplicate_ids" in cv["drift"]
    assert "self_refs" in cv["equivalent"]
