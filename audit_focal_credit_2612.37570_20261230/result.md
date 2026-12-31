# audit_focal_credit_2612.37570_20261230 —《Focal Credit Assignment for Ultra Long-Horizon Agentic RL》深读与消融

> 授权：用户「请精研并消融」+ arXiv:2612.37570 + github.com/microsoft/FocalRL（2026-12-30 19:58）。
> **裁定：GRADED_INDEPENDENT_INCREMENT**——与本仓 L4b 按提案归因差分高度同构（评估侧 ↔ 训练侧互相佐证），另产 3 条独立增量候选，落 `kb_writeback_candidates.json`，**写回须用户 R2 终裁，不自动采纳、不进判定链**。
> 一句话机制：outcome-only 轨迹级优势 = 理想动作信用 + **history offset** + **rollout noise**；效应集中在少数 pivotal 动作 → 用 LLM locator 定位 consequential error + 生成修复 rubric → 恢复错误前状态做 bounded local rollout → rubric 局部组 + outcome 全轨迹组分离归一化联合优化。

---

## 0. 裁定依据

| 判据 | 结论 |
|---|---|
| 论文号/机制词全仓精确去重 | `2612.37570`/`FocalRL`/`Focal Credit Assignment` 零同构命中（grep md/json/jsonl/py） |
| 与本仓既有纪律重叠度 | **与 L4b 同构但侧面不同**：L4b 是评估侧差分（提案是否有用），论文是训练侧信用分配（哪个动作该背锅）；同构佐证而非重复 |
| 实测支撑 | 14,664 MC 续采样/1,833 前缀动机实证；Qwen3.5-9B BrowseComp 57.9%（sub-10B SOTA）；完整消融（随机 pivot 对照 +7.40pp、rubric AUC 0.60→0.71、弱 locator 9B 仍胜 GRPO +4.8） |
| 证据等级 | 一手 arXiv HTML 全文（384,333 B，72,632 字符抽文本）+ abs（43,996 B）+ README（9,454 B）逐字节 SHA 落盘；锚点 14/15（A10 空格形态实质命中、A15 锚点误选撤销）；预印本非终稿，训练侧数字不作本仓能力断言（KB-RSI07） |

## 1. 一手取证

| 文件 | 字节 | SHA256 前 8 |
|---|---|---|
| `sources/abs.html` | 43,996 | `ac4e7372` |
| `sources/html.html`（全文） | 384,333 | `5bb97be0` |
| `sources/readme.md`（microsoft/FocalRL main） | 9,454 | `0748564c` |
| `anchors.json`（15 锚点，自咬修正后 14 命中） | — | `ae40235f` |
| `prereg.json`（分析前锁） | — | `cbae0701` |

- **判据自咬（如实）**：A10 MISS 根因=原文 `7.40 -point` 空格形态（改锚点实质命中）；A15 MISS 根因=**锚点误选**（100× speedup 是 AgentDoG2 词非本论文），撤销并记录，判据零放宽。

## 2. 机制精研

### 2.1 信用噪声分解（§3.2，公式 (2)）

GRPO 轨迹级优势 `A_i = R(ξ_i) − μ_R` 可分解为三项：
1. **action-specific credit**（`Q(H_t,τ_t,a_t) − V(H_t)`）——理想动作信用（Appendix A 论证其为理想目标）；
2. **history offset**（`V(H_t) − V(H_0)`）——前序错误累积使后续正确动作被负信用压制；
3. **rollout noise**（`R(ξ_i) − Q(·)`）——下游采样/环境随机性把好动作偶发带崩。

三条实证观察（14,664 MC 续采样）：失败轨迹 state value 随轮次单调下降（history offset 实锤）；早前缀 outcome 方差更大（noise 前重后轻）；**价值骤变集中在少数动作**（pivotal 浓度）——这正是「focal」的全部正当性。

### 2.2 FocalRL 三件套（§3.3）

| 组件 | 设计 | 关键细节 |
|---|---|---|
| **定位** | LLM locator 输入 (任务, 失败轨迹, 真值, 参考成功轨迹) → pivot 索引 k + repair rubric ρ_k | 提供 ground-truth 与成功参考降低 locator 难度（验证易、生成难的不对称性） |
| **局部回放** | 恢复 H_k 状态，重采样 G 条 bounded local trajectories（≤L 轮） | H_k 只作上下文**不进 RL loss**；L 太长引入无关动作混淆信用、太短来不及见效 |
| **混合优化** | 全轨迹组 outcome 奖励 + 局部组 rubric 奖励**分组归一化**，按 token 数加权平均 | 局部奖励三级：0（未避免错误）/ 0.5（仅 avoid error）/ 1（avoid error + redirect 有效修复） |

### 2.3 为何有效（§3.4）→ 三条作用路径

