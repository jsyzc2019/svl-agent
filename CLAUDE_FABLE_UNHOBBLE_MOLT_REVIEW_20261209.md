# 三份新材料借鉴研读：Fable 5.2 多智能体 / Unhobbling harnesses / MoLT

> 生成：2026-12-09 20:4x (GMT+8)　范围：能力层出域取料、防御性诚实审读　证据口径：`external_blog_and_paper_firsthand_publisher_reported`
> prereg：`audit_external/prereg_claude_fable_unhobble_molt_20261209.json` SHA `88f329d2…`（3 来源 SHA + 17 锚点 + 去重结论 + 红线 + 六字段，sidecar 校验 OK）
> 来源 SHA：`fable52.html` `07d64f39…`；`unhobble.html` `b2d3cada…`；`molt_abs.html` `07865292…`
> 边界：**不编译门禁、不翻 verdict、不碰冻结面、不训练模型、不把 publisher 数字当本仓能力证据、不引入概率化/连续 verdict**。属一般性借鉴，按 `PUSH_POLICY` §1 并入 B10 攒批，本轮不推（B9 已于 `c8383bbe87ae` 推送）。

## 去重结论先行（决定本轮记什么）

| 材料 | 仓内状态 | 本轮处理 |
|---|---|---|
| ① Fable 5.2 多智能体安全扩展 | **12-05 已一手精研并代码化**：`CLAUDE_FABLE_MULTIAGENT_DEEP_READ_20261205.md` + prereg `prereg_claude_fable_multiagent_20261205.json`，已落地 `dual_channel_monitor.py`（action-only 不看 CoT + 独立 CoT 通道）与 `identity_tag_integrity.py`（网关外绑身份）18/18、19/19 | **不重复**，仅增量确认（本轮原文细节与 12-05 报告一致，无新空缺点） |
| ② Unhobbling agent harnesses | `HARNESS_ADAPTER_DEEP_READ_20261208.md` 未覆盖其中的具体反模式（verification ritual / redundant review / narrow tools / boosters 等）——**真空缺** | 记真增量（但要害是"减法"，与本仓克制同构） |
| ③ Mixture-of-Loops Transformer | 仓内仅账本提过一次、无专文——**真空缺** | 记真增量（架构层，与本仓治理面无直接映射） |

---

## ① Fable 5.2：分层安全边界（增量确认，不重复代码化）

> 原文中心句："**no single layer of defense is sufficient to contain a team of agents**"，组合 sandboxing + real-time + offline monitoring 三层。

本轮一手读到、与 12-05 报告一致的关键点：

- **沙箱**：每 agent 独立 VM、无网络、唯一出口 pipe 到 gateway；只能推自己分支开 MR；DB 共享非特权角色、单 SQL 5 秒超时、256 MiB 写限；kernel lockdown 去除 loadable modules/kexec/raw memory/kernel probes；least privilege 移除 sudo、工具无法读写 agent loop。
- **身份外绑**：gateway 在沙箱外给每个请求打 agent 身份标签，防冒充。
- **双通道监控**：看 CoT + agent 间通信的监控在 red-team 分解攻击评测中检出全部 sabotage；**并行**跑 action-only 版本（不看 CoT），防 agent 推理"说服"监控放宽判定。本次实验实际只跑 action-only；阻断由人复核后才重启。
- **结果诚实**：百万级 tool calls 中无一条达到阻断阈值；用 CoT monitor + 今日 rubric 回放，仅一条（检查 root 权限）接近被阻断。
- **agent 行为**：1,000 agent / 28.7h 复现费马大定理形式化，1/3 输出 token、1/7 证明长度；lead 自建 5 张 SQL 表（announce/assign/notes/subtasks/landed）；47/60 语句早期被判 infeasible 但团队后来证明大部分；任务树 2,418 任务、10 层深。

**增量判断**：三条安全纪律（外绑身份 / action-only 独立通道 / 阻断需人复核）**已在 12-05 代码化为探针且判据一致**，本轮**不新增代码、不改探针**。数字仍一律不映射到本仓判定（本仓不跑 multi-agent，不承诺真有沙箱/监控在跑——"存在≠有效性"）。

## ② Unhobbling harnesses：harness 反模式（真增量）

> 原文中心句："harnesses need to balance *adding structure* with *getting out of Claude's way*"。随模型变强，**昨天的补丁是今天的反模式**——这条与本仓"能力层概括授权、不逐次裁定、不编译多余门禁"直接呼应。

**六类反模式与量化代价（support-desk toy benchmark，self-reported）**：

