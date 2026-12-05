# QCon 上海 2026《以 Agentic Infra 技术实践支撑词元工厂持续演进》深读借鉴

> 阅读规则：§4S290 RD-1～RD-5。阅读日期 2026-12-02。零外链／零 script／零 token。
> 判定三值、`Ambient=0`、不自封 L5、删仓否决权、权威口径 `0.6831` 均未动。

## 〇、一手定位与证据分级（RD-4）

| 来源 | 性质 | 采信级别 |
|---|---|---|
| QCon 官方议题页 `qcon.infoq.cn/2026/shanghai/presentation/7362` | 会议官方页，**仅议题预告摘要**，无 PPT/实录附件（"PPT下载"是导航菜单非实际文件） | S1-预告；只作主题定位，不作机制证据 |
| **演讲方官网图文实录** `infinigence-ai.com/news-updates/248.html` | **演讲方一手发布**《无问芯穹戴国浩：Agentic Infra 时代的 Token 供给需要引入 RSI 的"增长加速度"》，含演讲全文 + 幻灯片表格（Table 4 TTFT / Table 8 BCR） | **本次精研一手主体（S1）** |
| InfoQ 收官报道 `infoq.cn/article/0C1Wgt7N9NzM6KjHSFeA`（2026-10-26） | 第三方会议报道，独立复述演讲要点 | S2 交叉佐证，用于确认机制非官网单方措辞 |
| 微信转载版 | 二手 | 不采信数字，仅线索 |

**重要限定**：演讲中所有性能数字（29.77x/31.26x/15.20x 加速、663/672、98.7%、0.53 美元、64.7% 降本、10.6x、92.2%、97.6% 训练效率、推理成本降 10 倍等）均为**演讲方自报、无公开可复现口径、无第三方复现**，按 RD-3 一律标注"自报数字，不进本仓判定、不采信为事实"。本报告的借鉴对象是**机制与观点**，不是这些数字。

## 一、高价值机制清单 × 本仓对照（RD-1）

| # | 演讲机制（一手原文要点） | 本仓对应 | 判定 |
|---|---|---|---|
| 1 | "**反馈本身不会自动带来增长加速度**。关键在于，每一轮经过验证的改进，都应成为下一轮优化的起点，而不是让系统反复从相同状态重新开始。" | 本仓有 `rsi_claim_audit_honesty`（改进真实性四维）、`recursive_gain_probe`（任务同一性/反馈源/可采纳空间）、`generational_evidence_audit`（版本可回滚/先评估后传播），但**无"反馈→加速度"声明层 carry-forward 判定** | **真缺项 → RD-2 代码化** |
| 2 | "在满足质量约束的前提下最小化端到端成本……单位可验证任务成本" | 本仓 `claim_rigor_probe`（不超范围外推）、`evaluation_rigor_probe`（代理≠权威）覆盖"声明边界"，但**无"成本降而质量约束失守"的显式体检** | **真缺项 → RD-2 代码化** |
| 3 | "智能系统的改进对象，正从生成轨迹扩展到 **Workflow 与 Agent 自身**"；遗传算法选择/交叉/变异搜索候选 Workflow，以真实硬件编译结果+计算正确性+实测性能筛选 | 本仓 `self_evolving.py`（generator/verifier/redteam/calibrator/archivist + compounding）、`skill_admission_calibration.py` 已覆盖"自身改进 + 采纳校准" | 已覆盖，RD-3 沉淀（外部印证，非新机制） |
| 4 | "以自适应工作流组织多智能体协作……形式化验证反馈驱动迭代 + 跨任务知识复用" | 本仓 `recursive_gain_probe.check_feedback_source_grounding`、`rsi_claim_audit_honesty.selection_unused_eval`、`invariant_probe.check_feedback_source_separation` 已覆盖反馈源留痕与未选择任务评估 | 已覆盖，RD-3 沉淀 |
| 5 | PDD 三级分离式推理架构（Prefill–Relay Decode–Main Decode）、DLite 投机推理（去草稿侧历史 KV Cache）、FlashDecoding++/FlashOverlap/Semi-PD、软硬协同 | 纯系统/芯片层优化，与本仓"判定/证据纪律"是**范畴错误** | RD-3 沉淀（不代码化） |
| 6 | APXInf 端侧推理引擎（Python 接口 + Rust 运行时 + 专用算子库），Agent 自动搜算子 | 同上，范畴错误；"Agent 参与系统优化"层面与 #3 同构已覆盖 | RD-3 沉淀 |
| 7 | "Supplied 2.0 / 规模×效率 / 增长加速度 / 供给曲线与指数需求同阶" | 商业叙事与愿景，无判据、无 oracle | RD-3 沉淀（不可代码化） |

## 二、代码化产出（RD-2）

**新探针** `svagent/feedback_compounding_probe.py`（只读、不进判定、不注册 `_LAZY`、不读 key、不发网络、不写外部）。四维受控体检，入参必须真 bool，字面串 `"yes"`/`1` 一律 `fcp_.INVALID_INPUT`：

| 函数 | 检出 GAP | 对应演讲原文 |
|---|---|---|
| `check_feedback_not_acceleration` | `FEEDBACK_WITHOUT_CARRY`：有反馈 + 声称加速度，但验证改进未传承 | "反馈本身不会自动带来增长加速度……成为下一轮起点" |
| `check_no_restart_claim` | `RESTART_NOT_RECURSIVE`：声称递归却每轮同状态重启且无传承 | "而不是让系统反复从相同状态重新开始" |
| `check_verified_becomes_baseline` | `VERIFIED_NOT_CARRIED`：改进已验证却未成为下一轮起点 | "每一轮经过验证的改进，都应成为下一轮优化的起点" |
| `check_quality_constrained_cost` | `COST_WITHOUT_QUALITY`：成本降但质量约束失守 | "满足质量约束的前提下最小化端到端成本" |

- `audit()` 汇总多维 GAP；`selfcheck()` 13/13 可证伪（验证能检出反例，非"声明干净"）。
- **边界四值固定**：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True`；不自封 GREEN、不自封 L5。
- **与既有探针边界**（不重复造轮子）：`generational_evidence_audit` 管证据代际有效性、`rsi_claim_audit_honesty` 管改进真实性四维、`recursive_gain_probe` 管任务同一性/反馈源/可采纳空间；本模块只管"反馈→加速度"链条上的 carry-forward 状态传承与质量约束。

## 三、RD-3 举证沉淀（为何不可代码化）

- **#5/#6 系统与芯片层优化**（PDD/DLite/APXInf/FlashDecoding++）：范畴错误——本仓是判定与证据纪律工程，不含推理引擎/调度器，无可校验对象。
- **#7 商业愿景与增长叙事**：无判据、无 oracle、无失败条件，无法构造可证伪体检。
- **#1/#2 中embedding的遗传算法 Workflow 搜索、跨任务知识复用**：已有 `self_evolving` / `skill_admission_calibration` 覆盖其可判定部分，不重复。

## 四、验收

- 新测试 `tests/test_feedback_compounding_probe_20261202.py`：**18 passed**。
- 探针 selfcheck：**13/13**，`flag=FEED_COMPOUND_PROBE_SCORED`（SCORED 非 GREEN 自封）。
- 全量相关回归（feedback + recursive_gain + rsi + generational + secondary）：**130 passed** 零回归。
- token 真值 0 命中；报告零外链／零 script／零 token。
- 判定三值 `GAP_INCONCLUSIVE`/`consumed=False`/`is_gate_verdict=False`、`Ambient=0`、不自封 L5、删仓否决权、权威口径 `0.6831` 均未动。
