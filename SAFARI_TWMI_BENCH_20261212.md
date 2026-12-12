# §4S633 Safari 报告：TWMI-Bench（arXiv:2612.13699 + 开源代码）

> 体裁：Safari 借鉴 · 机制代码化边界探针 · 候选非采用
> 日期：2026-12-12 · 一手源：`audit_twmi_bench_20261212/`（sources SHA `9369202b…` / prereg SHA `12f926b6…`，先于代码锁定）

## 0. 一句话结论

TWMI-Bench（AAAI 2027）的价值不在"又一个视觉基准"，而在它把**跨图操作依赖、大规模工具检索、灵活过程评测**三件常被忽略的事同时纳入评测；本轮把其中**可证伪的机制边界**编成只读探针 `twmi_bench_gate.py`，四类真空缺代码化、四类已覆盖项借用不重造，判据候选不进判定。

## 1. 一手取证

| 源 | 类型 | SHA 前缀 | 内容 |
|---|---|---|---|
| arXiv:2612.13699v1 abs | text_normalized | `3d213653` | 标题/9 作者/摘要全文/AAAI 2027 |
| arXiv HTML 方法章节 | text_normalized | `60b605cd` | 附录 D 三分量公式、等价容错、强/弱依赖、四协议、实验数字 |
| GitHub README | binary_exact | `c8c0f85e` | 目录结构/评测命令/judge 模型配置 |
| eval_final/intent/correctness (+code 两版) | binary_exact | `353b5338`/`90efa7e9`/`956b1af4`/`55d21130`/`690c4f4d` | 五个 LLM-as-judge 的真实评分实现 |
| registry.py / prepare.py | binary_exact | `0ae0f149`/`9b45cd7f` | 四协议注册表 / 任务目录构建 |

**降级如实标注**：arXiv HTML 全文直取（2.4MB）今日网络多次超时（1.15MB/886KB 中断），弃用完整 HTML，改以 WebFetch 提取的方法章节（标为 secondary）+ abs 页 + 官方源码双源核对公式。PDF 未取，不以二手充当一手。

## 2. 精研：核心机制与公式（论文 + 源码双源核对）

- **任务版图**：1,349 人工核验任务，8 能力类 / 34 子类；三档难度（Easy/Medium/Hard，中难占 80.36%）；强依赖（跨图联合/有序操作）vs 弱依赖（独立处理再聚合）近对半；4,123 张图、每实例 2–12 张；参考轨迹 1–15 步。
- **四协议**：Direct（原图直答）/ Tool（全 61 工具）/ Tool Search（10 默认工具 + 检索函数按需取其余）/ Code（自由图像程序）。
- **过程三分量**（附录 D）：
  - **IS** ∈ [0,3]：整体策略意图，judge 评估；
  - **SCS** = (1/T)Σ J_corr(c_t)，每步 J_corr ∈ {0,1}，judge 逐 call 二值判后取均值；
  - **SES** = 步数，直接计数（非 judge）；方向相反、不计入 CS；
  - **CS(x) = ½·(IS(x)/3 + SCS(x)) ∈ [0,1]**——IS 先按最大值 3 归一化再与 SCS 等权（源码 `eval_intent.py` 的 `0<=score<=3`、`eval_correctness.py` 的 `score in (0,1)` 与公式一致）。
- **等价容错**：每实例带专家参考轨迹 + 每步 intent + 灵活性注解（等价工具/可选步骤/许可重排）；刚性单参考会惩罚 crop↔zoom_in 等等价解。
- **非单调增益**：最强 GPT-5.4 Thinking 62.86%（Tool Search）；专用 TWI 模型 <29%；工具使 GPT-5.4 +11.16、Thyme −4.92；多数模型多图工具调用 <100 次 vs 专家 888。

## 3. BIA：比对 / 融优 / 聚优 / 消融

