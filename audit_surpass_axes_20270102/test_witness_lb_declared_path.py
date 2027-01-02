# -*- coding: utf-8 -*-
"""红→绿见证：loop_bench 默认报告工件必须以完整路径字面量声明（探针可见性）。"""
def test_default_report_must_be_declared_as_single_literal():
    import target_gate as lb_srcmod  # noqa: F401  仅确保可导入
    from pathlib import Path
    src = Path(lb_srcmod.__file__).read_text(encoding="utf-8")
    assert 'DEFAULT_REPORT_REL = "audit_surpass_axes_20270102/loop_bench_run1.json"' in src, \
        "默认报告工件必须以完整路径字面量声明（organism-graph 探针按引号路径串匹配；路径拼接型写法回退即红）"
