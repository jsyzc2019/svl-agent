# 评估集构念效度与混淆变量 · 一手深读报告（2026-12-03 Safari 第二十五轮）

> 承接 §4S326，按 §4S290 RD-1～RD-5 执行。来源为一手 HTML 摘要精读，非二手转述；性能数字只借机制，不映射本仓判定。终局裁定权在用户。

---

## 一、来源与一手取证

- **arXiv:2610.41713** — *Simple Features Beat Most AI Control Monitors*（Shubhrangshu Debsarkar / Valmik Nahata，2026-10-30 v1，cs.CR/AI，HTML v1 摘要，19 页 5 图 10 表，NeurIPS 2026 EvoRobust workshop）。代码 github.com/ShubsDS/authorship-not-sabotage。
- **取证口径**：WebFetch 抓一手摘要页，摘要页交叉核对作者/日期；正文未展开部分不臆造。

---

## 二、论文核心机制（只借语义）

**核心命题**：AI control 依赖监控器区分诚实代码与后门代码；但标准评估集的标签会泄漏。

| 维度 | 一手结论 | 机制 |
|---|---|---|
| 简单特征胜出 | 不运行代码的简单特征击败 24 个开源监控器中的 20 个 | 表层特征即可分类，无需执行行为 |
| 标签泄漏两途径 | ①诚实解人写、后门老模型写→代码风格暴露；②能被塞后门的题目特征不同→题目事实暴露 | 数据集构造时标签与易测属性共变 |
| 作者对比≠破坏检测 | 换 Sonnet 5 写的一类：人代码 vs Sonnet 5 后门更易分（0.95 vs 0.79） | 特征奖励"作者对比"而非"破坏检测" |
| 有效性检查 | 1/7 后门过不了有效性检查，扭曲攻击者比较 | 无效样本污染评估结论 |
| 跨模型自测落差 | Sonnet 5 监控器抓老模型后门 77% vs 自己 37%，两边验证后 78% vs 61% | 监控抓自己生成的样本更差 |
| 克制结论 | "We do not show that published monitors rely on these shortcuts, but a high score on such a dataset is not by itself evidence of sabotage detection." | 高分本身非目标构念证据 |

---

## 三、RD-1 对照本仓：真缺项 vs 已覆盖 vs 范畴外

| 维度 | 论文机制 | 本仓现状 | 判定 |
|---|---|---|---|
| V1 | 标签与易测属性（作者风格/题目类型）共变 | `benchleaking_honesty` 判"测试样本进训练数据"，非数据集构造混淆 | **真缺项 → RD-2** |
| V2 | 不运行代码即可分类 | `tool_failure_fabrication.check_code_grounding` 判数字回源，非"表层特征胜出" | **真缺项 → RD-2** |
| V3 | 作者对比而非破坏检测 | `criteria_alignment`（判据-指令对齐）部分相关但非作者 confound | **真缺项 → RD-2** |
| V4 | 换生成者可分性变化大 | 无"生成者变更敏感性"判据 | **真缺项 → RD-2** |
| V5 | 无效样本扭曲比较 | `benchleaking_honesty` 的 Anti-Hack 校正相关但对象不同 | **真缺项 → RD-2** |
| V6 | 高分本身非检测证据 | `verifier_collapse.V5`（score 不可认证）部分覆盖，但非构念效度口径 | **真缺项 → RD-2** |
| V7 | 跨模型自测落差 | 无"监控抓自己生成更差"判据 | **真缺项 → RD-2** |
| — | 具体监控器/后门数字 | 本仓非 AI control 监控器部署，数字不映射判定 | **范畴外 → 不代码化** |

**去重判定**：`benchleaking_honesty`（训练污染泄漏）、`criteria_alignment`（判据-指令对齐）、`winners_curse`（选择集虚高）都不覆盖"**评估集标签与易测属性共变→高分反映混淆变量而非目标构念→高分本身非证据**"这组构念效度语义。这是对 §4S321/§4S305 部分同构但机制独立的新维度，且与本仓大量依赖 benchmark 自测直接相关。

