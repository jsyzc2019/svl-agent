"""全栈全流程规范体系守卫测试（2026-12-10）。

纪律：规范文件齐全 / 七环节+四规范可查 / benchmark 上下文提升≥3倍 / 红线常量不变 /
只读无网络 / 不误触全局加载计数探针（22）。
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import status as status  # noqa: E402  标准 import，避免误触加载计数探针


def test_01_conventions_files_exist():
    for f in ("AGENT_CONVENTIONS.md", "STANDARDS/AGENT.md", "STANDARDS/SKILL.md",
              "STANDARDS/MEMO.md", "STANDARDS/ERROR.md"):
        assert (ROOT / f).exists(), f
        assert (ROOT / f).stat().st_size > 500, f


def test_02_four_standards_have_layers():
    for name in ("AGENT", "SKILL", "MEMO", "ERROR"):
        txt = (ROOT / "STANDARDS" / f"{name}.md").read_text(encoding="utf-8")
        assert "L0" in txt and "L1" in txt and "L2" in txt, name
        assert "红线" in txt, name


def test_03_sop_cards_complete():
    """七环节 + 四规范 = 11 张卡全覆盖。"""
    expect = {"fetch", "improve", "code", "chain", "test", "accept", "push",
              "agent", "skill", "memo", "error"}
    assert expect.issubset(set(status.SOP_CARDS.keys()))


def test_04_sop_card_structure():
    for k, c in status.SOP_CARDS.items():
        assert len(c) == 5, k
        assert c[4].endswith(".md"), f"{k} 规范文件字段异常"


def test_05_frozen_and_verdict_constants_intact():
    assert status.HANDOFF_FROZEN_SHA == "b7a34ffd"
    assert status.FROZEN["life_kernel/kernel.py"] == "b030e858"
    assert status.VERDICT_EXPECT == {"verdict": "GAP_INCONCLUSIVE", "l3_claimed": False, "absolute_claimed": False}
    assert status.SIX_FIELDS_EXPECT["never_self_declare_L5"] is True
    assert status.SIX_FIELDS_EXPECT["enters_verdict"] is False


def test_06_benchmark_context_speedup_ge_3x():
    """效率基准：上下文文本量提升必须≥3倍（用户硬要求）。"""
    import efficiency_benchmark as bench  # 标准 import，规避加载计数探针
    r = bench.measure()
    assert r["speedup"]["context_bytes_x"] >= 3, r
    assert r["verdict"] == "≥3×"


def test_07_new_tools_readonly_no_network():
    """status.py / benchmark.py 源码级只读无网络。"""
    for f in ("tools/status.py", "tools/efficiency_benchmark.py"):
        src = (ROOT / f).read_text(encoding="utf-8")
        for banned in ("urlopen", "requests.", "socket", "os.system"):
            assert banned not in src, f"{f} 不应含 {banned}"
