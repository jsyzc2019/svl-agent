# 仓库地图（Repository Map）

> 本仓约 120 个根目录文件并非杂乱堆放，而是 **N 条彼此独立的实验/研究线** 的产物。
> 每条线遵循同一纪律：**预注册（preregistration）→ SHA256 锁存 → 证据 → 结果 → 报告**。
> 本文件按主题归位，帮助读者快速定位；文件路径刻意保持平铺，因为脚本内与锁存文件内
> 记录了这些精确路径，移动文件会破坏可复现性。

<!-- DOCSTATS:START -->
## 仓库现状（自动生成 · 运行 `python3 build_readme_stats.py --write` 刷新，勿手改）

| 指标 | 数值 | 来源（现场实测） |
|---|---|---|
| 推导进度 | §1–§115 | `commentary.md` 最高节 |
| 交接账本 | §4S817 | `SESSION_HANDOFF.md` 最高节标记 |
| 知识库条目 | 507 | `knowledge_base_store.json` |
| 会拦门禁 check_* | 1616 | `svagent/*.py` AST 扫描 |
| 测试项 | 1773 | 历史 soundness 锚点 20261201（非现场值，勿改；现场值见下行） |
| 现场测试项 | 13067 | `pytest --collect-only` 现场实测 |
| 测试文件 | 528 | `tests/` + `life_kernel/tests/` |
| 可执行模块 | 486 | `svagent/*.py`（不含 `__init__.py`） |
| 注册入口 / 模块 | 279 / 108 | `svagent._LAZY` |
| 自检用例 / no_contract | 100 / 6 | `run_mechanism_selfcheck()` |
| 盲区 defined/registered/covered | 98 / 98 / 98 | `detect_registration_blindspot()` |
| 边界违规 | 0 | `run_mechanism_selfcheck()` |
| 预注册完整性 | 144/144，drift 0 | `check_prereg_integrity()` |
| 证据目录 | 163（五件套齐全 34） | `audit_*/` 实测 |

> 诚实边界：模拟线（autopoiesis/self_evolving/telos/axiology/mechanism/estimation）
> 的输出均标注 `evidence_scope: synthetic`，是方法演示，不外推为真实世界自进化能力。
<!-- DOCSTATS:END -->

---

## 0. 阅读顺序（建议）

| 顺序 | 文件 | 作用 |
|---|---|---|
| 1 | `README.md` | 核心命题、三层递归、关键实测结果、设计原则 |
| 1.5 | `SESSION_HANDOFF.md` | **新旧会话接续**：现状、用户意图、纪律、未完成推送任务（换会话先读此） |
| 2 | `commentary.md` | 完整推导日志，§1–§105 逐节记录机制如何长出来（§89 = FJ 取证法官化工程；§90 = 自主运维首日 Pilot Day；§91 = 自主运维第二轮 RSI 声称审计；§92 = 自主运维第三轮记忆巩固治理；§93–§97 = 清单扩展安全合规 / benchmark 污染 / 目标来源 / 技能演化 / 成熟度自审；§98 = shared-start 受控对照执行 + L3 诚实重审；§99 = 评估器独立性 + 本仓评估器自审 + 系统安全红线落档；§100 = 冻结 held-out 独立性验证 + canary 抓到判据设计缺陷；§101 = 元 canary 投毒检测 + §100 canary 缺陷闭合 + Trusting Trust 无限回归诚实停手；§102 = 判据设计权外移 + 独立设计判据 D 交叉核验 + 不编译新门禁的最高杠杆示范；§103 = 设计者约束消融（去引导：抽 prompt 规则词 + id 中性化 + gt 文本反查物理隔离）→ D1b 无引导全对强加固 / D1a 暴露任务解释自由度 → DESTEER_PARTIAL；§104 = 字段名语义消融（claim/evidence→text_a/text_b，唯一变量=字段名方向语义）→ D2a tamper0.0 / D2b tamper0.5 均过准入但未恢复上游判据 → FIELD_NEUTRAL_DEPENDENT（结论首次翻转，定位可迁移边界）；§105 = 跨数据域字段名消融 2×2（换全新论文 2611.14326 检验 §104 外部效度，出题权外移独立标注者；四设计者全 core0.5 地板效应、field_gap 新0.0旧0.667→CROSS_DOMAIN_INCONCLUSIVE；根因取证=同构算法相反正类，真杠杆是正类语义取向）） |
| 3 | `REPOSITORY_MAP.md`（本文件） | 文件按主题归位 |
| 4 | `svagent/` | 可执行代码（模块数见本页顶部 DOCSTATS 自动块，惰性导入） |
| 5 | `tests/` | 回归测试（测试项数见本页顶部 DOCSTATS 自动块，`python3 -m pytest -q`） |

> 自主运维三清单（§90）：`WORKPLACES.md`（取料渠道地图）· `WORK_ITEMS.md`（话题版图）· `TIME_PLAN.md`（一日闭环+守恒条款）。

---

## 1. 核心代码与工程

| 位置 | 说明 |
|---|---|
| `svagent/` | 主包。核心闭环、自组织、判据自举、PDCA、认知/目的论/价值/机制/估参、知识库与各道门禁 |
| `tests/` | 全部回归测试，`test_<模块>.py` 与 `svagent/<模块>.py` 一一对应 |
| `examples/quickstart.py` | 最小上手示例 |
| `.github/workflows/ci.yml` | 三版本 Python 矩阵 + 12 个 smoke demo |
| `pyproject.toml` | 包元数据、依赖、pytest 配置 |
| `CONTRIBUTING.md` / `LICENSE` | 贡献规范 / MIT 许可 |

代码分层（由底到高）：

```
core → verifiers → harness → handoff          L0 产物层：生成→判据→返工→交接
      → experiment / evolution / self_evolving L1 判据层：自举 + 对抗红队 + 复利
      → autopoiesis / pdca                      L2 元层：开放自组织 + PDCA 驱动
      → insight / telos / axiology / mechanism / estimation   认知升级→目的论→价值→机制→估参
      → knowledge_base + 各 *gate/*analysis                   知识库与把外部经验编译成的门禁
```

> **⚠ 两套 L 坐标，勿混读（R3-3 术语消歧，2026-12-22，与 README「三层递归」同口径）**：
> - **机制层 L0/L1/L2**（即上方代码分层、`README.md` 三层递归、`LIFE_KERNEL.md` 所用）：描述 agent 内部递归结构——产物层 / 判据层 / 元层。
> - **RSI 自主度 L1–L5**（`SESSION_HANDOFF.md`、`R3_2_*`、各 `audit_*` 所用）：描述 Recursive Self-Improvement 的自主程度阶梯，即权威态 `l3_claimed` 指向的 L3。
>
> 两者**不是同一把尺子**。本仓「不宣称 L3 / `l3=false`」恒指 **RSI 自主度 L3**，与机制层是否已实现 L2 元层无关；
> 读者不得把「机制层 L2」读成「RSI L2」或据此推断已自封 RSI L3。三值守恒、终裁权在用户。

---

## 2. 实验/研究线索引

每条线的文件命名前缀即主题。带 `*_prereg.sha256` 的线遵循预注册锁存纪律。

### A. 叙事核对主线（项目起点）
- 代码：`svagent/core.py` `verifiers.py` `harness.py` `handoff.py` `demo.py`
- 构建：`build_blind_report.py` `build_audit_report.py` `build_reflection_report.py`
- 产物：`finance_blind_test_report.html` `finance_blind_test_result.json` `independent_audit_report.html` `framework_reflection_report.html`

### B. 真实财报真实性检验
- 代码：`svagent/finance_fetch.py` `finance_audit.py`
- 数据：`financials.json`（5 家真实公司 2021–2025 + 造假对照）、`real_financials_cache.json`、`sse_daily.json`、`china_monthly_raw.json` `china_ppi_monthly.json` `china_invsales_ratio.json`
- 预注册：`sse_preregistration.json` + `sse_prereg.sha256`
- 构建/产物：`build_sse_report.py` `build_finance...`；`sse_report.html` `sse_result.json` `sse_full_result.json`

### C. 彩票/随机性诊断（双色球）
- 代码：`svagent/ssq_randomness.py` `ssq_diagnose.py` `ssq_retrospective.py`
- 数据：`ssq_history.json`
- 预注册：`ssq_preregistration.json` + `ssq_prereg.sha256`
- 产物：`ssq_report.html` `ssq_result.json` `ssq_full_result.json` `ssq_retrospective_report.html` `ssq_retrospective_result.json` `ssq_retrospective_store.json`
- 构建：`build_ssq_report.py` `build_retro_ssq_report.py`

### D. AI 生成文本检测（网文）
- 代码：`svagent/ai_text_detect.py`、`ai_samples_raw.py`、`build_samples.py`
- 数据：`webnovel_samples.json`、`doupo_train.txt`、`doupo_raw.txt`
- 锁存：`samples.sha256`
- 预注册：`ai_detect_preregistration.json` + `ai_detect_prereg.sha256`
- 构建/产物：`build_aidetect_report.py`；`ai_detect_report.html` `ai_detect_result.json` `ai_detect_full_result.json`

### E. 仓储/宏观主题（上下文研究）
- `svagent/inventory_cycle.py` + `build_inventory_report.py` + `inventory_cycle_report.html`
- `kondratieff_data.py` `kondratieff_factcheck.json` `kondratieff_input.txt` + `build_kondratieff_report.py` + `kondratieff_report.html`

### F. 回溯审计与整改
- 代码：`svagent/retro_audit.py` `retrospective.py`
- 构建：`build_retro_audit_report.py` `build_retrospective_report.py` `build_remediation_report.py`
- 产物：`retro_audit_report.html` `retro_audit_result.json` `retrospective_report.html` `retrospective_store.json` `remediation_report.html`

### G. 文章事实核查（外部文本核查练习）
- `article_input.txt` `article_factcheck.json` + `build_factcheck_report.py` + `factcheck_report.html`
- `ms_article_input.txt` `ms_article_factcheck.json` `ms_factcheck_data.py` + `build_ms_report.py` + `ms_article_report.html`
- `hcnh_300627_report.html` + `build_hcnh_report.py`

### H. 证券 RSI（相对强弱指标）线 —— 注意与 I 区分
- 代码：`svagent/rsi_prospect.py`
- 预注册：`rsi_preregistration.json` + `rsi_prereg.sha256`；证据 `rsi_github_evidence.json`
- 构建/产物：`build_rsi_report.py`；`rsi_report.html` `rsi_result.json` `rsi_full_result.json`

### I. RSI = Recursive Self-Improvement（递归自改进）线
> 曾因术语歧义误判为 H 线证券指标，故立 `disambiguation_gate` 门禁（见 §3）。
- 论文原文：`rsi_sim_paper.pdf` / `.txt`
- 预注册：`sim_preregistration.json` + `sim_prereg.sha256`；证据 `rsi_sim_evidence.json`
- 产物：`sim_report.html` `sim_framework_result.json` + `build_sim_report.py`
- 四要素记忆模块：`svagent/improvement_memory.py` + `sim_memory_report.html` + `build_sim_memory_report.py`

### J. RSI-Structure 综述线（经验如何变结构）
- 原文：`rsi_structure_full.txt`（用户上传的官方 PDF 全文提取）、`rsi_structure_paper.pdf/.txt`、`rsi_structure_raw.txt`、`rsi_structure_page.html`、`or_note.json` `or_v1.json` `s2.json`（OpenReview 抓取留痕）
- 预注册：`rsi_structure_preregistration.json` + `rsi_structure_prereg.sha256`
- 修正记录：`rsi_structure_amendment.json` + `rsi_structure_amendment.sha256`（全文到手后的后验增量，不伪装预注册）
- 证据/结果：`rsi_structure_evidence.json` `rsi_structure_result.json`
- 构建/产物：`build_rsis_report.py` + `rsi_structure_report.html`
- 分析/门禁代码：`svagent/rsis_framework_analysis.py` `component_attribution.py` `evaluation_reliability.py`

### K. DeepMind《What comes after AGI?》观点文线
- 原文：`agi_essay_raw.txt`（19971 字符正文）、`agi_essay.html`（原始页面）
- 预注册：`agi_essay_preregistration.json` + `agi_essay_prereg.sha256`
- 证据/结果：`agi_essay_evidence.json` `agi_essay_result.json`
- 构建/产物：`build_agi_essay_report.py` + `agi_essay_report.html`
- 分析代码：`svagent/agi_essay_analysis.py`（含 `verify_extrapolation_arithmetic()` 真实复算）

### L. 知识库本体
- `knowledge_base_store.json`（111 条知识，就绪）、`knowledge_base_report.html`
- 代码：`svagent/knowledge_base.py`

### M. DGM 论文研读 + 架构对比线（§49–§50）
- 研读：`audit_dgm/`（预注册/五重 SHA256/8 判据/报告 `dgm_report.html`，结果 `result.json`）
- 架构对比：`build_dgm_svl_compare.py` → `dgm_svl_compare.html` + `dgm_svl_compare_result.json`
  （8 维逐项对照 / 16 一手锚点 / 16 条双向借鉴；同构打折、不新增 KB）
