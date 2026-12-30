"""L2 CI 左移门禁守卫（用户裁定 2026-12-30「扎实根治诚实清单」）。

门禁本体 tools/ci_leftshift_gate.py 已由 CI（.github/workflows/ci.yml 新步骤）
在全量测试前强制调用；本测试保证本地全量同样跑同一门禁，且台账全记录合规。
红→绿见证见 audit_constraint_weekly_20261228/l2_ci_leftshift_gate/。
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import ci_leftshift_gate as G  # noqa: E402


def test_01_ledger_records_all_compliant():
    r = G.run_gate()
    assert r["records"] >= 11, "台账记录数异常缩减"
    assert r["ok"], f"左移门禁红：{r['problems'][:5]}"


def test_02_gate_cli_exit_zero():
    r = subprocess.run([sys.executable, "tools/ci_leftshift_gate.py"],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, f"门禁 CLI rc={r.returncode}: {r.stdout[-400:]}"


def test_03_ci_workflow_invokes_gate():
    yml = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "ci_leftshift_gate.py" in yml, "CI 未接入左移门禁步骤"
