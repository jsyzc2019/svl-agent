# -*- coding: utf-8 -*-
"""永久守卫：organism-graph 探针 glob 型消费边覆盖（prereg 0f53c931 轴①）。"""
import json
from pathlib import Path

from tools import symbiosis_probe as probe

REPO = Path(__file__).resolve().parents[1]


def test_glob_consumer_edge_counted():
    src = {
        "writer.py": 'cfg = {"out": "reports/x_run1.json"}\n'
                     'open("reports/x_run1.json","w").write("{}")\n',
        "reader.py": 'def load(p):\n'
                     '    return _load_artifact("reports/x_run*.json")\n',
    }
    d = probe.analyze(src)
    assert any(e["consumer"] == "reader.py" for e in d["edges"]), \
        "glob 型消费必须入消费边（§4S942 覆盖缺口守卫）"


def test_repo_loop_bench_mcp_edge_in_graph():
    """仓内真实边：loop_bench 报告被 mcp_readonly_server 以 glob 消费，必须入图。"""
    src = {p.name: p.read_text(errors="replace")
           for p in sorted((REPO / "tools").glob("*.py"))}
    g = probe.analyze(src)
    edges = [e for e in g["edges"]
             if e["consumer"] == "mcp_readonly_server.py" and "loop_bench" in e["artifact"]]
    assert edges, "仓内 loop_bench→mcp_readonly_server 消费边缺失（glob 覆盖回退）"
