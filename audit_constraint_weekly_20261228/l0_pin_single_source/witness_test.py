"""Shift-Left 红→绿见证：L0 单一钉事实源 + 原子重排。

缺陷类：批量文本替换漏改双处镜像 / 漏匹配 dict 形态钉（与 2026-12-30 写回及
shift_left_log fingerprint 2ddc342e 同类）。未修复（legacy）必红，修复必绿。
"""
import hashlib

import target_gate as T


def _sha8(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def test_atomic_rebase_single_source_and_all_pin_forms():
    kb_before, kb_after = "eeee5555", "ffff6666"
    kb_before_16, kb_after_16 = "eeee5555aaaa1111", "ffff6666bbbb2222"
    base_before, base_after = "aaaa1111", "bbbb2222"
    mod_before = "cccc3333"

    baselines = {
        "seven_piece": {"knowledge_base_store.json": kb_before},
        "knowledge_base_store.json": kb_before,  # 顶层镜像（须消除）
        "_rebasing": "history note",
    }
    files = {
        "tests/test_a.py": f'assert sha8("life_kernel/baselines.json") == "{base_before}"\n'
                           f'assert sha16("knowledge_base_store.json") == "{kb_before_16}"\n',
        "tests/test_b.py": f'frozen = {{"svagent/m.py": "{mod_before}"}}\n',
        "svagent/m.py": f'BASELINE_PIN = "{base_before}"\n',
    }
    # 目标：模块内嵌 baselines 钉改为 base_after 后的真实 sha8（不动点计算）
    mod_text_after = files["svagent/m.py"].replace(base_before, base_after)
    mod_after = _sha8(mod_text_after)
    expected_pins = {
        "life_kernel/baselines.json": base_after,
        "svagent/m.py": mod_after,
        "knowledge_base_store.json": kb_after,
        "knowledge_base_store.json:16": kb_after_16,
    }
    out = T.atomic_rebase(baselines, files, expected_pins, kb_after, kb_after_16)
    nb, nf = out["baselines"], out["files"]

    # 单一事实源：顶层镜像必须消失，seven_piece 与现场 KB 一致
    assert "knowledge_base_store.json" not in nb, "顶层 KB 镜像未消除（双处歧义仍在）"
    assert nb["seven_piece"]["knowledge_base_store.json"] == kb_after
    # 所有钉形态（调用式 + dict 式 + 模块内嵌）必须同时精确同步
    assert base_after in nf["tests/test_a.py"] and base_before not in nf["tests/test_a.py"]
    assert kb_after_16 in nf["tests/test_a.py"] and kb_before_16 not in nf["tests/test_a.py"]
    assert mod_after in nf["tests/test_b.py"] and mod_before not in nf["tests/test_b.py"]
    assert nf["svagent/m.py"] == mod_text_after
    assert out["iterations"] >= 1 and out["all_pins_exact"] is True
