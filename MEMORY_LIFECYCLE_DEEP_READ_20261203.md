# 记忆生命周期保真深读（2026-12-03 · Safari 狩猎第十一轮）

> 承 §4S312。用户“请持续至中午12时”——本轮锁定 arXiv:2611.07631。
> 按 §4S290 RD-1～RD-5，不进判定、不解锁、不自封。

## 0. 一句话结论

arXiv:2611.07631（MEMOIR）把长程 agent 记忆建模成闭环在线（用后归因+UCB 探索）与离线（压缩前 judge 筛查）两阶段，核心不变量：**记忆只在仍保留"赢得检索信用的证据"时才配继续持有信用**。本仓 `memory_curation`/`memory_provenance_honesty`/`memory_consolidation_governance_honesty` 都不含"压缩前筛查 / 用后归因 non-decreasing / UCB 防 exposure lock-in"这组语义。已落 `memory_lifecycle_probe.py`（7 维、selfcheck 14/14、跨 5 seed 稳定）。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2611.07631 HTML v1 | **S1 一手全文** | 官方 HTML §1/§3.1–3.4/§4/§5/§6 + Appendix A/B/C/E/F | 两失效模式定义、三重门公式、non-decreasing、UCB、部署约束 |

> 论文数字（+11.92pp/0/100 audits/2.95% bound）**只借机制不映射判定**（KB-RSI07）。

## 2. 高价值机制（RD-1）

1. **两失效模式**：prospective corruption（压缩掉局部冗余却含未来证据的项）/ retrospective staleness（检索偏好表面相似而非真帮过回答的项）。
2. **Credit-Preservation 不变量**：记忆仅在保留赢得信用的证据时才配持有信用。
3. **certificate-gated consolidation**：merge-only；三重门 c≥0.6（三 framing LOSSLESS）/ κ≥0.45（retrieval coverage，防"语义保全但检索线索消失"）/ |z|≤0.9Σ|m|；高 credit 项须一致证书。
4. **retrospective attribution**：答案-记忆 unigram recall 估计支持度 → 更新 w_imp（non-decreasing，防休眠关键事实被过早压制）；置信度门 τ_conf=0.8 防自信答错强化无关证据。
5. **UCB 探索**：b=λ√(log(1+t)/(1+n))，防 exposure lock-in（已检索记忆更易再获 credit 的正反馈）。
6. **部署约束**：在线写路径零额外 LLM 调用；merge 筛查仅在周期性离线 checkpoint（每 8 queries）。

## 3. 与本仓逐条对照（RD-1 → 分流）

| 他方机制 | 本仓现状 | 判定 | 处置 |
|---|---|---|---|
| 压缩前证据保全筛查 | `memory_provenance_honesty` 只判压缩不可恢复/源证据丢弃 | 真缺项 | RD-2 → L1 |
| credit-preservation 不变量 | 无 | 真缺项 | RD-2 → L2 |
| 用后归因更新检索优先级 | 无 | 真缺项 | RD-2 → L3 |
| 重要性 non-decreasing | 无 | 真缺项 | RD-2 → L4 |
| UCB 防 exposure lock-in | 无 | 真缺项 | RD-2 → L5 |
| 高信用一致证书 | 无 | 真缺项 | RD-2 → L6 |
| 离线筛查在线零调用 | 无 | 真缺项 | RD-2 → L7 |
| selection/consolidation/nondestructive | `memory_curation` 已实现 | 已覆盖 | RD-3，不重造 |
| 留存量冒充巩固质量 | `memory_consolidation_governance_honesty` 已实现 | 已覆盖 | RD-3，不重造 |

**去重**：三个 memory 既有探针均无 L1–L7 语义（保真筛查/不变量/用后归因/non-decreasing/UCB/一致证书/离线化），新探针非重复。

## 4. RD-2 落地：`svagent/memory_lifecycle_probe.py`

| 维度 | 函数 | 检出反例 → code |
|---|---|---|
| L1 筛查 | `check_prescreen` | 压缩前不筛查证据保全 → `PRESCREEN_MISSING` |
| L2 不变量 | `check_credit_preservation` | 证据丢却仍持信用 → `CREDIT_DETACHED` |
| L3 归因 | `check_attribution` | 只按静态重要性、用后不归因 → `ATTRIBUTION_MISSING` |
| L4 non-decreasing | `check_nondecreasing` | 过早衰减且有休眠事实风险 → `PREMATURE_DECAY` |
| L5 UCB | `check_exploration` | exposure lock-in 无探索 → `EXPOSURE_LOCKIN` |
| L6 高信用证书 | `check_highcredit_certificate` | 高信用可被普通合并替换 → `HIGHCREDIT_REPLACEABLE` |
| L7 离线化 | `check_screening_offline` | 在线写路径做 judge 筛查 → `SCREENING_ONLINE` |

纪律：受控枚举 + 真 bool，字面串/整数伪装/partial 一律 `MLP.INVALID_INPUT`；短路不加权；中文锚点 `_A` 集中；四值边界固定；`MLP_SCORED` 不自封 GREEN；无 `all_passed`。

**验收**：selfcheck 14/14；跨 5 seed 全稳；`tests/test_memory_lifecycle_probe_20261203.py` 22 passed；相关既有（memory_curation/provenance/consolidation_governance/scope）合计 **66 passed 零回归**；token 真值 0；未注册 `_LAZY`。

## 5. RD-3 沉淀（不进判定）

1. **压缩不是免费的**——本仓"证据不删、口径替换"只保住了可恢复性，未保"未来查询所需证据"；MEMOIR 的 screening 提示：合并/摘要前要判答案相关证据是否还在。
2. **陈旧记忆是主动过程而非被动遗忘**——用后不归因 + exposure lock-in 会让高频记忆挤掉低频但关键的证据；这与 §4S308 process/content、§4S311 反馈保真互补。
3. **non-decreasing 是反直觉但重要的**——多会话记忆像 restless bandit，过早 decay 会抹掉休眠事实；本仓账本 append-only 正好天然满足"只增不减"，是纪律与论文收敛的又一点。
4. **置信度门防自信答错**——论文自承 verified self-feedback 仍需校准；本仓"自洽≠有效"再次同构。

## 6. 边界

未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
