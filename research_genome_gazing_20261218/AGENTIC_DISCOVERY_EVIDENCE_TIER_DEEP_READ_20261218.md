# Claude Conjectures / Genome Gazing 深读：agentic 科学发现的证据分级纪律

> 用户指定"仔细挖掘研究，看看有没有本仓可借鉴的"。一手来源：Anthropic Claude Conjectures 站点（curl 直连 403，正文经 WebFetch 渲染落盘）。**借鉴对象是证据分级纪律，不是生物学事实本身**。工程数字按 KB-RSI07 折价，只借结构不背书数值、不声称复现。

## 一手取证
| 源 | 说明 | SHA |
|---|---|---|
| CATALOG_HOME.txt | 站点首页：项目定义 | `0056256d06e8b267` |
| CONJECTURE_31_EVIDENCE.txt | 代表性 conjecture #31 完整证据链 | `1782928ed61ff89e` |
| prereg.json | 编译前锁，10:34:36 CST | `b358fe7b84d049e5` |

站点自述（一手）：用 Claude 在公共科学数据里搜索 noteworthy patterns，产出 "tens of thousands of candidate discoveries"，最有希望者称 **conjectures**——"statements that are supported by strong evidence, but that **haven't been confirmed experimentally**"。并设 $100M 资助邀请实验检验。技术论文署名 Yoon et al. 2026《Scaling agentic discovery reveals anomalous biological phenomena》。

## 核心可借鉴机制（四维）

### D1 conjecture ≠ confirmed（候选发现分层）
每条断言单列一层 conjecture，明确"强证据支持但未实验确证"，不等于确认发现。验证状态分三档：**Experimentally supported**（#31，Anthropic 2026-10~11 细胞实验验证）/ **Being tested** / 无标签（纯计算推测）。这与本仓"候选探针代码化 ≠ 落盘采用/不进 verdict"、三值 `GAP_INCONCLUSIVE` 的克制高度共鸣，但本仓没有把"外部 agent 输出的候选发现"按验证状态分层编译成判据。

### D2 逐步 prereg / exploratory 标注（最关键的真空）
同一条证据里**每个具体分析步骤分别标注**，而非整篇二选一。#31 原文：
> "The test of related genomes and the 43-genome count ... were **specified in advance** ... The analyses of guide complementarity and core length were **exploratory**, as were scans of 140 guide arrangements and 180 spacings."

#4（GAA 23rd amino acid）同样：阈值与谱计数对照 "specified in advance"，首次识别残基的搜索与 pooled-mass 分析标 "exploratory"。纪律要点：**探索性分析得出的结论不得当预注册确认来引用**——这正是本仓 prereg 先锁、anchors miss 改措辞不放水纪律的外部印证。本仓 prereg 是单份编译前锁，未见"逐步标注 prereg/exploratory + 阻止探索结论冒充预注册"的同构探针。

### D3 chance baseline + 阴性对照
异常必须相对随机基线成立：92% vs 37% by chance；13 observed vs 359 expected；related genomes 35% of expected。**反转序列作阴性对照**（reversed sites 523 vs 526 expected，与 chance 一致）。这跟本仓 RSIC 的 null control、EAWG 的 always-empty baseline、SDVI 的双侧对照同族，但对象是"基因组模式异常"，属主题近亲非同构。

### D4 竞争性解释坦白 + 版本化
显式声明能解释同一现象的替代机制：#31 "Site depletion need not reflect cleavage, because **binding alone could explain it**"；#4 "A glutamate adduct could mimic the heavier residue"、"mass alone cannot establish homocysteate, because isomers ... also fit"。每条 conjecture 带版本号（"Dec 17, 2026 (version 1)"）与 Disclosure（相关专利申请已提交）。这跟本仓"负面断言覆盖律/自洽≠有效/append-only 账本"共鸣，但未见把"竞争解释坦白 + 版本化"编译成判据的探针。

## BIA 去重结论
全仓约 456 探针 Grep：`specified in advance`/`null model`/`competing explanation`/`candidate discovery` 全仓 0；`预注册` 56 文件（本仓强项，但无逐步 scope 标注）。Explore 逐行核验 6 个"声明诚实"近亲（RSIC/RRAD/EAWG/SDVI/CSAG + 预注册族）——均判不同对象。结论 **partial → genuine gap**：M1/M3 有主题近亲但不同构；M2（逐步 prereg/exploratory 标注 + 探索不得冒充预注册）、M4（竞争解释坦白 + 版本化）为真空。编译 ADET。

## 借鉴边界
- 只判"agentic 输出证据的分层/标注/对照/坦白纪律"的结构诚实，不判断任何生物学发现真伪、不背书站点数字。
- 候选探针代码化 ≠ 落盘采用、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5。终裁权在用户。

---

## 补档（2026-12-18 10:4x）：后 4 章方法论细节补全

> 用户"继续深挖剩下 4 章，把方法论细节补全"。站点共 8 章，首轮深读基于前 4 章代表断言（#31/#4）。本轮逐章抓取 Chapter V–VIII 目录（每章 20 条）+ 4 个代表性详情页，落盘两个新一手源。curl 仍 403，正文经渲染通道读取。

### 新增一手源（SHA 落盘）
| 源 | 说明 | SHA |
|---|---|---|
| CHAPTERS_V_VIII_CATALOG.txt | 后 4 章目录，每章 20 条 + 验证状态标签 | `9713b10458e231477` |
| METHODOLOGY_DETAILS_V_VIII.txt | #34/#32/#12/#152 详情 Method/Limitations/对照/版本逐字 | `de6f9543f00f2a7e3` |

