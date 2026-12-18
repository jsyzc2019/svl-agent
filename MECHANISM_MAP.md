# 机制地图 — 判据分层全景

> 一页看懂「本仓在验证什么、判据怎么分层」。所有数字由现场只读统计得出（2026-12-02，账本 §4S267），可点「回源」复算。本页只读、不修改任何仓库字节。
>
> 第一次来先看 [START_HERE.md](START_HERE.md)；完整推导见 [commentary.md](commentary.md)；换会话先读 [SESSION_HANDOFF.md](SESSION_HANDOFF.md)。要卡片配色网页版见 [MECHANISM_MAP.html](MECHANISM_MAP.html)（本地或 Pages 打开才渲染）。

---

## 一句话命题

**把「对不对」交给会越来越完整的外置判据；而这套判据环境本身，可以被 agent 递归地造出来。**

地图就是这套判据环境的平面图：分三层递归、六类职责、单向冻结边界。

---

## 全貌数字（现场统计 · 可回源）

<!-- DOCSTATS:START -->
## 仓库现状（自动生成 · 运行 `python3 build_readme_stats.py --write` 刷新，勿手改）

| 指标 | 数值 | 来源（现场实测） |
|---|---|---|
| 推导进度 | §1–§115 | `commentary.md` 最高节 |
| 交接账本 | §4S732 | `SESSION_HANDOFF.md` 最高节标记 |
| 知识库条目 | 507 | `knowledge_base_store.json` |
| 会拦门禁 check_* | 1570 | `svagent/*.py` AST 扫描 |
| 测试项 | 1773 | 历史 soundness 锚点 20261201（非现场值，勿改；现场值见下行） |
| 现场测试项 | 12327 | `pytest --collect-only` 现场实测 |
| 测试文件 | 481 | `tests/` + `life_kernel/tests/` |
| 可执行模块 | 458 | `svagent/*.py`（不含 `__init__.py`） |
| 注册入口 / 模块 | 279 / 108 | `svagent._LAZY` |
| 自检用例 / no_contract | 100 / 6 | `run_mechanism_selfcheck()` |
| 盲区 defined/registered/covered | 98 / 98 / 98 | `detect_registration_blindspot()` |
| 边界违规 | 0 | `run_mechanism_selfcheck()` |
| 预注册完整性 | 144/144，drift 0 | `check_prereg_integrity()` |
| 证据目录 | 125（五件套齐全 34） | `audit_*/` 实测 |
| 注册入口动词分层 | adjudicate_7 / audit_5 / check_36 / detect_2 / guard_1 / other226 / verify_2 | `svagent._LAZY` key 前缀 |

> 诚实边界：模拟线（autopoiesis/self_evolving/telos/axiology/mechanism/estimation）
> 的输出均标注 `evidence_scope: synthetic`，是方法演示，不外推为真实世界自进化能力。
<!-- DOCSTATS:END -->

> 回源命令：`python3 build_readme_stats.py`（打印四块 + JSON）；单项目可现场运行 `python3 -c "import svagent as S; print(len(S._LAZY))"` / `python3 -m pytest --collect-only` / `python3 -c "import svagent.mechanism_selfcheck as M; v=M.run_mechanism_selfcheck(); print(v.total, v.n_no_contract)"`。数字以本页自动块为准。

---

## 三层递归架构

判据不是一堆并列脚本，而是有方向的递归：**下层被上层审判，唯一被持久化的是判据环境本身。**

| 层 | 名称 | 内容 | 是否进判定 |
|---|---|---|---|
| **L0** | 产物层 | 研究线产出的报告、分析、模拟结果（`agi_essay`、`finance_*`、`ssq_*`、`sim_framework` 等 29 个基础模块） | 否——只是被检验的对象 |
| **L1** | 判据层 | 108 个承接模块 / 279 入口，`check_*` `adjudicate_*` `forensic_*` `guard_*` 会拦会判会降级 | 是——会拦、会判、会降级的动作 |
| **L2** | 元层 | `mechanism_selfcheck`、`evidence_quality_audit`、`adversarial_criteria_audit`、`foundation_anchor_consistency`、`prereg_integrity`——审计判据本身的判据 | 是——但只审计结构，不代替裁定 |

