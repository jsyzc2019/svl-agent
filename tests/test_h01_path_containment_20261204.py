"""H-01 路径穿越 / containment 回归（审计 H-01 最后未销子项，2026-12-04）。

缺陷：_collect_source_locks() 用 Path(path).name 建索引，丢弃路径信息，
锁内 ../outside.txt 被当作证据根内的 outside.txt 接受；source 自身越界与
符号链接外指也可通过哈希校验。基线见 H01_PATH_TRAVERSAL_BASELINE_20261204.json。

修复：锁内路径与 source realpath 双向 containment 校验；越界拒收且不建索引。
"""
from __future__ import annotations

import hashlib
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from svagent.evidence_chain import (  # noqa: E402
    _collect_source_locks, _check_manifest, audit_all, verify_sources,
)


def _case(tmp: Path):
    case = tmp / "audit_case"
    (case / "downloads").mkdir(parents=True)
    outside = tmp / "outside.txt"
    outside.write_text("OUTSIDE_EVIDENCE\n", encoding="utf-8")
    h = hashlib.sha256(outside.read_bytes()).hexdigest()
    return case, outside, h, case / "downloads" / "ALL_SHA256.txt"


def test_h01_lock_traversal_entry_rejected():
    with tempfile.TemporaryDirectory() as td:
        case, outside, h, lock = _case(Path(td))
        lock.write_text(f"{h}  ../outside.txt\n", encoding="utf-8")
        locked, rejected = _collect_source_locks(case, detailed=True)
        assert not locked
        assert any(r["reason"] == "TRAVERSAL" and r["path"] == "../outside.txt"
                   for r in rejected)


def test_h01_lock_absolute_path_rejected():
    with tempfile.TemporaryDirectory() as td:
        case, outside, h, lock = _case(Path(td))
        lock.write_text(f"{h}  /etc/hostname\n", encoding="utf-8")
        locked, rejected = _collect_source_locks(case, detailed=True)
        assert not locked
        assert any(r["reason"] == "ABSOLUTE_PATH" for r in rejected)


def test_h01_outside_source_refused():
    with tempfile.TemporaryDirectory() as td:
        case, outside, h, lock = _case(Path(td))
        lock.write_text(f"{h}  ../outside.txt\n", encoding="utf-8")
        result = verify_sources(case, [str(outside)])
        assert result["checks"] == {"outside.txt": None}
        assert result["out_of_root"] == [str(outside)]
        assert result["all_verified"] is False
        assert "outside.txt" in result["unlocked"]


def test_h01_same_basename_inside_cannot_borrow_traversal_lock():
    with tempfile.TemporaryDirectory() as td:
        case, outside, h, lock = _case(Path(td))
        inside = case / "outside.txt"
        inside.write_bytes(outside.read_bytes())  # 内容逐字相同，仍不得借越界锁
        lock.write_text(f"{h}  ../outside.txt\n", encoding="utf-8")
        result = verify_sources(case, [str(inside)])
        assert result["checks"] == {"outside.txt": None}
        assert result["out_of_root"] == []
        assert result["all_verified"] is False


def test_h01_symlink_escape_refused():
    with tempfile.TemporaryDirectory() as td:
        case, outside, h, lock = _case(Path(td))
        link = case / "link.txt"
        link.symlink_to(outside)
        lock.write_text(f"{h}  link.txt\n", encoding="utf-8")
        result = verify_sources(case, [str(link)])
        assert result["checks"] == {"link.txt": None}
        assert result["out_of_root"] == [str(link)]
        assert result["all_verified"] is False


def test_h01_manifest_traversal_entry_is_mismatch():
    with tempfile.TemporaryDirectory() as td:
        case, outside, h, _ = _case(Path(td))
        mf = case / "manifest.sha256"
        mf.write_text(f"{h}  ../outside.txt\n", encoding="utf-8")
        chk = _check_manifest(mf, case)
        assert chk.ok is False
        assert "TRAVERSAL" in chk.detail


