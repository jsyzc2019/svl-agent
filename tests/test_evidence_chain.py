"""证据链强制执行测试（阶段3：双格式锁/五件套完整度/失配拒判）。"""
import shutil
import pytest

from svagent.evidence_chain import (
    sha256_file, verify_chain, require_intact, ChainIntegrityError,
    audit_all, live_regression,
)
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent


def test_sha256_file():
    assert len(sha256_file(_ROOT / "audit_evosteer" / "prereg.json")) == 64


def test_single_lock_verified():
    r = verify_chain(_ROOT / "audit_evosteer")
    assert r.five_piece_complete
    assert r.intact
    byname = {c.lock: c for c in r.locks}
    assert byname["prereg.sha256"].kind == "single"
    assert byname["prereg.sha256"].ok


def test_manifest_lock_format_no_false_alarm():
    """清单格式锁（hash␠␠filename）应被识别为 manifest，不误判为失配。"""
    r = verify_chain(_ROOT / "audit_evosteer")
    m = {c.lock: c for c in r.locks}["manifest.sha256"]
    # evosteer manifest 是单行锁
    assert m.kind == "single" and m.ok
    # flashprove 用 source.sha256 清单代 manifest → 如实标注为 manifest_alt
    fp = verify_chain(_ROOT / "audit_flashprove")
    fpm = {c.lock: c for c in fp.locks}
    assert fpm["manifest.sha256"].kind == "manifest_alt"


