# Efficient Exploration at Scale — 一手精研与借鉴报告（2026-12-05）

## 0. 结论先行

用户指令：「请精研并借鉴，可以去抓文后一手」（微信 rumor《RLHF：我 Scale 起来自己都害怕》，mp.weixin.qq.com/s/ITf1Ug004LfhBTNpFt2L_A，2026-03-23）。

**一手取证**：微信原文作 S2 线索，文末给出 6 个一手链接。核心论文 [2] 《Efficient Exploration at Scale》(Google DeepMind / Efficient Agent Team, arXiv:2603.17378v1) PDF 全文为 S1：

| 来源 | 定性 | SHA / 规模 |
|---|---|---|
| arXiv:2603.17378v1 PDF 全文 | **S1 核心一手** | sha `7853d415…`，pdftotext 987 行 |
| arXiv abs 页 | S1 摘要 | 42KB |
| 微信 rumor 原文 | S2 线索与解读 | 全文 WebFetch |
| 文末 [1][3][4][5][6] | 背景定位，不采信数字 | 仅定位 |

> **纪律**：机制以 arXiv PDF 一手为准；所有数字（10x / 1000x / 网络规模 / 学习率）**只作理解不映射到判定**（KB-META01，不承诺能力真值）。文章自身已诚实标注：1000x@1M 是 Figure 9 拟合公式**外推**、非实测；仅 9B Gemma、Gemini-1.5-Pro 模拟器反馈、单轮场景。

## 1. 抽取的可借鉴知识点

### 1.1 Affirmative Nudge：单向负漂移的保底正向护栏（→ ANG）
论文 §4.3 公式 5：`adding a small positive scalar ε, which we refer to as an affirmative nudge, to each reinforcement signal`。

- **机理**：在线 RLHF 的 tanking 源于奖励信号在某些优化方向**持续为负**，policy 越学越偏（过度悲观）；给每个信号加微小正标量 ε，即使方向为负也保底正向激励。
- **消融**：不加 nudge 必崩；加 nudge 但降学习率 → 延缓崩塌但性能打折（探索能力被压制）；加 nudge 且保持原学习率 → 既不崩又拉满。
- **本仓借用**：判"信号长期单向负 → 是否有保底正向护栏、是否只靠降 LR/回退 checkpoint 牺牲性能、是否保留探索能力"。这是**单向漂移护栏**拦截面。

### 1.2 ENN 信息导向探索：分歧测不确定 + 信息增益选样（→ EVA）
论文 §4.3.4：

- **双网络结构**：Z=0 走点估计；Z=1..100 走 prior + differential 集成。
  - `The prior networks are never updated in the training process` —— 无知先验**从不更新**，作无偏参照。
  - differential 网络更新时 `the backbone parameters are frozen` —— 只学"相对先验的偏差"。
- **选样准则**：`compute the variance over ensemble particles Z=1..100... select the response pair that maximizes this variance... choice probability variance serves as a measure of informativeness` —— 选**方差最大**（最拿不准）的配对，而非"奖励差最大"。
- **消融反直觉**：ENN 选（方差最大）> 奖励差最大 > 随机 —— 模型没把握的样本信息量大于"一眼看出好坏"的样本。
- **本仓借用**：判"不确定度是否由独立先验与偏差网络分歧产生、先验是否不被污染、选样是否按信息增益（方差）而非表面差值、是否覆盖高不确定样本"。这是**认知不确定与信息增益选样**拦截面。

### 1.3 未代码化的相邻机制（精确去重后判定不重建）
| 机制 | 已有覆盖 | 判定 |
|---|---|---|
| 外推诚实（1000x 是拟合外推非实测） | `claim_rigor_probe.check_scope_extrapolation`、`distribution_estimand_probe`、`benchmark_claim_probe` | 已充分覆盖，不重建 |
| 认知不确定（泛义） | `epistemic_policy_divergence_probe`（权威梯度污染）、`noisy_supervision_probe`（图像噪声标签不确定性头）、`monitor_calibration_probe`（描述/判定分离） | 语义不同，不重建 |
| 覆盖缺口 / 在线增量更新 | `evidence_acquisition_probe`（到达来源漏看视图）、`judge_drift_recalibration_probe`（judge 漂移闭环） | 相邻但偏训练实现细节，不重建 |

## 2. 严格去重（全仓 grep）

| 候选方向 | 命中情况 | 边界判定 |
|---|---|---|
| 正向偏置 / anti-tank / 单向负漂移 | 零命中 | 真空缺 |
| variance 最大 / acquisition / 集成分歧选样 | 零命中 | 真空缺 |
| 外推诚实 | 命中 20+ 探针 | 已覆盖，不重建 |
| 认知不确定（泛义） | 命中 epistemic/noisy_supervision/monitor_calibration | 语义不同，不重建 |

## 3. 落地的两个只读探针

| 探针 | 判据 | selfcheck | live |
|---|---|---|---|
| `affirmative_nudge_guard.py` (ANG) | 信号长期单向负须有 nudge；保底正 ε>0；不靠降 LR/回退牺牲性能；不压制探索 | 16/16 | GREEN |
| `epistemic_variance_acquisition.py` (EVA) | 先验不更新；偏差网络更新时 backbone 冻结；有集成分歧信号；按方差非表面差选样；覆盖高不确定样本 | 19/19 | GREEN |

两探针均：六字段边界固定；受控枚举 + 真 bool，字面串/整数伪装 → INVALID_INPUT；短路返回不事后加权；中文锚点集中；flag `*_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）。

## 4. 验证

- 新增测试 `tests/test_rlhf_scale_20261205.py` 25 项，覆盖两类反向注入、字面串/整数守卫、边界锁定、不注册 `_LAZY`、无 `live_regression`、盲区/自检/冻结锚点/prereg 回读。
- prereg `prereg_rlhf_scale_20261205.json` 先锁后改，sha `ec73a4fa…`；标准工具校验完整性 92/92/0。
- 全量 pytest 在最终稳定态执行，结果以最终核验为准（见账本 §4S499）。
- 冻结锚点全等（kernel `2cd9fdbe`/baselines `46a99d2c`/evidence_quality_audit `fadd8e7b`/mechanism_selfcheck `38de9b64`）；盲区 98/98/98；自检 100/6/0；`_LAZY`=279 且两新模块未注册。

## 5. 边界与诚实声明

- 本仓不做 RLHF 训练，探针只判"声明是否自洽可分类"，不承诺真有 policy/ENN 在跑（存在≠有效性 KB-RSI07）。
- 论文所有数字（10x/1000x/网络规模/学习率/模拟器胜率）不映射到判定；1000x 为拟合外推、文章自述局限已如实转述。
- 未改权威口径/门禁/判定，未自封 L5、未解锁 GATED、未开 WMA；生产级复审未重跑，不宣布生产放行。
- 本轮未授权推送，且本地 `/workspace` 非 git 仓库（`.git` 未挂载），未推送 GitHub。终局裁定权在用户。
