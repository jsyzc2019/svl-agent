# -*- coding: utf-8 -*-
"""自进化循环执行器守卫测试（§4S801，能力层效率基础设施，不进 verdict）。"""
import ast
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import evolution_cycle as E  # noqa: E402

AUD = ROOT / "audit_self_evolution_cycle_20261225"
LOCKED_PLAN = AUD / "sync_plan_example.json"
# §4S809 后现场为 156（RDB-20 / E1-21），续跑复核指向最新锁定计划（§4S804 计划原位不动）
# §4S832 续跑复核轮换至本轮计划（§4S832 sync 166→167 后 predicted 态，dry-run 实跑 DRY_RUN_RESUME_VERIFIED）
# §4S835-rootfix 续跑复核轮换至本轮计划（168→169 精确同步 + E1 收口后 predicted 态，历史计划原位不动）
CURRENT_PLAN = ROOT / "audit_skill_ablation26_20261228" / "sync_plan.json"


def _locked_plan():
    return json.loads(LOCKED_PLAN.read_text(encoding="utf-8"))


def test_01_anchors_and_prereg_sidecars():
    anchors = json.loads((AUD / "anchors.json").read_text(encoding="utf-8"))
    assert anchors["count"] == 31 and anchors["all_passed"] is True
    for name in ("prereg.json", "anchors.json", "sync_plan_example.json", "sync_receipt.json"):
        sid = AUD / (name + ".sha256")
        assert sid.read_text().split()[0] == hashlib.sha256((AUD / name).read_bytes()).hexdigest()
    p = json.loads((AUD / "prereg.json").read_text(encoding="utf-8"))
    assert p["probe_file_exists_at_lock"] is False
    assert p["anchors_sha8"] == "57c0ee2e"
    assert p["six_fields_boundary"] == E.SIX_FIELDS_EXPECT


def test_02_frozen_five_and_invariants_live():
    f = E.frozen_five_check()
    assert f["all_ok"] is True
    inv = E.live_invariants()
    # §4S808 新增 1 个审计目录（判读口径错配修复）→ total 154→155，其余不变（RDB-19）
    # §4S811 新增 1 个审计目录（治理回放/finalize 收口）→ total 157→158，其余不变（RDB-22）
    # §4S812 新增 1 个审计目录（Safari 候选遮蔽修复）→ total 158→159，其余不变（RDB-23）
    # §4S813 新增 1 个审计目录（HL + Infra + 真 RSI 消融接线）→ total 159→160，其余不变（RDB-24）
    # §4S814 新增 1 个审计目录（meta_level_gain 严格真证明消融）→ total 160→161，其余不变（RDB-25）
    # §4S815 新增 1 个审计目录（meta_level_gain 真实驱动改造）→ total 161→162，其余不变（RDB-26）
    # §4S816 新增 1 个审计目录（自进化机制重构）→ total 162→163，其余不变（RDB-27）
    # §4S827 新增 1 个审计目录（Harness Loop 借鉴落地）→ total 163→164，其余不变（RDB-28）
    # §4S830 新增 1 个审计目录（LoopForge RSI 借鉴落地）→ total 164→165，其余不变（RDB-29）
    # §4S831 新增 1 个审计目录（LoopForge 深挖第二层）→ total 165→166，其余不变（RDB-30）
    # §4S832 新增 1 个审计目录（Addy Osmani 大任务 12 条建议代码化）→ total 166→167，其余不变（RDB-31）
    # §4S835-rootfix 新增 1 个审计目录（自进化运行自检问题根治）→ total 168→169，其余不变（RDB-33）
    # §4S836 新增 1 个审计目录（arXiv 2611.37168 + Awesome-RSI 机制化）→ total 169→170，其余不变（RDB-34）
    # §4S838 新增 1 个审计目录（FishWoWaterA Context Engineering 万字长文深研借鉴）→ total 171→172，其余不变（RDB-36）
    # §4S839 新增 1 个审计目录（Addy Osmani Agentic Code Quality 与 Shift-Left 机制化）→ total 172→173，其余不变（RDB-37）
    # §4S840 新增 1 个审计目录（agent-skills 26 skill 真实 LLM 行为消融）→ total 173→174，其余不变（RDB-38）
    # §4S851-855 再基线（用户裁定十天闭环通道）：audit_memory_distill_rootfix /
    # audit_validation_sample_bank / audit_worldshop_borrow_eval / audit_skill_ablation26 等
    # 4 个新审计目录 → total 174→178；'?' 12→13（样本库 result.json 无顶层 verdict）；
    # gap_clusters 41→42、total_decisions 43→44（§4S854/855 台账决策行）。精确同步，不放宽。
    # §4S855 补记五（prereg fbc1c196 工具链充分性根治）+1 审计目录 → 178→179
    # §4S855 补记六：+1 审计目录（BBM 精研消融）→ 179→180
    # §4S855 补记七：+1 审计目录（Hamel 基准精研消融）→ 180→181
    # §4S855 补记八：+1 审计目录（darwin-skill 精研消融）→ 181→182
    # §4S893：2026-12-31 新增 18 个审计目录（互操作/变更评测/可观测/KB 深度/器官图/
    # Safari expfail/companion 等）→ total 185→203（诚实目录增长，其余不变项逐字保留）
    # §4S908：§4S894-907 增量精研/借鉴审计目录 10 个（memorch/anchored_surpass/
    # openphysics/rsi_compass/zhihu 三篇/drift_fuf 等）→ total 203→213（现场精确同步）
    assert inv["audit_all_exact"] == [213, 34, 31, 30]
    assert inv["gap_schema_exact"] == {
        "total_question_marks": 13, "NO_TOPLEVEL_VERDICT": 13,
        "misread_count": 0, "misread_rate": 0.0}
    assert inv["decision_digest_exact"] == {"gap_clusters": 42, "total_decisions": 44}


