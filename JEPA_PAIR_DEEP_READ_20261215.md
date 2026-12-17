# Fast-JEPA + JEPA-Anything 双论文深度研读与借鉴（2026-12-15）

> 一组两篇，同属 JEPA（Joint-Embedding Predictive Architecture）世界模型/预测模型主题。用户指令：「研究并借鉴一组文献：arXiv:2611.25927、arXiv:2609.20800」。
> 纪律：一手取证、prereg 先锁、逐字锚点、BIA 去重、append-only、不碰冻结面、不翻三值六字段、不自封等级、终裁权在用户。

## 0. 权威态（开局 QUICK）
冻结五件套 `b030e858 / fe56291b / 5f7a2584 / 0f3ccb13 / b7a34ffd` 零漂移；三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 未动；manifest 4338 全等。

## 1. 一手取证（全部 SHA 留痕）

| 论文 | PDF | HTML | abs | 文本 | 净文本 |
|---|---|---|---|---|---|
| Fast-JEPA (2611.25927 v2) | `54ca8de7` / 793679B | `7956f2cb` | `8036b192` | `8f802fb1` / 905 行 | `5d9e79cb` / 3813 行 |
| JEPA-Anything (2609.20800 v1) | `72d69c6e` / 3617282B | `2267af04` | `19ec979f` | `a0f5d7c1` / 1493 行 | `d8682939` / 4348 行 |

- JEPA-Anything PDF 首次 180s 超时（收到 1851778/3617282B），按既有断点续传经验 `curl -C -` 续传 3 次至完整，未以残件充数。
- JEPA-Anything 官方代码仓 `github.com/Gen-Verse/JEPA-Anything` 仅记录链接；本轮只做论文语义借鉴，**不下载权重/数据/镜像/key**，执行细节留白不臆造。
- 证据等级：PRIMARY_PAPER（arXiv 一手 PDF+HTML+abs 三路交叉）。

## 2. prereg 先锁与三自咬
- 主 prereg `c7792d9e`、gate `32345661`，均锁于 `2026-12-15T21:38:11+08:00`，先于逐字锚点定稿、BIA 结论与探针代码；现场校验非未来（规避历史误写未来重演）。
- 逐字锚点 `anchors_final.json`（`fc229703`）：初签 15/18，F1_goal_direct/F1_numbers/J1_opf/J1_complementary 因 PDF 双栏断行、F2_* 因 MathJax 双渲染（`z t z_{t}`）miss；按「锚点 miss 改措辞不放水」以一手精确连续散文修正，**prereg 不回改、判据未动**，复核 18/18。
- 关键数字（作者自报）交叉核对两源一致。三自咬 S1（来源锚定）/S2（数字不映射判定）/S3（不臆造执行细节）全绿。

## 3. 两篇核心机制（只借语义，不照搬领域）

### Fast-JEPA（潜在世界模型规划，成功-延迟前沿）
- **锚点不回代**：世界模型查询以观测表示 `z_t` 为锚，而非先前预测状态；「the predicted outcome is never substituted for `z_t` as the anchor of any subsequent world-model query」；整个求解中观测锚与模型参数固定。这是反递归自证漂移的关键约束。
- **顺序非递归**：动作构造是 sequential action dependency，而非 recursive state-transition；候选评估用 batched direct terminal queries，不做递归 rollout。
- **成功-成本双轴**：规划者须同时决定「考虑哪些动作」与「花多少计算比较它们」；作者报平均成功率同时报规划延迟（96.50% @ 10.88ms，2.41× faster than INTACT），并做 search-budget sweep 证明跨候选数/细化深度稳健。
- DynaGoal 基准：OOD 条件（Shift）、执行 deadline（Deadline）、响应延迟（Delay）下的评估（73.83% / 87.67% 等）。

### JEPA-Anything（正交预测分解 OPF，跨世界预测）
- **正交预测分解**：把潜在目标分解为互补因子、各走专门通路、在共享预测设计内重组；跨 7 域（视觉/生物/临床/控制/分子/物理场/天气）。
- **正交性机制审计四维**：因子块是否重叠、分析矩阵是否稳定覆盖状态空间、原状态能否由因子坐标直接合成、结构是否靠停用多数因子获得——四维齐全才证明「正交」非空话。
- **提名需实验落地**：因子提名的生物干预在细胞共培养、患者来源类器官、肿瘤碎片和小鼠中获得实验支持；潜在轨道模态恢复开普勒标度指数（fitted slope -1.4991）。这是「从表示到因果干预再到实验验证」的链条。
- 数字自报：Interventional Pong 单干预误差降 34.8%（文中精确 34.83%）、10 个动力学任务全提升、100 步分子 rollout 四系统最低误差。

## 4. BIA 去重（逐项核实，不笼统判 gap）
| 机制维度 | 归属 | 依据 |
|---|---|---|
| 递归委派/收割相关结果（RLM）、计划-步骤失败源分离（plan_step_conflation） | `fully_covered_existing` | 已有探针覆盖，非本两篇语义 |
| `anchor.*substitut / Pareto frontier / complementary factor` 字面命中 | `partially_covered_non_isomorphic` | 命中多为账本散文/探索前沿/常用词，非探针层同构覆盖 |
| Fast-JEPA：预测结果不回代当观测锚、顺序非递归、成功-成本双轴披露 | `genuine_gap` | `predicted outcome never substituted` 唯一命中是账本 RLM 散文；svagent 探针层零命中 |
| JEPA-Anything：正交四维审计、互补因子非塌缩、提名需实验支撑 | `genuine_gap` | `factor.*塌缩 / nominated intervention / dedicated pathway` 在 svagent 探针层零命中 |

- 不重造：`construct_validity`（标签混淆）、`causal_contribution_honesty`（贡献归因）、`retrieval_grounding`（检索落地）均非「正交因子四维审计 + 提名实验支撑」。

## 5. 机制代码化（两个候选探针）
- `svagent/anchor_conservation_gate.py`（ANCHORCONS）：F1 锚点不回代 / F2 直接终态评估（非递归）/ F3 成功-成本双轴披露。
- `svagent/orthogonal_factor_audit_gate.py`（ORTHFACTOR）：F1 正交四维审计 / F2 互补因子非塌缩 / F3 提名需实验支撑。
- 两探针共性：三维受控枚举、字面串/整数/None/True 伪装→flag（R0）、R0-R4 优先级短路不事后加权、六字段固定、flag 用 `*_SCORED` 不自封 GREEN、selfcheck 反例必红、不注册 `_LAZY`、不定义 `live_regression`（盲区 98/98/98）、纯只读无网络/spawn/文件IO/exec-eval（AST 真实节点自审）。
- 守卫 `tests/test_jepa_pair_gates_20261215.py`：46 项全绿（含 prereg SHA 锁、锚点 18/18、六字段固定、AST 无网络、真空纪律、dataclass frozen、短路优先级）。

## 6. 诚实边界
- 96.50% / 2.41× / 73.83% / 87.67% / 34.83% / -1.4991 / 湿实验支持均为**作者自报**，按 KB-RSI07 折价；本仓未独立复现，不背书能力有效（KB-META01 / AUDIT03）。
- 两探针只判**声明结构诚实**，不证明世界模型规划真的成功、不证明正交分解真学到互补因子；「存在结构」≠「有效」。
- 不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。

## 7. 状态
知识增量、账本 §4S690、manifest 重建与全量回归详见 result.json 与 SESSION_HANDOFF.md。本轮为攒批新借鉴，按推送纪律不单独推送 GitHub。
