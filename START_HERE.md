# START HERE — 从这里开始

> **本仓证明**：coding agent 能自证，不是因为模型懂代码，而是因为它把「对不对」交给了会越来越完整的外置判据——而这套外置判据环境本身，可以被 agent 递归地造出来。

本页是给第一次点进来的浏览者的一页式导览。它只读、不改任何仓库字节。完整推导见 [commentary.md](commentary.md)，换会话先读 [SESSION_HANDOFF.md](SESSION_HANDOFF.md)。

> 目录平铺是刻意的：脚本与 SHA256 锁记录了精确路径，移动会破坏可复现性——所以整理靠导航，不靠移动文件。想要带卡片与配色的网页版，见 [START_HERE.html](START_HERE.html)（需 GitHub Pages 或本地打开才渲染）。

---

## 一眼看全貌

下列数字由只读盘点脚本（`build_readme_stats.py`）现场重算并写入下方自动块，勿手改。

<!-- DOCSTATS:START -->
## 仓库现状（自动生成 · 运行 `python3 build_readme_stats.py --write` 刷新，勿手改）

| 指标 | 数值 | 来源（现场实测） |
|---|---|---|
| 推导进度 | §1–§115 | `commentary.md` 最高节 |
| 交接账本 | §4S811 | `SESSION_HANDOFF.md` 最高节标记 |
| 知识库条目 | 507 | `knowledge_base_store.json` |
| 会拦门禁 check_* | 1616 | `svagent/*.py` AST 扫描 |
| 测试项 | 1773 | 历史 soundness 锚点 20261201（非现场值，勿改；现场值见下行） |
| 现场测试项 | 13006 | `pytest --collect-only` 现场实测 |
| 测试文件 | 523 | `tests/` + `life_kernel/tests/` |
| 可执行模块 | 486 | `svagent/*.py`（不含 `__init__.py`） |
| 注册入口 / 模块 | 279 / 108 | `svagent._LAZY` |
| 自检用例 / no_contract | 100 / 6 | `run_mechanism_selfcheck()` |
| 盲区 defined/registered/covered | 98 / 98 / 98 | `detect_registration_blindspot()` |
| 边界违规 | 0 | `run_mechanism_selfcheck()` |
| 预注册完整性 | 144/144，drift 0 | `check_prereg_integrity()` |
| 证据目录 | 158（五件套齐全 34） | `audit_*/` 实测 |

> 诚实边界：模拟线（autopoiesis/self_evolving/telos/axiology/mechanism/estimation）
> 的输出均标注 `evidence_scope: synthetic`，是方法演示，不外推为真实世界自进化能力。
<!-- DOCSTATS:END -->

> 口径：每条线遵循同一纪律——**预注册 → SHA256 锁存 → 证据 → 结果 → 报告**。数字以本页自动块为准（运行 `python3 build_readme_stats.py --write` 刷新）。

---

## 核心命题与导航卡

| 卡片 | 一句话 | 权威源 |
|---|---|---|
| 核心命题 | 把「对不对」交给越来越完整的外置判据；这套环境本身可被递归造出 | [README.md](README.md) |
| 三层递归 | L0 产物层 → L1 判据层 → L2 元层；唯一持久化的是 Environment | [README.md](README.md) |
| 独立审计 | 两轮第三方独立审计——FJ 让门禁从「填表裁判」变成「取证法官」 | [INDEPENDENT_AUDIT_20261130.html](INDEPENDENT_AUDIT_20261130.html) |
| 生命内核 | 不可变宪法层 + 自主感知 + novelty 守卫 + O→A→I→V 进化闭环（v7.5.0） | [LIFE_KERNEL.md](LIFE_KERNEL.md) |
| 交流认知链 | 日常语言逐层追问、经真实 Agent 问答验证搭出的交流判据（§4S4–§4S12） | [COMMUNICATION_THEORY_CLOSURE_20261127.html](COMMUNICATION_THEORY_CLOSURE_20261127.html) |
| 价值与裁定 | 用户裁定权最小中断：删仓否决权、token 不外泄、法律与公序良俗为三条不可让渡红线 | [BOUNDARY_ATTESTATION_20261201.html](BOUNDARY_ATTESTATION_20261201.html) |

---

## 按你的目的选一条路

