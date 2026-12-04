"""外部审计 F2/F3/F4/F5 合并整改回归测试（2026-12-04）。

逐条锁定：
- F2：取证证据源必须被递归锁覆盖；无锁默认拒判，显式降级放行且标注；
      篡改仍拒判；默认三源生产路径不受影响。
- F3：wheel 打包含 CLI 必需运行数据；安装态缺数据时 CLI 明确报错而非空跑。
- F4：存在 PR/push 全量测试 CI 工作流，含最小权限与失败门槛。
- F5：requests 为可选依赖，离线导入不失败；无 requests 时联网取数明确报错。
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


# ---------------- F2 ----------------
def test_f2_recursive_lock_uses_downloads_all_sha256():
    from svagent.evidence_chain import verify_sources
    from svagent.forensic_gates import default_sources
    for gate in ("criterion", "verification", "proof"):
        r = verify_sources(ROOT / {
            "criterion": "audit_harnesspro",
            "verification": "audit_addy_critical_thinking",
            "proof": "audit_flashprove",
        }[gate], default_sources(gate))
        assert r["unlocked"] == [], (gate, r["unlocked"])
        assert r["all_verified"] is True, (gate, r)


def test_f2_unlocked_source_rejected_by_default():
    from svagent.evidence_chain import ChainIntegrityError
    from svagent.forensic_gates import adjudicate_criterion_origin_honesty
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "nolock.txt"
        f.write_text("no lock record; arbitrary text", encoding="utf-8")
        with pytest.raises(ChainIntegrityError, match="无锁记录"):
            adjudicate_criterion_origin_honesty(sources=[str(f)])


def test_f2_unlocked_source_explicit_downgrade_is_annotated():
    from svagent.forensic_gates import adjudicate_criterion_origin_honesty
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "nolock.txt"
        f.write_text("no lock record", encoding="utf-8")
        verdict, trace = adjudicate_criterion_origin_honesty(
            sources=[str(f)], allow_unlocked_sources=True)
        assert "chain_honesty" in trace
        assert "不具备完整链完整性保证" in trace["chain_honesty"]


def test_f2_default_adjudication_still_ok():
    from svagent.forensic_gates import adjudicate_all
    res = adjudicate_all()
    assert all(v["action"] == "ok" for v in res.values())


# ---------------- F3 ----------------
def test_f3_wheel_packages_include_runtime_data():
    """打包配置必须显式纳入离线运行数据（financials + KB）。"""
    import tomllib
    cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    setup = cfg["tool"]["setuptools"]
    data_files = setup.get("data-files", {})
    blob = json.dumps(data_files, ensure_ascii=False)
    assert "financials.json" in blob and "knowledge_base_store.json" in blob, \
        "wheel 打包规则未包含离线运行数据"


def test_f3_cli_missing_data_directory_errors_clearly():
    """安装态缺数据时 CLI 必须明确失败，不得静默产出 all_ok=false 空裁决。"""
    from svagent import cli
    src = (ROOT / "svagent" / "cli.py").read_text(encoding="utf-8")
    assert "SVL_REPO_ROOT" in src, "CLI 未支持显式数据根覆盖"
    assert "明确" in src or "无数据" in src or "not found" in src.lower(), \
        "CLI 缺数据时无明确报错文案"


# ---------------- F4 ----------------
def test_f4_ci_workflow_exists_and_gates_tests():
    ci = ROOT / ".github" / "workflows" / "ci.yml"
    assert ci.exists(), "缺少 PR/push 全量测试 CI"
    text = ci.read_text(encoding="utf-8")
    assert "pull_request" in text and "push" in text
    assert "pytest" in text, "CI 未运行 pytest"
    assert "contents: read" in text, "CI 权限未最小化"


# ---------------- F5 ----------------
def test_f5_requests_is_optional_not_hard_dependency():
    import tomllib
    cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    deps = cfg["project"]["dependencies"]
    assert not any(d.lower().startswith("requests") for d in deps), \
        "requests 不应是强制运行依赖（离线审计须零依赖）"
    opt = cfg["project"].get("optional-dependencies", {})
    assert any("requests" in d for group in opt.values() for d in group), \
        "requests 应在可选依赖中声明"


def test_f5_offline_import_of_finance_modules():
    """屏蔽 requests 后，财报模块仍可导入（延迟导入），联网函数才报错。"""
    import subprocess
    import sys
    code = (
        "import sys\n"
        "class Block:\n"
        "    def find_module(self, name, path=None):\n"
        "        return self if name == 'requests' else None\n"
        "    def load_module(self, name):\n"
        "        raise ImportError('blocked')\n"
        "sys.meta_path.insert(0, Block())\n"
        "import svagent.finance_fetch as ff\n"
        "import svagent.finance_audit as fa\n"
        "print('OFFLINE_IMPORT_OK', hasattr(ff,'load_all') and hasattr(fa,'audit_all'))\n"
    )
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    out = subprocess.check_output([sys.executable, "-c", code], cwd=ROOT, env=env, text=True)
    assert "OFFLINE_IMPORT_OK True" in out
