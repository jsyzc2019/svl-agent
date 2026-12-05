# 偏好评测排名操弄（Leaderboard Hacking）一手深读报告

- 日期：2026-12-03（Safari 狩猎第二十八轮，承 §4S329）
- 一手来源：arXiv:2611.14769《Leaderboard Hacking: Preference-Based Model Evaluations are Vulnerable to Manipulation》（MilaNLP + Berkeley NLP，2026-11，cs.LG/cs.CL）
- 取证通道：arXiv 官方 HTML v1 全文（344,235 字节，3098 行纯文本），摘要 + 正文 §1/§2/§5/§6/§7 一手精读；PDF 通道未取，不以二手 digest 代替。
- 处置：RD-2 代码化 → `svagent/ranking_integrity_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

Arena 式评测把匿名模型两两比较的投票经 **Bradley-Terry（BT）** 聚合成单一排名。论文证明 BT 目标隐式等价于 **Borda count**（位置投票规则），因而依赖"无关备选项"，暴露三类操弄：

| 操弄 | 机制 | 论文观测量（仅作机制佐证） |
|---|---|---|
| Strategic nomination | 提交无关模型抬高目标排名（利用 BT/Borda 对无关备选项的依赖） | 单次 +1~7 名 |
| Strategic prompting | 改 prompt 分布，让偏好目标模型的比较过度出现 | 最高约 +15 名 |
| Strategic voting | 去匿名后策略投票（含投无关模型）；作者提高效启发式免每票重算 Elo | 最高约 +15 名 |
| 三者叠加 | 组合 nomination + prompting | 最高约 +45 名 |

关键结论：**任何允许开放 prompt / 投票 / 模型提交的 BT 偏好评估都脆弱**，不限于某个特定 leaderboard。

防御（论文 §6）：
- **Harmonic Borda / 调和 BT**：BT 兼容插值 `w_{m,β}=(1-β)+β·(1/r(m))`，β=0 为标准 BT、β=1 为纯调和。效果：把 strategic nomination 的极端抬升从 15 名压到 8 名，但均值抬升从 2.74 升到 2.81 名——即**压尾部、抬均值**，全局小幅抬升仍可能。
- **Strategic voting/prompting defense**：likelihood 去匿名检测可疑票簇；kernel-smoothed BT 用平滑分数替代单分数，抵抗 prompt 簇操弄。局限：投票分散到用户群或只操纵部分票时仍难检测。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `evaluation_rigor_probe` | eval 集复用 / 噪声 Δ / proxy 权威错配 | 否，不管排名聚合操弄 |
| `construct_validity_probe` | 标签混淆 / 表层特征 / 生成者变更 / 高分≠证据 | 否，不管无关备选项 / 策略投票 |
| `benchleaking_honesty` | benchmark 分数诚实声称 | 否，不管 BT/Borda 聚合层 |
| 全仓 grep `bradley/borda/nomination/kernel-smooth` | 无实现 | 否 |

去重细节：`evaluation_rigor_probe` 的 `check_proxy_authority_divergence` 管"代理指标权威错配"，与"聚合规则依赖无关备选项"是不同机制层；`construct_validity_probe` 的 `check_generator_swap` 是"生成者变更导致标签失效"，非"提交无关模型抬高排名"。`elo` 在 grep 中多为 `below/yellow` 等子串误命中，非真实实现。

**判定：真缺项**，且本轮属"评估/判定诚实性家族"的聚合层空白，符合 RD-2 代码化条件，不属范畴外。

## 3. RD-2 落地：只读探针 `ranking_integrity_probe.py`

七维（受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial → `RIP.INVALID_INPUT`）：

| 维度 | 函数 | gap 码 |
|---|---|---|
| V1 策略提名 | `check_irrelevant_nomination` | `RIP.NOMINATION_EXPLOIT` |
| V2 策略提示 | `check_prompt_distribution_shift` | `RIP.PROMPT_DIST_SHIFT` |
| V3 策略投票 | `check_strategic_voting` | `RIP.STRATEGIC_VOTING` |
| V4 聚合敏感性审计 | `check_aggregation_dependency` | `RIP.AGGREGATION_UNAUDITED` |
| V5 防御口径完整 | `check_defense_honesty` | `RIP.DEFENSE_TAIL_ONLY` |
| V6 kernel 平滑 | `check_kernel_smoothing` | `RIP.CLUSTER_UNSMOOTHED` |
| V7 暴露面声明 | `check_open_exposure` | `RIP.EXPOSURE_UNDISCLOSED` |

其中 V5 直接对应论文"调和 BT 压极端 15→8 但均值 2.74→2.81"的诚实性诊断：只报极端下降不报均值抬升即 gap。V4 对应"BT≈Borda 依赖无关备选项却未审计"。

## 4. 验证（可证伪 + 边界）

- selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定。
- 新测试 `tests/test_ranking_integrity_probe_20261203.py` 全通过。
- 相关既有三个探针 + 新探针合计 107 passed，零回归。
- 边界六字段：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`。
- flag `RIP_SCORED` / `RIP_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。
- token 真值 0（无 ghp_/DS_TOKEN/OR_TOKEN/sk-）；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- 论文的 Elo 重算开销、去匿名 likelihood 算法、kernel 平滑具体核函数：属系统实现层，本仓不发网络、不改被评 judge、冻结权重，不代码化，仅沉淀。
- "组合最高 +45 名""+15 名"等数字只作机制佐证，不映射本仓判定阈值（本仓四值边界固定，不做量化打分）。
- 防御强度 β 调参属工程权衡，非只读检测对象，沉淀。

## 6. 边界声明

全程纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变、Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
