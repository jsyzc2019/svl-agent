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


# ---- 跨项目通用规范采纳（2026-12-10 用户裁定：应纳尽纳 + 保留特有）----

def test_08_adoption_matrix_exists_and_complete():
    """采纳矩阵存在，四类判定齐全，本仓特有保留清单完整。"""
    p = ROOT / "STANDARDS" / "ADOPTION_MATRIX_20261210.md"
    assert p.exists(), p
    txt = p.read_text(encoding="utf-8")
    for cat in ("纳入", "适配", "不适用", "本仓特有保留"):
        assert cat in txt, f"矩阵缺判定类别 {cat}"
    # 本仓特有 10 条红线必须登记
    for r in ("内核层不联网", "冻结面", "判定三值", "六字段", "双闸门",
              "不自封 L3/L5", "allowlist", "判据自咬", "CONSISTENT_WITH_FRAGILE", "加载计数探针"):
        assert r in txt, f"本仓特有红线 {r} 未在矩阵登记"
    # 三条根本差异
    for d in ("无 `.git`", "Python", "红线"):
        assert d in txt, f"差异 {d} 未登记"


def test_09_standards_incorporate_adopted_terms():
    """四类规范确已纳入通用规范适用条款（非仅矩阵登记）。"""
    expect = {
        "AGENT.md": ("客户是用户", "审计只答", "一个 Agent 能做完就不拆多个", "增量原则"),
        "SKILL.md": ("重复 **≥3 次**", "must-pass 清单 ≤5", "Evals 四类", "确定性优先"),
        "MEMO.md": ("状态 ≠ 记忆", "数字由实算生成", "失效历史", "无 `.git`"),
        "ERROR.md": ("四类错误分类", "降级不是命中", "如实封顶", "变异注入六步"),
    }
    for name, anchors in expect.items():
        txt = (ROOT / "STANDARDS" / name).read_text(encoding="utf-8")
        for a in anchors:
            assert a in txt, f"{name} 未纳入 '{a}'"


def test_10_checklist_complete_and_structured():
    """作业清单巡检覆盖 11 场景，每项为 (文本, 判红核验) 二元组。"""
    expect = {"plan", "code", "test", "agent", "skill", "memo", "error",
              "accept", "handoff", "research", "adopt"}
    assert expect.issubset(set(status.CHECKLISTS.keys()))
    for k, (title, items) in status.CHECKLISTS.items():
        assert title and len(items) >= 3, k
        for item in items:
            assert len(item) == 2 and item[0] and item[1], f"{k} 条目结构异常: {item}"


def test_11_no_quant_specific_terms_in_checklist():
    """量化项目专有条款（判不适用）不得混入本仓操作清单。"""
    blob = "\n".join(
        item[0] + item[1]
        for _, items in status.CHECKLISTS.values()
        for item in items
    )
    for banned in ("gofmt", "go build", "parquet", "run_eod.ps1", "√252",
                   "PIT 池", "git rev-parse"):
        assert banned not in blob, f"量化专有词 '{banned}' 误入操作清单"


def test_12_original_source_archived_with_sha():
    """通用规范原件已只读留档，SHA256 与矩阵一致。"""
    md = ROOT / "library_docs" / "全栈工程规范与作业清单-2026-12-10.md"
    assert md.exists(), md
    import hashlib
    h = hashlib.sha256(md.read_bytes()).hexdigest()
    assert h.startswith("bf32d329"), h
    matrix = (ROOT / "STANDARDS" / "ADOPTION_MATRIX_20261210.md").read_text(encoding="utf-8")
    assert "bf32d329" in matrix, "矩阵未记录原件 SHA"
