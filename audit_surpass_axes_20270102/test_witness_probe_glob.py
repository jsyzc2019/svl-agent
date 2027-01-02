# -*- coding: utf-8 -*-
"""红→绿见证：organism-graph 探针 glob 型消费边覆盖（prereg 0f53c931 轴①）。"""
from pathlib import Path


def test_glob_consumer_edge_must_be_counted():
    """MCP glob 型消费（reader 以 reports/x_run*.json 引用 writer 的工件）必须入消费边。"""
    import target_gate as probe
    src = {
        "writer.py": 'cfg = {"out": "reports/x_run1.json"}\n'
                     'open("reports/x_run1.json","w").write("{}")\n',
        "reader.py": 'def load(p):\n'
                     '    return _load_artifact("reports/x_run*.json")\n',
    }
    d = probe.analyze(src)
    edges = [e for e in d["edges"] if e["consumer"] == "reader.py"]
    assert edges, "glob 型消费必须入图：writer→reader 的消费边缺失"
    assert any(e["producer"] == "writer.py" and e["artifact"] == "reports/x_run1.json"
               for e in edges), "消费边三要素（producer/consumer/artifact）不完整"