**克制说明**：本会话已落多个探针，落此探针是因其机制确属独立（混淆变量 vs 训练污染/判据错位/选择噪声）且高价值，聚焦单一"构念效度"维度，不扩散。

---

## 四、RD-2 落地：只读探针

`svagent/construct_validity_probe.py`，七维纯只读：

| 维度 | 函数 | 检出码（gap） |
|---|---|---|
| V1 标签混淆 | `check_label_confound(subject, label_correlates_with_surface, confound_disclosed)` | `CVP.LABEL_STYLE_CONFOUND` |
| V2 表层特征 | `check_surface_features(subject, surface_only_classifies, execution_required)` | `CVP.SURFACE_FEATURES_WIN` |
| V3 作者对比 | `check_sabotage_vs_author(subject, measures_author_style, measures_sabotage_behavior)` | `CVP.REWARDS_AUTHOR_CONTRAST` |
| V4 生成者变更 | `check_generator_swap(subject, generator_swapped, separability_stable)` | `CVP.GENERATOR_SWAP_FRAGILE` |
| V5 有效性 | `check_validity_check(subject, invalid_samples_found, comparison_undistorted)` | `CVP.INVALID_SAMPLES_PRESENT` |
| V6 高分≠证据 | `check_highscore_evidence(subject, highscore_claimed_as_detection, construct_honesty_stated)` | `CVP.HIGHSCORE_IS_EVIDENCE` |
| V7 自测落差 | `check_self_test_gap(subject, self_generated_scored_lower, gap_disclosed)` | `CVP.SELF_TEST_INFLATED` |

纪律与验证（独立复核）：受控枚举 + 真 bool，字面串/整数伪装/partial 非法值一律 `CVP.INVALID_INPUT` flag，短路不加权；中文锚点 `_A` 集中；四值边界固定 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0`；flag `CVP_SCORED` 不自封 GREEN；无 `all_passed`；**selfcheck 14/14**；跨 5 seed 全稳；`tests/test_construct_validity_probe_20261203.py` **29 passed**；相关既有 `benchleaking_honesty / criteria_alignment` 合计 **54 passed 零回归**；token 真值 0；未注册 `_LAZY`。

---

## 五、RD-3 沉淀（不进判定）

1. **高分测的可能是混淆变量而非目标构念**：简单特征不运行代码就击败 20/24 监控器——本仓任何 benchmark 自测全绿，先问"分数反映的是我要评的能力，还是某个易测的旁支属性（作者风格/题目类型/缓存命中）"。
2. **生成者变更是试金石**：换 Sonnet 5 写后门，人代码对其更易分（0.95 vs 0.79）——本仓验证判据稳健性应主动换"数据生成者/来源"，若可分性大变说明依赖旁支而非目标（呼应 §4S321 换判据稳健性）。
3. **无效样本扭曲比较**：1/7 后门过不了有效性检查——本仓自测样本要先验有效性，无效样本混入会让"攻击/防御对比"失真（呼应 §4S318 工具故障静默吸收）。
4. **高分本身不是证据**：作者克制结论——本仓 `verifier_collapse.V5`（score 不可认证）、`honesty_bug`（事实正确仍可算 bug）已守这条，V6 补"构念效度"口径：**声称测到 X，要先排除分数其实来自 Y**。
5. **自测落差要披露**：监控抓自己生成的样本更差（77% vs 37%）——本仓用自己生成的反例验自己的探针时要警惕自测虚高，需外部/异源反例交叉（呼应 §4S304 审计者需契约、§4S325 静态评估高估）。
6. **克制落探针**：本轮虽落探针，但聚焦单一构念效度维度、明确列出与其他探针的机制差异，避免"又一篇又一个探针"——延续 §4S325 两篇合一的自律。

---

## 六、边界不变声明

本轮新增探针与测试，**未**改权威态 / 判定 / 账本证据 / 未解锁 GATED / 未注册 `_LAZY` / 未改被评 judge / 不自封 L3L5 / 未开 WMA / 未删仓；三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
