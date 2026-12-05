# 微信二手稿"找原文精研"：模型合并三篇一手论文深读

日期：2026-12-02
规则：§4S290 RD-1～RD-5。本次触发点是用户"找找此文的原文精研"——**重点在"找原文"**：微信稿是 S2 二手，精研必须回到 S1 一手，这是 RD-4 的直接应用。

## 〇、找原文结果（本次核心交付）

微信稿《连中 CVPR/ICML/NeurIPS'26！…系统破解模型合并"三重门"》（极市平台转载自"我爱计算机视觉"/52CV）点名三篇工作但未给 arXiv 号。逐篇定位一手原文：

| 论文 | 一手原文 | 级别 | 代码 | 核到程度 |
|---|---|---|---|---|
| EvoGM（ICML 2026） | arXiv:2605.29295 | S1 | `JiangTao97/evogm` | HTML v1 全文 5509 行/85KB |
| CASS（NeurIPS 2026） | arXiv:2609.34184 | S1 | 未核到 | HTML v1 全文 6389 行/106KB |
| DuetMerging（CVPR 2026） | CVF Open Access pp.41954-41963 | S1 | 无（papernotes 标注 Code: None） | 官方 PDF 638 行，xref 完整、%%EOF 正常 |

二手解读（papernotes / zhaoyang97 Paper-Notes）仅作定位线索，数字不采信。**未采信微信稿表格的 82.4 / 0.380 / 99.2% 等转述数字**，全部以一手正文为准。

## 一、RD-1 高价值机制 × 本仓对照

| 论文 | 一手机制（原文关键句） | 本仓对照 | 判定 |
|---|---|---|---|
| EvoGM | "constructing winner-loser pairs from historical search trajectories" + 双生成器 cycle-consistency + basis shift（精英合并模型作新专家起点）；未见任务 0.380 vs 基座 0.352 vs MTL 0.330；多 seed 统计显著(p=…)；"600 epochs causes a minor performance drop of 0.0035, **likely due to the generator over-fitting on specific historical search trajectories**" | 历史轨迹学习/偏好对 ≈ 本仓 pairwise A/B + flip 对照；过拟合披露 ≈ §4S274 记忆线索 | 机制层面范畴错误（本仓不搜索合并系数）；**"一手限定被二手删去"是真缺项** → RD-2 代码化 |
| CASS | "task-relevant components are **sparse and partially disjoint**"；Fig.3 "largely disjoint"，off-diagonal 多 <20%；附录强调 **不是严格互斥的证明**；>80% 神经元贡献可忽略；用无标签探针估贡献，掩码只置零任务更新不删组件 | "沉默背景更新混入他人高贡献组件"≈ 本仓来源污染/反馈≠来源 | 模型内部组件范畴错误；**"部分不重叠被二手讲成绝对"是真缺项** → RD-2 代码化 |
| DuetMerging | "This residual is **not merely noise**; it is a repository of non-global information that is often highly task-specific"；Tucker 共享核张量 vs 逐任务独立 SVD；消融：退化独立 SVD −2.1/−1.7，移除静态修正 −0.6/−0.5；ViT-B/32 89.8%(99.2%) | "残差非噪声"≈ 本仓 §4S271 不能把未解释部分当噪声丢 | 张量分解范畴错误；**"残差当纯噪声"是真缺项** → RD-2 代码化 |

**最重要的发现不是三篇模型本身，而是二手→一手的失真**：微信稿把 CASS 的"部分/大体不重叠"讲成绝对分离、把 EvoGM 的过拟合限定略去、未标注 DuetMerging 残差的非噪声性质。这三条与本仓 RD-4"证据分级"和 §4S271 GT 错位同源——**声称与证据不对齐**，且此前没有机器可校验的探针。

## 二、RD-2 代码化落地：`svagent/secondary_source_probe.py`

只读四维保真度体检（不进判定、不注册 `_LAZY`、不读 key、不发网络、不写外部）：

1. `check_strength_exaggerated`：一手 `partial` 证据、二手 `absolute` 声明 → `STRENGTH_EXAGGERATED`（CASS 案）。一手严格或二手带限定则放行。
2. `check_omission_of_limitation`：一手有限定、二手未传达 → `OMISSION_OF_LIMITATION`（EvoGM 过拟合案）。
3. `check_residual_not_noise`：残差被定性为纯 `noise` → `RESIDUAL_MISCLASSIFIED`（DuetMerging 案）。
4. `check_secondary_number_unanchored`：数字无一手锚（`secondary_only`）→ `SECONDARY_NUMBER_UNANCHORED`（82.4/0.380/99.2% 案）。

- 与既有探针边界：`claim_rigor_probe.check_scope_extrapolation` 管**空间范围**外推，本模块管**转述强度/限定/数字锚**（保真维度）；`evaluation_rigor_probe` 管评估集复用与代理权威分歧。三者互补不重复。
- 入参真 bool/受控枚举，字面串 `"yes"` 拒绝；四值固定；flag=`SECONDARY_SOURCE_PROBE_SCORED` 不自封 GREEN；非法 `ssp_.INVALID_INPUT`。
- `selfcheck()` 验"能否检出四类注入失真"，非"转述是否干净"。

## 三、验收

- 新测试 `tests/test_secondary_source_probe_20261202.py`：18 passed。
- selfcheck：11/11。
- 全量相关（secondary/evaluation/claim_rigor/recursive_gain/invariant/evidence_consistency）：115 passed 零回归。
- token 真值 0 命中未驻留。
- 不变项：未改 sha 锁证据／未解锁 GATED／未注册 `_LAZY`／未进判定／未改被评 judge／不自封 L5／删仓否决权完好／三值 `GAP_INCONCLUSIVE`·`consumed=False`·`is_gate_verdict=False` 不变／Ambient=0／权威口径 0.6831 未动。

## 四、RD-3 举证沉淀（做不到代码化）

1. 模型合并算法本身（任务向量、Tucker/SVD 分解、MoE 路由、梯度掩码）——**范畴错误**：本仓无神经网络模型对象，不做参数合并。
2. 消融数字（−2.1/−1.7/−0.6/−0.5、99.2%、0.380）——**无可复现口径**：本仓无对应基准与数据，仅作背景不采信进判定。
3. 8 条探针样本、A100 数秒、参数量帕累托——**范畴错误 + 无 oracle**。
4. EvoGM 的 winner-loser 偏好学习机制——**范畴错误**：本仓判定是确定性规则+大模型盲评，不是可学习生成器；其"历史轨迹当训练信号"思想仅作知识沉淀。

## 五、结论

"找原文精研"的最大价值是**校准二手失真**：三篇一手论文都是坚持限定语（partially/largely disjoint、over-fitting caveat、residual not merely noise）的严谨工作，而二手稿把它们讲得更绝对、更干净。本仓把这类失真机制化为只读探针，延续 §4S271 GT 错位、§4S278 口径替换的"声称必须对齐证据"纪律。三篇模型算法本身因范畴错误按 RD-3 沉淀，不进代码。
