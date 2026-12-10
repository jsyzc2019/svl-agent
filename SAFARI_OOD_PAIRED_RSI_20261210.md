# Safari 自主验证 R3-2/E1 在办项方法论 · OOD paired（2026-12-10）

> 用户指令："你继续safari。"
> 纪律：出域属概括授权（allowlist 内只读 GET + SHA 留痕）；prereg 分析前锁 SHA；一手/二手分级；publisher 数字不采信；自洽≠有效；不编译门禁、不碰冻结面、不翻 verdict；R3-2/E1 仍为排期/候选占位不实施；内核层不联网；终裁权在用户。
> 与前两轮错位：验证效率之后，本轮转向**在办工作项的方法论印证**——R3-2 OOD paired 验证设计 与 E1 双向阈值发版门槛。

## 1. 过程亮点：一次真实的"锚点 miss → 改工具不放水"

- 首轮据 API feed 的**位置**把 RSI-PDEbench 摘要错配到 `arXiv:2611.41119`。
- WebFetch 一手 abs 逐字核对发现 `2611.41119` 实为数学论文《Transience of a balanced excited random walk》——**锚点 miss**。
- 按纪律不放水、不沿用错误 ID：改用标题精确查询 `ti:"RSI-PDEbench"`（totalResults=1）定位真 ID **`2611.14949v2`**，重新去重（命中 0）、重新取料留痕（SHA `5ac02b9e…`）、重新取 abs 逐字原文。
- 这次自纠本身就是本仓"一手取证 / 不靠位置推断 / 锚点 miss 改工具"纪律的实证——与只报告"结果全绿"相比，过程可审计性更高。

## 2. 内部在办项锚点（本地，先于出域）

| 在办项 | 状态 | 关键设计 |
|---|---|---|
| R3-2 OOD paired | 排期占位（未实施） | 同机制 OOD 隔离 held-out 冻结集 / paired 双侧 / 自改对照 / 三角色旁证 |
| E1 双向阈值门槛 | 工程债候选（待授权） | 冻结 paired 两连续量 / 双向阈值 prereg 先锁 / 冻结版本化制品 / 拒绝留痕 |

## 3. 出域取证（prereg `5d0a73d3682a` 分析前锁定，含错配如实记录）

一手源：**arXiv:2611.14949v2 RSI-PDEbench**（S1，abs 逐字 SHA `4b1d8d73…`，取料留痕 SHA `5ac02b9e…`）。逐字锚点：

- OOD 隔离："**Hard-OOD** tests challenging out-of-distribution generalization to **unseen equation templates and shifted coefficient ranges**"；"especially under **noise and distribution shifts**"；"a benchmark of **1,001 cases spanning 42 equation templates**"。
- paired 双侧："**improves the pass rate** averaged across the four models by 106.5–181.9% relative to single-run baselines"；"**while reducing total recorded model calls by 46.9%** across the 12 model-setting pairs"；"Across the three settings"。
- 验证门控："applies a **validation gate to policy and memory updates**"；"a **recursively self-improving agent harness**"；"the potential of **validated recursive self-improvement**"。

三命题：
- **P1**：严格 OOD 隔离 held-out 评估 ⟷ R3-2 "同机制 OOD 隔离 held-out 冻结集"。
- **P2**：paired 双侧同报效果与代价 ⟷ E1 "冻结集 paired 两连续量" / R3-2 "paired 双侧"。
- **P3**：validation gate 约束 policy/memory 更新 ⟷ E1 "双向阈值先锁 + 拒绝留痕 + 冻结版本化制品"。

## 4. 确定性引擎裁决

`audit_external/safari_ood_paired_rsi_20261210/engine.py`：9 条同构映射（P1=3/P2=3/P3=3）+ 三注入自咬。
- 首跑即 **DEFENDED**：abs 逐字锚点预核对充分，未降任何阈值。`all_pass=true`；prereg SHA 自洽；一手 SHA 自洽；三注入（外部清空/内部清空/伪造映射）全抓。

## 5. 同构映射（外部一手 → 本仓在办项，非逐字引用）

| 外部一手 | 本仓在办项 | 命题 |
|---|---|---|
| Hard-OOD / unseen templates / shifted ranges | R3-2 同机制 OOD 隔离 held-out 冻结集 | P1 |
| noise and distribution shifts / 1001 cases 42 templates | R3-2 外部固定 benchmark + 冻结集 + 自改对照 | P1 |
| pass rate ↑ 且 model calls ↓（paired 双侧） | E1 冻结集 paired 同测安全/效用两连续量 | P2 |
| baseline / native harness 对照 | AGENTDOG2 paired runs 双侧 ASR+utility | P2 |
| validation gate on policy/memory updates | E1 达标冻结版本化制品 + 双向阈值 | P3 |
| recursively self-improving harness | 归因→补丁→成对验证→冻结发版闭环 | P3 |
| validated recursive self-improvement | E1 被拒候选 append-only 留痕供下轮 | P3 |

## 6. 诚实边界

- 一手锚点来自 WebFetch abs 原文；本仓在办项为**同构映射非逐字引用**；RSI-PDEbench 是 **PDE 科学计算域**，与 AgentDoG2（安全对齐）、本仓治理**不同域**，只印证方法论收敛方向，**不声称能力等同**。
- RSI 自报"pass rate +106.5–181.9%""calls −46.9%" **仅背景不采信为本仓结论**（不同任务/协议，作者未声称可横比）。
- R3-2 / E1 仍为**排期占位 / 候选**，本轮不实施、不启用、不编译门禁；进入实施须单独立项 + prereg + 授权。
- 自洽≠有效：三命题被外部一手印证 + 引擎自洽，不等于本仓阈值化门槛在真实任务上有效。首跑 DEFENDED 由三注入自咬保证判据完整性，不等于永不返工。
- 未碰冻结面、未翻 verdict、不声称本仓有缺陷、内核层不联网。终局裁定权在用户。