旧两源 SHA 复核未变（CATALOG_HOME `0056256d`、CONJECTURE_31 `1782928e`）。

### D1 conjecture≠confirmed —— 后 4 章的标签分布实证
后 4 章 80 条断言的验证状态三档在目录层即可读：
- **Experimentally supported**：#34（动物 intein 可在无细胞系统剪接，Anthropic 2026-10~11）、#32（纯化 Ebg 切割 Gal-Hyl，2026-12）。
- **Being tested**：#50/#296/#104（V）、#39/#298（VI）、#161/#293/#294/#295（VII）、#22/#35（VIII）。
- **无标签**（绝大多数为纯计算推测）：如 #12/#152。
这印证 D1 不是孤例而是全站统一纪律：候选发现按验证状态分层，纯计算推测绝不冒充已确证。Zero 标签 ≠ 低质量断言，而是"尚未实验检验"的诚实标注。

### D2 逐步 prereg/exploratory —— 后 4 章出现的关键细化（本轮最有价值的补全）
后 4 章把"逐步标注"推进到更细的四种确定性层级，前 4 章摘要未见：
1. **预注册 + 盲法**：#34 "The ratio ... was calculated **blind** ... The ratio test and the tests of sharing were **specified in advance**, whereas the expected number of invasions was an **exploratory estimate**."
2. **阈值在已知结果后锁定仍如实披露**：#34 "The threshold for this test was specified in advance, **when intact copies were already known to retain the residues**."；#152 "specified in advance, **after an earlier examination of the data that included most of the 78 sites**."
3. **部分分析明确非盲**：#152 "the test of convergent gene pairs **was not blind**"；#12 "Disrupted frames were identified **without full blinding** to repeat order."
4. **post hoc 重分析单列**：#34 "the fragment counts come from a **separate reanalysis, specified after the first results were known**"；#12 "the count of 19 lineages and the inspection of recombinase genes were **exploratory** ... Inversion counts ... **did not include** two amplified macaque samples ..."（明确列出被排除项）。
> 纪律要点升级：不是"预注册 vs 探索"二值，而是 blind / specified-in-advance / not-blind / post-hoc-reanalysis 四档逐步标注，且**明知局限仍主动披露**（threshold 在结果已知后锁、检测非盲、排除特定样本）。这比 ADET 现有 `prereg_scope` 四枚举更细，但属同族细化，不构成新真空维度。

### D3 chance baseline + 阴性对照 —— 后 4 章的对照形态扩展
- **置换/移位对照**：#12 "changed less often ... than in any of **2,000 permutations**"；"using block-shuffled windows ... **mock reversed sequences** ... as controls"；#152 "maps **shifted by 1 Mb** as a control"、shuffle 20 次 within 1-Mb intervals。
- **模拟固定顺序阴性对照**：#12 "not in any of **220 controls simulated with a fixed order**"。
- **独立程序交叉核验**：#12 "counts were **checked with independent programs**"；#152 "**without rephasing**"（不重新定相，直接用已发布 calls）。
- **留出集（held-out）验证**：#152 "tested on variants that had been **held out for this purpose**"（East/South Asian ancestry），并排除 gnomAD 已列位点 "to avoid **circularity**"。
- **常规 baseline 仍在**：#32 control genomes 5.9% vs 0.9%；#34 "100–200 expected by chance"；#152 duplications 17-fold vs point mutations 1.12-fold（对照）。
> 这些与 RSIC/EAWG/SDVI 的 null control 同族但对象不同（基因组模式异常），仍归 D3 主题近亲非同构。新增形态（held-out、permutation、circularity 规避）与 AUDIT frozen_holdout / rsi_overfit 系列同族。

### D4 竞争解释坦白 + 版本化 —— 后 4 章的"未重复"坦白
- **显式竞争解释**：#34 "**Ordinary recombination could explain the pattern** ..."；#32 "**Neighboring genes and predicted structures do not demonstrate function** ..."；#12 "**another enzyme could have shuffled the repeats**"。
- **未重复/跨队列失败坦白**（本轮新增）：#152 "The bias is **unreplicated** and rests on about 45 duplications whose tracing was not verified"；Korean 队列 "remains **unconfirmed** because it rests entirely on a few medium-confidence calls"；长读组装 "enriched ... only **4.5-fold, rather than 17-fold**"（自身稳健性下修）。
- **版本化**：4 个详情页均 "Versions: 1. Dec 17, 2026 (version 1)"；#34/#32 均 "A patent application related to this conjecture has been filed."（Disclosure）。
> "坦白未重复/跨队列失败/自身下修"是竞争解释坦白的加强形态，与 append-only 账本、负面断言覆盖律共鸣，仍属 D4 同族。

### 本轮 BIA 复核（负面断言覆盖律）
工具：Grep 全仓 `.py`/`.md`/`.txt` 两组正则（held-out/circularity/unreplicated/独立程序；block-shuffled/permutation/shifted-as-control/not-blind/post-hoc），工具覆盖目标类=是。结果：关键词命中大量既有目录（frozen_holdout / evaluator_independence / rsi_overfit / rlrollouts 等），均为**别的主题**的审计文档，非"agentic 输出证据分层/逐步 prereg"同构探针。

**结论**：后 4 章是 D1–D4 的更多实证样本与纪律细化（新增 blind/not-blind 四档、held-out、permutation、circularity 规避、未重复坦白等形态），**未产生 ADET 四维之外的新真空维度**。故本轮只补全一手源与深读细节，**不新编译探针、不改 ADET 枚举、不碰冻结面三值六字段**。ADET 候选探针维持首轮 `compile_candidate_probe_only` 裁定，终裁权在用户。
