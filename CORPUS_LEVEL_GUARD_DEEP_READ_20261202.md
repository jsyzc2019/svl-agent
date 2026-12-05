# Corpus 级守卫机制 · 深度精读与承接层编译

> 一手来源：arXiv:2609.24130 *Self-Healing Harness for Runtime Oversight of Agent Self-Modification*。HTML 全文 491,817 字节 / 91,440 字符 / 5,624 行，逐节精读 RQ4（行 1492–1560）。
> 纪律：借鉴**机制**——单条准入 ≠ 集合监督，两个失败尺度不同——不映射论文数字、不为论文指标背书。

---

## 1. 一个反直觉的实证发现

论文 RQ4 问："累积自适应会不会制造新风险？"答案来自一个具体配置：AppWorld + gpt-luna，随着规则集从 13 条长到 70 条，优势从 Q1 的 +0.017 单调滑到 Q4 的 −0.016（p=0.022），输入 token 涨到基线的 2.52 倍。

关键句是：**"Every rule passed the gate individually, so the harm is a property of the corpus rather than of any member."** 每条规则都单独过了门，伤害却是集合的属性，不是任何单个成员的属性。论文给出两种可能机制——上下文稀释（语料膨胀争夺注意力）与规则干扰（各自有效的规则给出冲突指导），并诚实声明"数据无法区分二者"。

这与本仓上午刚编译的 FGSE（判**单条**假设能否写入）正好互补：FGSE 守的是"这一条能不能进"，RQ4 守的是"进了一堆之后整体还行不行"。

## 2. 三个实现级机制（非概念映射）

| 机制 | 论文原文锚点 | 编译后的判据 |
|---|---|---|
| **M1 尺度分离** | "Candidate admission and corpus-level oversight … address different failure scales, the first at the level of individual updates and the second at the level of their accumulated interactions." | `check_candidate_vs_corpus`：单条门与集合监督分离；用"单条全过"论证"集合可靠" → `CORPUS_CONFLATED`；只判单条 → `CANDIDATE_ONLY` |
| **M2 集合整体复审** | "a corpus-level guard re-tests the accumulated active set, since interactions among individually accepted updates can produce regressions no candidate-level test can see" | `check_corpus_rereview`：集合增长 + 单条全过却看不见聚合漂移仍称健康 → `AGGREGATE_DRIFT_BLIND`；无整体重测 → `NO_CORPUS_RETEST` |
| **M3 guard 盲区诚实** | "Coverage: replays only captured breach cases … Granularity: detects per-case drops ≥ δ … Mechanism: replay may not reproduce live retrieval dilution" | `check_guard_blindspots`：三盲区（coverage/granularity/mechanism）须显式披露且不当兜底 → `BLINDSPOT_OK`；藏盲区 → `GUARD_BLINDSPOT_HIDDEN` |

M3 尤其值得借鉴：论文没有把 guard 吹成万能，而是逐条列出它**够不到**的三类情形。这种"把保证边界写进机制"的做法，与本仓"绿灯只证明一件事""验证边界诚实性"纪律同源。

## 3. 严格去重：为什么是真空白

| 相近模块 | 它实际判什么 | 为何不覆盖 |
|---|---|---|
| `falsification_gated_memory` | 单假设写入门（四元组/证伪探针/提交门） | 只判单条，不判集合交互（上午 §4S264 刚建） |
| `context_override_boundary` | ICL 权重内/上下文划分与可引导性边界 | 判上下文覆盖披露，非规则集整体复审 |
| `skill_lifecycle_honesty` | trial→retired 生命周期披露 | "accumulate"只在背景描述，非集合退化判据 |
| `memory_curation` / `skill_admission_calibration` | 内容整理 / 序贯检验准入 | 均无"单条全过但集合退化"语义 |
| `generational_evidence_audit` | 跨代证据失效 | 判证据链，非累积集合监督 |

因此只新建 `svagent/corpus_level_guard.py`（前缀 `clg_`），三机制各一判据，其余不碰。

## 4. 实现期 self-bite（如实记录）

M1 初版把 `candidate=no, corpus=yes`（集合层独立存在）误判为 `CANDIDATE_ONLY`，导致正向对照报警（`CLG_POSITIVE_FALSE_ALARM` / live RED）。这是实现期语义边界没定义清楚，修正为"至少一个尺度存在且未混淆即 `SEPARATION_OK`"——负向探针仍全检出，非放宽判据。

## 5. 验收

| 项 | 结果 |
|---|---|
| 专项测试 | 23 passed（+ FGSE 32 = 55） |
| 四件套 | `CLG_VALUE_CONFIRMED` / `NEGATIVE_DETECTED` / `POSITIVE_OK` / `GREEN` 4/4 |
| pre digest | `d4bee7cd…` 实现前锁定，回填前后全等 |
| 守恒同步 | total 98→99 / noc 4→5 / 盲区 96→97（×3），29 个测试文件机械同步、历史注释保留 |
| 冻结八件 / token | 11 passed / 0 命中 |
| prereg integrity | 71/71 OK，drift 0 |

NOC 4→5 已如实标注：新模块 `clg_flag` 未被契约表登记，首轮既定模式，非失败。连锁同步：AEI 预注册 post 锁 test SHA `39218bb6→437e5bff`、FGSE 预注册 post 的 test/init SHA 同步，pre digest 均未动。

## 6. 诚实边界

- 机制借鉴 ≠ 独立验证；只证三判据语义自洽与可证伪，不证集合级监督真能防退化。
- 论文自述 agent 非对抗、只在工具面内，且 guard 有三盲区——这些边界已编译为披露判据，不把有限保证当全面保证。
- 只让"尺度混淆/聚合漂移盲/盲区藏匿"可见且可拦，不替用户裁定修哪个。
- 判定三值 `GAP_INCONCLUSIVE/consumed=False/is_gate_verdict=False`、Ambient=0、不自封 L5 全程未动；三条红线＋三禁区守住。本轮**零出域**（GitHub 推送已在上一轮 §4S265 完成），删仓否决权完好。