| 机制点 | 本仓已有判据 | 结论 |
|---|---|---|
| 等价操作 / 有效顺序容错 | `judge_invariance_probe`（换序不变 + 相似度≠质量等价）、`content_free_state_probe` | **借用**，不重造不变性判据 |
| judge 凭证路径化 / 不入仓 | `credential_boundary_integrity`（token 放置 + harness 盲）、darwin `--key` | **借用**，已完全覆盖 |
| 一手定位 / file+line+SHA 双键 | `evidence_chain._resolve_lock_target`、`knowledge_cycle.dedup` | **借用**，仅新增 task_id 降级语义 |
| 非单调增益 / 混淆隔离 | `contrastive_debias_probe`、`mechanism_increment_isolation` | **借用**，只判四协议齐备 |
| 多图依赖分层 + 跨图协调 | 无（全仓无 image/vision/tool 协调判据） | **真空缺 → 代码化 D1** |
| 过程三分量分离 + 量纲归一 | 仅 `plan_step_conflation_probe` 双分，无三分量与 IS/3 归一 | **部分覆盖 → 聚优 D2** |
| 参考轨迹降级键 task_id→(file,line) | 仅 file+line+SHA，无 task_id 优先链 | **部分覆盖 → 融优 D3** |
| 四协议 + tool_search + 非一致增益 | 无四协议本体判据 | **真空缺 → 代码化 D4** |

## 4. 机制代码化

新增 `svagent/twmi_bench_gate.py`（TWMI），四维 `check_d1–d4`：
- **D1** 依赖类型受控（STRONG/WEAK）、强依赖必须 joint_or_ordered、弱依赖允许独立后聚合、难度三档 + 交叉验证；
- **D2** 三分量分离、SES 必为 COUNTED、IS/SCS 必为 JUDGED、CS 归一等权（RAW_SUM→量纲错位红码）；
- **D3** task_id 优先→file+line 降级、灵活性注解必须、schema 版本门控、等价操作不得惩罚；
- **D4** 四协议受控集合（禁重复/自由串）、tool_search 默认+检索、增益非一致（universal 假设判红）、族内可比。

`audit` 短路取首红（D4→D3→D2→D1），verdict 恒 `GAP_INCONCLUSIVE`，六字段固定。**不进判定/门禁、不注册 `_LAZY`、不实现任何视觉工具或 judge、内核不联网不 spawn、无 `live_regression`**。75 项守卫测试全绿，selfcheck 55/55、live 13/13。

## 5. 诚实自咬（均不放水）

1. `d2_cs_not_average` 是不可达死码（COMPOSE_MODE 仅 NORMALIZED_EQUAL 合法，其余已被前置码覆盖）→ **删除死码与对应断言**，不假装可触发。
2. 判据自咬发现 D2/D4 的 `INVALID` 哨兵曾落到 ok → **补显式 INVALID 拒绝**（d2 四字段 + d4 三字段）。
3. `test_06` 断言 `IS/3` 字面在一手 markdown 不存在（渲染为 `IS(x)3`）→ 改断言一手真实语义串 `normalized by its maximum`（prereg 已锁不改）。

## 6. 轮次号刷新（本轮用户明确要求）

`status.py` 的 round 读 `LIVE_STATE_SNAPSHOT.json.live_round`，由 `build_readme_stats.py` 从账本最高 `<!-- §4S\d+ -->` 章节标记抽取。前几轮 append 只用普通 `> **§4Sxxx**` 文本、无标准标记，故 round 停在 `§4S630`。本轮账本 append 加 `<!-- §4S633 -->` 标准标记 → 快照 live_round 刷新为 `§4S633`。**冻结面（`authoritative_state.json` 5f7a2584 等）一律不动**。

## 7. 交付状态

- 守卫测试 75 passed；selfcheck 55/55、live 13/13；证据链四源 SHA 全自洽。
- 计数：probes 397→398、reports 384→385、cards 76 不变；计数测试按仓库惯例同步。
- 边界候选≠采用，是否进入任何路径终裁权归用户。
