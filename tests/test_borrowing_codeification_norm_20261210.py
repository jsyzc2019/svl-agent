"""借鉴项机制代码化纪律（总纲 §9c）落地守卫测试（2026-12-10 用户裁定长期遵守）。

验证这条规范确实写进五处（总纲/SKILL/ERROR/MEMO/status.py），且
"机制代码化 ≠ 落盘采用"两条分开裁定；只读无网络、不误触加载计数探针。
"""
import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import status as status  # noqa: E402
import svagent  # noqa: E402


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_01_conventions_has_section_9c():
    txt = _read("AGENT_CONVENTIONS.md")
    assert "## 9c." in txt
    assert "借鉴项必须机制代码化" in txt
    assert "纸面映射" in txt
    assert "长期遵守" in txt


def test_02_norm_distinguishes_codeify_vs_adopt():
    """机制代码化（强制）与落盘采用（另走约定）须分开裁定。"""
    txt = _read("AGENT_CONVENTIONS.md")
    assert "代码化 ≠ 落盘采用" in txt or "落盘采用" in txt
    assert "单独立项 + prereg + 用户授权" in txt
    assert "自动进门禁/进 verdict/改判据/翻三值" in txt


def test_03_three_standards_carry_the_norm():
    for f, kw in (("STANDARDS/SKILL.md", "借鉴必机制代码化"),
                  ("STANDARDS/ERROR.md", "纸面映射≠机制"),
                  ("STANDARDS/MEMO.md", "借鉴记忆指向代码")):
        txt = _read(f)
        assert kw in txt, f"{f} 未落地规范关键词"
        assert "§9c" in txt, f"{f} 未回指总纲 §9c"


def test_04_skill_l2_has_step7():
    txt = _read("STANDARDS/SKILL.md")
    assert "7. 借鉴项" in txt
    assert "只写对照表不算完成" in txt


def test_05_status_research_checklist_item():
    items = status.CHECKLISTS["research"][1]
    assert any("机制代码化" in q and "纸面映射" in q for q, _ in items)
    assert any("test_paired_release_gate_20261210.py" in v for _, v in items)


def test_06_status_sop_skill_updated():
    card = status.SOP_CARDS["skill"]
    assert "借鉴必机制代码化" in card[3]


def test_07_canonical_example_exists_and_selfverifies():
    """规范带一个真达标范例：代码 artifact + 可证伪守卫。"""
    from svagent import paired_release_gate as prg  # 标准 import，不误触加载计数探针
    code = ROOT / "svagent" / "paired_release_gate.py"
    test = ROOT / "tests" / "test_paired_release_gate_20261210.py"
    assert code.exists() and test.exists()
    s = prg.selfcheck()
    assert s["flag"] == "PRG_PROBE_SCORED" and s["passed"] == s["n"] == 20


def test_08_artifact_sha_locked_in_supplement():
    """补充 prereg 锁定 artifact SHA，防事后掉包。"""
    import json
    supp = json.loads(_read("audit_external/safari_ood_paired_rsi_20261210/prereg_code_supplement.json"))
    for a in supp["code_artifacts"]:
        h = hashlib.sha256((ROOT / a["path"]).read_bytes()).hexdigest()
        assert h == a["sha256"], f"{a['path']} SHA 漂移"


def test_09_no_frozen_or_lazy_drift():
    for rel, expect in (("life_kernel/kernel.py", "b030e858"),
                        ("life_kernel/constitution.json", "fe56291b"),
                        ("authoritative_state.json", "5f7a2584"),
                        ("audit_l3_gap_targeted/result.json", "0f3ccb13"),
                        ("svagent/mechanism_selfcheck.py", "38de9b64")):
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8] == expect
    assert len(svagent._LAZY) == 279


def test_10_status_py_readonly_no_network():
    src = _read("tools/status.py")
    assert "urlopen" not in src and "requests." not in src and "subprocess" not in src


def test_11_knowledge_cycle_norm_section_9d():
    txt = _read("AGENT_CONVENTIONS.md")
    assert "## 9d. 知识自循环" in txt
    assert "knowledge_cycle.py" in txt
    assert "--dedup" in txt and "--recall" in txt and "--gaps" in txt
    assert "索引与召回基础设施" in txt  # 诚实边界到位