> **L3 未达**：多轮异家 Agent 全链外置仍标 `l3=false` / `absolute=false`。不宣称跨模型绝对独立，不翻案。

递归方向：`L0 产物 → L1 判据审判 → L2 元层审判判据 → 结论沉淀回 L0 账本`。账本 append-only、冻结字节锁死，构成递归的「环境」。

---

## L1 六类职责分层（108 模块）

按下表把 108 个注册模块按**主职责**归类（关键词优先级规则，可重叠——一个模块常兼多职，只按最主要的一面归档）。完整名单见各层内链接。

| 职责类 | 模块数 | 代表模块 | 在地图中的作用 |
|---|---|---|---|
| **核心工程与生命周期** | 31 | `goal_verifier_loop` · `heartbeat_writeback_guard` · `evaluation_reliability` · `session_continuity` | 把真实工程故障 / 论文机制编译成会判动作 |
| **诚实性门禁** | 29 | `proof_boundary_honesty` · `evidence_scope` · `silent_failure_honesty` · `boundary_attestation` | 判据声明的边界是否诚实、有无过度声称 |
| **审计·取证·自检** | 23 | `forensic_gates` · `evidence_chain` · `mechanism_selfcheck` · `adversarial_criteria_audit` | 从「填表裁判」变「取证法官」，审计审计者 |
| **价值与裁定轨** | 10 | `value_foundation` · `value_adjudication` · `deliberation_engine` · `ruling_intake` | 宪法契约 → 裁定执行 → 辨论 → 受理 |
| **自进化与改进** | 5 | `autopoiesis` · `self_evolving` · `evolution` · `evolvable_keyframe` | 判据环境自己把自己造完整（标 synthetic，不外推） |
| **记忆·检索·知识** | 4 | `knowledge_base` · `improvement_memory` · `memory_scope` | 可寻址知识库 + 记忆作用域门禁 |

> 另：29 个核心基础模块（`core.py` · `harness.py` · `verifiers.py` · `handoff.py` 等）不进 `_LAZY`，经直接调用参与 L0，见 [仓库地图](REPOSITORY_MAP.md)。

### 279 入口的动词分层

动词分层的**实时计数见本页顶部 DOCSTATS 自动块的「注册入口动词分层」行**（`build_readme_stats.py` from `svagent._LAZY` key 前缀，勿手改）。语义分层保持不变：

| 动词 | 语义 |
|---|---|
| `live_*` | 现场回归（live_regression / live_*），证伪实证的锚点 |
| `check_*` | 会拦——执行前拦截、分类判定 |
| `adjudicate_*` | 会判——逐项裁定、目标值受理 |
| `audit_*` | 会审计——审计审计者 |
| `guard_*` / `detect_*` / `verify_*` | 守卫 / 检出 / 验证的专用动作 |
| 其他（run/kb/unlock/sync…） | 运行、知识、幂等锁、同步等支撑动作 |

---

## 守恒机制（判据可信的机械保证）

每一条判据都嵌在四道守恒里，改动必须机械同步、不许放水：

守恒机制的**实时数值见本页顶部 DOCSTATS 自动块**（预注册完整性 / 自检用例+no_contract / 盲区 defined·registered·covered / 边界违规），由 `build_readme_stats.py` 现场重算，勿手改；机制说明保持不变：

| 守恒 | 机制 |
|---|---|
| **预注册锁定** | `prereg_*.json` 的 pre digest 实现前锁定，post 回填后全等 |
| **自检计数** | `_LAZY` 新增 `live_regression` → total +1 / no_contract +1 |
| **盲区守恒** | AST 扫描 `defined` = 注册表 `registered` = 覆盖 `covered` |
| **冻结字节** | 八件权威态 SHA256 锁，零漂移（`life_kernel` 冻结锚点） |

> 本轮方向 3 是纯展示层，**未新增任何判据入口**，因此上述四个守恒值全部保持不变——地图只呈现，不改动它们。

---

## 近期机制编译（§4S251–§4S267）

最近几轮把「明示借鉴」的文献/真实故障都编译成只读判据层，而非概念映射：

