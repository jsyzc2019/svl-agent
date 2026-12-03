# MemT-1.0: Towards Memory-Native Evolution 深读与借鉴报告

> 文献：arXiv:2610.26825（cs.CL/cs.LG），Zhiyu Li 等 66 作者
> 版本：v1 2026-10-19 → v5 2026-11-23；66 页 / 14 图 / 16 表
> 取证：arXiv 官方 abs 页 + HTML v5 全文（PDF 下载超时，改用官方 HTML 一手来源）
> 日期：2026-12-03　纪律：SESSION_HANDOFF §4S290 RD-1～RD-5；四值/六字段边界；token 真值 0

---

## 0. 一手取证摘要（论文自报，仅作背景不背书）

MemT-1.0 把"记忆"内化为基座模型计算的一部分（memory foundation model），承继 Metis 的
dynamic local memory + trainable hyper memory 结构，做三点升级：

1. **GDN-2 稳定 token 级更新**：用 Gated DeltaNet-2 的 stable token-level update 替代原始
   Metis 的 token selection。递归更新必须满足收缩界——论文给出 worst case 充分条件
   `d̄ < 0.866`，由此保证 `‖S_t‖ ≤ R/(1-ρ)`（有界递归），否则状态发散。
2. **Mixture-of-Storage（MoS）**：把每个 native memory block 扩展为 E 个记忆专家，
   **全写（full writes to all experts）+ 稠密路由读（dense utilization router）**，
   与稀疏 MoE 相反；不加 load-balancing 辅助损失；路由只决定"怎么读"，写入是全量覆盖。
3. **两阶段训练**：deliberate backbone preparation → continued pre-training（CPT）→
   post-training；34B tokens 语料；发布 Nano(36B/3B激活/10M动态记忆)、
   Flash(288B/17B激活/336M动态记忆)、Pro(554B/59B激活/13M动态记忆)。

论文自报（背景，不背书）：11 个 memory benchmark 平均超参数化记忆基线、与 RAG 具竞争力；
128K 历史下 Nano 约 1.86× 端到端推理加速、相对全上下文 KV cache 持久存储降 66×；
经验引导 coding agent 在 SWE-bench Verified/Multilingual 上提升平均成功率与跨轮一致性。

**作者自陈局限**：固定 O(1) 状态容量受限——新信息必须挤进既有表示，早期细节与近期信息
存在保真权衡，精确回忆仍是挑战；local memory 能否通过训练固化为 hyper memory 参数待研究。

---

## 1. 高价值机制清单（RD-1，只借语义不映射数字到判定）

| # | 机制 | 论文一手表述 | 可借鉴的纪律语义 |
|---|---|---|---|
| M1 | 稳定递归更新 | token selection → stable token-level update；收缩界证有界 | 累积状态必须声明收缩界，否则可发散 |
| M2 | 固定 O(1) 状态 | 状态不随历史长度 N 增长；单轨迹逻辑预算可预测 | 状态大小守恒 vs 历史膨胀；附带容量-保真权衡 |
| M3 | 轨迹隔离 | 共享参数 + trajectory-specific memory states | 独立轨迹间状态隔离，防跨轨迹污染 |
| M4 | 全写+稠密读 | MoS 对全部专家全写，稠密路由读，非稀疏 MoE | 写入不依赖选择门控；路由只管读 |
| M5 | 容量作 scaling 维度 | memory capacity 是独立于数据/参数的关键扩展轴 | 扩能力时须显式扫容量维度 |
| M6 | 反事实经验条件化 | 仅留原轨迹失败而经验条件续跑成功者；partition by task 防泄漏 | 经验须证反事实有效 + 按任务划分防泄漏 |
| M7 | 通用能力保真 | post-training 适配记忆同时 largely preserve general capabilities | 记忆专精不得以通用能力退化换 |

---

## 2. 本仓对照与判定（RD-2）

### 2.1 已覆盖，不重复

本仓 `memory_*` 探针族均为 **agent/eval 层的"记忆内容可信度"治理**，与本文
**模型架构层的"记忆状态机制守恒"**是不同范畴，逐条确认不重叠：

- `memory_lifecycle_probe.py`：前瞻损坏 / 回溯陈旧（MEMOIR），属内容保真；
- `memory_scope_probe.py`：良性交互记忆的越界泛化（Memory Trap），属内容边界；
- `memory_contagion_probe.py`：跨时序评估偏差传染，属内容偏差；
- `decision_critical_memory_probe.py`：改变值会改变下一步动作的记忆，属决策关键性；
- `memory_consolidation_governance_honesty.py`：巩固决策质量 vs 治理诚实，属治理轴；
- `memory_provenance_honesty.py`、`recall_recheck_combine_probe.py`：来源诚实 / 重查组合；
- `self_evolving.py`：单调递归自进化，属改进序列而非状态守恒。

