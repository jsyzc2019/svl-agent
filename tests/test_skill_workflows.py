# -*- coding: utf-8 -*-
"""§4S841 流程型 skill 工作流门测试（7 个 Δ>0 流程，正反双臂全覆盖）。"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from svagent.skill_workflows import (  # noqa: E402
    WORKFLOW_ORDER,
    WORKFLOWS,
    check_adr_entry,
    check_append_only,
    check_constraints_declared,
    check_source_citations,
    check_spec_before_impl,
    check_tdd_witness,
    declare_assumptions,
    launch_checklist,
    route_task,
)

# 引入名单与一手消融证据的守卫：7 项流程型、Δ>0、与 summary 一致
EXPECTED_DELTAS = {
    "constraint-driven": 0.7111,
    "using-agent-skills": 0.3333,
    "source-driven": 0.3333,
    "documentation-and-adrs": 0.2411,
    "test-driven": 0.1583,
    "spec-driven": 0.1000,
    "shipping-and-launch": 0.0833,
}


def test_01_adoption_list_matches_prereg_evidence():
    assert set(WORKFLOWS) == set(EXPECTED_DELTAS)
    for wf_id, delta in EXPECTED_DELTAS.items():
        w = WORKFLOWS[wf_id]
        assert w["delta_judge_mean"] == delta, wf_id
        assert w["delta_judge_mean"] > 0
    summary = json.loads(
        (REPO / "audit_skill_ablation26_20261228" / "summary_20261228.json")
        .read_text(encoding="utf-8"))
    for wf_id, wf in WORKFLOWS.items():
        src = summary["per_skill"][wf["skill"]]
        assert src["delta_judge_mean"] == wf["delta_judge_mean"], wf_id
        assert src["wins"] == wf["wins"] and src["losses"] == wf["losses"]
    # 降序展示顺序
    deltas = [WORKFLOWS[k]["delta_judge_mean"] for k in WORKFLOW_ORDER]
    assert deltas == sorted(deltas, reverse=True)


def test_02_route_task_meta_skill():
    # 正臂：发版任务 → shipping；决策任务 → ADR
    assert route_task("准备推送发版") [0]["workflow"] == "shipping-and-launch"
    assert route_task("这个架构决策怎么定")[0]["workflow"] == "documentation-and-adrs"
    # 多命中按词数排序
    r = route_task("修 bug 并准备发版推送")
    assert {x["workflow"] for x in r} >= {"test-driven", "shipping-and-launch"}
    # 反臂：空输入
    assert route_task("") == []
    assert route_task("   ") == []


def test_03_constraints_declared_gate():
    good = (
        "方案：给 manifest 加校验。\n"
        "约束清单：\n"
        "- 红线：不碰冻结面\n"
        "- 判据：全量 pytest 绿\n"
        "- 阈值：MISSING=0\n"
    )
    assert check_constraints_declared(good)["ok"]
    # 反臂 1：只有口号无枚举
    assert not check_constraints_declared("我们遵守所有约束纪律。")["ok"]
    # 反臂 2：完全无约束
    bad = check_constraints_declared("直接实现即可。")
    assert not bad["ok"] and any("约束" in f for f in bad["findings"])
    # 反臂 3：空
    assert not check_constraints_declared("")["ok"]


def test_04_spec_gate():
    good = "# spec\n## 目标\n...\n## 范围\n...\n## 验收判据\n- 全量绿"
    assert check_spec_before_impl(good)["ok"]
    # 尚未动工可放行
    assert check_spec_before_impl(None, impl_started=False)["ok"]
    # 反臂：实现已开始但无 spec
    r = check_spec_before_impl(None, impl_started=True)
    assert not r["ok"] and "无成文 spec" in r["findings"][0]
    # 反臂：有 spec 无验收判据
    r = check_spec_before_impl("## 目标\nx")
    assert not r["ok"] and any("验收" in f for f in r["findings"])


def test_05_tdd_witness_bridge():
    good = {"without_fix": "failed", "with_fix": "passed",
            "without_fix_exit_code": 1, "with_fix_exit_code": 0}
    assert check_tdd_witness(good)["ok"]
    # 反臂 1：修复后通过不算检查（只见绿不见红）
    r = check_tdd_witness({"without_fix": "passed", "with_fix": "passed"})
    assert not r["ok"]
    # 反臂 2：红臂是 error 不是断言失败
    r = check_tdd_witness({"without_fix": "error", "with_fix": "passed"})
    assert not r["ok"] and "WITNESS_INVALID_RED" in r["findings"][0]


def test_06_adr_and_append_only():
    good = (
        "# ADR-001 引入流程型 skill\n"
        "## 状态\nAccepted\n## 背景\n消融显示流程型 Δ>0\n"
        "## 决定\n引入 7 项\n## 后果\n工作流多 7 道结构检查，advisor-only\n"
    )
    assert check_adr_entry(good)["ok"]
    r = check_adr_entry("直接记一句：引入了。")
    assert not r["ok"] and len(r["findings"]) >= 3
    # append-only
    old = "第一行\n第二行\n"
    assert check_append_only(old, old + "新增行\n")["ok"]
    r = check_append_only(old, "第一行\n被改了\n")
    assert not r["ok"] and "append-only" in r["findings"][0]


def test_07_source_citations_gate():
    with_sha = "结论依据官方文档 audit_skill_ablation26_20261228/summary_20261228.json，SHA8 62cd6227 已锁"
    assert check_source_citations(with_sha)["ok"]
    with_url = "依据 https://addyosmani.com/blog/agentic-code-quality/ 的一手材料"
    assert check_source_citations(with_url)["ok"]
    # 反臂：外部断言零引用
    r = check_source_citations("DeepSeek 的评分总是准确的，大家都这么说。")
    assert not r["ok"] and "一手源" in r["findings"][0]
    # 无外部断言放行
    assert check_source_citations("x", external_claims=False)["ok"]


def test_08_launch_checklist_and_assumptions():
    all_green = {k: True for k in
                 ("tests_green", "manifest_ok", "push_gates_green", "post_push_verified")}
    r = launch_checklist(all_green)
    assert r["ok"]
    # 反臂 1：一项未绿
    r = launch_checklist({**all_green, "manifest_ok": False})
    assert not r["ok"] and "manifest_ok 未绿" in r["findings"]
    # 反臂 2：缺项未实测即 FAIL（不缺省放行）
    r = launch_checklist({"tests_green": True})
    assert not r["ok"] and "缺项" in r["findings"][0]
    # assumptions 格式化
    text = declare_assumptions(["A", "B"])
    assert text.startswith("ASSUMPTIONS I'M MAKING:") and "2. B" in text


def test_09_cli_end_to_end(tmp_path):
    target = tmp_path / "plan.md"
    target.write_text("约束：\n- 红线一\n- 判据二\n", encoding="utf-8")
    p1 = subprocess.run(
        [sys.executable, str(REPO / "tools" / "skill_workflow.py"), "check",
         "--workflow", "constraint-driven", "--target", str(target)],
        capture_output=True, text=True, cwd=str(REPO))
    assert p1.returncode == 0 and "PASS" in p1.stdout
    bad = tmp_path / "bad.md"
    bad.write_text("没有约束的一句方案。", encoding="utf-8")
    p2 = subprocess.run(
        [sys.executable, str(REPO / "tools" / "skill_workflow.py"), "check",
         "--workflow", "constraint-driven", "--target", str(bad)],
        capture_output=True, text=True, cwd=str(REPO))
    assert p2.returncode == 1 and "FAIL" in p2.stdout
    p3 = subprocess.run(
        [sys.executable, str(REPO / "tools" / "skill_workflow.py"), "list"],
        capture_output=True, text=True, cwd=str(REPO))
    assert p3.returncode == 0 and "constraint-driven-development" in p3.stdout
    p4 = subprocess.run(
        [sys.executable, str(REPO / "tools" / "skill_workflow.py"), "route",
         "--task", "准备推送发版"],
        capture_output=True, text=True, cwd=str(REPO))
    assert p4.returncode == 0 and "shipping-and-launch" in p4.stdout


def test_10_workflows_module_is_pure_and_non_adopting():
    # 纯函数纪律：无网络/进程导入；metadata 不含放行语义
    src = (REPO / "svagent" / "skill_workflows.py").read_text(encoding="utf-8")
    for banned in ("requests", "urllib", "subprocess", "socket", "os.system"):
        assert banned not in src, banned
    # 不触碰冻结面词汇的放行语义
    assert "never_self_declare_L5" not in src
    assert WORKFLOWS["constraint-driven"]["wins"] == 3
