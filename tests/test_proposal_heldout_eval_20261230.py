"""L4 提案真实差分评估脚手架守卫（prereg 见 audit_constraint_weekly_20261228/l4_proposal_heldout/）。

advisor-only：本测试只验证确定性与边界，不验证任何差分结论。
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import proposal_heldout_eval as E  # noqa: E402


def test_01_fold_assignment_deterministic_and_total():
    ps = E.load_proposals()
    assert len(ps) == 212, f"提案数 {len(ps)} != 212"
    fa1 = E.fold_assignment(ps, 4)
    fa2 = E.fold_assignment(ps, 4)
    assert fa1 == fa2, "折分配不确定"
    assert sum(len(v) for v in fa1.values()) == 212, "折分配未覆盖全部提案"


def test_02_protocol_byte_identical_and_isolated_pool():
    p1 = E.build_protocol(E.load_proposals(), 4)
    p2 = E.build_protocol(E.load_proposals(), 4)
    d1 = json.dumps(p1, ensure_ascii=False, sort_keys=True)
    d2 = json.dumps(p2, ensure_ascii=False, sort_keys=True)
    assert d1 == d2, "协议非字节级确定"
    assert p1["protocol_digest"] == p2["protocol_digest"]
    assert len(p1["heldout_task_pool"]) >= 5, "held-out 任务池过小（应取自真实缺陷台账）"
    pool_ids = {t["task_id"] for t in p1["heldout_task_pool"]}
    all_ids = {i for f in p1["fold_details"] for i in [f["fold"]]}
    assert not (pool_ids & all_ids), "held-out 任务池与折分配不隔离"


def test_03_no_auto_adopt_and_six_fields():
    p = E.build_protocol(E.load_proposals(), 4)
    assert p["adopter"] == "none (advisor-only; 采纳须用户终局裁定)"
    for k, v in E.SIX_FIELDS.items():
        assert p[k] == v


def test_04_execute_without_credentials_reports_honestly(tmp_path):
    plan_p = tmp_path / "plan.json"
    plan_p.write_text(json.dumps(E.build_protocol(E.load_proposals(), 4), ensure_ascii=False))
    import os
    env = {k: v for k, v in os.environ.items() if k != "SVL_LLM_KEY"}
    r = subprocess.run([sys.executable, "tools/proposal_heldout_eval.py", "execute",
                        "--plan", str(plan_p)], cwd=ROOT, capture_output=True,
                       text=True, timeout=120, env=env)
    out = json.loads(r.stdout)
    assert out["status"] == "needs_credentials", "无凭据未如实报 needs_credentials"
    assert out["protocol_digest"] == E.build_protocol(E.load_proposals(), 4)["protocol_digest"]