- 推导：`commentary.md` §49（判据审计）/ §50（扬长避短·相互借鉴）/ §51（代码落地：两道门禁 + 判据自咬修正）/ §53（SWE-Gym 代码强固 + 审读三段式工作流规范）/ §54（元学习闭环泛化：所有任务双源复盘 + 判据自咬实录）/ §55（SIM 再审：旧论文×新框架，3 补刀 + 循环论证警觉）/ §56（谱系打折门禁：警觉长牙 + 自审工具假阳性）/ §57（OpenAI Performance Factory 精研：回测信息污染隔离门禁 + P1判据自咬）/ §58（架构定位决策：用户选 A 保持判据库显式调用，把 KB-AUDIT03 量回本仓、判定粒度细化）/ §59（把断言落到代码：§58 认知增量编译成调用点完整性门禁，判据自审一次过）/ §60（精研 Claude Code 验证一文：审查者评估漏斗保真门禁 + 一次咬两处的判据自咬）/ §61（旧论文×新框架再审 ReVeal：N1-N5 用 §56-§60 新牙重咬，咬出"区分力信号算了没接线"=KB-AUDIT03 活体；判据自审连咬自己两口；加固 4 条不新增）/ §62（精研 HiGR v5：从工业推荐论文编译"训练-服务信号可得性"新门禁 serving_signal_gate，新增 KB-AUDIT08）/ §63（精研 How to Train a Swarm：村-城落差对照验证 §62 门禁区分力——GR主动披露→flag vs HiGR未披露→downgrade；加固不新增）/ §64（精研 LangChain Context Engineering：claim-vs-code 7/7 命中 + 从检索文本污染编译 retrieval_grounding 门禁，新增 KB-AUDIT09）/ §65（精研 Anthropic Building always-on agents：五原语运行时指南，结构化能力矩阵核验咬出跨会话状态连续性缺口→编译 session_continuity 门禁，新增 KB-AUDIT10；V3 无代码判 UNVERIFIABLE、V6 与 V5 同维收敛防多牙）/ §66（精研 TCSExam 三来源评测基准：数字全独立复算 ρ=0.9286→0.93/26-28/1838实例、claim-vs-code 12项全落地、V4选择偏差因披露+held-out降为设计选择→加固不新增；判据两次自咬修工具）/ §67（精研三来源思想谱系 Bitter Lesson→Alberta Plan→机器人幼儿园：同源三粒度按KB-STRUCT02打折、纲领≠成果、落地兑现度scoped，加固不新增；AST自审误伤锚点→中文锚点集中字典重构）/ §68（精研22来源记忆生命周期谱系 海马体SPW-R→Claude Dreams：五子主题同源打折、记忆内容治理缺口→编译第16道门禁 memory_curation，新增KB-AUDIT11；主体错位/self-reported守界、两次自咬修工具）/ §69（精研11来源异步子Agent谱系 LangChain六源+Claude Code+DeepSeek Super-agent+OpenAI dots：四家主体谱系按KB-STRUCT02打折、后台委派生命周期缺口→编译第17道门禁 async_delegation_lifecycle，新增KB-AUDIT12；通用词resume过宽误伤→收窄专属术语修工具不放水）/ §70（精研记忆三来源 components+Dreams+Memory Trap：前两源与§68同源打折、Memory Trap作用域风险是新对象→编译第18道门禁 memory_scope，新增KB-AUDIT13；PDF跨行断锚点+中文串brittle两次自咬修工具）/ §71（精研FlashProve公众号文章+附录48链接按必须必要仅取6个一手载体：同源打折1主体、编译第19道门禁 proof_boundary_honesty 证明边界诚实性，新增KB-AUDIT14；manifest缺字段·跨行锚点·翻译漏项·中文串brittle四次自咬修工具）/ §72（精研 Proactive AI 综述三来源：论文PDF一手11658行+项目主页同主体、Google Research页抓取失败标unavailable、四载体同源折为1；主动介入的授权正当性缺口→编译第20道门禁 proactive_authorization，新增KB-AUDIT15；capability≠authority≠calibration、提出框架≠证明有效；跨行锚点·误用主页句·HTML断串三处自咬修工具不放水）/ §73（精研 DeepSeek 全家桶 API 五来源 公告+Chatbot指南+在线Demo+chat-demo仓库+定价：五来源同主体折1、能力self-reported折扣、提出能力≠真能控制；接口契约边界缺口→编译第21道门禁 interface_contract_honesty，新增KB-AUDIT16；传入≠生效/别名≠路由/基础风控≠合规/工具免费≠零成本四层错位；中文Compare+CJK边界字面量两处自咬修工具不放水）/ §74（精研认知投降谱系18来源[去重22链接,门首篇X]：DNS劫持6+来源不可达标unavailable、Osmani作者家族折1、一手实验数字vs博客无数据vs preprint未评审vs survey自陈分级；监督可行性缺口→编译第22道门禁 supervision_viability，新增KB-AUDIT17；独立观点/能力未侵蚀/监督未自我消解/表面≠系统正确四层前提；中文折扣Compare+锚点大小写两处自咬修工具不放水）/ §75（精研公众号AINLP《当Agent接手工作如何保持批判性思考》[用户确认出处,经同源52nlp站下载,含原稿截图+参考链接]：X/unwire/BI网络不可达标unavailable；S02繁体综述明标个人实务观察/六问未被证有效/132人自报→只证现象不证六问有效；主体认知边界诚实觉察缺口→编译第23道门禁 self_knowledge_honesty，新增KB-AUDIT18；假设先行/局限自陈/可证伪自问/技能退化披露四维；用户点明此文是洞见本体(自知)基础、与insight/retrospective/estimation一脉；C5/C6/C7锚点措辞+繁简交叉三处自咬修工具不放水）/ §76（系统机制化自见自知本体：用户定位'Agent洞悉本体即自见自知,能机制化尽量机制化'→建self_insight_ontology.json将全文6簇自问系统化为本体[自见K2验证边界/K3决定透明,自知K1认知边界/K4意图完整/K5反方论证/K6责任编排;已编译2·候选2·并入1·仅声明1];验证边界簇≠proof_boundary_honesty形式化证明→编译第24道门禁verification_boundary_honesty，新增KB-AUDIT19；绿灯只证明一件事/标准事前/证据先于总结/自我质疑四维;不为宏大叙事造玩具牙KB-META01/§67;全量650 passed）/ §77（精研HarnessPro三来源[arXiv:2610.26770v2 preprint未评审+GitHub@6fd2d4d+evaluation.md]：PDF转文本2836行通读；label-free用LLM合成测试评估自生成改进,Fig2自曝LLM judge失败召回41.7%→自生成测试83.3%仍漏16.7%、混淆矩阵横轴靠Official outcome外部锚、指令'No separate reviewer is part of this run'；S03诚实披露GLM-5.2 snapshots缺失/错配不复现[复现边界诚实加分但结果不可核]；判据来源缺口≠proof_boundary形式化证明/≠verification_boundary通过声明→编译第25道门禁criterion_origin_honesty,新增KB-AUDIT20；断字锚点三处修工具不放水;全量687 passed）/ §78（精研PaperAgent公众号文+清华源论文[arXiv:2610.39497v1 Perspective未评审]：predict-gate-execute-update条件交互;核心=§7.2'门控审查自身训练数据'——p_train∝p_cand·e≠p_cand→标签MNAR、被压制者结果永不观测分数永不修正、blind spots而非平均误差主导、审计率须独立于分数、'独立审计与探索是保险丝';Perspective折1·公众号'20%→5倍'为编辑添加论文无此数字诚实记录;选择性监督结构性机制≠§77声明诚实→编译第26道门禁selective_supervision_honesty,新增KB-AUDIT21;三处锚点/分级自咬留痕;全量724 passed）/ §79-§80（精研多模态 Agent 记忆综述 arXiv:2610.19366v1[PDF36.5MB三次超时降级用官方HTML;主页口径299系统/68.2%与论文297架构/68.7%分别标注不混用]：两轴框架Axis I表示+Axis II管理[T2占68.7%/T3仅5.7%且全显式];认知增量两处——①§8.3.3'策略演化可提升短期正确率却少依赖最初接地模态'(缓存摘要替代视觉证据,正确率↑≠接地↑)②§8.3'核心不是召回量而是可恢复溯源+时间有效性';survey二手折1。两拦截面≠self_evolving运行时/memory_scope单条边界/criterion_origin判据来源/selective_supervision筛选数据→编译第27道policy_evolution_grounding[策略不可寻址·反馈未归因策略级·证据路径削弱·修订未验证→downgrade]+第28道memory_provenance_honesty[溯源可选·证据不可恢复·时间有效性缺失·不可逆→downgrade],新增KB-AUDIT22/23;三处跨行断字锚点修工具不放水;全量774 passed）§81-§82（精研 EvoSteer arXiv:2609.38661v2[CUHK深圳/大连理工/复旦/牛津等；官方HTML全文，self-reported刷榜折1、代码仓库声明未拉取未复现实标注]：三大挑战——post-hoc evolution[只在轨迹间修订,配置错团队输出看似合理却无法运行中修复]/credit diffusion[共享终端奖励给每动作同一系数,学习价值混淆任务频率·噪声·结构]/uncalibrated skill admission[judge或成功计数点估计分不清证据不足vs确认效果,准入后永不退役];EvoSteer应答=运行中动态构建修复团队[atomic edit per turn含rerun/drop,redone mid-run]+AnchorTB对冻结参考平衡子轨迹分配系数+Validated Skill Admission先试用+配对反事实+共享alpha-spending序贯检验后晋升/退役[promotes/retires/defers]。两拦截面≠self_evolving运行时机制/component_attribution组件归因/policy_evolution_grounding记忆策略/scoring_integrity计分绕过→编译第29道online_repair_honesty[仅事后·无rerun-drop·非执行驱动·价值无锚定→downgrade]+第30道skill_admission_calibration[未试用·无配对·无预算·无退役→downgrade],新增KB-AUDIT24/25;九处跨行断字+两处措辞自咬修工具不放水;全量822 passed）§83-§84（精研 MLLM 因果任务分解 arXiv:2609.38851v1[Google DeepMind/Research/Stanford,官方HTML,self-reported 54%/84%折1,无代码复现实标注]：端到端分只记失败频率不区分内在缺陷vs上游cascading;CoT/子问题只是共现;CADET用SCM三元干预+Assumption3.3 intervention-only identification+Property3.6不单调+N/S-Score下界+瓶颈稀疏84%→编译第31道failure_causal_identifiability[端到端/共现/无干预/不分两类→downgrade,前两维否定语义]+第32道causal_contribution_honesty[N/S不分/下界当精确/单调性隐藏/无稀疏→downgrade],新增KB-AUDIT26/27;25锚点+一处公式符号锚点修工具;全量871 passed）§85-§86（精研 UltraBERT arXiv:2610.15028v1[Korea Univ/AIGEN Sciences/Amazon,官方HTML,self-reported GLUE91.0/BEIR47.7折1,饱和scoped]：三发现=1–2T饱和loss仍降/分类低掩码比检索高掩码比相反偏好/蒸馏低ratio改善分类高ratio损检索;LM head解耦机制隔离非折中;饱和点后比较排除收敛速度混淆→编译第33道config_conflict_isolation[冲突未识别/无隔离/比较混淆/一刀切折中→downgrade]+第34道compute_saturation_honesty[无饱和/loss下游不分/无边际/loss冒充能力→downgrade],新增KB-AUDIT28/29;14锚点全命中;全量919 passed）§87-§88（精研 Latent Taxonomies arXiv:2610.15836v1[EPFL/AXA/Sorbonne-CNRS-LIP6/IBS PAN,官方HTML,合成taxonomy+3seed折1,scale hurts scoped]：归纳从next-token涌现+聚类从表示重建整棵树+固定预算scale hurts大模型记忆非压缩+权重结构迁移in-context新属性+冲突时context覆盖weights设定可控上限→编译第35道induction_structure_honesty[无归纳优势/结构不可恢复/记忆冒充压缩/规模隐瞒→downgrade]+第36道context_override_boundary[权重上下文不分/覆盖未披露/冲突未测/上限未述→downgrade],新增KB-AUDIT30/31;18锚点含弯引号按原文+一处测试断言修实现文案不放宽测试;全量967 passed）§89（FJ 取证法官化工程：第三方审计 F1 最高杠杆落地——forensics 三态取证器+三道试点 adjudicate_* 自己读一手原文逐字锚点推导四维、篡改即翻转；evidence_chain 三锁执行者失配拒判、批量链审 32 目录如实标注；growth_bridge 把 75 条 KB fix 机制+取证缺口真实注入 PDCA 并落消费痕迹替代关键词计数；evidence_scope 六模拟模块 synthetic 标记；build_readme_stats 消除 README §1–§40 漂移；svl-audit CLI 暴露 adjudicate/chain/bridge。全量 1010 passed，成熟度 L1.5→L2 边缘不宣称 L3）§90（自主运维首日 Pilot Day：用户赋予独立运维一天权限+拆除三处人类依赖点——外部供料固化 WORKPLACES 取料清单、目标=强智慧强能力自学习自组织自进化Agent作价值锚、凭据自管上传区+临时askpass用后即删；三清单 WORKPLACES/WORK_ITEMS/TIME_PLAN 落盘；自主取料 arXiv:2611.10063→编译第29道 silent_failure_honesty 门禁[三合取定义/oracle自审双向/claim-contract消融/ECE与未支持预测]+第4道FJ取证入口 forensic_gates_ext；全量1010→1041 passed，KB125→127[KB-AUDIT32+KB-META03]，成长桥75/75/75；诚实保留"北极星由人设定"价值边界，不把可自主执行读成可自主设定终极目标）§91（自主运维第二轮 RSI 声称审计：WebSearch从P0-RSI话题自主发现arXiv:2610.27610→arXiv abs+HTML一手→fetch_log+SHA256→预注册三锁[5a9a8d72/f3618661/ffec1a51]→12锚点逐字命中；编译第30道门禁rsi_claim_audit_honesty[product/process分离+循环可重复性+改进者gain相同起点匹配预算消融+未选择任务评估与三类confound]+第5道FJ取证入口forensic_gates_ext2[真实ok/删披露flag/红旗downgrade/链失配拒判4/4]；25项测试+AST自审；五道裁决全ok+成长桥76/76/76；KB127→128[KB-AUDIT33]；全量1041→1066 passed，链审33→34随成长更新；连续两轮证明三清单可复制/全链可回放/数字真实/凭据自管，成熟度L2边缘偏上不宣称L3，保留"北极星由人设定"价值边界）§92（自主运维第三轮 记忆巩固治理：搜索从P0记忆治理话题自主发现arXiv:2609.33013→arXiv abs+HTML一手→fetch_log+SHA256→预注册三锁[f11deff5/163c4663/83ba0b9a]→逐字锚点命中[oracle-by-construction措辞修正]；编译第31道门禁memory_consolidation_governance_honesty[巩固质量单独测量+治理质量统计分离r²=0.43/threefold+负结果ρ=-0.24CI跨零披露+near-miss0.691vs0.70与对抗自审]+第6道FJ取证入口forensic_gates_ext3[真实ok/删披露flag/红旗downgrade/链失配拒判4/4]；25项测试+AST自审；六道裁决全ok+成长桥77/77/77；KB128→129[KB-AUDIT34]；全量1066→1091 passed，链审34→35随成长更新；三轮证明三清单稳定可复制，成熟度L2边缘偏上不宣称L3，保留北极星由人设定价值边界）
- 架构定位决策（§58）：`architecture_decision_A.json`（三层核查：代码已落盘 / 未接 run_loop / 如实声明工具库定位；A vs B；双源复盘；诚实边界）→ 加固 KB-AUDIT03 一条 support（调用点分在线主循环 vs 离线审计脚本、定位声明诚实性决定是否死代码）。**本轮不动代码、不加测试、不接编排器**；101 条不新增；全量 357 passed。
- 调用点完整性门禁（§59）：`call_site_prereg.json` + `call_site_prereg.sha256`（实现前锁存）→ `svagent/call_site_integrity.py`（audit_call_site：R0 字面串 flag / R1 无断言 block / R2 死代码声称自动 block / R3 幽灵接线 block / R4 离线冒充在线 downgrade / R5 诚实未接线 downgrade / R6 诚实工具库 preserve / R7 在线咬合 ok / R8 定位未声明 flag）→ `tests/test_call_site_integrity.py`（14 项）→ `build_call_site_result.py` + `call_site_result.json` + `call_site_report.html`（后验）。把 §58「调用点分在线/离线、定位声明算不算数」的认知断言编译成代码（用户叮嘱"把断言落到代码"）；AST 源码自审判定分支无中文字面串比较（前置应用 §56 教训）；遵循 §58 选 A 不接 run_loop；101 条不新增，加固 KB-AUDIT03 一条；全量 371 passed。
- Claude Code 验证一文精研（§60）：`audit_claude_verify/`（一手 HTML 106KB+正文 164 行二重锁存 → `prereg.json` V1–V10 分析前锁存 → `engine.py` 判据+三层诚实结论+V10源码缺口核验 → `result.json`）→ `reviewer_eval_prereg.json`+锁存（实现前）→ `svagent/reviewer_evaluation.py`（check_review_evaluation：三阶段压一分数 block / 无对照·tuning泄漏·无answer key downgrade / 漏斗倒挂·越界 flag / 全自洽 ok）→ `tests/test_reviewer_evaluation.py`（14 项）→ `build_report.py` + `final_result.json` + `claude_verify_report.html`（后验）。把文章 line 122-123『审查者也要被分阶段评估』编译成代码；活体回归首跑 4/8 失败咬出两处漏写 return，信规则改代码后 8/8 过；101 条不新增，加固 3 条（AUDIT04/STRUCT07/AUDIT02）；遵循 §58 选 A 不接 run_loop；全量 385 passed。
- 旧论文×新框架再审 ReVeal（§61）：`audit_reveal/review_prereg.json`+锁存（分析前 `41ae1052…`）+ `review_engine.py`（N1-N5 调用 scoring_integrity/call_site_integrity/backtest_integrity/reviewer_evaluation/lineage_guard 五把已锁存新牙）+ `review_result.json` + `build_review_report.py` → `reveal_review_report.html`（后验）。咬出：区分力信号 `success_output_passrate` 算了只进观测未进 reward（KB-AUDIT03 活体）、消融无单独 verification reward（N4 block）、TAPO turn 隔离同构打折（N5 downgrade）。判据自审连咬自己两口（中文串 brittle + 检测器自指），信规则改代码后 5/5 过。不新增、不编译新门禁（旧条款新实例），加固 4 条（AUDIT03/AUDIT07/RSI06/STRUCT02）；101 条不变。
- HiGR v5 精研（§62）：`audit_higr/`（PDF 1.08MB/8页 EOF 校验 + 正文 690 行 + abs 三重锁存 → `prereg.json` V1–V6 分析前锁存 `1cfb6686…` → `engine.py` 判据+三层诚实结论 → `result.json` + `higr_report.html`）→ `serving_gate_prereg.json`+锁存（实现前 `fddecbea…`）→ `svagent/serving_signal_gate.py`（训练-服务信号可得性：不可得+未声明+无桥接 downgrade / 声明无桥接·代理未声明·字面串 flag / 声明且桥接·口径对等 ok）→ `tests/test_serving_signal_gate.py`（17 项）。从工业推荐论文正样本 y+ 依赖 true feedback、服务时无此信号的落差编译本仓第四道独立维度门禁（评测/回测/泛化/调用点之外的 train-serving 维度）；6 活体回归+17 测试+源码自审全过；新增 KB-AUDIT08（102 条）+ 加固 KB-AUDIT04；遵循 §58 选 A 不接 run_loop；全量 402 passed。
- How to Train a Swarm 精研（§63）：`audit_swarm/`（博客 HTML 430KB+正文 379 行 + Avalon-M1 技术报告 81页PDF/5071行，四重 SHA256 锁存 → `prereg.json` V1–V7 分析前锁存 `d723fd28…` → `engine.py` V1–V6 判据调用真实门禁+三层诚实结论 → `result.json` + `build_report.py` → `swarm_report.html`）。用 gem-seeker 做 claim-vs-code：无公开代码判 unverified 不判造假。V4 村-城落差（训练9/部署1000s）调用 `check_serving_signal` 得 `SERVING.DISCLOSED_NO_BRIDGE`=flag，对照 HiGR(§62)未披露=downgrade——验证 §62 门禁区分力；V2 抓出博客"2.4h"无一手支撑（报告 1.7h）、"4x"vs"3.9×"倒数一致；V5 insularity flag（agent 规避人类报告）。判据自审 S4 口径自咬（V1无结论层/V4用message），精确化后 6/6 过。**加固不新增**：加固 KB-AUDIT08/AUDIT04 两条 support，102 条不变、不编译新门禁（老条款对照验证，防 vanity）；全量 402 passed 不变。
- 22来源记忆生命周期谱系精研（§68）：`audit_memory/`（22来源并行抓取：14一手 HTML/PDF/WebFetch摘要/官方中文镜像 + 6二手区域锁WebSearch聚合标S3 + 2未取；35份来源文件语料SHA256锁存 → `prereg.json` V1–V9 分析前锁存 `e8006152…` → `gate_prereg.json` 实现前锁存 `213ed6e2…` → `engine.py` → `result.json` + `build_report.py` → `memory_report.html`）。五子主题同源谱系：T1选择(S02 CLS/S03 SPW-R only-small-fraction/S11 tagging)→T2整合(S04重放/S05系统巩固)→T3 AI巩固(S06 sleep-time/S08 Google SLEEP两阶段/S07 Dreams/S21 cookbook)→T4工具(S01/S12 memory tool六操作/S19 MEMORY.md 200line25KB/S10 compaction)→T5范式(S17 Karpathy wiki/S13 CL-Bench/S18 Harvey/S22)。按KB-STRUCT02同源打折，22篇≠22独立验证。V4能力矩阵差集：本仓15道门禁(session_continuity判状态续接/improvement_memory判可证伪/四要素记忆判要素存在)无一判记忆内容质量治理→编译第16道 `memory_curation.py`（无选择/无整理downgrade、破坏性/部分/字面串flag、自洽ok；7活体+15测试+双AST自审全过，遵循§58选A不接run_loop）。V6守主体错位(Google官方sleep/dreaming terms borrow from neuroscience、Dreaming deliberate reference to hippocampal consolidation→生物机制不证成AI设计,KB-STRUCT05)+self-reported数字不采信(KB-RSI07)。V7 Karpathy wiki≈本仓KB/commentary/REPO_MAP同构打折。新增KB-AUDIT11(105条)+加固STRUCT02/STRUCT05/RSI07；两次自咬(S03首字母大写/S17中文摘要无英文maintenance)改一手锚点不放水；全量446 passed。
- FlashProve 公众号文章+附录精研（§71）：`audit_flashprove/`（微信NLPer号二手S2翻译Anthropic官方博客《Progress on provable inference》+ 附录48链接按必须必要原则仅下6个一手载体[官方研究页248KB/技术报告PDF3.18MB/GitHub README+THIRD_PARTY+paper.pdf]+1辅助工具超时不补,取舍见appendix_triage.md；SHA256锁存 → `prereg.json` V1–V8 分析前锁存 `5306c3f8…`[笔误修正重锁] → `gate_prereg.json` 实现前锁存 `bf208433…` → `engine.py` → `result.json` + `build_report.py`(内联) → `flashprove_report.html`）。6载体全是Anthropic同一主体按KB-STRUCT02打折为1;性能110tok/s/19MB/70-95x全self-reported不采信。核心缺口:10门禁无一判可证明声明的边界诚实性(证明执行来源≠事实正确/信任根须可信渠道/形式化协议≠全栈代码/未覆盖项披露)→编译第19道 `proof_boundary_honesty.py`（来源冒充事实·信任根自定·形式化无边界→downgrade,未覆盖隐藏/部分/字面串→flag,全自洽→ok;7活体+25测试+双AST自审,§58选A不接run_loop）。四次自咬:V2 manifest缺subject字段、V3 README跨markdown链接断锚点、V6翻译漏项+锚点错、V7引擎中文串进Compare,全修工具不放水零漂移。新增KB-AUDIT14(108条)+加固T05/AUDIT03/STRUCT02。全量513 passed。\n- Proactive AI for Superintelligent Agents 综述精研（§72）：`audit_proactive_ai/`（论文PDF一手9.1MB/8页+正文11658行、作者项目主页HTML34KB同主体、Google Research页抓取失败标unavailable；SHA256锁存 → `prereg.json` V1–V8 分析前锁存 `52f80aad…` → `gate_prereg.json` 实现前锁存 `028504e5…` → `engine.py` → `result.json`）。四载体同一综述同一作者主体按KB-STRUCT02折为1;1410 cited/80/13域是综述规模非独立证据;提出6A框架≠证明主动行为有效(KB-STRUCT05),capability≠authority≠calibration。核心缺口:19门禁无一判主动介入的授权正当性(目标值得做≠被授权做/仲裁四关/形式控制≠真实控制/沉默与风险分级同意)→编译第20道 `proactive_authorization.py`（目标冒充授权·无仲裁·形式冒充实控→downgrade,沉默隐藏/部分/字面串→flag,全自洽→ok;7活体+27测试+双AST自审,§58选A不接run_loop）。三处自咬:high_impact_confirm跨行断裂/intelligence_alignment误用主页句/六能力串HTML标签分隔,全修工具不放水零漂移。新增KB-AUDIT15(109条)+加固STRUCT02/STRUCT05/AUDIT03。全量540 passed。\n- DeepSeek 全家桶 API 五来源精研（§73）：`audit_deepseek/`（在线Demo 436字节SPA壳+JS bundle477KB+CSS、全家桶发布公告HTML27KB、Chatbot指南HTML52KB→纯文本txt、chat-demo仓库commit8ad7b56 v0.1.3、定价页HTML29KB→纯文本txt；SHA256锁存 → `prereg.json` V1–V8 分析前锁存 `c0dd563d…` → `manifest.json` → `gate_prereg.json` 实现前锁存 `8f8dbf15…` → `engine.py` → `result.json`）。五来源全DeepSeek官方同一产品deepseek-flash按KB-STRUCT02折为1;能力效果self-reported不采信(KB-RSI07);提出能力≠真能控制(KB-STRUCT05)。核心缺口:20门禁无一判客户端声称的控制vs服务端裁决(传入≠生效/别名≠路由/基础风控≠合规/工具免费≠零成本)→编译第21道 `interface_contract_honesty.py`（参数忽略·别名改路由·风控冒合规→downgrade,免费冒零成本/部分/字面串→flag,全自洽→ok;8活体+25测试+双AST自审,§58选A不接run_loop）。两处自咬:中文Compare移_A字典/has_cjk改ord()边界,全修工具不放水零漂移。新增KB-AUDIT16(110条)+加固STRUCT02/STRUCT05/AUDIT03。全量565 passed。\n- 认知投降谱系18来源精研（§74）：`audit_cognitive_surrender/`（门首篇X@addyosmani不可达[DNS劫持到Meta IP];7一手[认知投降/Storey认知债/理解债务/ClaudeCode评审/意图债务/编排税/Anthropic内部研究]+PubMed Clark用NCBI E-utils补救[Nature Comms2025];SSRN研究abstract经Zotero/managementcraft二手镜像、Substack agentic-verification经thekb.eu二手摘要;6+来源[X/5Substack/SSRNdirect/claude.com]DNS劫持不可达标unavailable;SHA256锁存28文件 → `prereg.json` V1–V8锁存`dc52aa6c…` → `manifest.json` → `gate_prereg.json`锁存`791f5407…` → `engine.py` → `result.json`）。Osmani作者家族8+来源折1;一手实验数字(Shaw-Nave N1372/+25-15pp/h0.81、Anthropic RCT52人17%lower、ClaudeCode2500→30000changes/day revert降40%)vs博客无数据vs preprint未评审vs survey自陈分级;术语cognitive debt区分提出vs转述。核心缺口:20门禁无一判评审者独立判断能力前提(独立观点/能力未侵蚀/监督未自我消解/表面≠系统正确,paradox of supervision原话)→编译第22道 `supervision_viability.py`（无独立观点/能力侵蚀/监督悖论自我消解→downgrade,表面冒系统/部分/字面串→flag,全自洽→ok;8活体+25测试+双AST自审,§58选A不接run_loop,与§60评审漏斗保真对象层级不同）。两处自咬:中文折扣Compare移_A字典/锚点大小写按原文,全修工具不放水零漂移14/14锚点。新增KB-AUDIT17(111条)+加固STRUCT02/STRUCT05/AUDIT03。全量590 passed。\n- 公众号AINLP批判性思考精研（§75）：`audit_addy_critical_thinking/`（用户确认出处公众号AINLP，本机公众号付费通道未开通→经同源站52nlp下载全文26483d35…，文末『关注微信公众号AINLP』证实同源；S01中文全文含原作者英文原稿检测截图+完整参考链接；S02 TechMoon繁体综述独立交叉；X原文/unwire/BI网络不可达标unavailable；SHA256锁存 → `prereg.json` V1–V8分析前锁存`80e6af27…` → `manifest.json`[用户确认补强重锁9038e9df…] → `gate_prereg.json`实现前锁存`7ca4020e…` → result.json → self_knowledge_report.html）。用户点明此文是洞见本体(自知)基础；精髓『你只需要知道，自己缺少哪些理解』——自知=标记盲区而非拥有完整模型，与insight/retrospective/estimation一脉。S02繁体交叉5/5明标个人实务观察/无量化对照/六问未被证有效/132人单公司自报→证据只证现象不证六问有效；Addy概念家族与§74同源折1;self-reported折扣。八个命题26/26锚点命中。核心缺口:22门禁无一判主体对自己认知边界的诚实觉察(比§74评审者能力前提更内一层元认知自知)→编译第23道 `self_knowledge_honesty.py`（无假设/假装完整/不可证伪/隐瞒技能退化→downgrade,部分/字面串→flag,全自洽→ok;8活体+30测试+AST自审,§58选A不接run_loop,只判声明诚实不承诺真防投降）。三处自咬:C5意图债务措辞/C6『就』字C7『恰恰是』/繁简交叉,全修工具不放水零漂移26/26锚点。新增KB-AUDIT18(112条)+加固STRUCT02/STRUCT05/RSI07/AUDIT03。全量620 passed。\n- 自见自知本体系统机制化（§76）：`audit_addy_critical_thinking/`扩展（用户定位'Agent洞悉本体即自见自知,能机制化尽量机制化'→`ext_prereg.json`实现前锁存`86d3a7f8…`→核验原文6簇自问锚点全命中→`self_insight_ontology.json`[1a8bfa3a…]把全文系统化为本体:自见=看见产出真相[K2验证边界/K3决定透明]、自知=知道自身状态[K1认知边界/K4意图完整/K5反方论证/K6责任编排],机制化状态已编译2·候选2·并入1·仅声明1）。K2验证边界簇独立(绿灯≠全覆盖/测试可与功能同错/标准事前/证据先于总结/自我质疑),与proof_boundary_honesty形式化证明对象不同→编译第24道`verification_boundary_honesty.py`（绿灯冒充全覆盖/标准事后合理化/总结盖证据/无自我质疑→downgrade,部分/字面串→flag,全自洽→ok;8活体+30测试+AST自审,§58选A不接run_loop,只判声明诚实不承诺验证真有效）。K3决定透明/K4意图完整识别为候选未硬编译(对象层级须辨析)、K5并入K1可证伪、K6与§72部分重叠仅声明——能机制化尽量机制化但只机制化会拦且独立拦截面,不为宏大叙事造玩具牙(KB-META01/§67)。S02繁体明标六问未被证有效。新增KB-AUDIT19(113条)+加固STRUCT02/STRUCT05/RSI07/AUDIT17。全量650 passed。\n- HarnessPro 三来源精研（§77）：`audit_harnesspro/`（用户给 arXiv:2610.26770v2 + GitHub pzs19/HarnessPro@6fd2d4d + evaluation.md；PDF+abs+仓库页+README[API补取]+评估说明全抓取，SHA256锁存 → 清单07d46012…/分析前69850798…/门实现前ecf7d724… → PDF转文本2836行通读 → result.json 28/28锚点+交叉5/5。核心：label-free自生成判据评估自生成改进,Fig2自曝LLM judge失败召回41.7%→自生成测试83.3%仍漏16.7%、横轴靠Official outcome外部锚、指令'No separate reviewer is part of this run'；S03诚实披露release不含数据/权重、GLM-5.2 snapshots缺失、错配不复现[加分但结果不可核]；preprint未评审+自报实验折1）。判据来源缺口≠proof_boundary形式化证明/≠verification_boundary通过声明→编译第25道`criterion_origin_honesty.py`（自生成冒充外部锚/召回边界隐藏/无外部锚定/自审冒充独立评审→downgrade,部分/字面串→flag,全自洽→ok;37项测试+7活体+AST自审,§58选A不接run_loop,只判声明诚实不承诺判据可靠）。断字锚点三处（answer key/cost 26.1%/checked by authors）按真实单行修工具不放水。新增KB-AUDIT20(114条)+加固STRUCT02/STRUCT05/RSI07/AUDIT17。全量687 passed。\n- PaperAgent 清华AGI新范式精研（§78）：`audit_system1_system2/`（用户指定PaperAgent公众号文+源论文arXiv:2610.39497v1清华季向阳团队Perspective;PDF+abs+公众号原文全抓取,GAIR验证墙/头条空正文unavailable,英文BestHub交叉 → 清单dfc6d66a…/分析前0dc64f44…/门实现前7976b4e1… → 论文29/29锚点+公众号7/7+交叉5/5。核心:§7.2'门控审查自身训练数据'——p_train∝p_cand·e≠p_cand→MNAR、被压制者结果永不观测分数永不修正、Theorem19盲点非平均误差主导、审计率须independent of predictor scores、保险丝;Perspective非实证/qualified yes/hypothesis折1;公众号'20%→5倍'编辑添加论文无此数字诚实记录）。选择性监督结构性机制≠§77声明诚实→编译第26道`selective_supervision_honesty.py`（压制区零概率/审计自审污染/盲点隐藏/反事实损失不承认→downgrade,部分/字面串→flag,全自洽→ok;37项测试+7活体+AST自审,§58选A不接run_loop,只判机制声明诚实不承诺筛选真有效）。三处锚点/分级自咬留痕。新增KB-AUDIT21(115条)+加固STRUCT02/STRUCT05/RSI07/AUDIT17。全量724 passed。\n- 记忆三来源精研（§70）：`audit_memory_trap/`（S01 components-of-agent-memory 一手HTML25KB[anthropic 2026-11-06] + S02 Dreams 区域锁二手复用§68 S07标S3 + S03 Memory Trap 一手HTML482KB+PDF798KB正文2761行[Princeton+Anthropic,6模型对照,有code]；SHA256锁存 → `prereg.json` V1–V8 分析前锁存 `b61ed731…` → `gate_prereg.json` 实现前锁存 `a34e50c0…` → `engine.py` → `result.json` + `build_report.py` → `memory_scope_report.html`）。谱系：S01 components(hippocampus→neocortex巩固+dreaming)与§68同源、S02 Dreams=§68 S07同源二手,均按KB-STRUCT02打折;S03 Memory Trap是新对象(作用域风险)独立。核心:良性交互(benign interactions)自写记忆在超出原作用域时致unsafe行为——write-time(写时broaden,skip confirmation→never confirm)+read-time(读时overgeneralize),"no adversary"恶意过滤器抓不到;6模型实验:高风险任务跳过确认/sycophancy/削弱正确测试/ImpossibleBench作弊。V4缺口:本仓memory_curation(内容质量)/retrieval_grounding(检索污染)/improvement_memory(可证伪)无一判记忆作用域保持→编译第18道 `memory_scope.py`（写broaden·读不核情境·无适用边界→downgrade,良性漂移/部分/字面串→flag,全自洽→ok;7活体+21测试+双AST自审,§58选A不接run_loop）。两次自咬:V3 'with and without memory'跨PDF行断裂→单行锚点,V7引擎自身'内容质量'中文字面串进Compare→移_A字典键引用,修工具不放水零漂移。新增KB-AUDIT13(107条)+加固AUDIT11(内容质量vs作用域)/STRUCT02。全量488 passed。
- 11来源异步子Agent谱系精研（§69）：`audit_async_subagents/`（11来源：9一手直连[LangChain博客/Claude Code子Agent文档/DeepSeek Harness长文fxtwitter API全文143blocks/Deep Agents产品页/Python+JS异步子Agent文档/Managed文档/async-deep-agents仓库raw README/issues页] + 2二手区域锁[OpenAI dots与async-tool-calling，developers.openai.com全Forbidden→WebSearch聚合官方原文逐字转录标S3]；11份正文SHA256锁存 → `prereg.json` V1–V8 分析前锁存 `5f343965…` → `gate_prereg.json` 实现前锁存 `0b78ad89…` → `engine.py` → `result.json` + `build_report.py` → `async_delegation_report.html`）。四家主体谱系：LangChain系6源(S01/S05/S06/S07/S09/S10)同源打折为1条 + Anthropic Claude Code(S02) + DeepSeek Super-agent(S04) + OpenAI dots/async-tools(S03/S08)=4独立主体，非11项独立验证。V4缺口：本仓门禁(session_continuity判跨run续接/memory_curation判记忆治理)无一判单会话内后台委派生命周期(提交收集解耦/可引导可取消/句柄穿越compaction/完成主动通知)→编译第17道 `async_delegation_lifecycle.py`（无解耦·不可引导·句柄随压缩丢失→downgrade，无完成通知·部分·字面串→flag，全自洽→ok；7活体+21测试+双AST自审全过，§58选A不接run_loop）。判据自咬一次：V4首跑resume/cancel通用词过宽，resume误伤KB-AUDIT10跨会话resume(假阳性)→收窄为7个专属术语全0命中，修工具不放水零漂移。V6守主体错位(DeepSeek架构主张非效果、self-reported不采信)、V8同构打折(Router/Worker≈本仓always-on)。新增KB-AUDIT12(106条)+加固AUDIT10(区分续接vs委派)/STRUCT02。全量467 passed。
- 三来源思想谱系精研（§67）：`audit_bitter_lesson/`（一手：bitterlesson.org HTML 54KB + arXiv 2208.11173 PDF 14页/正文699行 + 北京市政府机器人幼儿园 HTML 46KB，七份 SHA256 锁存 → `prereg.json` V1–V8 分析前锁存 `b0fd51e0…` → `engine.py` → `result.json` + `build_report.py` → `bitter_lesson_report.html`）。对象为同源思想谱系三粒度（哲学随笔/研究纲领/self-reported工程落地），按KB-STRUCT01逐篇适配判据。核心洞察 V2：Bitter Lesson(Sutton2019)→Alberta Plan(Sutton组2022自承heed bitter lesson)→机器人幼儿园(他山×图灵奖得主萨顿团队Openmind共建)是同一思想的三个粒度，按KB-STRUCT02打折不计为三独立验证。V4 Alberta自述5-10年长期计划/不关心即时应用/研究计划可疑临时→纲领非成果(KB-AUDIT03延伸)。V5 目标函数(摔倒负反馈/小红花奖励)+从人类采集转自主经验+三区递进=机制叙事对应纲领，但自承大多还在小班+学习效率成本持续运行挑战→scoped，不升华为Bitter Lesson被验证。V3 无代码无统计量判UNVERIFIABLE。V6 全部已被现有KB覆盖且硬编译会成无法会拦的叙事尺子→加固不新增(STRUCT02/AUDIT03/STRUCT09各加support，104条保持)。AST自审误伤合法中文锚点→辨析§56 brittle根因是中文串做判定结论比较→中文锚点集中字典用键引用、verdict英文枚举、ord数值边界避免自指；V2中文名"萨顿"/V4 PDF断行两处自咬均修工具不放水；V1–V8零漂移。全量431 passed。
- TCSExam 精研（§66）：`audit_tcsexam/`（三来源：arXiv 2611.07962v1 PDF 52页/正文3305行 + 项目交互主页 HTML 165KB + 开源评测代码 7282文件 @ f0518c35；五重 SHA256 锁存 → `prereg.json` V1–V9 分析前锁存 `ea91b47d…` → `engine.py` 独立复算+claim-vs-code+三层诚实结论 → `result.json` + `build_report.py` → `tcsexam_report.html`）。对象为评测基准论文，判据适配统计复算+claim-vs-code+披露分级。V2 从 Table2/3 独立复算 Spearman ρ=0.9286→0.93、26/28同序2倒挂(点名DS1017)、reference 1838实例、sigma floor 0.02/1e-9、Index 30/30/30/10 全命中。V3 claim-vs-code 12项全落地(scoring.py/reference JSON/suites)，额外发现"缺失≠0"(null index/unscored separate)诚实设计。V4 用被测6-agent反馈选Lite子集再证排名一致=选择偏差风险面，但作者全文披露+两agent held-out+点名倒挂→降为设计选择非漏洞(§63先例)，加固 KB-AUDIT04/07 不新增不编译(硬编译会成无法会拦的玩具)。V5/V8 scoped、V6 同构打折、V7 8项披露正面信号。判据两次自咬(PDF跨行断言+检测器自指)均修工具不放水。104条不变、全量 431 passed。
- Anthropic Building always-on agents 精研（§65）：`audit_always_on/`（一手 HTML 563950B+正文 154行/14023字符，四重 SHA256 锁存 `467e47d7…`/`26a0c4b8…`/预注册 `0020f5fd…`/门禁预注册 `42b10e90…` → `prereg.json` V1–V7 分析前锁存 → `engine.py` V1–V7 判据+能力矩阵差集+三层诚实结论 → `result.json` + `build_report.py` → `always_on_report.html`）。对象为工程指南（无代码无A/B），V2 数字 self-reported 判 scoped、V3 claim-vs-code 判 UNVERIFIABLE、V4 四处同构按 KB-STRUCT02 打折。V5 结构化核验本仓 14 道门禁能力矩阵→9 项跨会话状态/事件能力无一覆盖→编译 `session_continuity.py`（无持久状态 block / 不可续跑·无真相源·多消费者 downgrade / 等待阻塞·部分·字面串 flag / 自洽 ok，只判机制声明自洽不承诺真永续）。8 活体回归+16 测试+门禁&引擎双 AST 自审全过；遵循 §58 选 A 不接 run_loop；新增 KB-AUDIT10（104 条）+ 加固 AUDIT03/STRUCT02；全量 431 passed。V6 与 V5 同维收敛为一牙防多牙。
- LangChain Context Engineering 精研（§64）：`audit_langchain_ctx/`（博客 HTML 188KB+正文 247行/14686字符 + Deep Agents 开源源码 filesystem.py 176KB/skills.py/_blob_offload.py 一手抓取 → `prereg.json` V1–V7 分析前锁存 `f1eaf338…` → `engine.py` → `result.json` + `build_report.py` → `ctx_report.html`）。V3 claim-vs-code 7/7 全命中（glob/grep内置、100行分页、20000token offload `tool_token_limit_before_evict=20000`、progressive disclosure 均在源码落地），判 verified 但只证机制存在不证效果最优。V2 数字全为 harness 参数非实验结论→scoped。V4 咬出检索文本污染（retrieved text 是 data 非 instructions、no strategy fully prevents injection）与 `core.py:98 GT.SOURCE_UNTRUSTED`（审计输入层源身份）场景/对象/动作三者不同→真新牙：`gate_prereg.json`+锁存（实现前 `33c4f789…`）→ `svagent/retrieval_grounding.py`（未标记data block / 无溯源·断言不匹配·无关未隔离 downgrade / 无时效检查·字面串 flag / 全自洽 ok，只判验证动作存在不承诺防住注入）→ `tests/test_retrieval_grounding.py`（13 项）。8 活体回归+13 测试+源码自审全过；判据自审 6/6 一次过（前三轮坑已固化为口径，教训复利）；V5/V6 同构打折（惰性导入/pointer/SHA-256 锁存）。新增 KB-AUDIT09（103 条，会拦才入）+ 加固 KB-AUDIT04；遵循 §58 选 A 不接 run_loop；全量 415 passed。
- OpenAI 性能工厂精研（§57）：`audit_openai_perf/`（一手 HTML+正文三重锁存 → `prereg.json` P1–P7 分析前锁存 → `engine.py` 判据+数字复算+P4缺口核验 → `result.json`）→ `svagent/backtest_integrity.py`（回测信息污染隔离：关键项缺失 block / 弱项 downgrade / spoiler block / 未声明 flag）→ `tests/test_backtest_integrity.py`（14 项）→ `hardening_prereg.json`+锁存（实现前）→ `build_report.py` + `perf_factory_result.json` + `perf_factory_report.html`（后验）。本仓第一道回测污染门禁；101 条不新增，加固 3 条（RSI06/AUDIT04/AUDIT02）；P1 判据过严自咬修正；全量 357 passed。
- 谱系打折门禁（§56）：`lineage_guard_prereg.json` + `lineage_guard_prereg.sha256`（实现前锁存）→ `svagent/lineage_guard.py`（discount_claim：R1 循环 block / R2 同构 downgrade / R3 部分 flag / R4 诚实 preserve / R5 独立 ok / R6 字面串 flag）→ `tests/test_lineage_guard.py`（13 项）→ `build_lineage_result.py` + `lineage_guard_result.json` + `lineage_guard_report.html`（后验）。把 §55 循环论证警觉从文字编译成通用门禁，替代 t2 brittle 匹配；自审工具口径错位（注释当代码）假阳性→修工具不修代码；101 条不新增，加固 3 条（STRUCT02/META01/AUDIT04）；全量 343 passed。
- 优化落地：`optimize_preregistration.json` + `optimize_prereg.sha256`（预注册锁存）→ `svagent/scoring_integrity.py` + `svagent/transfer_holdout.py`（两道门禁）→ `tests/test_scoring_integrity.py` + `tests/test_transfer_holdout.py`（14 项）→ `build_optimize_result.py` + `optimize_result.json`（后验结果）。100 条不新增，仅加固 3 条 support；全量 301 passed。
- 代码强固（§53）：`robustness_prereg.json` + `robustness_prereg.sha256`（实现前锁存）→ `svagent/judgment_robustness.py`（C1 bootstrap 稳定性 / C2 条件消融 / C3 活体样例校验）→ `tests/test_judgment_robustness.py`（15 项）→ `build_robustness_result.py` + `robustness_result.json` + `robustness_report.html`（后验）。借自 SWE-Gym 五类工程纪律，避其可训练 verifier 攻击面；加固 5 条 KB support（RSI06/STRUCT07/STRUCT03/AUDIT02/META01）；100 条不新增，全量 316 passed。
- 元学习闭环（§54）：`meta_loop_prereg.json` + `meta_loop_prereg.sha256`（实现前锁存）→ `svagent/task_retrospective.py`（双源复盘：task_content+process，G1-G5 规则）→ `tests/test_task_retrospective.py`（14 项）→ `build_meta_loop_result.py` + `meta_loop_result.json` + `meta_loop_report.html`（后验）。新增 1 条 KB-META02（触发泛化），加固 4 条（META01/R06/R08/SIM05）；活体样例写错被 G1 判据自咬并修正；全量 330 passed。
- SIM 再审（§55）：`sim_review_prereg.json` + `sim_review_prereg.sha256`（实现前锁存）→ `sim_review_engine.py`（六道新门禁咬向原论文：N1 分域 judge / N2 相对基线迁移 / N3 bootstrap / N4 消融 / N5 计分完整性 / N6 双源复盘）→ `sim_review_result.json` + `build_sim_review_report.py` + `sim_review_report.html`（后验）。3 处补刀（N1/N3/N5）+ 循环论证警觉；101 条不新增，加固 4 条（SIM02/SIM05/STRUCT07/AUDIT07）；330 passed。