def test_h01_same_byte_mode_still_refuses_outside_source():
    """验读同源与 containment 叠加：快照有效也不得放行越界源。"""
    from svagent.forensics import read_sources_snapshot
    with tempfile.TemporaryDirectory() as td:
        case, outside, h, lock = _case(Path(td))
        lock.write_text(f"{h}  ../outside.txt\n", encoding="utf-8")
        snap = read_sources_snapshot([str(outside)])
        result = verify_sources(case, [str(outside)], snapshot=snap)
        assert result["same_byte_mode"] is True
        assert result["verified_digests"]["outside.txt"] == h
        assert result["all_verified"] is False
        assert result["out_of_root"] == [str(outside)]


def test_h01_legitimate_nested_lock_still_matches():
    """历史兼容：锁在 downloads/ 内写纯 basename，须仍匹配根内同名文件。"""
    with tempfile.TemporaryDirectory() as td:
        case, outside, h, lock = _case(Path(td))
        src = case / "downloads" / "S01.txt"
        src.write_text("LEGIT\n", encoding="utf-8")
        hs = hashlib.sha256(src.read_bytes()).hexdigest()
        lock.write_text(f"{hs}  S01.txt\n", encoding="utf-8")
        result = verify_sources(case, [str(src)])
        assert result["checks"] == {"S01.txt": True}
        assert result["all_verified"] is True
        assert result["out_of_root"] == []
        assert result["rejected_lock_entries"] == []