def test_tamper_detected_and_rejected(tmp_path):
    """篡改 prereg.json → 锁失配 → require_intact 拒判（F2 决定性验收）。"""
    src = _ROOT / "audit_evosteer"
    dst = tmp_path / "audit_x"
    shutil.copytree(src, dst)
    assert require_intact(dst).intact
    p = dst / "prereg.json"
    p.write_text(p.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert not verify_chain(dst).intact
    with pytest.raises(ChainIntegrityError):
        require_intact(dst)


def test_historical_dir_honestly_marked():
    """历史目录（fg_compare 无 engine/result/prereg）如实标注，不伪造。"""
    r = verify_chain(_ROOT / "audit_fg_compare")
    assert not r.five_piece_complete
    assert "历史证据" in r.integrity_note or "缺" in r.integrity_note


def test_audit_all_counts():
    a = audit_all(str(_ROOT))
    # 每新增一个完整证据目录，total 与 five_piece_complete 各 +1（随仓库成长更新，不放宽）
    # §108 跨集复现确认 + 外部 orchestrator 审计目录加入 → total 50→52 / five_piece 33→34 / 三锁 30→31
    # §110 异厂商 designer 受控实验目录（缺 gate_prereg，受控轮不编译新门禁）→ total 52→53，five_piece/三锁不变
    # §111 准入规则 AST v2 修订验证目录（受控轮不编译门禁）→ total 53→54
    # §112 真正跨厂商 designer 交叉目录（受控轮不编译门禁）→ total 54→55
    # §113 跨集×跨厂商 2×2 闭合目录（受控轮不编译门禁）→ total 55→56，five_piece/三锁不变
    # §114 解释者独立性受控验证目录（受控轮不编译门禁）→ total 56→57，five_piece/三锁不变
    # §115 解释者跨厂商交叉确认目录（受控轮不编译门禁）→ total 57→58，five_piece/三锁不变
    # L3 外家 Agent 全链外置验收目录（计划/契约+验收器，不编译门禁）→ total 58→59，five_piece/三锁不变
    # §L3-R2 缺口定向外置验收目录（契约+验收器+裁决引擎，不编译门禁）→ total 59→60，five_piece/三锁不变
    # §4ao prove_canary_construct_validity 诊断脚本归入 gap_targeted 目录未增审计目录
    # §4ap 构念效度增强集 §100-CE 目录（预注册+回放器，内部受控诊断不编译门禁）→ total 60→61，five_piece/三锁不变
    # §4ge 独立性前提证伪目录（audit_aggregation_dependence，证伪Safari非门禁目录、无五件套）→ total 61→62
    # §4gi 外部时间锚证据快照目录（audit_temporal_anchor，remote_evidence+prereg+result，非五件套）→ total 62→63
    # §4gu 论证取证工作台产品化目录（audit_argument_audit，规则+引擎+验证结果+截图，非五件套）→ total 63→64
    # §4gy vanity 自检反用回自己目录（audit_vanity_selfaudit，预注册+引擎+结果，非五件套）→ total 64→65
    # §4gb 财报构念效度目录（audit_finance_construct_validity，预注册+引擎+结果+候选证伪记录，非五件套）→ total 65→66
    # §4hc 记忆治理审计目录（audit_memory_governance，预注册+引擎+结果，候选不写回，非五件套）→ total 66→67
    # §4hf 裁定回执一致性目录（audit_decision_receipt，首用快照+引擎+结果，非五件套）→ total 67→68
    # §4hg 权威态结构化定位目录（audit_authoritative_state，首用快照+结果，非五件套）→ total 68→69
    # §4hi 注意力预算终止器官目录（audit_affect_budget，首用快照+结果，非五件套）→ total 69→70
    # §4ij 本体同一性器官目录（audit_self_identity，首用快照+结果，非五件套）→ total 70→71
    # §4S1 Safari 本体前提打靶目录（audit_safari_self_identity，结果+引擎+4篇一手原文，非五件套）→ total 71→72
    # §4S2 Safari 注意力预算前提打靶目录（audit_safari_affect_budget，结果+引擎+4篇一手原文，非五件套）→ total 72→73
    # §4S3 Safari 路标下一猎场目录（audit_safari_social_agents，结果+引擎+6件一手原文+SHA清单，非五件套）→ total 73→74
    # §4S4 真实Agent对话目录（audit_agent_dialogue，4轮真实一问一答逐字落档+completion id，非五件套）→ total 74→75
    # §4S103 记忆体物理层治理清理清单目录（audit_memory_footprint_20261129，仅cleanup_manifest.json，
    #   非五件套/无三锁）→ total 75→76，five_piece/three_locks不变
    # §4S142 Context Language Models 精研目录（audit_context_language_models，一手回源+prereg+gate_prereg+
    #   门禁 context_self_edit_integrity+测试+报告，非五件套/无三锁）→ total 76→77，five_piece/three_locks不变
    # §4S144 Mind2Act World 精研目录（audit_mind2act_world，一手回源+prereg+gate_prereg+
    #   门禁 diagnostic_mode_honesty+测试+报告，非五件套/无三锁）→ total 77→78，five_piece/three_locks不变
    # P1-B 离线 pin 证据目录（audit_external_pin，仅 pin pointer 指纹对拍证据，非五件套/无三锁）
    #   → total 78→79，five_piece/three_locks 不变
    # 2026-12-09 Safari E1 门槛统计前提打靶目录（audit_external/safari_e1_threshold_20261209，
    #   prereg+一手原文+引擎+result，非五件套/无三锁）→ total 79→80，five_piece/three_locks 不变
    # §4S600 编码Agent评审流水线借鉴目录（audit_code_review_pipeline_20261210，
    #   sources+prereg+result 三件套但无五件套/无三锁）→ total 80→81，five_piece/three_locks 不变
    # §4S602 多Agent工程化编排借鉴目录（audit_multi_agent_orchestration_20261210，
    #   sources+prereg+result 三件套但无五件套/无三锁）→ total 81→82，five_piece/three_locks 不变
    # §4S603 Gemini DemoLab 借鉴目录（audit_demolab_20261210，
    #   sources+prereg+result 三件套但无五件套/无三锁）→ total 82→83，five_piece/three_locks 不变
    # §4S604 Hindsight 四网络记忆借鉴目录（audit_hindsight_20261210，
    #   sources+prereg+result 三件套但无五件套/无三锁）→ total 83→84，five_piece/three_locks 不变
    # §4S606 OpenShell 策略边界借鉴目录（audit_openshell_20261210，
    #   sources+prereg+result 三件套但无五件套/无三锁）→ total 84→85，five_piece/three_locks 不变
    # §4S608 AlphaLab 自主研究借鉴目录（audit_alphalab_20261210，
    #   sources+prereg+result 三件套但无五件套/无三锁）→ total 85→86，five_piece/three_locks 不变
    # §4S611 darwin-skill 进化借鉴目录（audit_darwin_20261211，
    #   sources+prereg+result 三件套但无五件套/无三锁）→ total 86→87，five_piece/three_locks 不变
    # §4S613 BIA 已覆盖项四环节流程改进目录（audit_borrow_integrate_20261211，
    #   sources+prereg+result 三件套但无五件套/无三锁）→ total 87→88，five_piece/three_locks 不变
    # §4S615 候选探针判定力消融实证目录（audit_ablation_validation_20261211，
    #   sources+prereg+result+runner 但无五件套/无三锁）→ total 88→89，five_piece/three_locks 不变
    # §4S617 AQuA 递归研究治理借鉴目录（audit_aqua_20261211，
    #   sources+prereg+result+归一化文本 但无五件套/无三锁）→ total 89→90，five_piece/three_locks 不变
    # §4S619 AIG 规则治理借鉴目录（audit_aig_20261211，
    #   sources+prereg+result+两 snapshot 但无五件套/无三锁）→ total 90→91，five_piece/three_locks 不变
    # §4S621 Verification Plateau / verifier-lag 借鉴目录（audit_solver_selection_lag_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log 但无五件套/无三锁）→ total 91→92，five_piece/three_locks 不变
    # §4S622 Hegel Machine / assumption-lineage 借鉴目录（audit_assumption_lineage_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log 但无五件套/无三锁）→ total 92→93，five_piece/three_locks 不变
    # §4S623 Self-Evolve Safely / misevolution 借鉴目录（audit_misevolution_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log 但无五件套/无三锁）→ total 93→94，five_piece/three_locks 不变
    # §4S624 Experience Compression Spectrum / 压缩谱系 借鉴目录（audit_compression_spectrum_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log 但无五件套/无三锁）→ total 94→95，five_piece/three_locks 不变
    # §4S625 Consistency Gap / 一致性缺口 借鉴目录（audit_consistency_gap_20261212，
    #   sources+prereg+result+两 snapshot+fetch_log 但无五件套/无三锁）→ total 95→96，five_piece/three_locks 不变
    # §4S626 MemRSI 策略-harness 协同进化 借鉴目录（audit_memrsi_20261212，
    #   sources+prereg+result+三 snapshot+fetch_log 但无五件套/无三锁）→ total 96→97，five_piece/three_locks 不变
    # §4S627 Hermes Agent 闭环学习循环 借鉴目录（audit_hermes_agent_20261212，
    #   sources+prereg+result+九源取证+fetch_log 但无五件套/无三锁）→ total 97→98，five_piece/three_locks 不变
    # §4S628 aiXdecision-4b 决策接口与 harness 证据链 借鉴目录（audit_aixdecision_4b_20261212，
    #   sources+prereg+result+20源取证 但无五件套/无三锁）→ total 98→99，five_piece/three_locks 不变
    # §4S629 人脑睡眠清理机制/夜间巩固轨道 借鉴目录（audit_sleep_consolidation_20261212，
    #   sources+prereg+result+4源取证 但无五件套/无三锁）→ total 99→100，five_piece/three_locks 不变
    # §4S630 夜间巩固轨道转正 OCP 借鉴目录（audit_consolidation_promotion_20261212，
    #   prereg+result 复用 sources 但无五件套/无三锁）→ total 100→101，five_piece/three_locks 不变
    # §4S631 Agent自进化四框架决策链 EVO-FW 借鉴目录（audit_evolution_frameworks_20261212，
    #   sources+prereg+result+4源取证 但无五件套/无三锁）→ total 101→102，five_piece/three_locks 不变
    # §4S632 Terminal-RSI 边界判据 TRSI 借鉴目录（audit_terminal_rsi_20261212，
    #   sources+prereg+result+11源取证 但无五件套/无三锁）→ total 102→103，five_piece/three_locks 不变
    # §4S633 TWMI-Bench 边界判据 TWMI 借鉴目录（audit_twmi_bench_20261212，
    #   sources+prereg+result+11源取证 但无五件套/无三锁）→ total 103→104，five_piece/three_locks 不变
    # §4S634 Science Robotics 交互边界判据 SRI 借鉴目录（audit_scirobotics_interaction_20261212，
    #   sources+prereg+result+5源取证 但无五件套/无三锁）→ total 104→105，five_piece/three_locks 不变
    # §4S636 异构计算判据 HC 借鉴目录（audit_heterogeneous_compute_20261213，
    #   sources+prereg+result+5源取证 但无五件套/无三锁）→ total 105→106，five_piece/three_locks 不变
    # §4S637 GWT 选择性访问判据 GSA 借鉴目录（audit_gwt_selective_access_20261213，
    #   sources+prereg+result 待写+4源取证 但无五件套/无三锁）→ total 106→107，five_piece/three_locks 不变
    # §4S638 夜间真跑名单动态调度判据 DRR 借鉴目录（audit_dynamic_replay_roster_20261213，
    #   sources+prereg+result+3源取证 但无五件套/无三锁）→ total 107→108，five_piece/three_locks 不变
    # §4S639 动态名单配对消融对照判据 DRA 借鉴目录（audit_dynamic_roster_ablation_20261213，
    #   sources+prereg+result+3源取证 但无五件套/无三锁）→ total 108→109，five_piece/three_locks 不变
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
    # §4S648 OPG 双向义务保全借鉴目录（audit_ai_native_skill_compiler_20261213，
    #   sources+prereg+result+16源码取证，非五件套）→ total 116→117，其余不变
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
    #   均非五件套）→ total 125→136；five_piece_complete / three_locks_intact 不变（B11 测试基线维护先例）
    # §4S787–§4S788 新增 2 个审计目录（知乎 RSI 精研一手锚点、负知识 schema）→ total 136→138，其余不变
    # §4S790 新增 1 个审计目录（负知识闭环）→ total 138→139，其余不变（B11 测试基线维护先例）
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
    # §4S847 新增 1 个审计目录（SAFARI 自验证链自主验证）→ total 174→175，其余不变（RDB-39）
    # §4S852 新增 1 个审计目录（WorldShop 借鉴评估，十天授权 LOOP-001）→ total 175→176，其余不变（RDB-40）
    # §4S853 新增 1 个审计目录（记忆蒸馏根因根治，LOOP-002）→ total 176→177，其余不变（RDB-41）
    # §4S855 新增 1 个审计目录（统一验证样本库，LOOP-003）→ total 177→178，其余不变（RDB-42）
    # §4S855 补记五（prereg fbc1c196 工具链充分性根治）新增 1 个审计目录 → total 178→179
    # §4S855 补记六（BBM 精研消融，prereg 779ce6b5）新增 1 个审计目录 → total 179→180
    # §4S855 补记七（Hamel 基准精研消融，prereg 8f05b6c1）新增 1 个审计目录 → total 180→181
    # §4S855 补记八（darwin-skill 精研消融，prereg 22c71ae4）新增 1 个审计目录 → total 181→182
    # §4S855 补记十三（PCC 动态口径根治，prereg+result+旁车形态，同近期审计目录）新增 1 个审计目录 → total 182→183，其余不变
    # §4S855 补记十五：Safari 取料+精研新增 2 个审计目录 → total 183→185。
    # §4S893：2026-12-31 新增 18 个审计目录（audit_mcp_interop_20261231/audit_change_eval_20261231/
    # audit_observability_20261231/audit_safari_expfail_20261231/audit_coding2anything 系列/
    # audit_kb_depth_20261231/audit_symbiosis_20261231/audit_constraint_weekly 月报等）
    # → total 185→203，其余不变（诚实目录增长，非回归）
    # §4S908：§4S894-907 增量审计目录 10 个 → 203→213（与 test_h01 裸断言同步供 _current_depth 解析）
    assert a["total"] == 213
    assert a["five_piece_complete"] == 34
    assert a["three_locks_intact"] == 31
    assert 0 < a["three_locks_intact"] <= a["total"]


def test_live_regression():
    r = live_regression()
    assert r["all_passed"] and all(r["checks"].values())