① 共享上下文使 pivot 前 history offset 归零；② 短奖励视野压缩下游随机性；③ pivot 处定向监督。诚实边界（论文自陈）：局部奖励只是任务成功的代理，**依赖定位准确与 rubric-任务对齐**（§4.5 实证其失效模式）。

### 2.4 消融提炼（§4.3–4.6，本仓消融对账的一手对照）

| 消融 | 数字 | 含义 |
|---|---|---|
| FocalRL vs Tree-GRPO/ARPO/FocalRL-Full | 42.9% vs +7.6/+10.6/+6.6 pp | 定位+局部缺一不可；FocalRL-Full（定位但滚到终局）也胜 → **定位本身已值 6.6pp** |
| 随机 pivot + 同 rubric + 同 PRM | 仅 +1.02pp vs GRPO；**定位再 +7.40pp** | **关键对照**：局部回放框架本身贡献小，「定位到对的步骤」才是主效应——rate-matched 对照纪律的范例 |
| 弱 locator（9B 自定位自评） | 仍胜 GRPO 平均 +4.8pp | 验证<生成不对称性，增益非来自强教师蒸馏 |
| rubric 消融 | PRM-task 对齐 AUC 0.60→0.71 | 无 rubric 时 PRM 偏向中性 0.5 分——**评分判据必须任务特定且显式** |
| 成本 | $6,902.63 → $7,387.20（+7.0%） | 定向监督成本可控 |
| pivot 位置漂移 | 48.9% → 69.3%（训练 0-19→60-79 步） | 早期决策改善后错误后移——机制自洽性证据 |

## 3. 消融对账：映射到本仓机制

| 论文机制 | 本仓同构物 | 差异与结论 |
|---|---|---|
| 轨迹级优势稀释动作信用 | **月度增益差分整卷口径无法归因单提案**（fold 级稀释）——正是 2026-12-30 L4b 改造前的问题 | L4b 单条 mechanism 注入 = 评估侧 focal credit；论文在训练侧独立发现同一结构性问题，**互为佐证** |
| history offset 归零（共享上下文不进 loss） | L4b baseline 空引导 12 任务共享 + 同任务 paired 差分 | 同构；本仓更干净（确定性任务分配 h=sha256%12） |
| bounded local rollout（L 轮截断降噪） | L4b 每提案 4 任务 bounded 评估 vs 整卷 860 调用 | 同构；本仓视野更短 |
| rubric-based process reward（三级 0/0.5/1） | 本仓确定性词面 coverage 0/1 | **本仓更保守**（无 LLM PRM 主观性）；论文证明任务特定显式判据比中性 PRM 对齐高 11pp AUC——支持本仓「确定性判据先行」路线，也提示 coverage 0/1 可能有信息损失 |
| 随机 pivot rate-matched 对照 | 本仓 prereg 对照臂纪律（L4 两臂消融、Beyond Warm Starts rate-matched 同向） | 三篇论文在同一纪律上收敛——**方法学三角互证** |
| 验证<生成不对称 | 本仓「确定性评分/只读探针便宜、生成贵」设计哲学 | 同构佐证 |

**重叠判定**：本仓 L4b 已实现评估侧 focal credit assignment，论文不产生「本仓缺失的机制」；其价值在 (a) 训练侧独立证据强化 L4b 改造的正当性（history offset/noise 两类稀释与 L4b 动机逐字对应），(b) 三个可登记增量（下）。

## 4. KB 写回候选（3 条，须用户终裁）

1. **KB-EXT-FCL01（pivotal 浓度分析）**：月度增益差分月报可加「效应浓度」分析行——860 回执/提案 delta 分布的集中度（基尼/Top-k 占比），检验「少数提案贡献大部分 delta」是否在本仓成立；若成立，月报主结论可附 pivotal 提案短名单。依据：论文 §3.2 观察三 + A2 锚点。
2. **KB-EXT-FCL02（rubric 三级评分扩展）**：E1 任务层安全探针/良性任务若将来引入 LLM PRM（现确定性词面），须采用任务特定 rubric 显式判据且禁中性默认分——论文 AUC 0.60→0.71 一手证据；登记为将来改造的判据约束，不改动现行确定性评分。
3. **KB-EXT-FCL03（对照臂等价性纪律）**：任何「新评估机制」的消融须设 rate-matched 随机对照（同 rubric、同预算、随机选点）——论文随机 pivot 仅 +1.02pp vs 定位 +7.40pp 是「框架≠机制」的量化解耦；与本仓 prereg 对照臂纪律同向，作为 L4b 后续轮次的强制对照设计参考。

## 5. 边界

训练侧数字（57.9% BrowseComp 等）不作本仓能力断言；不碰冻结面/判定三值/六字段；KB 候选不自动采纳；消融=机制对账与借用价值判定，不重跑训练实验。