| 来源 | 承接层 | 编译的机制 |
|---|---|---|
| Hadwiger 论文 | `proof_claim_comparator` | 证明声明的可机器验证比较 |
| ME-Brain | `evolvable_keyframe` / `compounding_archive_view` | 关键帧视图 / archive lineage 原子重建 |
| Jason Liu《Codex》 | `goal_verifier_loop` | goal+verifier、steering vs queuing、draft-not-send |
| RLOps 综述 | `generational_evidence_audit` | 证据跨代失效、可改范围、版本链可恢复 |
| dsh-superagent | `human_gated_coordination` | 授权门、observe 只记录、注意预算 |
| AEI 论文 | `aei_verification` | 结果验证三态、`S_valid=G·1[C]`、提出者不得独审 |
| 真实心跳写回故障 | `heartbeat_writeback_guard` | 非白名单写脏→rebase 卡死、冻结件不得落盘、stash 守卫充分性 |
| Sage S2.1 Flash | `sage_verifiable_env` | 可验证环境六门控（依赖图/真实性分层/回滚预算/反奖励黑客/公私隔离/失败路由） |
| GAP 修真 | `ssq_diagnose_view` / `secondary_contract` | 孤儿纳管视图 / 二级健康契约表（NOC 38→2） |
| FGSE 论文 | `falsification_gated_memory` | 记忆写入准入：结构化假设/可验证探针三元组/临时态评估/三条件提交门/提交后监控 |
| Self-Healing Harness | `corpus_level_guard` | 集合级守卫：单条准入≠集合监督/集合整体复审/guard三盲区披露 |
| INDEPENDENT_AUDIT 批评 | `evidence_strength_audit` | 证据强度四级分级/冒烟GREEN检出/自指循环检出/两套记分牌分离 |

> 全部只读、不写盘、不联网、不读凭证、不 import runner、不进最终判定；判定三值恒 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False`，Ambient=0。

---

## 14 条研究线（A–N）

| 线 | 主题 | 线 | 主题 |
|---|---|---|---|
| A | 叙事核对主线 | H | 证券 RSI |
| B | 真实财报真实性检验 | I | 递归自改进 RSI |
| C | 彩票/随机性诊断 | J | RSI-Structure 综述 |
| D | AI 生成文本检测 | K | DeepMind AGI 观点文 |
| E | 仓储/宏观主题 | L | 知识库本体 |
| F | 回溯审计与整改 | M | DGM 论文研读 |
| G | 文章事实核查 | N | SWE-Gym 精研 |

每条线遵循同一纪律：**预注册 → SHA256 锁存 → 证据 → 结果 → 报告**。按线进入见 [仓库地图](REPOSITORY_MAP.md)。

---

## 诚实边界（先读这段再下结论）

- **机制可运行 ≠ 能力有效**：门禁/自检/审计只证结构与声明自洽，不承诺真防住攻击或判对事实。
- **实证 ≠ 执行**：所有承接层是只读判据，不解锁任何 GATED 项、不放行、不执行。
- **判定权归用户**：verdict 恒三值，Ambient 恒 0，不自封 L5 / 不宣称收官或授权失效。
- **L3 未达 / 模拟线标 synthetic**：不外推为真实世界自进化能力。
- **三层递归已落地 ≠ 递归封闭**：环境仍在被持续审计和修正，不是已完成态。

### 三条红线（不可让渡）

| 红线 | 状态 |
|---|---|
| ① 删仓否决权 | 用户随时可一键删仓/否决，全程完好，机器不可剥夺 |
| ② token 不外泄 | 凭据字面扫描 0 命中；负向注入可检出；本页零外部资源引用 |
| ③ 法律与公序良俗 | 不可机器自动判定，仅留人工裁定位，绝不输出「已合规=True」 |

---

本页为只读地图，新增于 2026-12-02 §4S260，未修改任何判据模块或冻结字节。深入请读 [START_HERE.md](START_HERE.md) · [REPOSITORY_MAP.md](REPOSITORY_MAP.md) · [SESSION_HANDOFF.md](SESSION_HANDOFF.md)。
