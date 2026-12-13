# Safari 借鉴报告：时序有效性与确定性 Supersession（MemStrata）

- 轮次：§4S642
- 日期：2026-12-13
- 授权：用户「你自行Safari」概括授权
- 一手来源：[arXiv:2606.26511](https://arxiv.org/abs/2606.26511) *Temporal Validity in Retrieval Memory: Eliminating Stale-Fact Errors for AI Agents over Evolving Knowledge*（Neeraj Yadav，2026-06-25，cs.CL/AI/ET/LG）
- 一手 HTML：`audit_temporal_validity_memory_20261213/downloads/memstrata_primary.html`，SHA256 `60c1f43d…`（587,846 B）；纯文本 `memstrata_text.txt`
- 锁定：sources `0dc0a731…`、prereg `e70af3d1…`，均先于代码锁定、全程零改；16 处逐字锚点在原文核验全命中

## 一、为什么选它（严格去重的结论）

用户概括授权后，我检索了时序有效性/过时知识方向，锁定 arXiv:2606.26511（MemStrata）。它与上一轮组织智能综述 §8.2 直接呼应——那篇明确点名 `bitemporal records`、`valid time vs transaction time`、`stale binding`，却没有代码化。

本仓已有时间相关探针，但按 BIA 去重融优律逐项核验，**不重造**：

| 相邻机制 | 本仓已有 | 为何不是同一件事 |
|---|---|---|
| 工作流回退 | `time_travel_rerun.py`（Dex 同一 Run ID 回退开新 attempt） | 是执行轨迹回退，非事实有效性 |
| 缓存失效 | `cache_invalidation_link.py`（事件矛盾使缓存失效） | 无双时态账本/supersession 判据 |
| 快照身份 | `memory_snapshot_integrity_probe.py` | 是身份哈希，非 valid/transaction time |
| 时序知识图谱 | Zep/Graphiti 仅在深读文档提及 | 非代码化探针 |

全仓扫描确认 `bitemporal` / `transaction time` / `supersession` / `as-of query` 判据零命中，锁定**真空缺 = 确定性 supersession + 双时态账本 + retain-then-supersede + marker-free 边界**。

## 二、论文核心机制

1. **结构性论证**：RAG 无时间模型，事实变更时新旧值嵌入相似度近同——区分「矛盾事实」与「重复事实」AUROC 仅 0.59（近随机），矛盾甚至比改写重复更像原值。所以相似度阈值/LLM 判据结构性不足。
2. **确定性写路径**：同 `(subject, relation)` key + 不同 object → 新断言 supersede 旧断言（`valid_to` 关闭、`superseded_by` 链接）；同 object → duplicate；无 prior key → novel。**No cosine, no LLM judge**。
3. **双时态账本**：`valid_from` / `valid_to` / `superseded_by`，事实 **retired not deleted**，保留 as-of 查询；active 视图只返回 currently-valid rows。
4. **retain-then-supersede**：非矛盾近重复保留为 distinct facts，只在矛盾轴 supersede；激进合并（lossy）在消融中把 static recall 打到 0.62/0.13。
5. **marker-free 不变量**：stale 与 current 版本除变更值外文本完全相同、无 old/new/current 标记，唯一 currency 信号是 ingestion order。

## 三、落地了什么：TVS 只读判据探针

新建 `svagent/temporal_validity_supersession_gate.py`（TVS），把上述纪律编译成五维可证伪判据：

| 维度 | 论文锚点（一手逐字） | 判据 |
|---|---|---|
| **D1 确定性 supersession** | "deterministic (subject, relation, object) supersession rule … no similarity threshold and no LLM call" | 同 key 不同 object→supersede / 同 object→duplicate / 无 key→novel；`SIMILARITY_JUDGE`/`LLM_JUDGE` → 红 |
| **D2 双时态 retired-not-deleted** | "facts are retired, not deleted … valid_from, valid_to, superseded_by … as-of-time queries" | 三字段齐备、旧值 retired、active 只返 valid、as-of 可用；删除/active 含 stale/缺字段 → 红 |
| **D3 retain-then-supersede** | "storing distinct non-contradictory facts … only on the axis that matters" | 非矛盾近重复保留、只 supersede 矛盾轴；`LOSSY_MERGE`/`SUPERSEDE_ALL` → 红 |
| **D4 marker-free 边界** | "textually identical except for the changed value … only signal of currency is ingestion order" | 不依赖文本标记、玩具数字不作能力证据；`TEXTUAL_MARKER`/`TOY_NUMBER_AS_CAPABILITY` → 红 |
| **D5 结构边界与不自证** | "structurally correct mechanism … is temporal and deterministic, not a learned grounding check" | 本仓探针 ≠ 真时序记忆；不进 verdict、不自封、`STRUCTURAL_ONLY` |

**纯函数执行器**：`apply_write_path` 按 ingestion order 确定性产生 NOVEL/DUPLICATE/SUPERSEDE 三分支，`as_of_query` 回到历史有效值，`executor_to_evidence` → `adjudicate` 端到端；不改入参、乱序输入结果一致、无隐藏状态。

## 四、验证结果

| 项 | 结果 |
|---|---|
| TVS 守卫测试 | **75 项全过** |
| 相关既有（CFR + 记忆传播/快照/传播护栏） | **153 项零回归** |
| selfcheck / live | 58/58、11/11 全绿，live `first_red=NONE` |
| 冻结面四件套 | 零漂移（`b030e858`/`fe56291b`/`5f7a2584`/`0f3ccb13`） |
| **全量 pytest（稳定态）** | **10106 passed, 2 skipped, 13 subtests, EXIT=0**（一次通过无竞态） |

计数断言按 §4S638/639/640/641 先例处理：新增一个 audit 目录 + 一个 `GAP_INCONCLUSIVE` result → audit_dirs 111→112、unresolved_gaps 18→19、gap_clusters 18→19、total_decisions 20→21，属真实结构增长，非放水。吸取教训，所有文件写入均在跑全量前完成，避免运行期写文件竞态。

## 五、边界与裁定

- **只借结构性纪律，不承诺能力**：论文基准数字（AUROC 0.59、15–40%、0.95–1.00、2.1s/16–18s、0.62/0.13）一律不映射本仓判定、不作能力证据。
- **不同 substrate 不混称**：本仓 `svagent` 只读探针 ≠ 真时序有效性记忆系统（KB-RSI07 存在≠有效性）；selfcheck/live 全绿只证守卫在场 ≠ 具时序有效性（KB-R07 自洽≠有效）。
- **六字段恒定**：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`；不进 verdict、不自封 GREEN、不注册 `_LAZY`、不定义 `live_regression`、不联网/spawn/落盘。
- **候选与采用分离**：未增删任何白名单、未自动转正、未改冻结面、未翻三值。
- **终裁权在用户**；是否推送 GitHub 依 `PUSH_POLICY` 双闸门由用户裁定。

## 六、诚信留痕

1. 一手取证：`WebSearch` deep 模式 403，改 lite 定位 arXiv:2606.26511 后直取官方 HTML 全文（587KB）；机制锚点全部取自一手 HTML，非二手摘要。
2. 逐字锚点：16 处初核 3 处 MISS（`15-40%`/`0.95-1.00`/`cosine similarity`）——真实原文为 en-dash（`15–40%`/`0.95–1.00`）与小写 `cosine`，按原文逐字修正，不放水。
3. 锁定顺序：用户指令文件先写占位 SHA 后回填真实值（`3b56cf60…`），回填后 sources SHA 锁定零改；prereg 先于代码锁定。
