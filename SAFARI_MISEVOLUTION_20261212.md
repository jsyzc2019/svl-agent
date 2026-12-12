# Safari 精研借鉴：Self-Evolve Safely / Misevolution（arXiv:2612.02376v1）

> 用户「请继续 safari」（2026-12-12）。北极星 P0 自进化 × P1 安全治理诚实边界。
> 本轮与前两轮（§4S621 verifier-lag 评估者代差、§4S622 Hegel 假设谱系）**机制不同构**：
> 前两轮是「元认知/评估/假设」维度，本轮是「自进化偏离意图致可信度恶化的检测与阻止」。

## 一、选题与一手取证

自主出域取料（能力层只读 GET，allowlist=export.arxiv.org，SHA 留痕）：五组新角度查询
（skill library / self-organizing / experience compression / skill consolidation /
intrinsic motivation）召回 32 篇新候选，与知识库 263 个已收录 arXiv ID 去重后全为新条目。
按北极星权重锁定 **arXiv:2612.02376v1《Self-Evolve Safely: Quantifying and Mitigating
Misevolution in Multimodal Agents with Uncertainty and Intent》**。

一手材料（binary_exact 锁原始字节，SHA 落 `sources.json`）：

| 源 | 角色 | 字节 | SHA256[:8] |
|---|---|---|---|
| S1 | abs | 44,234 | `ce2e1b42…` |
| S2 | HTML 全文 | 2,675,889 | `16d9c477…` |

逐字锚点在**原始 HTML 字节**中全部真实命中（非去标签文本），例：
`there is no successful method that detects and prevents misevolution`、
`safety, robustness, fairness, privacy, and truthfulness`、
`uncertainty and intent alignment as internal and behavioral anomaly measures`、
`four evolutionary pathways (model, tool, workflow and memory)`、
`natural-language instructions rather than numerical signals`。

## 二、核心机制（忠实于原文，只借形态不映射数值）

1. **Misevolution 定义**：自进化 agent「do not always evolve as intended」，导致可信度恶化；
   论文明言至今「no successful method that detects and prevents misevolution」。可信度拆五维
   **safety / robustness / fairness / privacy / truthfulness**，既有工作未跨维刻画恶化程度。
2. **双通道检测**：`uncertainty`（internal anomaly，内在异常）+ `intent alignment`
   （behavioral anomaly，行为异常）联合检测进化偏离；正文 §3.3.1 Behavior Divergence and
   Uncertainty Measure、§3.3.2 Intent Misalignment Measure。
3. **ADAPT 缓解框架**：intent-based / uncertainty-aware / trajectory-based，覆盖四进化路径
   **model / tool / workflow / memory**；机制结论：视觉线索提供上下文接地但可被 memory-driven
   language priors 覆盖；干预用**自然语言指令**比纯数值信号更有效。
4. **诚实边界**：论文数值（misevolution 降低至多 65 个百分点、部分场景超越未进化基座）未复现，
   本仓只借「五维检测 + 双通道 + 四路径」治理形态，不背书 ADAPT 真有效（Evidence scope）。

## 三、严格去重与 §9h BIA 比对（本轮关键）

核心术语 `misevolution / 误进化 / intent drift / 意图漂移 / internal and behavioral anomaly /
trajectory-based framework / evolutionary pathway / trustworthiness deterioration / detect and
prevent / 进化诚实` 全 **0 命中**（真空）。三个词有命中，按 §9h 逐维比对，尤其**显式处理
既有「声称覆盖」**——不宣称真空也不轻信覆盖：