| 反模式 | 原文机制 | 量化 |
|---|---|---|
| Verification ritual | 强制"复核一遍"等仪式化指令（Opus 5 起模型已自查） | 每单成本 +23%，无性能增益 |
| Redundant review | 每个中间阶段/每次工具调用都加 reviewer | 每次调用加 reviewer +89% 成本，准确率无提升 |
| Reasoning scaffold | `<brainstorm>` 标签、think 工具（内置 interleaved thinking 后多余） | Opus 5.5 写推理指令甚至可能导致请求被拒 |
| Fixed process / narrow tools | 固定步骤、单一用途工具成为能力天花板 | Claude Code 删 80% system prompt 无评测损失；FLT 用通用 SQL 替代 Prove2Me 专用平台 |
| Mis-calibrated sub-agents | 强制派给专家 sub-agent（单 agent + skills 常更优） | 强制委派 fact-finding +55% 成本 |
| Hidden resource signals | 过小 token 预算、无时钟、IMPORTANT/MUST booster | 6k token 预算尾段只解决 41%（40k 为 100%）；booster +11% 成本 |

**作者总纲**：完成后按清晰 completion criteria 检查、把具体失败回传且限制重试；用 effort 而非 booster；给目标/原因/完成标准而非规定步骤；通用工具简单接口；按需委派而非强制；显示真实资源限制、保留硬限制但别设太小。作者提供的 `/doctor prompt-audit`、`/claude-api harness-audit` 审计命令：在 benchmark 中逐个人为植入反模式后审计，成本平均 −23%、准确率 +0.8 点——但作者自陈"patterns planted by ourselves, treat as illustrative"（自己种的因，仅示例）。

**与本仓同构 & 边界**：
- 同构：本仓 `OPERATING_AUTHORITY` 已确立"内核层不联网红线 + 能力层概括授权、不逐次裁定"，正是"别用固定流程绑住更强模型"的本仓版本；P1 三阶段完成后保持 G3 旁路不接线，也是"不把多余门禁编译进判据"。
- **反向警示（记下不照搬）**：论文的"移除复核仪式"针对**模型已自查且任务可自查**的场景；本仓的 prereg/双闸门/独立回源是**治理层可证伪纪律**，不是模型自查仪式，**不因这篇文章而删减**。两处 audit 命令的 −23% 是自植自测，不作能力证据。

## ③ MoLT：Mixture-of-Loops Transformer（真增量，纯架构）

> arXiv:2611.34923v1，11-25，华中科技大学 Lianghui Zhu 等；代码 github.com/hustvl/MoLT。

**核心机制**：循环 Transformer 共享层复用提表达但损效率；MoLT 的 MoLA 用 **KV 作为跨深度/跨循环的 selective memory**。两条路线：MoLT-R（loop residual，保留 residual stream、跨循环读 local KV，偏表达）与 MoLT-KV（从 embedding 重启、读当前循环 local KV + 前序循环 early-position memory KV，偏效率，消除同位置跨循环依赖）。配 loop forcing 并行训练，解锁**超出训练循环 horizon 的单次遍历 MoL decoding**。U-MoLT 把 memory 构造与 prediction readout 分离、跳过无用 decoder 遍历且不改预测。

**数字（publisher-reported）**：400B token 预训练，U-MoLT 在 700M/1.5B dense 与 3B MoE 上超 OLMo3——700M validation CE token efficiency 1.7×、3B MoE 10 域困惑度 −0.75 / 10 任务准确率 +2.1pp；Qwen3.5-0.8B 100B token 继续预训练 11 域 CE 全降、均值 1.4× token efficiency；推理 S-size（~113M）MoL-Hybrid-2 匹配非循环 OLMo3 延迟 996.6 vs 1,000.6 ms。

**与本仓关系**：架构/效率层研究，**与本仓治理面（冻结基线、六字段、verdict 三值、独立验证域）无直接映射**，不借鉴进判据。唯一认识论旁证："跨深度/跨循环选择性复用记忆"是模型内部结构叙事，与本仓"外部账本 append-only 可追溯"是不同层——不混谈、不互相背书。

## 四、处置

- ①已代码化部分本轮**零改动**（不重复探针、不改 `dual_channel_monitor.py` / `identity_tag_integrity.py`）；②只记反模式清单与"减法"总纲，作为 `OPERATING_AUTHORITY` 的同构旁证，不删减本仓治理纪律；③纯架构记录，不进判据。
- 不编译门禁、不改判据、不碰冻结基线（kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / 账本 2400 行 `b7a34ffd`）、verdict 三值未动、127 既有六字段文件未改、ambient 恒 0、未自封等级、未训练模型。
- 研读笔记并入 **B10 待推**（一般性借鉴文档增量，攒批不即时推）；B9 已于 `c8383bbe87ae` 推送并 15/15 blob 回源 MATCH、冻结基线复核零漂移。终裁权归用户。

### 六字段声明
```json
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false, "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