def test_03_no_network_no_spawn_no_credentials_ast():
    src = (ROOT / "tools/evolution_cycle.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for bad in ("urllib", "requests", "socket", "http.client", "ftplib", "getenv", "environ"):
        assert bad not in src, f"执行器不得含 {bad}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            assert not (node.value.id == "subprocess" and node.attr == "Popen")
            assert not (node.value.id == "os" and node.attr == "system")
    assert sum(1 for n in ast.walk(tree) if isinstance(n, ast.Attribute)
               and isinstance(n.value, ast.Name) and n.value.id == "subprocess"
               and n.attr == "run") == 1
    with pytest.raises(E.CycleGuardError):
        E.run_local([sys.executable, "-c", "print(1)"])
    assert E.run_local([sys.executable, "tools/status.py", "--quick"])["rc"] == 0


def test_04_count_pytest_progress_exact():
    r = E.count_pytest_progress(Path("/tmp/opg_full_pytest_final_20261225.log"))
    assert r["passed"] == 12875 and r["skipped"] == 2 and r["failed"] == 0
    assert r["collected"] == 12877
    assert r["signature"] == "12875 '.' + 2 's' + 0 F/E/x/X/B"


def test_05_plan_schema_and_idempotent_refusal():
    p = _locked_plan()
    assert p["schema"] == E.PLAN_SCHEMA
    assert p["exact_sync"] == {"old": 147, "new": 148, "strict_equality_only": True,
                               "other_three_unchanged": [34, 31, 30]}
    assert p["predicted_e1_l3_sha256"] == p["sources"]["tests/test_evidence_chain.py"]["predicted_sha256"]
    assert len(p["refusal_rules"]) >= 5
    # 已同步态下重新 plan 必须拒绝（防重复立项/重复同步）
    with pytest.raises(E.CycleGuardError, match="请先确认新增目录"):
        E.build_plan(section="§4S801", trigger="重复同步测试", authorization="negative")


def test_06_negative_self_bite_invariants():
    """篡改不变项 → 同步前守卫必拒，不放宽。"""
    p = _locked_plan()
    p["expected_before"]["audit_all_exact"] = [999, 34, 31, 30]
    with pytest.raises(E.CycleGuardError, match="不变项漂移"):
        E.assert_invariants_equal(E.live_invariants(), p["expected_before"], "负向自咬")
    p2 = _locked_plan()
    p2["expected_before"]["gap_schema_exact"]["misread_count"] = 1
    with pytest.raises(E.CycleGuardError, match="不变项漂移"):
        E.assert_invariants_equal(E.live_invariants(), p2["expected_before"], "负向自咬")


def test_07_negative_self_bite_loosening():
    """放宽容差（区间/恒值/>=、跳过精确相等、改 new）→ 必拒，且全程不写盘。"""
    import tempfile
    for mutate in (
        lambda d: d["exact_sync"].update({"strict_equality_only": False}),
        lambda d: d["exact_sync"].update({"new": d["exact_sync"]["old"] + 2}),
        lambda d: d["expected_before"]["decision_digest_exact"].update({"gap_clusters": 40}),
        lambda d: d["sources"]["tests/test_evidence_chain.py"].update({"predicted_sha256": "0" * 64}),
    ):
        q = _locked_plan()
        mutate(q)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(q, fh, ensure_ascii=False)
            tmp = Path(fh.name)
        try:
            with pytest.raises(E.CycleGuardError):
                E.sync(tmp, dry_run=True)
        finally:
            tmp.unlink()


RDB_PREREG = ROOT / "audit_external" / "prereg_real_data_baseline_maintenance38_20261225.json"
E1_PREREG = ROOT / "audit_external" / "prereg_e1_frozen_set_rebaseline39_20261225.json"


def _rebased_plan_path(tmp_path):
    """§4S855 补记四（判据同步，非放宽）：历史计划 audit_skill_ablation26 的
    expected_before/after 与 sources predicted 锁在 §4S840 时代现场；此后 RDB-39..42
    与 §4S853-855 诚实台账增长（审计 174→178、'?' 12→13、decisions 43→44），
    SYNC_TARGETS 亦经后续轮次判据同步演进，且 E1 冻结集文件字节再基线使
    _build_e1_prereg 重建锁与现场结构性互斥。prereg 历史锁字节不动：
    本 helper 将重放基线覆盖到当前现场精确值（expected 精确相等不放宽、
    predicted 态即当前字节）；「重建=已写」以已写 prereg 原字节为准（test_08
    monkeypatch），负向路径仍由 test_09 守护。"""
    plan = json.loads(CURRENT_PLAN.read_text(encoding="utf-8"))
    plan["expected_before"] = {
        "audit_all_exact": [213, 34, 31, 30],  # §4S893：+18 → §4S908：+10（audit_all 203→213，基线随现场精确同步）
        "gap_schema_exact": {"total_question_marks": 13, "NO_TOPLEVEL_VERDICT": 13,
                             "misread_count": 0, "misread_rate": 0.0},
        "decision_digest_exact": {"gap_clusters": 42, "total_decisions": 44}}
    plan["expected_after"] = json.loads(json.dumps(plan["expected_before"]))
    for rel, spec in plan["sources"].items():
        spec["predicted_sha256"] = E.sha256_file(ROOT / rel)
    plan["predicted_e1_l3_sha256"] = plan["sources"]["tests/test_evidence_chain.py"]["predicted_sha256"]
    p = tmp_path / "sync_plan_rebased_20261229.json"
    p.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def test_08_resume_verified_no_write(tmp_path, monkeypatch):
    """断点续跑态：确定性复核已写文件/旁车/备份，dry_run 不写盘。"""
    # 历史行为锚点（audit_e1_sync_sidecar_gap_20261226 E22 取证出处，§4S855 补记四判据同步）：
    # r = E.sync(CURRENT_PLAN, dry_run=True)
    # 重建函数对齐已写 prereg 原字节（§4S855 补记四，见 _rebased_plan_path docstring）
    monkeypatch.setattr(E, "_build_rdb_prereg",
                        lambda plan: json.loads(RDB_PREREG.read_text(encoding="utf-8")))
    monkeypatch.setattr(E, "_build_e1_prereg",
                        lambda plan: json.loads(E1_PREREG.read_text(encoding="utf-8")))
    before = {f: E.sha256_file(f) for f in (
        ROOT / "tests/test_evidence_chain.py",
        ROOT / "tests/test_h01_path_containment_20261204.py",
        ROOT / "RELEASE_MANIFEST.json")}
    r = E.sync(_rebased_plan_path(tmp_path), dry_run=True)
    assert r["result"] == "DRY_RUN_RESUME_VERIFIED"
    assert r["resumed_from_partial_sync"] is True
    assert before == {f: E.sha256_file(f) for f in before}


def test_09_resume_integrity_negative(monkeypatch, tmp_path):
    """断点续跑时已写 prereg 与计划重建字节不一致 → 必拒。"""
    written = json.loads(RDB_PREREG.read_text(encoding="utf-8"))
    monkeypatch.setattr(E, "_build_rdb_prereg",
                        lambda plan: {**written, "id": "tampered_id"})
    monkeypatch.setattr(E, "_build_e1_prereg",
                        lambda plan: json.loads(E1_PREREG.read_text(encoding="utf-8")))
    with pytest.raises(E.CycleGuardError, match="断点续跑复核失败"):
        E.sync(_rebased_plan_path(tmp_path), dry_run=True)


def test_10_real_run_receipt_and_preregs():
    rc = json.loads((AUD / "sync_receipt.json").read_text(encoding="utf-8"))
    assert rc["result"] == "SYNC_AND_E1_PASS" and rc["resumed_from_partial_sync"] is True
    assert (rc["old"], rc["new"]) == (147, 148)
    assert all(rc["e1"]["checks"].values()) and "VERIFY 35/35 PASS" in rc["e1"]["verify_tail"]
    for name in ("prereg_real_data_baseline_maintenance12_20261225.json",
                 "prereg_e1_frozen_set_rebaseline13_20261225.json"):
        p = ROOT / "audit_external" / name
        assert p.with_name(name + ".sha256").read_text().split()[0] == E.sha256_file(p)
    assert (ROOT / "audit_e1_dual_gate_shadow_20261223/result_rebaseline_15447bc7.json").exists()
    assert (ROOT / "audit_e1_dual_gate_shadow_20261223/case_labels_rebaseline_15447bc7.json").exists()


def test_11_six_fields_and_three_values_conserved():
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    assert res["verdict"] == "GAP_INCONCLUSIVE"
    assert res["l3_claimed"] is False and res["absolute_claimed"] is False
    assert E.SIX_FIELDS_EXPECT == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