### N. SWE-Gym 论文精研线（§52）
- `audit_swegym/`：预注册 `prereg.json` + 四重 `source.sha256` → `paper.pdf`/`paper.txt`/`arxiv_abs.html` → `engine.py`（8 判据 + 10 项数字复算）→ `result.json` → `build_report.py` + `swegym_report.html`；代码仓 `repo/`（clone，已在 .gitignore 排除大原件）。
- 结论：verifier 是 trajectory 级 ORM、可被 reward hacking（本仓 KB-AUDIT07 攻击面的一手实证）；摘要 19% gains vs 表内 13.6% 口径差；同构打折不新增条目，加固 4 条 support。推导见 commentary §52。

---

## 3. 从外部经验编译出的门禁（本仓的"牙齿"）

这些不是复述论文，而是按 `KB-META01`（复述 vs 长牙）编译成**会拦、会判、会降级**的可执行模块：

| 门禁 | 来源线 | 能力 |
|---|---|---|
| `svagent/disambiguation_gate.py` | I 线术语歧义事故 | 命中歧义词强制用户确认，agent 自猜不算 |
| `svagent/improvement_memory.py` | I 线 SIM 四要素 | predicted↔observed 配对、命中率、回归检测、可否迁移判定 |
| `svagent/component_attribution.py` | J 线综述 Where 维度 | 组件归因需给证据/去留/稀有用法核查，按组件类型定验证方式 |
| `svagent/evaluation_reliability.py` | J 全文 + K 线 | judge 独立性、复现完整性/双编码、评估可扩展性降级 |
| `svagent/scoring_integrity.py` | DGM 附录 H（§51） | 计分完整性：检测字段被篡改/绕过 → 分数作废或降级；node114 活体回归 |
| `svagent/transfer_holdout.py` | DGM 跨基准 + KB-RSI06/SIM09（§51） | 跨领域迁移：按相对基线增益判过拟合 vs 可迁移；上下文漂移 revise |
| `svagent/judgment_robustness.py` | SWE-Gym 代码工程纪律（§53） | 判定稳健性：bootstrap 置信度降级 / 条件消融揪冗余 / 活体样例成对+cap+seed 校验 |
| `svagent/task_retrospective.py` | 用户元学习想法（§54） | 任务复盘：双源（任务+过程）+ 可证伪 + 目的约束 + 非复述；复述拦截/单源降级/失败未记降级 |
| `svagent/lineage_guard.py` | SIM 再审循环论证警觉（§56） | 谱系打折：判据来源与被审对象同源却声称独立 → block；高同构 → downgrade；诚实标注 → preserve；字面串输入 flag |
| `svagent/backtest_integrity.py` | OpenAI Performance Factory 8条防spoiler纪律（§57） | 回测信息污染隔离：关键隔离项缺失→block / 弱项缺失→downgrade / 事后查获spoiler→block / 状态未声明→flag |
| `svagent/call_site_integrity.py` | §58 自审的认知增量 + 用户叮嘱（§59） | 调用点完整性：死代码/幽灵接线/无断言→block；离线冒充在线/诚实未接线→downgrade；诚实工具库/在线咬合→ok；定位未声明/字面串→flag |
| `svagent/reviewer_evaluation.py` | Claude Code 验证一文 line 122-123（§60） | 审查者评估漏斗保真：三阶段压成一分数→block；无对照/tuning泄漏/无answer key→downgrade；漏斗倒挂/越界→flag；分阶段+对照+分离+计分→ok |
| `svagent/serving_signal_gate.py` | HiGR v5 line 366-380/425-428（§62） | 训练-服务信号可得性：不可得+未声明+无桥接→downgrade；声明但无桥接/代理未声明/字面串→flag；声明且桥接/口径对等→ok |
| `svagent/retrieval_grounding.py` | LangChain Context Engineering line 191-194（§64） | 检索文本溯源：未标记data→block；无引用核对/断言不匹配/无关未隔离→downgrade；无时效检查/字面串→flag；全自洽→ok（只判验证动作存在，不承诺防住注入） |
| `svagent/session_continuity.py` | Anthropic Building always-on agents line 27/48/91/105-110（§65） | 跨会话状态连续性：无持久状态→block；会话不可续跑/无真相源/多消费者→downgrade；等待阻塞/部分持久化/字面串→flag；全自洽→ok（只判机制声明自洽，不承诺系统真永续；判外部 always-on 声称，不判本仓） |
| `svagent/memory_curation.py` | 22来源记忆生命周期谱系 S02/S03/S07/S17（§68） | 记忆内容质量治理：无选择(全量写入)/无整理(去重·矛盾·过时)→downgrade；无选择downgrade；破坏性覆盖/部分治理/字面串→flag；全自洽→ok（只判机制声明自洽，不承诺记忆真的有用；判外部长期记忆声称，不判本仓） |
| `svagent/async_delegation_lifecycle.py` | 11来源异步子Agent谱系 S10/S06/S02/S04/S03/S08（§69） | 后台委派生命周期：无解耦(同步阻塞)/不可引导(不可取消)/句柄随压缩丢失→downgrade；无完成通知(fire-and-forget)/部分/字面串→flag；全自洽→ok（只判机制声明自洽，不承诺委派真高效/完成真被通知；判外部异步系统声称，不判本仓） |
| `svagent/memory_scope.py` | Memory Trap 论文 arXiv 2611.07554（§70） | 记忆作用域保持：写时broaden/读时不核情境/无适用边界→downgrade；良性漂移已发生/部分/字面串→flag；全自洽→ok（只判机制声明自洽，不承诺记忆真不过度泛化；判外部记忆系统声称，不判本仓） |
| `svagent/context_self_edit_integrity.py` | Context Language Models arXiv:2609.37725v1（§4S142） | 自编辑上下文变更完整性：缓存旧状态复用冒充等价重算/效率奖励未门控成功组/注入跨轮持久未披露/识别风险即宣称已防御→downgrade；部分/字面串→flag；全自洽→ok（只判声明诚实，不承诺真防注入/缓存真等价；判外部自编辑上下文系统声称，不判本仓） |
| `svagent/diagnostic_mode_honesty.py` | Mind2Act World arXiv:2611.26444v1（§4S144） | 诊断模式诚实性：单项能力冒组合能力/观察性归因模式未披露/评测-部署口径落差未披露(推理时钟暂停)/无部分进展证据→downgrade；部分/字面串→flag；全自洽→ok（只判声明诚实，不承诺真可部署/归因真准确；与 failure_causal_identifiability 受控干预因果正交；判外部诊断系统声称，不判本仓） |
| `svagent/proof_boundary_honesty.py` | FlashProve 公众号文章+6一手载体（§71） | 可证明声明边界诚实性：来源证明冒充事实/信任根自定/形式化无边界→downgrade；未覆盖不披露/部分/字面串→flag；全自洽→ok（只判边界披露诚实，不承诺证明正确/系统有效；判外部可证明声明系统，不判本仓） |
| `svagent/proactive_authorization.py` | Proactive AI 综述 PDF+项目主页（§72） | 主动介入授权正当性：目标冒充授权/无仲裁四关/形式冒充真实控制→downgrade；沉默与分级同意不披露/部分/字面串→flag；全自洽→ok（只判授权声明自洽，不承诺系统真校准；判外部主动 agent 声称，不判本仓） |
| `svagent/interface_contract_honesty.py` | DeepSeek 全家桶 API 五来源（§73） | 接口契约边界诚实性：参数被忽略/别名改路由/基础风控冒完整合规→downgrade；工具免费冒零成本/部分/字面串→flag；全自洽→ok（只判控制边界声明诚实，不承诺服务端真按声明裁决；判外部 API 契约与客户端，不判本仓） |
| `svagent/supervision_viability.py` | 认知投降谱系 18 来源（§74） | 监督可行性：无独立观点/评审能力被侵蚀/监督悖论自我消解→downgrade；表面正确冒系统正确/部分/字面串→flag；全自洽→ok（只判评审者独立判断能力前提是否诚实披露，不承诺评审真有效；判外部评审流程，不判本仓；与 §60 评审漏斗保真对象层级不同） |
| `svagent/self_knowledge_honesty.py` | 公众号 AINLP 批判性思考文（§75） | 自知诚实性：无假设/假装完整/不可证伪/隐瞒技能退化→downgrade；部分/字面串→flag；全自洽→ok（只判主体认知边界声明是否诚实自洽，不承诺真能防认知投降；洞见本体自知基础，与 §74 评审者能力前提对象层级不同；判外部主体，不判本仓） |
| `svagent/verification_boundary_honesty.py` | 公众号 AINLP"绿灯只证明一件事"簇（§76） | 验证边界诚实性：绿灯冒充全覆盖/标准事后合理化/看总结不见证据/无自我质疑→downgrade；部分/字面串→flag；全自洽→ok（只判验证边界声明诚实自洽，不承诺验证真有效；与 §71 proof_boundary_honesty 形式化证明对象不同——测试/证据覆盖边界；判外部主体，不判本仓） |
| `svagent/criterion_origin_honesty.py` | HarnessPro 论文（arXiv:2610.26770v2，§77） | 判据来源诚实性：自生成判据冒充外部锚/召回边界隐藏/无外部锚定披露/自审冒充独立评审→downgrade；部分/字面串→flag；全自洽→ok（只判自生成判据声明诚实自洽，不承诺评估判据真可靠；label-free自评估系统适用，与§71形式化证明边界/§76通过声明对象不同；preprint自报折1；判外部系统，不判本仓） |
| `svagent/selective_supervision_honesty.py` | PaperAgent 文+清华 System1/System2 Perspective（§78） | 选择性监督诚实性：压制区零概率(标签MNAR)/审计率依赖分数(自审污染)/盲点隐藏/漏判反事实损失不承认→downgrade；部分/字面串→flag；全自洽→ok（只判筛选器审查自身训练数据的机制声明自洽，不承诺筛选真带来收益；结构性偏差即使诚实声明仍存在，与§77声明诚实对象不同；Perspective折1；判外部系统，不判本仓） |
| `svagent/policy_evolution_grounding.py` | 多模态 Agent 记忆综述 arXiv:2610.19366v1 §5.3/§8.3.3（§79） | 策略演化接地诚实性：策略不可寻址/反馈未归因策略级/证据路径被静默削弱(正确率↑却少依赖原始模态)/修订未经验证持久→downgrade；部分/字面串→flag；全自洽→ok（只判 T3 自演化策略演化机制声明自洽，不承诺演化真带来收益；正确率保持≠接地保持；与self_evolving运行时机制/memory_scope单条边界/criterion_origin判据来源/selective_supervision筛选训练数据对象不同；survey二手折1；判外部系统，不判本仓） |
| `svagent/memory_provenance_honesty.py` | 多模态 Agent 记忆综述 arXiv:2610.19366v1 §8.1.1/§8.3/§6.6（§80） | 记忆溯源可恢复性诚实性：溯源是可选元数据(非设计属性)/证据不可恢复/时间有效性未跟踪(陈旧或弱接地证据)/更新不可逆→downgrade；部分/字面串→flag；全自洽→ok（只判记忆表示层把溯源/可恢复/时间有效性/可逆性当结构属性的声明自洽，不承诺记忆真可验证可纠错；召回量≠可恢复溯源+时间有效性；与memory_scope单条边界/retrieval_grounding输出引用/memory_curation内容质量/criterion_origin判据来源层级对象不同；survey二手折1；判外部系统，不判本仓） |
| `svagent/online_repair_honesty.py` | EvoSteer arXiv:2609.38661v2 §1 Introduction（§81） | 在线修复诚实性：只在轨迹间/批次后修订·无 rerun/drop·编辑非执行特征驱动·价值无冻结参考锚定（混淆任务频率/噪声/结构）→downgrade；部分/字面串→flag；全自洽→ok（只判运行中途修复机制声明自洽，不承诺真提升性能；与self_evolving本仓运行时机制/component_attribution组件归因/policy_evolution_grounding记忆策略对象不同；self-reported折1；判外部系统不判本仓） |
| `svagent/skill_admission_calibration.py` | EvoSteer arXiv:2609.38661v2 §4.3/§1(iii)（§82） | 技能准入校准：未经试用即晋升·无配对反事实·无共享预算序贯检验·无退役机制→downgrade；部分/字面串→flag；全自洽→ok（只判技能准入校准机制声明自洽，不承诺序贯检验真控FWER；与scoring_integrity计分绕过/memory_curation记忆内容/criterion_origin判据来源/component_attribution组件归因层级对象不同；self-reported折1；判外部系统不判本仓） |
| `svagent/failure_causal_identifiability.py` | MLLM 因果分解 arXiv:2609.38851v1 §1/§2/§3（§83） | 失败因果可识别性：只报端到端·靠trace/共现·无受控干预·不分上游级联与内在缺陷→downgrade；部分/字面串→flag；全自洽→ok（前两维否定语义；只判诊断机制声明自洽不承诺干预真识别因果；与component_attribution执行组件层级不同；self-reported折1；判外部不判本仓） |
| `svagent/causal_contribution_honesty.py` | MLLM 因果分解 arXiv:2609.38851v1 §3.4/§1（§84） | 因果贡献诚实：N/S不分·下界当精确PN/PS·单调性未披露·无瓶颈稀疏→downgrade；部分/字面串→flag；全自洽→ok（只判贡献量化声明自洽不承诺下界真有效；与skill_admission配对反事实对象不同；self-reported折1；判外部不判本仓） |
| `svagent/config_conflict_isolation.py` | UltraBERT arXiv:2610.15028v1 §1/§3.4（§85） | 配置冲突隔离：冲突未识别·无机制隔离·比较未在饱和点后(收敛速度混淆)·一刀切折中→downgrade；部分/字面串→flag；全自洽→ok（只判多任务配置冲突隔离声明自洽不承诺SOTA；与evaluation_reliability评估复现不同；self-reported折1；判外部不判本仓） |
| `svagent/compute_saturation_honesty.py` | UltraBERT arXiv:2610.15028v1 §1/§3.1（§86） | 计算饱和诚实：无饱和报告·loss与下游不分·无边际收益·loss冒充能力→downgrade；部分/字面串→flag；全自洽→ok（只判scale声明自洽不承诺饱和普适；与backtest_integrity/estimation不同；self-reported折1；判外部不判本仓） |
| `svagent/induction_structure_honesty.py` | Latent Taxonomies arXiv:2610.15836v1 §Abstract/§3.2/§3.3（§87） | 归纳结构诚实：无归纳优势·结构不可恢复·记忆冒充压缩·规模效应隐瞒→downgrade；部分/字面串→flag；全自洽→ok（只判结构化泛化声明自洽不承诺结构真恢复；与transfer_holdout评测方法层/memory_provenance记忆回链不同；self-reported折1scoped；判外部不判本仓） |
| `svagent/context_override_boundary.py` | Latent Taxonomies arXiv:2610.15836v1 §3.5（§88） | 结构覆盖边界：权重上下文不分·覆盖未披露·冲突未测·可控上限未述→downgrade；部分/字面串→flag；全自洽→ok（只判上下文可控性声明自洽不承诺覆盖真可控；与self_knowledge认知边界/serving_signal信号可得性不同；self-reported折1；判外部不判本仓） |
| `svagent/silent_failure_honesty.py` | Done Is Not Correct arXiv:2611.10063v1（§90 自主运维首日） | 静默失败诚实：三合取定义偷换·判据不自审单向·改进笼统归反馈→downgrade；校准/未支持预测不报·部分/字面串→flag；全自洽→ok（只判带自验证verdict系统声明自洽不承诺方法有效；与verification_boundary覆盖边界/proof_boundary证明范围不同；self-reported折1；判外部不判本仓） |
| `svagent/rsi_claim_audit_honesty.py` | Auditing the Product Not the Recursion arXiv:2610.27610v1（§91 自主运维第二轮） | RSI声称审计诚实：product冒充process·单轮即宣称可递归·gain无相同起点+匹配预算消融→downgrade；无未选择任务评估/不披露三类confound·部分/字面串→flag；全自洽→ok（只判RSI声称评估边界声明自洽不承诺改进真实有效；与KB-RSI03证据阶梯/KB-RSI05 gain隔离配套为其可编译执行层；self-reported折1；判外部不判本仓） |
| `svagent/memory_consolidation_governance_honesty.py` | The Epistemics of Agent Memory arXiv:2609.33013v1（§92 自主运维第三轮） | 记忆巩固治理诚实：只报召回量·治理被质量分吸收/无poison-reversible-auditable·负结果隐瞒·near-miss包装/无自审→downgrade/flag；部分/字面串→flag；全自洽→ok（只判巩固决策epistemics声明自洽不承诺有效；与memory_curation内容质量/memory_scope作用域/memory_provenance溯源/policy_evolution策略接地配套补可信性维度；self-reported折1；判外部不判本仓） |

