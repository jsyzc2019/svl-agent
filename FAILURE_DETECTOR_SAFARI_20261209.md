# Safari 打靶：心跳 watchdog 固定阈值判据的理论前提

> 日期：2026-12-09（UTC 23:04）｜类型：自主域外调研（Safari）｜裁决：**REFINE**
> 纪律：一手取证、prereg 先锁 SHA、严格去重、不碰冻结面、不编译门禁、六字段固定。

---

## 〇、结论先行

本仓 watchdog 用**固定 3h 阈值 + 二值 trust/suspect** 判定心跳停滞。本轮拿两篇 A 级一手（Chandra-Toueg JACM 1996 + φ-accrual SRDS 2004）打靶其前提，结论：

> **固定阈值判据是工程折中，不是可靠真相。** 分布式系统理论（FLP 谱系）一手证明：在异步/弱同步下，"进程崩溃"与"进程极慢"**不可区分**；任何失败检测只能在**完整性**（真死最终被发现）与**准确性**（不误报慢拍）之间权衡，无法同时最强。

判 **REFINE**（非 OVERTHROW）：本仓 watchdog 的 3h 阈值 + 外部 dispatch 唤醒 + 多副本对拍，恰好符合理论给出的"最终稳定即可、以工程补偿换取可用性"的可行路径——但 **3h 单一阈值本身必须标注为工程折中**，不宣称它能可靠区分真死与慢拍。

---

## 一、去重与选题

- 仓内已有 `HEARTBEAT_PEER_MECHANISMS_DEEP_READ_20261203.md`（他方心跳**运维机制**检索）与 `prereg_l2_heartbeat_observable_20261130.json`（心跳可观测性），但均为"怎么做"的工程检索。
- `failure detector` / `φ-accrual` / `Chandra-Toueg` / `completeness-accuracy` / `怀疑度` **全仓 0 命中**——本轮打的是**理论前提**，是真增量。
- 扣题：本仓刚闭环 §4S 心跳看门狗 dispatch（3h 阈值告警 + 外部 runner 唤醒），正是打靶对象。

---

## 二、一手取证（prereg 先锁）

| 一手源 | 形态 | SHA256 | 说明 |
|---|---|---|---|
| Chandra & Toueg, *Unreliable Failure Detectors for Reliable Distributed Systems*, JACM 1996 | PDF 43 页 | `f2c4b22a…` | 完整性/准确性二属性、不可区分性、超时实现的理论边界 |
| Hayashibara et al., *The φ Accrual Failure Detector*, SRDS 2004 | PDF 16 页 | `2bee16cd…` | 布尔→连续怀疑度、保守/激进权衡、强完整性/最终强准确性 |
| Hayashibara, *Accrual Failure Detectors*, JAIST report | PDF 4 页 | `8f355a4c…` | 连续怀疑度概念精炼版 |

- prereg `ce44b220…` 于 **23:04:47Z** 锁定，先于系统性锚点分析。
- 核验引擎：**11/11 逐字锚点命中**、三源 PDF SHA 自洽、prereg sidecar 自洽、**三注入自咬全抓**（篡改来源/锚点/prereg 均被抓），`overall=True`。

---

## 三、三问裁决

### F1 · 不可区分性（命中 · 对我不利的核心）
- Chandra-Toueg 一手把失败检测刻画为两个属性：**completeness**（每个崩溃进程最终被怀疑）与 **accuracy**（正确进程不被永久怀疑）；不可能性根源原文：*"determining whether a process has actually crashed or is only very slow"*。
- 超时实现在异步系统下 *"does not implement a failure detector with the properties of ◇W"*——无界过早超时可反复加/删怀疑列表，破坏准确性。
- φ-accrual 复述：*"failed process cannot be distinguished from a very slow one"*。
- **读法**：固定阈值无法可靠区分真死/慢拍，这是**理论不可能性**，不是本仓实现缺陷。

### F2 · 权衡与布尔局限（命中）
- φ-accrual 一手：*"there exists an inherent tradeoff between (1) conservative failure detection ... and (2) aggressive failure detection"*。
- 布尔 trust/suspect *"difficult to meet the requirements of several distributed applications"*；解法是连续怀疑度，随时间 *"accrue ... and tend toward infinity"*，阈值交应用自设。
- Chandra-Toueg 实践建议：超时须 *"set very conservatively: Premature time-outs are costly"*。
- **读法**：固定阈值（本仓 3h）是**检测延迟 ↔ 误报率**的工程折中，不是可靠真相。

### F3 · 保证范围与有界映射（命中）
- φ-accrual：强完整性/最终强准确性均为 *"there is a time after which ..."* 形式——**最终稳定即可，非瞬时准确**。
- Chandra-Toueg：实践不要求永久准确性，只需 *"sufficiently long"* 稳定期。
- 本仓现状：外部 dispatch 唤醒（补 completeness）+ 四份独立冻结 SHA + 回源 blob 对拍（补 accuracy/一致性）——与理论的可行路径一致。
- **读法**：保证范围收窄为"最终稳定 + 工程补偿"，3h 阈值须标注语义边界。

---

## 四、有界映射（落到本仓）

1. **语义收窄**：watchdog 3h 阈值在 `PUSH_POLICY.md` / 巡检语境中应表述为"工程折中的停滞告警阈值"，而非"可靠判定心跳已死"。
2. **保留补偿**：外部 dispatch 唤醒 + 多副本对拍是本仓对 completeness/accuracy 权衡的合理工程补偿，与 Chandra-Toueg "最终稳定即可"一致——**不改动现有机制**。
3. **不越界**：本仓是单 runner 调度场景，非纯异步分布式共识；理论不可能性**不等于**本仓已存在误判缺陷；不声称、不编译门禁、不翻 verdict。

---

## 五、红线与验收

- 判定三值 `GAP_INCONCLUSIVE / false / false`；内核 `b030e858`、宪法 `fe56291b`、权威态 `5f7a2584`、result `0f3ccb13` **零漂移**。
- 六字段恒定：不进判定链、不消费元数据、不自封 L5、Ambient 恒 0。
- 一手论文数字与理论均为外部 A 级来源，不作本仓能力证据；内核不联网（Safari 属能力层域外检索）。

---

## 六、交付物

- 研读笔记：本文件
- 裁决：`audit_external/safari_failure_detector_20261209/result.json`
- 预注册：`audit_external/prereg_safari_failure_detector_20261209.json`（+ `.sha256`）
- 一手原文与引擎：`audit_external/safari_failure_detector_20261209/`（3 PDF + 3 txt + engine.py + engine_result.json）