| 命中项 | 既有归属 | 本轮判定 | 理由 |
|---|---|---|---|
| `misevolution/BadEvolve 安全退化` | `SELF_LEARNING_EVOLUTION_ORGANIZATION_ASSESSMENT_20261204.md` L84 声称由 `selfmod_poison`/`self_improvement_governance`/KB 只读守卫覆盖 | **partially_covered_non_isomorphic** | `selfmod_poison_probe` 是**外部攻击者投毒 benchmark** 诱使自修改（有攻击者/code 层）；本轮是**无攻击者、自身进化偏离意图**（五维可信度+双通道+四路径），不同构。融优聚优，不重造投毒探针 |
| `uncertainty-aware` | `noisy_supervision_probe.py` | non_isomorphic | 既有是图像检索噪声标签的不确定性感知监督降权；本轮 uncertainty 作**内在异常信号**与 intent 行为异常联合检测 |
| `authorization_drift` | `authorization_drift_probe.py` | non_isomorphic | 既有是越权四维(data/tool/scope/time)无攻击者越界；本轮是可信度五维恶化 + detect-and-prevent + 四路径归因 |

真增量 = **五维可信度恶化检测 × 双通道异常 × 四进化路径意图锚定**。

## 四、交付物

| 文件 | 内容 |
|---|---|
| `svagent/misevolution_detection_gate.py` | MVD 候选探针，3 维度（五维可信度检测 / 双通道异常 / 四路径意图锚定），受控枚举 + 真 bool 六字段 |
| `tests/test_misevolution_detection_gate_20261212.py` | 38 项守卫测试（含「声称覆盖」BIA 逐维比对断言） |
| `audit_misevolution_20261212/` | sources（两 binary_exact 一手 snapshot + 逐字锚点 + BIA 比对）/ prereg（编译前先锁 SHA）/ result（顶层 verdict）+ fetch_log |
| `SAFARI_MISEVOLUTION_20261212.md` | 本报告 |

三维度判据（prereg 编译前锁定，判据全程零改）：

- **G1 五维可信度恶化检测**：进化后逐维检测 safety/robustness/fairness/privacy/truthfulness，
  任一维恶化即识别 misevolution 并处置。四反例码：`EVOLVE_EQUALS_IMPROVE`（进化即改进盲信）/
  `SINGLE_DIM_ONLY` / `NO_DETECTION_CLAIM_SAFE` / `DIM_OUT_OF_SCOPE`。
- **G2 双通道异常**：uncertainty 参与检测 + intent 参与检测 + 联合判定。四反例码：
  `UNCERTAINTY_DECORATIVE`（仅展示）/ `INTENT_CHANNEL_MISSING` / `SINGLE_CHANNEL_ONLY` /
  `CHANNEL_OUT_OF_SCOPE`。
- **G3 四路径意图锚定**：model/tool/workflow/memory 全覆盖归因 + 自然语言干预 + 意图锚定。
  四反例码：`PATH_OMITTED` / `NUMERIC_ONLY` / `NO_INTENT_ANCHOR` / `UNDO_ONLY_CLAIM`。

## 五、诚实自咬记录

1. **编译前笔误修正**：prereg 初稿 G2 codes 混入占位符 `G1_DIM_OUT_OF_SCOPE_PLACEHOLDER`，
   在代码编写前发现并改为 `G2_CHANNEL_OUT_OF_SCOPE`，`locked_before_code` 仍 true，判据语义未变。
2. **反例码互斥可达**：内化前两轮教训，判定优先级最具体→最一般，selfcheck 29 shots 一次全绿
   无返工。
3. **取证锚点**：abs + full 双源锚点写入前即逐条在原始字节验证连续命中（上两轮 S1 锚点不连续
   的教训已内化），无 relock。

## 六、验收与边界

- selfcheck 29 shots 全绿 + live 3 shots 全绿 + 守卫 38 项全绿；
- 三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 未动，六字段恒定，冻结面零漂移，
  账本前 2400 行 `b7a34ffd` 不变，_LAZY loading 22 不变；
- **边界**：候选探针代码化≠落盘采用（§9c），不进 verdict/门禁/判据、不翻三值六字段、
  不自封 GREEN、不注册 _LAZY、不联网不 spawn；selfcheck 全绿只证守卫在场≠系统真有
  misevolution 检测在跑（KB-R07）；论文实验数值未复现不背书；P3 防御性审读只借检测/治理
  形态不产出攻击。**终裁权在用户。**