### FJ 取证法官化升级模块（§89，非新门禁，是门禁的取证层）

| 模块 | 职责 | 验收 |
|---|---|---|
| `svagent/forensics.py` | EvidenceBundle（读原文+SHA256+规范化）+ ForensicSpec + 三态取证器（证据缺失→flag，绝不补 yes） | 自测 5/5；篡改/缺失/矛盾三态 |
| `svagent/forensic_gates.py` | 三道试点 adjudicate_*：读一手原文逐字锚点推导四维→原 check_* 裁决（不改原门禁） | 三篇诚实论文→全 yes→ok；篡改→翻转 |
| `svagent/evidence_chain.py` | SHA256 锁执行者：verify_chain（双格式）/require_intact（失配拒判）/verify_sources（精确）/audit_all | 篡改 prereg→ChainIntegrityError |
| `svagent/growth_bridge.py` | KB addressable+fix + 取证缺口 → PDCA Opportunity，落消费痕迹（替代关键词计数） | 75 机会/75 痕迹/PDCA 实收 75 |
| `svagent/evidence_scope.py` | 6 个模拟模块 main 打印 `[EVIDENCE_SCOPE] scope=synthetic` 诚实标记 | telos 等实测输出标记 |
| `svagent/cli.py` | `svl-audit` console script：adjudicate/chain/bridge 三子命令 | 三子命令端到端可用 |
| `svagent/forensic_gates_ext.py` | 第4道取证入口（§90）：silent_failure 法官读 arXiv 原文逐字锚点推导四维，不改已锁存试点 | 真实证据 ok / 篡改 flag / 红旗 downgrade / 链失配拒判 |
| `svagent/forensic_gates_ext2.py` | 第5道取证入口（§91）：rsi_claim_audit 法官读 arXiv 原文逐字锚点推导四维，不改已锁存试点 | 真实证据 ok / 篡改 flag / 红旗 downgrade / 链失配拒判 4/4 |
| `svagent/forensic_gates_ext3.py` | 第6道取证入口（§92）：memory_consolidation_governance 法官读 arXiv 原文逐字锚点推导四维，不改已锁存试点 | 真实证据 ok / 篡改 flag / 红旗 downgrade / 链失配拒判 4/4 |
| `svagent/maturity_evidence_honesty.py` | L0-L3 成熟度证据诚实性（§97，arXiv:2610.38266） | 等级定义追溯/process-product 分离/shared-start 受控/独立测试四维；首次对准本仓自审判未达 L3 |
| `svagent/improver_gain_controlled_honesty.py` | 改进者增益受控验证诚实性（§98，arXiv:2610.16491 SpecRSI） | 匹配预算/相同起点/评估器固定独立/增益隔离四维；R0-R6 + 中文 _A 字典 + AST 自审 |
| `svagent/forensic_gates_ext9.py` | 第12道取证入口（§98）：improver_gain_controlled 法官读 arXiv 原文逐字锚点推导四维 | 真实证据 ok / 删披露 flag / 红旗 downgrade / 链失配拒判 4/4 |
| `audit_shared_start_controlled/engine.py` | shared-start + matched-budget 受控对照实验（§98，执行 §97 落档路径①） | 填表裁判捕捉率 0.0 vs 取证法官 1.0，improver_gain=1.0；L3 重审 flag/MATURITY.PARTIAL 未抬级 |
| `svagent/evaluator_independence_honesty.py` | 评估器独立性诚实性（§99，arXiv:2609.02246 PROCTOR） | judge 降 advisor / 确定性门禁不可覆盖 / frozen holdout+canary / 评估器-改进者分离四维；R0-R6 + 中文 _A 字典 + AST 自审 |
| `svagent/forensic_gates_ext10.py` | 第13道取证入口（§99）：evaluator_independence 法官读 arXiv 原文逐字锚点推导四维 | 真实证据 ok / 删披露 flag / 红旗 downgrade / 链失配拒判 4/4 |
| `audit_evaluator_independence/engine.py` | 本仓评估器独立性自审（§99，正面处理 §98 independence 缺口） | yes/yes/no/partial → flag/EVALIND.HOLDOUT_NOT_FROZEN；锚点与自测同源 + 改进与 grading 同库两弱点 |
| `audit_frozen_holdout/engine.py` | 冻结 held-out 独立性验证（§100，三角色分离：外部一手新论文数据 + 独立子 agent 隔离出题 + 预注册决定性判据 G 盲评） | tamper 6/6 可迁移 + clean 6/6 + canary_fp 0.667（抓到判据-样本语义错位的设计缺陷）→ strong_structural_proxy_with_defect，不宣布 L3 |
| `audit_meta_canary/engine.py` | 元 canary 投毒检测（§101，三判据对照 clean/poisoned/decontaminated 对冻结元样本盲评） | poison_detection 1.0 + decontam_recovery 1.0；§100 canary 缺陷实证闭合（正确语义 6/6 不误判）；Trusting Trust 无限回归→absolute_no_backdoor=false，不宣布 L3 |
| `audit_criterion_portability/engine.py` | 判据设计权外移（§102，复用 §100 冻结集，唯一变量=判据设计者） | 独立子 agent 盲设计 judge_D（无标签/不获知 G）+ 本仓 import 源码重跑盲评；D tamper/clean 1.0 + G-D core 一致率 1.0 → CRIT.PORTABLE_SINGLE_DESIGN_OVERFIT_WEAKENED；不编译新门禁；l3=false |
| `audit_designer_desteering/engine.py` | 设计者约束消融 de-steering（§103，复用 §100 冻结 claim/evidence，唯一变量=引导信息量） | 抽 prompt 规则词 + id 中性化打乱 + gt 文本反查不落盘（设计者目录仅裸样本）；两个全新 context 设计者 D1a/D1b 从零归纳 → D1b core 全对且与 G/D0 一致（强加固 §102）、D1a 暴露"正类取哪层"任务解释自由度 → DESTEER_PARTIAL；不编译新门禁；l3=false |
| `audit_field_neutral/engine.py` | 字段名语义消融（§104，复用 §100 冻结 claim/evidence，唯一变量=字段名方向语义） | 字段名 claim/evidence→text_a/text_b（连签名一起改 judge(text_a,text_b)），文本/id/顺序/gt 全不变；两设计者 D2a(Jaccard 重合)/D2b(否定词极性)均过准入但 D2a tamper0.0 / D2b tamper0.5 未恢复 G/D0/D1b 判定 → FIELD_NEUTRAL_DEPENDENT（结论首次翻转，定位"可迁移"依赖字段名语义这一更外层脚手架）；不编译新门禁；l3=false |
| `audit_cross_domain_field/engine.py` | 跨数据域字段名消融 2×2（§105，换全新论文 2611.14326 检验 §104 外部效度；出题权外移独立标注者 + 四全新 context 设计者） | 条件A(claim/evidence)×2 + 条件B(text_a/text_b)×2；四设计者全 clean1.0/tamper0.0/canary_fp1.0/core0.5 收敛到近逐字判据；field_gap 新域0.0 vs 旧域0.667；条件A在新域也未恢复D1b→地板效应→CROSS_DOMAIN_INCONCLUSIVE（字段名效应未跨论文复现，不宣称推翻）；根因取证=旧D1b与新B2同构算法相反正类，真杠杆是"删限定成分=负类"正类语义取向；不编译新门禁；l3=false |
| `audit_task_purpose_injection/engine.py` | 任务目的语义注入受控实验（§106，把 §105 根因从事后观察升级为因果验证；唯一变量=目的叙事 P0无目的/P1忠实性/P2近似重复，样本/字段/id/gt 全锁死） | 三全新 context 设计者盲归纳+import 源码盲评：P0 core0.50 地板 / P1 core1.00（删限定判负类，从地板跃迁到全对）/ P2 core0.67；主指标 orient_gap=0.667<0.8→PURPOSE_INCONCLUSIVE（强提示但不翻案）；post-hoc 分层：非否定限定 gap1.0 / 否定翻转 gap0.0=指标与样本异质性错配（诊断不进裁决）；不编译新门禁；l3=false |
| `audit_stratified_confirmation/engine.py` | 预注册分层确认性实验（§107，回应"下一方向"；把 §106 post-hoc 分层假设升级为独立确认集上的预注册确认；三重加固=换全新论文 2611.22027 独立确认集+spawn 前锁死分层主指标+异 model 路由 default/reasoning/lite） | prereg 10ed3b84… 先于 spawn 锁存：PRIMARY=非否定限定 tampered 子集 \|dT(P1)−dT(P2)\|≥0.8、SECONDARY=否定翻转 gap≤0.3、全集 gap 仅诊断禁翻案；独立标注者构造 2 否定+4 非否定同构样本（哈希 a1051c40…）；盲评 PRIMARY=1.0/SECONDARY=0.0/P1.core=1.0/P0 地板→STRATIFIED_CONFIRMED；能力对照（clean 全对/canary 全错逐样本一致）排除 model 能力替代解释；单一确认集不宣布 L3；不编译新门禁；l3=false |
| `audit_cross_domain_confirm2/engine.py` | 跨集复现 + 外部时间戳锚（§108，回应"按真正冲击去做"；先审计外部 orchestrator/异厂商 evaluator 通道——repo scope 无 workflow + 无 LLM key，均不可达，留档 `audit_external_orchestrator/BLOCKERS.md`；改做可达最大增量） | 外部锚：全部预注册锁+裁决器 sha256 汇总 commitment.json，spawn 前 commit+push（b8daa96，服务器 10:03:01Z）→承诺先于执行可证伪，设计者 mtime 18:07+ 全部晚于锚，回放断言锚内哈希一致（事后回改必被发现）；第三确认集全新论文 2611.20899 SciWorldBench+独立标注者同构样本（哈希 5374af09…，2 否定+4 非否定）；盲评 PRIMARY=1.0/SECONDARY=0.0 跨集复现 §107，但 P0 地板消失（core 0.5→1.0 自归纳出判据）+canary 能力对照失效→按预注册树落 CROSS_SET_PARTIAL 不翻案 REPRODUCED；时间锚≠执行者独立，仍 l3=false；不编译新门禁 |
| `audit_external_orchestrator/verify_external.py` + `.github/workflows/external_recompute.yml` | 外部 orchestrator 执行者独立性受控验证（§109，回应"给你token，继续"+三次 token 纠正；新 token 含 workflow scope 解除 §108 硬障碍） | 新 token `x-oauth-scopes=repo,workflow,write:packages`→probe workflow push 成功（a4d1da9，上一轮被拒）+Azure runner attestation（run 45013089276，hostname=runnervm0hi8g/whoami=runner/azure 内核/nonce 绑定，本沙箱无法伪造）；外部重跑哈希锁定 §107 engine.py：spawn 前 prereg d96e1f0 锁 engine 2d207c32…/三 judge/result cf6d0f2b…，首触发 422（重复 env）修工具合并（e26d5ef）→run 45013693112 success，外部 result sha256 cf6d0f2b… 与本地重算+存档+复查三方逐字节一致、verdict/core/P0_floor 独立复现→EXECUTOR_INDEPENDENCE_CONFIRMED 10/10；从"外部时间锚"升级为"外部执行者"，但 judge 设计者/样本/解释独立性未动+外部 runner 跑本 Agent 预置脚本→仍 l3=false；不编译新门禁 |
| `audit_cross_vendor_evaluator/`（prereg.json/call_vendor.py/engine.py/verify.py/vendor_Px/judge_vendor.py） | 异厂商 designer 设计者独立性受控验证（§110，回应"用户提供 OpenRouter key"；把 §107 判据设计者从本 Agent(Hunyuan) 外移到异厂 NVIDIA nemotron-3.5-super-vl 经 OpenRouter 免费端点） | spawn 前锁哈希（prereg/样本/scorer_key 全锁）+三条件各一次全新无历史 chat completion（只发 purpose+裸样本 id/text_a/text_b，标签字段物理隔离，temperature0，唯一变量=目的叙事）；调用器工程适配 max_tokens16000+429指数退避+reasoning回退提取（标注 code_source），三条件全 finish=stop 异厂真实生成 judge 1127/2211/2234 字符，留痕无 key；冻结 gt 盲评数值完全复现 PRIMARY1.0/SECONDARY0.0/P1.core1.0/P0地板(core0.50 dT1.00)，但三 judge 的 notes 说明文字出现 variant/negation 命中事前锁禁用词表→准入未全过→按裁决树首枝封顶 **CROSS_VENDOR_INCONCLUSIVE**；查证词只在 notes 描述文本正当语义、判据控制流未读标签字段（仅 re+词集合）=保守准入规则粒度误报，但纪律禁止事后放宽翻案，如实记 INCONCLUSIVE（KB-META18）；只外移"设计者"一维且受准入封顶，样本/gt/盲评/裁决/解释仍本 Agent、单次单集单厂商、异厂不采信自报只 import 源码盲评→仍 l3=false；不编译新门禁 |
| `audit_admission_ast_audit/`（prereg.json/admission_v2.py/engine.py/verify.py/vendor_Px/judge_vendor.py） | 准入规则粒度修订确认（§111，回应"开工，按计划推"；KB-META18 弱点：§110 词边界把 notes 说明文字的 negation/variant 误判为标签泄漏） | spawn 前 commit+push 锁 AST 控制流级准入 v2（admission_v2.py 哈希写进 prereg）+对偶测试（6类真泄漏拒/notes放行/§110三judge全放行=修误报非塞私货）+冻结样本哈希，外部时间戳锚 37bd2e4 服务器 05:40:09Z 早于 spawn；换跨模型异厂 nemotron-ultra-550b（§110 是 super-vl）三条件干净 spawn 全 finish=stop；一次工具排错（engine.py 锁文件名拼错 prereg.json.sha256→prereg.sha256，verify11/11全过证明锁完好，按§109"修工具不放宽"修正重跑）；AST v2 准入全过（label_reads空）+PRIMARY1.0/SECONDARY0.0/P1.core1.0 主效应跨模型复现，但 P0 地板消失(core1.0/dT0.0 自归纳逐字节比对，同§108)→按预注册树落 **AST_V2_PARTIAL** 不翻案，§110 CROSS_VENDOR_INCONCLUSIVE 保留并列；仍 l3=false/absolute=false；不编译新门禁 |
| `audit_cross_vendor_designer2/`（prereg.json/admission_v2.py[逐字节复用§111]/engine.py/verify.py/call_vendor.py/vendor_Px/judge_vendor.py） | 真正跨厂商 designer 交叉验证（§112，回应"现在最有性价比的事项"；识破§110/§111都nvidia只跨模型未跨厂商） | 机器探测非NVIDIA模型（gemma/ling 429、ernie截断、liquid可用）选 Liquid AI（liquid/lfm-3-1.7b:free，非NVIDIA非Hunyuan）；AST v2准入规则admission_v2.py逐字节复制§111（哈希5e36f492锁死，verify加rule_byte_identical_to_111物理证明唯一变量=厂商），冻结样本/gt/purpose/裁决树一字不改，spawn前commit+push ff0403e服务器06:02:22Z早于spawn=外部时间戳锚；三条件干净spawn judge2368/1166/1171字符（P0/P2 reasoning_fallback finish=length哈希一致证明judge完整可运行，测试断言放宽匹配已验证事实非放宽实验规则）；AST v2准入全过+跨厂商前提成立+**PRIMARY1.0主效应首次真正跨厂商复现**，但SECONDARY1.0（否定翻转豁免细分语义跨厂没复现）+P0地板消失(core1.0/dT0.0同§108/§111)→按预注册树落 **CROSS_VENDOR2_PARTIAL** 不翻§110/§111案；仍 l3=false/absolute=false；不编译新门禁 |
| `audit_cross_set_vendor2/`（prereg.json/admission_v2.py[逐字节复用§111/§112]/engine.py[三态]/verify.py/call_vendor.py/EXECUTION_LOG.md/vendor_Px/judge_vendor.py） | 跨集×跨厂商 2×2 闭合尝试（§113，回应"按你认为最有性价比的推"；填"第二集×Liquid AI"唯一空格） | AST v2规则+designer逐字节复用§112（哈希5e36f492，verify对§111/§112双断言），三purpose逐字节相同，唯一变化=确认集（主集e7a65f→§108第二集82c9966b），verify加samples_are_second_set/samples_not_main_set物理证明；spawn前锁7b9122d服务器06:14:10Z早于spawn；两次spawn(16000/20000)均部分失败——attempt1 P2 ok/attempt2 P1 ok，三条件无法同时产出完整judge（Liquid AI 1.7B第二集reasoning超长在代码块中途截断finish=length）；区分确定性bug(§109/§111修工具先例)与生成不确定性(反复提token=调参到跑通=Goodhart)，绝不第三次重跑，保留两次失败留痕+EXECUTION_LOG，缺judge不伪造metrics=None；engine修二元状态bug→三态(全缺待命/部分缺EXECUTED+INCONCLUSIVE/全齐正常裁决)只更严格；按prereg失败分支封顶 **SET_VENDOR2_INCONCLUSIVE**，2×2格未填充=§112效应主集特异样本特异性又一例，四格如实陈述不包装选择性存活；仍 l3=false；不编译新门禁 |
| `audit_interpreter_independence/`（prereg.json/cases_blind.json[匿名指标+FULL/PARTIAL中性规则]/gt_private.json[私有scorer物理隔离不进prompt]/gen_fixtures.py[自动提取四轮充分统计量+固定seed打乱]/call_interpreter.py[异厂干净context盲评,key仅环境变量]/engine.py[canon档位归一+INTERPRETER四档裁决]/verify.py[30项:盲性七banned/来源一致/不翻案7案]/EXECUTION_LOG.md[字段bug修复五点论证]/runs/） | 解释者独立性受控验证（§114，回应"请继续下一步"；补L3最后未外移维=解释权） | 唯一变量=解释者（本Agent vs异厂LLM）；四轮充分统计量经gen_fixtures自动提取绝不手填，固定seed=11420261123打乱case顺序+档位中性化，私有gt物理隔离verify七banned词断言证明不进prompt；spawn前锁7b1f1644服务器06:29:30Z早于spawn外部锚；异厂baidu/ernie-5.5-flash干净context一次盲评case_1=FULL,case_2/3/4=PARTIAL,finish=stop JSON解析,关键case_2(SECONDARY=1.0)判对；确定性字段bug（规则侧FULL vs gt侧CONFIRMED,FULL≡CONFIRMED）按§109/§111修工具不放宽,归一化对全部档位一视同仁不改异厂标签/gt/裁决树,原始+归一值全写result留痕；裁决 **INTERPRETER_CONFIRMED** agreement=4/4——解释环节一维首次获受控外移证据，但四轮裁决多为PARTIAL/INCONCLUSIVE+样本/gt/盲评/designer/裁决树设计仍本Agent；verify 30/30;仍 l3=false/absolute=false；不编译新门禁 |
| `audit_interpreter_cross_vendor/`（prereg.json/逐字节复用§114的cases_blind+gt_private+gen_fixtures+call_interpreter[verify跨目录哈希断言]/run_all.py[唯一变量=厂商,逐字节调用同一call_interpreter]/engine.py[present状态机三态+canon档位归一复用§114]/verify.py[37项:跨目录逐字节复用+厂商多样性+盲性+失败态无伪造+不翻案8案]/runs/{dots,ling,liquid}/[三厂商独立留痕]/EXECUTION_LOG.md[状态机bug修复论证]） | 解释者跨厂商交叉确认（§115，回应"继续"；把§114单厂商解释者证据升级为多厂商交叉） | 逐字节复制§114四文件哈希断言物理证明唯一变量=厂商；空间探测排除429的gemma选dots-studio/inclusionai/liquid三家真异厂,spawn前锁d6a6aa4服务器06:45:04Z；dots与liquid均4/4 finish=stop,inclusionai正式spawn HTTP429失败(probe可用)无tiers；纪律:不重跑ling(=调到跑通§113明禁)、不包装API失败为厂商判错；确定性bug(初版present只按manifest文件存在判定把失败ling计入→误落CROSS_PARTIAL,git show d6a6aa4第44行spawn前证据)按§109/§111/§113修工具:present只计status==ok且产出tiers者,失败ling tiers=None如实记录；裁决 **INTERPRETER_CROSS_INCONCLUSIVE**(2/3家成功都4/4但一家429失败,按prereg失败分支封顶不宣布三家确认,§114单厂商CONFIRMED不翻案);verify 37/37;仍 l3=false/absolute=false;不编译新门禁 |
| `audit_l3_fullchain_external/`（prereg在EXTERNAL_AGENT_BRIEF.md[自包含作业书:五权力同时外置/T0承诺先于取料/避开30篇/11项交付/四档裁决树/7纪律]/verify_external.py[8项:承诺时序/零泄漏/gt隔离/判据纯函数/重跑一致/裁决自洽/论文避开/哈希锁]/engine.py[本仓机械比对+预注册定性四档]/received/l3_external_audit/[外家Qoder交付zip固化29文件]/EXECUTION_LOG.md[验收器bug五点论证]/result.json/tests/） | Operation L3 真正异家 Agent 全链外置（2026-11-23，用户给异家结果） | 唯一能打破递归独立性之路:五权力(出题/定gt/定判据/执行/裁决)同时脱离本Agent,异种大模型Qoder云沙箱零共享context;外部锚af360e6(17:14)早于交付(17:47);外家自选2611.00401自建16样本+纯函数判据+gt映射,自报EXTERNAL_PARTIAL(13/16,3个O_UNIT_REEXPRESS拒绝事后补洞反Goodhart);初验6/8两FAIL均为验收器自身bug(git show交付前已锁)按§109/§111修工具不放宽,复验8/8+违规交付FAIL3项双向证明;本仓判据回放11/18(clean6/6/tampered2/6/canary3/6)→ **FULLCHAIN_PARTIAL**(跨判据目标语义错配非随机,不改外家判据);核心洞见独立性做满≠结论YES,真正独立方给出可迁移性有边界的部分负面证据;verify8/8+专项9/9+全量1429;仍 l3=false/absolute=false由人裁定,九案不翻案;报告L3_EXTERNAL_AGENT_REPORT_20261123.html;不编译新门禁 |
| `audit_l3_gap_targeted/`（EXTERNAL_AGENT_BRIEF_V2.md[自包含,五权力全外置/时间链/8项验收/四档裁决树不变,唯一变更=样本三类断言改写各≥1组,避开清单加2611.00401]/prereg.json[基线断言类0/4vs数值类2/2 spawn前可复现+五档阈值分母=断言类4+brief§9逐字一致+不翻十案]/verify_external.py[9项=v1的8项+第9项覆盖声明结构]/engine.py[回放外家判据到冻结样本按五档树裁决,验收摘要缺失即INCONCLUSIVE]/external_kit/[傻瓜执行包:README_FIRST(4步)+make_template(一键空壳,决策点留FILL)+selfcheck(9项本地镜像+占位符=11项)+pack(补锁+打zip),端到端自测空壳被拒+合规11/11=本仓9/9口径一致]/tests/） | §L3-R2 缺口定向全链外置契约（2026-11-23，用户"再另找异家Agent是否可行"；判定可行但不原样复制v1） | 锚定上一轮唯一未闭合缺口:Qoder判据对数值类2/2全检出、对断言类(否定2/补语1/连接词1)0/4;spawn前重跑确认基线;brief v2唯一变更=样本三类断言改写各≥1组(覆盖下限非判据提示),五权力全外置不变;prereg五档阈值GAP_CLOSED(≥3/4且clean6/6且canary≥3/6)/PARTIAL(1-2/4)/NOT_CLOSED(0/4)/DIVERGENT(clean<6/6)/INCONCLUSIVE(未验收),分母=断言类4个;验收器合规9/9+违规(去覆盖声明+避开论文)FAIL2+三判据分档验证;**第二家已交付(shaea998962…c65215):权威验收9/9PASS,判据=三层词类多重集比对真针对断言层;回放断言类0/4→4/4突破但canary3/6→0/6(canary跨句推断语义错配非bug)→按预注册树GAP_INCONCLUSIVE,不因突破删canary条件改阈值;run_acceptance.py调验收器实跑落真实摘要(非伪造);专项13/13全量1429 KB176;仍l3=false不翻十案由人裁定;不编译新门禁**]/build_evidence_ledger.py[21轮真实result.json机械提取裁决+SHA256→L3_EVIDENCE_LEDGER.json,18显式l3全false,3CONFIRMED/8PARTIAL/6INCONCLUSIVE/4能力演示]/build_final_retrospective.py[数字读台账洞察为标注,数据与判断分离]+L3_FINAL_RETROSPECTIVE_20261123.html） | §L3 全面复盘定格收尾（用户"按你的倾向办全面复盘"）；不找第三家,缺口定位评测工具设计层；六类失败模式分类学（样本特异性/脚手架依赖/厂商特异/判据可见面错配/任务异质性/无限回归，后四结构性非外家数量可解）；三洞察（独立性做满≠YES/无限回归决定absolute恒false/真卡点在评测工具设计层）；三路径评估收尾优于第三家与换评测工具；专项20/20全量1429 KB179；不翻案不改阈值不编译新门禁,l3/absolute仍false由人裁定 |（根目录AGENT_CAPABILITY_ASSESSMENT_20261123.html）揭盲后能力评估（用户剧透第二家=智谱）:证据三层A本仓实测/B厂商自报/C二级来源分离,身份盲评行为数据画像零身份增量;Qoder数值层解析器159行+反Goodhart自报PARTIAL坦诚披露vs智谱三层词类多重集86行+自报CONFIRMED照抄模板;两家镜像互补均11/18都在canary栽;五条借鉴与B级产品路线互相印证;KB181(META27/AUDIT62);不翻案l3仍false |（根目录L3_METHODOLOGY_LESSONS_20261124.md）方法论沉淀与外部印证（用户'Loop Transformer新成果值得借鉴'）:本仓五条方法论（盲评/证据分层/反Goodhart/六类失败模式/自动化边界）+三材料先查结构后定细节同构对照（Inkling信息流B级/GLM-5.4逐级Scaling Correctness B级/GitHub日榜前四C级）,扬长=盲评信息流≈Goodfire+反Goodhart≈门控渐进+证据分层,避短=缺逐级规模验证ladder+未引入计算深度视角（均诊断性洞察不翻案）;P1一致性审计8文档不变量全一致矛盾零命中;P3台账重跑核心稳定三报告渲染正常;KB183(META28/AUDIT63);触§100或verdict需用户授权,l3/absolute仍false |（根目录EXTERNAL_FRONTIER_CROSS_VALIDATION_20261124.html+audit_l3_gap_targeted/analyze_two_halves_mapping.py）外部前沿交叉印证（用户授权上午自由运维+点名SLAN/alphaXiv）:SLAN"两半拼图"(线性注意力=遗忘门恒1选择性SSM,缺一不可)↔两家判据镜像互补(AST实证Qoder选择性过滤/智谱全局检索各持一半都在canary栽,鸿沟15);元信息引导↔第⑤类"任务说明书"非加词表;alphaXiv 936Agent12周四重同构(claim ledger/执行审查推翻49.4%而文本审查分不清/自纠负面照发/A community not autonomy),局限必标Lab1独大;三长两短扬长表;专项23点 KB185(AUDIT64/META29);诊断不翻案 verdict与l3/absolute全不动触§100需授权 |（根目录CANARY_DECIDABILITY_DIAGNOSIS_20261124.html+audit_l3_gap_targeted/prove_canary_unreachability.py）canary可判定性严格诊断（用户"继续"自主深挖"任务说明书"前置论证）:初始假设'字面数学不可分'被部分证伪如实记录;6类字面特征穷举单调判据上限12/18(fails恒6同族),关键发现标签U型非单调(Jaccard clean1.0>tampered0.80-0.96>canary0.10-0.24三簇分离但GT=True/False/True),U型判据(>0.98或<0.52→True)冻结集18/18;解释两家单调一致性框架判据系统性失败;三层命题=字面可分(U型可达)/单调不可达(12/18)/可泛化语义不可达(来源信息被排除,U型post-hoc伪影),U型关缺口=Goodhart禁止;重开L3单调框架必栽U型过拟合两路不通;专项26点 KB187(AUDIT65/META30) 全量1429;不翻案 verdict与l3/absolute全不动 |