def test_h01_historical_audit_statistics_unchanged():
    r = audit_all(str(ROOT))
    # P1-B 新增 audit_external_pin 证据目录（离线 pin pointer，非五件套）→ total 78→79，其余不变
    # 2026-12-09 Safari E1 门槛统计前提打靶目录（audit_external/safari_e1_threshold_20261209，
    #   非五件套）→ total 79→80，其余不变
    # §4S600 编码Agent评审流水线借鉴目录（audit_code_review_pipeline_20261210，
    #   sources+prereg+result，非五件套）→ total 80→81，其余不变
    # §4S602 多Agent工程化编排借鉴目录（audit_multi_agent_orchestration_20261210，
    #   sources+prereg+result，非五件套）→ total 81→82，其余不变
    # §4S603 Gemini DemoLab 借鉴目录（audit_demolab_20261210，
    #   sources+prereg+result，非五件套）→ total 82→83，其余不变
    # §4S604 Hindsight 四网络记忆借鉴目录（audit_hindsight_20261210，
    #   sources+prereg+result，非五件套）→ total 83→84，其余不变
    # §4S606 OpenShell 策略边界借鉴目录（audit_openshell_20261210，
    #   sources+prereg+result，非五件套）→ total 84→85，其余不变
    # §4S608 AlphaLab 自主研究借鉴目录（audit_alphalab_20261210，
    #   sources+prereg+result，非五件套）→ total 85→86，其余不变
    # §4S611 darwin-skill 进化借鉴目录（audit_darwin_20261211，
    #   sources+prereg+result，非五件套）→ total 86→87，其余不变
    # §4S613 BIA 已覆盖项四环节流程改进目录（audit_borrow_integrate_20261211，
    #   sources+prereg+result，非五件套）→ total 87→88，其余不变
    # §4S615 候选探针判定力消融实证目录（audit_ablation_validation_20261211，
    #   sources+prereg+result+runner，非五件套）→ total 88→89，其余不变
    # §4S617 AQuA 递归研究治理借鉴目录（audit_aqua_20261211，
    #   sources+prereg+result+归一化文本，非五件套）→ total 89→90，其余不变
    # §4S619 AIG 规则治理借鉴目录（audit_aig_20261211，
    #   sources+prereg+result+两 snapshot，非五件套）→ total 90→91，其余不变
    # §4S621 Verification Plateau / verifier-lag 借鉴目录（audit_solver_selection_lag_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log，非五件套）→ total 91→92，其余不变
    # §4S622 Hegel Machine / assumption-lineage 借鉴目录（audit_assumption_lineage_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log，非五件套）→ total 92→93，其余不变
    # §4S623 Self-Evolve Safely / misevolution 借鉴目录（audit_misevolution_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log，非五件套）→ total 93→94，其余不变
    # §4S624 Experience Compression Spectrum / 压缩谱系 借鉴目录（audit_compression_spectrum_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log，非五件套）→ total 94→95，其余不变
    # §4S625 Consistency Gap / 一致性缺口 借鉴目录（audit_consistency_gap_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log，非五件套）→ total 95→96，其余不变
    # §4S626 MemRSI 策略-harness 协同进化 借鉴目录（audit_memrsi_20261212，
    #   sources+prereg+result+三 snapshot+fetch_log，非五件套）→ total 96→97，其余不变
    # §4S627 Hermes Agent 闭环学习循环 借鉴目录（audit_hermes_agent_20261212，
    #   sources+prereg+result+九源取证+fetch_log，非五件套）→ total 97→98，其余不变
    # §4S628 aiXdecision-4b 决策接口与 harness 证据链 借鉴目录（audit_aixdecision_4b_20261212，
    #   sources+prereg+result+20源取证，非五件套）→ total 98→99，其余不变
    # §4S629 人脑睡眠清理机制/夜间巩固轨道 借鉴目录（audit_sleep_consolidation_20261212，
    #   sources+prereg+result+4源取证，非五件套）→ total 99→100，其余不变
    # §4S630 夜间巩固轨道转正 OCP 借鉴目录（audit_consolidation_promotion_20261212，
    #   prereg+result 复用 sources，非五件套）→ total 100→101，其余不变
    # §4S631 Agent自进化四框架决策链 EVO-FW 借鉴目录（audit_evolution_frameworks_20261212，
    #   sources+prereg+result+4源取证，非五件套）→ total 101→102，其余不变
    # §4S632 Terminal-RSI 边界判据 TRSI 借鉴目录（audit_terminal_rsi_20261212，
    #   sources+prereg+result+11源取证，非五件套）→ total 102→103，其余不变
    # §4S633 TWMI-Bench 边界判据 TWMI 借鉴目录（audit_twmi_bench_20261212，
    #   sources+prereg+result+11源取证，非五件套）→ total 103→104，其余不变
    # §4S634 Science Robotics 交互边界判据 SRI 借鉴目录（audit_scirobotics_interaction_20261212，
    #   sources+prereg+result+5源取证，非五件套）→ total 104→105，其余不变
    # §4S636 异构计算判据 HC 借鉴目录（audit_heterogeneous_compute_20261213，
    #   sources+prereg+result+5源取证，非五件套）→ total 105→106，其余不变
    # §4S637 GWT 选择性访问判据 GSA 借鉴目录（audit_gwt_selective_access_20261213，
    #   sources+prereg+result 待写+4源取证，非五件套）→ total 106→107，其余不变
    # §4S638 夜间真跑名单动态调度判据 DRR 借鉴目录（audit_dynamic_replay_roster_20261213，
    #   sources+prereg+result+3源取证，非五件套）→ total 107→108，其余不变
    # §4S639 动态名单配对消融对照判据 DRA 借鉴目录（audit_dynamic_roster_ablation_20261213，
    #   sources+prereg+result+3源取证，非五件套）→ total 108→109，其余不变
    # §4S640 Fable 5.2 误判恢复判据 GMDR 借鉴目录（audit_fable_difficulty_recovery_20261213，
    #   sources+prereg+result+1源HTML取证，非五件套）→ total 109→110，其余不变
    # §4S641 组织智能综述 OI 借鉴目录（audit_org_intel_survey_20261213，
    #   sources+prereg+result+1源HTML取证，非五件套）→ total 110→111，其余不变
    # §4S642 时序有效性 TVS 借鉴目录（audit_temporal_validity_memory_20261213，
    #   sources+prereg+result+1源HTML取证，非五件套）→ total 111→112，其余不变
    # §4S643 CRH conformal保证范围诚实借鉴目录（audit_conformal_risk_honesty_20261213，
    #   sources+prereg+result+2源HTML取证，非五件套）→ total 112→113，其余不变
    # §4S644 EVC 从分数到证据证书借鉴目录（audit_verifier_evidence_certificate_20261213，
    #   sources+prereg+result+1源HTML取证，非五件套）→ total 113→114，其余不变
    # §4S646 CAL 受控信任让步谱系借鉴目录（audit_lean_elan_formalpapers_20261213，
    #   sources+prereg+result+6源HTML/TOML取证，非五件套）→ total 114→115，其余不变
    # §4S647 SSI 配置选择排序完整性借鉴目录（audit_looped_transformer_20261213，
    #   sources+prereg+result+HTML/PDF/PDF-txt 取证，非五件套）→ total 115→116，其余不变
    # §4S649 MEI 迁移评测治理借鉴目录（audit_fold_subagents_20261213，
    #   sources+prereg+result+17源HTML/文档取证，非五件套）→ total 117→118，其余不变
    # §4S650 PRTG 论文派生rubric任务治理借鉴目录（audit_pesto_surrogate_task_20261213，
    #   sources+prereg+result+3源HTML/txt取证，非五件套）→ total 118→119，其余不变
    # §4S651 RFG REVIEW_FLAG评测规则二分借鉴目录（audit_fantasticml_20261213，
    #   sources+prereg+result+6源HTML/txt/md取证，非五件套）→ total 119→120，其余不变
    # §4S656-658 自主Safari三轮借鉴目录（audit_safari_2612.19031/19018/18956_20261214，
    #   sources+prereg+result+abs/html取证，非五件套）→ total 120→123，其余不变
    # §4S725 EGD 接引擎受控对照目录（audit_exg_engine_control，prereg/result+受控数据，
    #   非五件套）→ total 123→124，其余不变
    # §4S726 路径二经验图真实日志目录（audit_experience_graph_real_log，prereg/result+真实日志，
    #   非五件套）→ total 124→125，其余不变
    # §4S727–§4S783 新增 11 个审计目录（R3-2 实验线、跨厂商评估线、E1 旁路观察目录，
    #   均非五件套）→ total 125→136；其余三项不变（与 test_evidence_chain.py 同步，B11 先例）
    # §4S787–§4S788 新增 2 个审计目录（知乎 RSI 精研一手锚点、负知识 schema）→ total 136→138，其余不变
    # §4S790 新增 1 个审计目录（负知识闭环）→ total 138→139，其余不变（B11 先例）
    # §4S793 新增 1 个审计目录（微信四层评估框架精研与 CAE4 候选探针）→ total 139→140，其余不变（RDB-4）
    # §4S794 新增 1 个审计目录（四层评估二轮深挖与 CAE4-R 记录级审计器）→ total 140→141，其余不变（RDB-5）
    # §4S795 新增 1 个审计目录（CAE4-R 调用次数/重试/并行断言建模升级）→ total 141→142，其余不变（RDB-6）
    # §4S796 新增 1 个审计目录（CAE4-R 跨日独立复现重跑）→ total 142→143，其余不变（RDB-7）
    # §4S797 新增 1 个审计目录（arXiv:2612.38337 KDA 精研）→ total 143→144，其余不变（RDB-8）
    # §4S798 新增 1 个审计目录（arXiv:2612.20556 vHarness/veriDSH 精研）→ total 144→145，其余不变（RDB-9）
    # §4S799 新增 1 个审计目录（arXiv:2612.20556 vHarness/veriDSH 二轮深挖）→ total 145→146，其余不变（RDB-10）
    # §4S800 新增 1 个审计目录（OpenAI plugins 深度研究）→ total 146→147，其余不变（RDB-11）
    # §4S801 新增 1 个审计目录（自进化循环深化执行器与真跑实证）→ total 147→148，其余不变（RDB-12）
    # §4S802 新增 1 个审计目录（自进化执行器覆盖盘点与 C1–C9 补强）→ total 148→149，其余不变（RDB-13）
    # §4S803 新增 1 个审计目录（Neuron-Based Attention 精研与 NAB-1 候选探针）→ total 149→150，其余不变（RDB-14）
    # §4S804 新增 1 个审计目录（自进化自动化运能强化 A1–A5）→ total 150→151，其余不变（RDB-15）
    # §4S805 新增 1 个审计目录（A1/A2 按同样标准再盘并补上历史目录）→ total 151→152，其余不变（RDB-16）
    # §4S806 新增 1 个审计目录（冲突隔离那 1 个也补上，别留痕）→ total 152→153，其余不变（RDB-17）
    # §4S807 新增 1 个审计目录（E1 同步链旁车缺口补测）→ total 153→154，其余不变（RDB-18）
    # §4S808 新增 1 个审计目录（判读口径错配修复后新增 Tier-1 审计目录同步）→ total 154→155，其余不变（RDB-19）
    # §4S809 新增 1 个审计目录（心跳实质动作与推送账期闭环后新增 Tier-1 审计目录同步）→ total 155→156，其余不变（RDB-20）
    # §4S810 新增 1 个审计目录（广泛借鉴与自进化治理闭环落地后新增 Tier-1 审计目录同步）→ total 156→157，其余不变（RDB-21）
    # §4S811 新增 1 个审计目录（治理闭环回放finalize落地后新增Tier-1审计目录同步）→ total 157→158，其余不变（RDB-22）
    # §4S812 新增 1 个审计目录（Safari 候选遮蔽修复落地后新增 Tier-1 审计目录）→ total 158→159，其余不变（RDB-23）
    # §4S813 新增 1 个审计目录（HL + Agentic Infra + 真 RSI 机制消融接线落地后新增 Tier-1 审计目录）→ total 159→160，其余不变（RDB-24）
    # §4S814 新增 1 个审计目录（meta_level_gain 严格真证明消融（M1_NOT_PROVEN）新增 Tier-1 审计目录）→ total 160→161，其余不变（RDB-25）
    # §4S815 新增 1 个审计目录（meta_level_gain 改成真实驱动（真实跨夜成对改进者证据门）新增 Tier-1 审计目录）→ total 161→162，其余不变（RDB-26）
    # §4S816 新增 1 个审计目录（自进化机制重构（真实驱动/可重复验证/可持续迭代）新增 Tier-1 审计目录）→ total 162→163，其余不变（RDB-27）
    # §4S827 新增 1 个审计目录（Harness Loop 归因与受控修改借鉴落地）→ total 163→164，其余不变（RDB-28）
    # §4S830 新增 1 个审计目录（LoopForge RSI 工作台机制借鉴落地）→ total 164→165，其余不变（RDB-29）
    # §4S831 新增 1 个审计目录（LoopForge 深挖第二层机制借鉴落地）→ total 165→166，其余不变（RDB-30）
    # §4S832 新增 1 个审计目录（Addy Osmani 大任务 12 条建议代码化）→ total 166→167，其余不变（RDB-31）
    # §4S834 新增 1 个审计目录（P0 真实派生 + P1 12 项能力结构化事件采集器与接线）→ total 167→168，其余不变（RDB-32）
    # §4S835-rootfix 新增 1 个审计目录（自进化运行自检问题根治）→ total 168→169，其余不变（RDB-33）
    # §4S836 新增 1 个审计目录（arXiv 2611.37168 + Awesome-RSI 机制化）→ total 169→170，其余不变（RDB-34）
    # §4S837 新增 1 个审计目录（每周制约普查与Workflow凭据分用）→ total 170→171，其余不变（RDB-35）
    # §4S838 新增 1 个审计目录（FishWoWaterA Context Engineering 万字长文深研借鉴）→ total 171→172，其余不变（RDB-36）
    # §4S839 新增 1 个审计目录（Addy Osmani Agentic Code Quality 与 Shift-Left 机制化）→ total 172→173，其余不变（RDB-37）
    # §4S840 新增 1 个审计目录（agent-skills 26 skill 真实 LLM 行为消融（用户连发三次强调））→ total 173→174，其余不变（RDB-38）
    # §4S847-855 新增 4 个审计目录 → total 178（RDB-39..42）；
        # §4S855 补记五（工具链充分性根治）+1 → 179
    # §4S855 补记八（darwin-skill 精研消融，prereg 22c71ae4）+1 → 181→182
    # §4S855 补记十三（PCC 动态口径根治）+1 → 182→183，其余不变
    assert (r["total"], r["five_piece_complete"], r["three_locks_intact"], r["both_ok"]) == (
    # §4S855 补记十五：+2 Safari 取料+精研审计目录
        # §4S893 audit 目录计数维护 185→203（诚实目录增长；断言行保持裸格式供 _current_depth 解析）
        # §4S908 增量精研/借鉴审计目录 10 个 → 203→213（裸格式保持供 _current_depth 解析）
        213, 34, 31, 30)


def test_h01_real_gates_still_ok_after_containment():
    import svagent.forensic_gates as fg
    import svagent.forensic_gates_ext as ex
    v1, t1 = fg.adjudicate_criterion_origin_honesty()
    assert v1.action == "ok"
    assert t1["source_verification"]["all_verified"] is True
    assert t1["source_verification"]["out_of_root"] == []
    v2, t2 = ex.adjudicate_silent_failure_honesty()
    assert v2.action == "ok"
    assert t2["source_verification"]["all_verified"] is True
    assert t2["source_verification"]["out_of_root"] == []