**① 3 分钟了解**
1. [README.md](README.md) 核心命题 + 实测结果
2. [本页数字](#一眼看全貌) 建立规模感
3. [诚实边界](#诚实边界先读这段再下结论) 知道它不声称什么

**② 想验证真假**
1. [独立审计（初轮）](INDEPENDENT_AUDIT_20261122.html) 挑出 0 个自读证据的门禁
2. [独立审计（二轮）](INDEPENDENT_AUDIT_20261130.html)
3. [边界实证](BOUNDARY_ATTESTATION_20261201.html) 三条红线机器实证

**③ 想复现工程**
1. [仓库地图](REPOSITORY_MAP.md) 按 A–N 归位
2. [快速开始](README.md) 12 条 demo 命令
3. `python3 -m pytest -q` 全量回归

**④ 关心裁定与纪律**
1. [三条红线 / 三禁区](BOUNDARY_ATTESTATION_20261201.html)
2. [9 项 GATED 裁定清单](RULING_CHECKLIST_20261201.html)
3. [会话接续账本](SESSION_HANDOFF.md)（append-only）

---

## 14 条研究线（A–N）

| 线 | 主题 | 一句话 | 主要文件 |
|---|---|---|---|
| A | **叙事核对主线** | 项目起点：生成→判据→定位→返工→交接的核心闭环 | `svagent/core.py · verifiers.py · harness.py · handoff.py` |
| B | **真实财报真实性检验** | 东方财富真实财报 + 造假对照提前检出 | `svagent/finance_fetch.py · finance_audit.py` |
| C | **彩票/随机性诊断** | 双色球随机性诊断与回溯 | `svagent/ssq_randomness.py` |
| D | **AI 生成文本检测** | 网文 AI 文本检测 + 预注册锁存 | `svagent/ai_text_detect.py` |
| E | **仓储/宏观主题** | 库存周期与康波研究（上下文） | `svagent/inventory_cycle.py` |
| F | **回溯审计与整改** | 失败回溯 → 审计 → 整改闭环 | `svagent/retro_audit.py · retrospective.py` |
| G | **文章事实核查** | 外部文本核查练习 | `factcheck_report.html · ms_article_report.html` |
| H | **证券 RSI** | 相对强弱指标线（与 I 线区分） | `svagent/rsi_prospect.py` |
| I | **递归自改进 RSI** | Recursive Self-Improvement 主线 | `svagent/sim_framework · improvement_memory.py` |
| J | **RSI-Structure 综述** | 经验如何变结构（综述线） | `svagent/rsis_framework_analysis.py` |
| K | **DeepMind AGI 观点文** | 《What comes after AGI?》精研 | `svagent/agi_essay_analysis.py` |
| L | **知识库本体** | 可寻址知识库与消费痕迹 | `svagent/knowledge_base.py` |
| M | **DGM 论文研读** | DGM + 架构对比（§49–§50） | `svagent/dgm_svl_compare · growth_bridge.py` |
| N | **SWE-Gym 精研** | verifier 奖励攻击面实证（§52） | `audit_swegym/` |

每条线点 [仓库地图](REPOSITORY_MAP.md) 进入对应章节。

---

## 近期围墙内实证（§4S237–§4S242）

连续多轮在「不解锁 GATED / 不出域 / 不自封」边界内，把「严谨诚信」从口头承诺做成可回源机制。

| 实证 | 内容 | 报告 |
|---|---|---|
| 围墙内边界实证 | 三条红线 + 三禁区可回源机器实证 | [BOUNDARY_ATTESTATION_20261201.html](BOUNDARY_ATTESTATION_20261201.html) |
| 实证质量审计 | AST 静态审计 live_regression 真读现场 | [EVIDENCE_QUALITY_AUDIT_20261201.html](EVIDENCE_QUALITY_AUDIT_20261201.html) |
| 对抗判据审计 | 审计审计者：4 组诱饵绕过 / 严格判据检出 | [ADVERSARIAL_CRITERIA_AUDIT_20261201.html](ADVERSARIAL_CRITERIA_AUDIT_20261201.html) |
| 地基锚点一致性 | 手敲 SHA 共识与现场对拍，披露无单一源边界 | [FOUNDATION_ANCHOR_CONSISTENCY_20261201.html](FOUNDATION_ANCHOR_CONSISTENCY_20261201.html) |
| 裁定清单 | 9 项 GATED 勾选受理，逐项索取目标值 + 绑定回执 | [RULING_CHECKLIST_20261201.html](RULING_CHECKLIST_20261201.html) |
| 沙盒野蛮生长 | 围墙内外双轨可视化的能力生长边界 | [WILD_GROWTH_SANDBOX_20261201.html](WILD_GROWTH_SANDBOX_20261201.html) |

---

## 诚实边界（先读这段再下结论）

- **机制可运行 ≠ 能力有效**：门禁/自检/审计只证结构与声明自洽，不承诺真的防住攻击或判对事实。
- **判定权归用户**：所有 verdict 保持三值纪律，Ambient 恒 0，不自封 L5 / 不宣称收官或授权失效。
- **实证 ≠ 执行**：边界实证、判据审计均为只读承接层，不解锁任何 GATED 项、不放行、不执行。
- **落账 ≠ 收官**：SESSION_HANDOFF.md 为 append-only 历史，逐轮记录但不等于最终裁决；终局裁定权在用户（宪法修正案 A1-V / A2，用户 2026-12-07 亲口确认 A2 有效）：用户在价值层保留删仓否决权与主动否决权，除此之外默认自动放行、沉默不构成否决；事实层裁定归机械证据，不由任何人的沉默搁置。
- **模拟线诚实标记**：autopoiesis / self_evolving / telos / axiology 等输出标注 `evidence_scope: synthetic`，是方法演示，不外推为真实世界自进化能力。
- **L3 未达**：多轮异家 Agent 全链外置仍标 `l3=false` / `absolute=false`，结论有边界，不翻案。

### 三条红线（不可让渡）

| 红线 | 状态 |
|---|---|
| ① 删仓否决权 | 用户随时可一键删仓/否决，全程完好，机器不可剥夺 |
| ② token 不外泄 | 凭据字面扫描 0 命中；负向注入可检出；导览页零外部资源引用 |
| ③ 法律与公序良俗 | 不可机器自动判定，仅留人工裁定位，绝不输出「已合规=True」 |

---

本页为只读导览，新增于 2026-12-01，未修改任何既有仓库字节。欲深入请读 [REPOSITORY_MAP.md](REPOSITORY_MAP.md) · [commentary.md](commentary.md) · [SESSION_HANDOFF.md](SESSION_HANDOFF.md)。