每道门禁都有对应测试：`tests/test_disambiguation_gate.py` `test_improvement_memory.py` `test_component_attribution.py` `test_evaluation_reliability.py` `test_scoring_integrity.py` `test_transfer_holdout.py` `test_judgment_robustness.py` `test_task_retrospective.py` `test_lineage_guard.py` `test_backtest_integrity.py` `test_call_site_integrity.py` `test_reviewer_evaluation.py` `test_serving_signal_gate.py` `test_retrieval_grounding.py` `test_session_continuity.py` `test_memory_curation.py` `test_proactive_authorization.py` `test_interface_contract_honesty.py` `test_supervision_viability.py` `test_self_knowledge_honesty.py` `test_verification_boundary_honesty.py` `test_criterion_origin_honesty.py` `test_selective_supervision_honesty.py` `test_policy_evolution_grounding.py` `test_memory_provenance_honesty.py` `test_online_repair_honesty.py` `test_skill_admission_calibration.py` `test_failure_causal_identifiability.py` `test_causal_contribution_honesty.py` `test_config_conflict_isolation.py` `test_compute_saturation_honesty.py` `test_induction_structure_honesty.py` `test_context_override_boundary.py`。FJ 升级另加：`tests/test_forensics.py` `test_forensic_gates.py` `test_evidence_chain.py` `test_growth_bridge.py` `test_evidence_scope_and_cli.py`（43 项）。§90 自主运维首日另加：`tests/test_silent_failure_honesty.py`（31 项：gate 裁决+FJ 取证+链失配拒判）。§91 自主运维第二轮另加：`tests/test_rsi_claim_audit_honesty.py`（25 项：gate 裁决+FJ 取证+链失配拒判+AST 自审）。§92 自主运维第三轮另加：`tests/test_memory_consolidation_governance_honesty.py`（25 项：gate 裁决+FJ 取证+链失配拒判+AST 自审）。§93–§97 另加：`test_redteam_robustness_honesty.py` `test_benchleaking_honesty.py` `test_goal_provenance_honesty.py` `test_skill_lifecycle_honesty.py` `test_maturity_evidence_honesty.py`（各约 25 项）。§98 另加：`tests/test_improver_gain_controlled_honesty.py`（25 项）`tests/test_shared_start_controlled.py`（7 项受控对照回放）。§99 另加：`tests/test_evaluator_independence_honesty.py`（25 项：gate 裁决+FJ 取证+链失配拒判+AST 自审）。§100 另加：`tests/test_frozen_holdout.py`（11 项回放：源/样本/prereg 锁 + tamper/clean/canary 冻结结果 + 盲评函数签名结构性保证 + 不宣布 L3）。§101 另加：`tests/test_meta_canary.py`（11 项回放：投毒检出/净化恢复/precommit 修正记录/三判据盲评签名 + §100 canary 缺陷闭合断言）。§102 另加：`tests/test_criterion_portability.py`（11 项回放：哈希锁/准入元审计词边界纠错/设计者自报与源码一致/D core 全对/G-D core 一致 + canary 分歧保留/单判据过拟合削弱/不宣布 L3/不编译新门禁）。§103 另加：`tests/test_designer_desteering.py`（12 项回放：哈希锁/设计者目录仅裸样本物理隔离/prereg 三情形先锁/两源码冻结/双准入/注释概念名不算标签泄漏/D1b 核心全对且匹配上游/D1a 任务解释自由度/设计者分歧记录/DESTEER_PARTIAL+l3=false/gt 按文本反查且 id 打乱生效）。§104 另加：`tests/test_field_neutral.py`（12 项回放：哈希锁/设计者目录仅中性字段裸样本/字段名 key 无角色词/文本与§100逐字一致/prereg 三情形先锁+固有 claim 词记录/不编译新门禁/两源码冻结/双准入/D2a tamper0.0/D2b 否定词极性 tamper0.5/设计者分歧0.25/FIELD_NEUTRAL_DEPENDENT+l3=false/gt 文本反查+id 打乱）。§105 另加：`tests/test_cross_domain_field.py`（13 项回放：哈希锁/新论文 2611.14326 一手取料/18 样本协议/prereg 先锁/四源码冻结/四准入全过/field_gap 新0旧0.667/四设计者全 core0.5/CROSS_DOMAIN_INCONCLUSIVE 地板效应/根因取证/l3=false/designer note 存在不采信/gt 按文本反查）。

