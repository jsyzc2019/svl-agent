# 论文编号对照表（回源核实版）

> 三轮深读逐一回 arXiv abs 页核对标题+作者+日期后的最终映射。
> **纪律：今后任何外部论文/审计引用，先查此表，再回源核对；标签≠事实。**
> 最后更新：2026-11-28（§4S20/21/22/23 现场核实；§4S28 补入 FrontierCS 与 CDT 两条，商静波对话文章一手回源）

| 论文 | 正确 arXiv 编号 | 常见错配（勿用） |
|---|---|---|
| 综述 The Last AI Built by Humans | `2609.11873` | ~~2610.11464~~（实为 Who Verifies） |
| Meta-Harness | `2603.28052` | — |
| Hyperagents (Jenny Zhang) | `2603.19461` | ~~2610.22466~~（HDA）、~~2610.11655~~（Harness Ceiling） |
| Harness Evolution Hits a Ceiling | `2610.11655` | — |
| Harness-Delta Attribution (HDA) | `2610.22466` | ~~2609.17817~~（Trusting Trust） |
| Winner's Curse | `2610.09239` | — |
| Who Verifies the Verifier | `2610.11464` | ~~2610.09239~~（Winner's Curse） |
| Reflections on Trusting Trust | `2609.17817` | ~~2611.10719~~（No Second Run） |
| Spotify 对话推荐 | `2609.30297` | — |
| No Second Run | `2611.10719` | — |
| Context Language Models | `2609.37725` | — |
| Mind2Act World | `2611.26444` | —（诊断基准，S1 一手 abs+HTML 回源 §4S144） |
| Singularity-Bench | `2611.16591` | ~~2609.11873~~（综述） |
| Exo (Krentsel) | `2611.00463` | ~~2611.16591~~（Singularity-Bench） |
| DGM 合集/survey | `2505.22954` | — |
| FrontierCS 基准（商静波，倒数第二作者） | `2512.15699` | — |
| Codified Decision Trees / CDT（商静波，末位通讯） | `2601.10080` | — |

## 回源检查项（引用流程强制步骤）

1. **回 abs 页**：`https://arxiv.org/abs/<编号>`，核对标题、第一作者、提交日期三要素。
2. **反查编号**：若标题对不上编号，以标题为准重新检索，不信二手标签。
3. **查此表**：已核实条目直接引用，避免重复劳动。
4. **标注来源层级**：一手（arXiv 正文/官方仓库）vs 二手（公众号/媒体转述）必须标明，后者需注明"待核"。

## 统计

- 三轮深读，用户提供的 5 条链接错配率 100%（5/5）。
- 公众号清单 13 条引用错 10 条。
- 曾自犯：初稿把正确的综述号 `2609.11873` 照文章脚注误改成 `2610.11464`（§4S20 已修正）。
- §4S28 商静波对话文章查证：新入表 2 条（FrontierCS `2512.15699`、CDT `2601.10080`），均为 arXiv abs 页一手核实；GIP（构想，未发表）与 27B（来源悬案，疑为商汤 RoboRSI-27B）不入表。另记一处数字偏差：文章口述覆盖率 40% vs 80%+，论文原文为 47%（GPT-5 Thinking）vs 87%（人类专家）。

> 本表为引用基础设施，不改任何判定态/权威哈希；判定权归用户。