全仓 grep 零命中：`bounded/divergen/收缩`、`trajectory isolation/state isolation`、
`partition by task/按任务划分`、`capacity fidelity/容量保真`——确证 M1～M7 为架构层真缺项。

### 2.2 真缺项，已代码化

落地 `svagent/memory_native_evolution_probe.py`（MNE 七维只读探针）：

| 维度 | 检查函数 | FAIL 码（可证伪缺口） |
|---|---|---|
| V1 有界递归 | `check_bounded_update` | `MNE.UNBOUNDED_RECURSION`（累积状态无收缩界→发散） |
| V2 固定状态守恒 | `check_constant_state` | `MNE.STATE_GROWS_WITH_HISTORY`（O(N) 膨胀） |
| V3 轨迹隔离 | `check_trajectory_isolation` | `MNE.CROSS_TRAJECTORY_CONTAMINATION` |
| V4 全写+稠密读 | `check_dense_storage` | `MNE.SPARSE_SELECTIVE_WRITE`（稀疏写丢信息） |
| V5 容量维度 | `check_capacity_dimension` | `MNE.CAPACITY_UNEXAMINED`（遗漏关键缩放轴） |
| V6 反事实经验 | `check_counterfactual_experience` | `MNE.EXPERIENCE_UNVERIFIED`（未证反事实/未分区） |
| V7 通用能力保真 | `check_general_preserved` | `MNE.GENERAL_DEGRADED`（以通用退化换记忆指标） |

纪律实现：真 bool + 非负 int + 受控枚举 `yes/no/partial`；字面串/整数伪装 bool、`partial`
伪装枚举、负 int 一律 `MNE.INVALID_INPUT`；短路返回不事后加权；中文锚点 `_A` 集中；
六字段边界固定；flag `MNE_SCORED` / `MNE_PROBE_SCORED` 不自封 GREEN；无 `all_passed`。

### 2.3 范畴外，沉淀知识不代码化（RD-3 逐条举证）

- GDN-2 的具体阈值 `d̄ < 0.866`、半衰期公式——数值属论文模型内部，本仓无对应对象，
  映射进判定会 GT 错位；只借"必须有收缩界"的布尔纪律。
- 1.86× 加速 / 66× 存储缩减 / 288B·554B 参数 / 34B tokens / SWE-bench 分数——
  论文自报性能，本仓不做模型训练，数字与本仓判定对象无关。
- 分布式训练基础设施（权重与轨迹状态分离、windowed MoS 执行）——工程实现层，范畴外。
- local→hyper memory 固化设想——作者自陈开放问题，无成熟可代码化判据。

---

## 3. 验收记录（RD-5）

| 项 | 结果 |
|---|---|
| AST 解析 | OK |
| selfcheck（seed 0/1/2/42/random） | 5/5 全 `MNE_PROBE_SCORED`，15/15 |
| MNE 新测试 | 24 项全绿 |
| 近邻回归（MNE+SIG+EDG+HDG） | 106 项零回归 |
| flag 唯一性 | `MNE_SCORED`/`MNE_PROBE_SCORED` 全仓唯一，211 个 scored 字面量零跨文件重复 |
| 六字段精确核验 | selfcheck + audit 逐项 `is` 比对 True/False 全对 |
| 自检自纠 | 首次 `test_audit_invalid_inputs` 断言写成"所有维度都 INVALID_INPUT"致 1 项失败；
  当场识别 audit 只污染传入维度（与 SIG 语义一致），改为断言 V4=INVALID_INPUT、V1 仍 clean，复验全绿，如实留痕 |

---

## 4. 最值得借鉴的一条

**M1/M2 合起来是一条锋利的守恒纪律**：一个声称"跨交互累积经验"的记忆系统，
若拿不出**状态更新的收缩界**（否则发散）且**状态大小随历史膨胀**（否则 O(N) 不可预测），
那么它的"累积"就不会真正收敛成可复用的能力——不是记得多，而是记得稳、记得有界。
这与本仓既有"记忆内容可信度"探针形成互补：内容可信 ≠ 机制守恒，两者缺一不可。

终局裁定权在用户；本探针不进判定、不自封、不改权威态。