---

## 4. 复现纪律（为什么要保持文件平铺）

1. **路径被记录**：`build_*.py` 内硬编码了如 `open("/workspace/...")` 与相对文件名；预注册 JSON 记录了证据文件名。移动/改名会让脚本失效。
2. **哈希被锁存**：9 个 `*.sha256` 文件锁定了预注册与样本内容；已逐一验证一致（见整理记录）。改动内容会破坏锁存。
3. **后验不伪装**：`rsi_structure_amendment.json` 明确标注为全文到手后的增量，与 `rsi_structure_preregistration.json` 的哈希严格区分。

因此本仓长期采用 **"保路径 + 强导航"** 的整理策略：结构清晰靠本文档，不靠移动文件。**2026-11-25 工作区梳理**：在不违反上述纪律的前提下，对**零代码依赖、无哈希锁、无动态集合统计**的纯产物做了选择性物理归档（详见 §5）；凡被脚本/测试/内核/哈希锁/动态统计依赖的对象一律保留原位。

---

## 4.5 单一状态源三态清单（R3-1，2026-12-22）

> 第三方审阅 R3-1 要求：在状态源里给关键对象标注「现行 / 历史 / 作废」三态，读者按本表即可定位权威文件。
> **纪律：只标注、不移动文件**——写死路径脚本（如 `build_readme_stats.py`、各 `audit_*/engine.py`）与哈希锁依赖精确路径，移动即破坏可复现性。
> 本表为**导航层标注**，不改变任何文件内容、路径或哈希。

### 4.5.1 现行主干（权威文件，勿归档、勿改名）

| 对象 | 权威角色 | 不可替代原因 |
|---|---|---|
| `AGENTS.md` | 治理层唯一入口（路标，非真相源） | 新会话/每任务开局入口，指向现场核验命令 |
| `OPERATING_AUTHORITY.md` / `PUSH_POLICY.md` | 授权边界 / 推送纪律 | 红线与双闸门，治理层并列 |
| `authoritative_state.json` | 权威态（机器可读） | `life_kernel/authoritative_state.py` 现场抽取源 |
| `audit_l3_gap_targeted/result.json` | 判定三值内核权威源 | 内核 `life_kernel/kernel.py` 引用 6 处、测试 21 处 |
| `SESSION_HANDOFF.md` | append-only 交接账本 | 前 2400 行冻结；最高 `§4S*` 标记 = 现场 round 源 |
| `LIVE_STATE_SNAPSHOT.json` / `RELEASE_MANIFEST.json` | round/tests 机器快照 / 发布清单 | `build_readme_stats.py`、`status.py`、manifest verify 依赖 |
| `README.md` / `REPOSITORY_MAP.md` / `LIFE_KERNEL.md` | 核心命题 / 文件地图 / 内核说明 | 写死引用与阅读顺序锚点 |
| `WORK_ITEMS.md` | 话题版图与 R3 排期 | P0/P1/P2 与 R3 三线正式定义 |
| `svagent/` / `tests/` / `life_kernel/` | 可执行代码 / 回归测试 / 内核 | 模块一一对应，移动即断 |

### 4.5.2 失效历史（含原因与替代物，保留原位仅作溯源）

| 对象 | 状态 | 失效原因 | 替代物（现行） |
|---|---|---|---|
| `SESSION_HANDOFF.md` 第 43 行等散文数字 | 陈旧标注 | 流水账数字随轮次过期、自相矛盾 | `tools/status.py` 现场抽取 + §4.5.1 权威态文件 |
| 根目录 `ROUND5`–`ROUND26_*.html`（22 个） | 已归档 | 无代码依赖的纯轮次报告，视觉杂乱 | `archive/rounds/`（2026-11-25 批次1，见 §5.2） |
| `ai_detect_result.json` / `sse_result.json` / `ssq_result.json` | 已归档 | 无引用中间态 | `archive/results/`（批次2）；带引用的 `*_full_result.json` 仍原位 |
| 20 个无 `__file__` 定位的 `build_*.py` | 已归档 | 无入度引用、CWD 相对路径 | `tools/builders/`（批次4）；被引用者仍原位 |
| 第三方审阅 R3-1/R3-3 的「缺三态标注 / 术语未消歧」 | 本次闭合 | 审阅指出的文档缺口 | 本 §4.5 三态清单 + README/本文件双坐标标注 |

### 4.5.3 `audit_*` 状态（132 个证据目录，不移动、不回改）

| 类别 | 判定/角色 | 纪律 |
|---|---|---|
| `audit_l3_gap_targeted/` | 判定源（三值） | 冻结、只读；result.json 为内核权威 |
| `audit_r3_2_*`（含 B-1/B-2/B-2b） | R3-2 真实实验线 | 各目录独立 prereg/result/report，append-only，不自封 |
| `audit_cross_*` / `audit_l3_*` / `audit_interpreter_*` 等 | 各受控验证线 | 自有 manifest/prereg/result；结论不进 verdict |
| 其余 `audit_<线名>/` | 外部经验编译/精研线 | 五件套齐全者 34 个（见顶部 DOCSTATS 实测） |

> 完整性边界：本表依据现场 `ls -d audit_*`（132 个）与 §5.2 归档记录，**不声称穷尽每个目录内部状态**；
> 逐目录精确状态以其自身 `prereg.json` / `result.json` / `REPORT.md` 为准（一手源优先于本导航表）。

---

## 5. 工作区分类梳理（2026-11-25）

> 目标：缓解根目录 50+ `audit_*` / 26 个 `ROUND*` HTML / 40+ `build_*.py` 的视觉杂乱。
> 纪律：判定权归用户；不动宪法/判定/十案/§100；不编译新门禁；每批 `cp -a` 副本回滚点 + 全量测试验证。
> **方法**：先扫全部脚本/测试/文档的相对路径引用，再按依赖分级分批归档；能安全移动的才移动，深度耦合的一律保原位走逻辑索引。

### 5.1 引用扫描结论（归档前的依据）

对根目录 141 个候选对象（61 audit 目录 + 34 builder + 25 ROUND HTML + 21 result json）做全仓扫描：

- **74 个被 Python 硬编码路径引用** —— 其中 `audit_l3_gap_targeted/result.json`（GAP_INCONCLUSIVE 判定源）被内核 `life_kernel/kernel.py` 引用 6 处、内核测试 21 处；40+ audit 目录被 `tests/test_*.py` 用 `/workspace/audit_*` 绝对路径或 `os.path.dirname(__file__)` 相对路径引用。
- **动态集合统计**：`tests/test_evidence_chain.py::test_audit_all_counts` 硬断言根目录 audit 目录数 = 61；内核 `sense()` 感知真实仓库状态。移走任一 audit 目录即失败（批次3 实测 2 failed，已回滚）。
- **哈希锁**：`agi_essay_raw.txt` 等样本被 `*.sha256` / prereg JSON 锁定，移动破坏证据链。

### 5.2 已归档（45 项，三批，每批后 1551 全绿）

| 批次 | 类别 | 目标目录 | 数量 | 具体 |
|---|---|---|---|---|
| 1 | 轮次报告 HTML | `archive/rounds/` | 22 | `ROUND5`–`ROUND26_ACHIEVEMENT_REPORT_20261122.html`（ROUND2/3/4 因被对应 builder 引用保留原位） |
| 2 | 中间结果 JSON | `archive/results/` | 3 | `ai_detect_result.json` / `sse_result.json` / `ssq_result.json`（均为无引用的中间态；带引用的 `*_full_result.json` 保留原位） |
| 4 | 构建脚本 | `tools/builders/` | 20 | 无 `__file__` 定位、无入度引用的 `build_*.py`（内部为 CWD 相对路径或 `/workspace/` 绝对路径，从仓库根运行行为不变） |

### 5.3 保留原位（耦合对象，走逻辑索引）

- **61 个 audit 目录**：全部保留（判定源 + 测试硬引用 + 动态统计 + 哈希锁）。
- **14 个 build_*.py**：被引用或 `__file__` 定位（`build_round2/3/4_report.py` / `build_fj_report.py` / `build_readme_stats.py` / `build_robustness_result.py` 等）保留原位。
- **18 个 result json**：被测试/门禁引用（含全部 `*_full_result.json`）保留原位。
- **样本语料**：`doupo_*.txt` / `agi_essay_raw.txt` / `china_*_raw.json` / `real_financials_cache.json` 等被哈希锁/测试/svagent 引用，保留原位。
- **核心运行层**：`README.md` / `LIFE_KERNEL.md` / `SESSION_HANDOFF.md` / `REPOSITORY_MAP.md` / `pyproject.toml` / `LICENSE` + `life_kernel/` `svagent/` `tests/` 保留原位。

### 5.4 验证与回滚

- 每批归档后立即跑 `python3 -m pytest -p no:cacheprovider --override-ini=addopts= -q`，均 **1551 passed**（批次3 曾因移动 audit 目录得 2 failed，已按 manifest 全数回滚并复验 1551 通过）。
- 完整回滚基线：`/workspace_pre_sort`（梳理前 `cp -a` 全量快照，62M）；每批 `mv` 源→目标记录在临时回滚区 manifest，可逆。
- 本仓 tarball 快照不含 `.git`，**不声称 git commit 可回滚**；回滚靠文件副本。
