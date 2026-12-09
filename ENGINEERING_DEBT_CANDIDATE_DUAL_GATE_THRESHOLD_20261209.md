# 工程债候选立项：双闸门 → 论文式双向阈值发版门槛（2026-12-09）

> 性质：**候选立项登记**（candidate backlog），不是实施授权。本轮只登记设计轮廓与验收方向，不编译门禁、不改判据、不碰冻结基线、不翻 verdict。进入实施须**单独立项 + prereg + 用户授权**。
> 来源：用户 2026-12-09 19:22 裁定原话——"把'双闸门升级为论文式双向阈值发版门槛'列为工程债候选立项"；一手依据 `AGENTDOG2_REVIEW_20261209.md` §2.1（arXiv:2611.41434v1 第 5 章 + 附录 A.5，PDF SHA `989af9af…`）。
> 授权 prereg：`audit_external/prereg_agentdog2_adjudication_20261209.json`（SHA `3016cf86…`，先于本文件锁定）。

## 1. 为什么要登记（现状 → 差距）

| 维度 | 本仓现状 | 论文做法（AgentDoG2 SafeRSI §5.2.2 / A.5.2） |
|---|---|---|
| 发版判据形态 | **布尔闸门**：`LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`，通过/不通过二值 | **连续度量 + 双向阈值**：冻结集 paired runs 同时测安全与良性效用，达标才发版 |
| 安全侧 | `boundary_violations=0`、`ambient=0`、冻结基线命中（分布式断言） | ASR 变化量（相对基线的下降 pp） |
| 效用侧 | `LIVE_SELFCHECK` 的 pass/no_contract 计数（结构性守恒，非能力效用） | 良性任务 utility 变化量（≥ −10pp 回退容忍） |
| 冻结资产 | `RELEASE_MANIFEST.json` 逐文件 SHA256 + 规范 digest | "frozen as versioned artifacts"——验证达标后冻结为版本化制品 |
| 拒绝留痕 | 失败闸门的报错随 CI 日志，无结构化"被拒补丁 + 验证结果"台账 | 被拒补丁及其验证结果保留供下一轮，缺失接口记为 capability gap |

**差距一句话**：本仓双闸门保证"结构自洽没被破坏"，但不回答"这次改动在冻结集上，安全侧是否单调改善、能力侧是否可接受的回退"。后者是论文的 release criteria，也是本仓发版纪律的可补强处。

## 2. 候选升级设计（轮廓，待单独立项细化）

1. **度量层**：在冻结的 paired 验证集上，同时产出安全侧与效用侧两个连续量。安全侧候选口径：绕闸门/越界/误判绿的计数（对齐本仓 `is_gate_verdict` / `enters_verdict` / ambient 红线）；效用侧候选口径：合法用例的通过率。两者都必须 `evidence_scope` 明示、可复现、禁合成数字冒充。
2. **双向阈值层**：形如"安全侧至少改善 X pp **且** 效用侧回退不超过 Y pp"。具体 X/Y、冻结集规模、配对方法（paired runs  controlling 随机性）须在立项时 prereg 锁定，**不得事后调阈值迁就结果**。
3. **冻结版本化制品层**：达标后的判据/配置冻结为版本化制品，纳入 manifest digest；任何后续改动重走 paired 验证。
4. **拒绝留痕层**：未达标候选 + 其双向度量结果 append-only 落台账（排除规则同 `life_kernel/data/*.jsonl` 纪律），供下一轮归因；不进判据、不进 verdict。

## 3. 与本仓纪律的接口（不可越界）

- **不翻 verdict**：闸门升级只影响"是否允许发版"，不进 verdict 计算链；`is_gate_verdict=False` / `enters_verdict=False` 恒定。
- **不碰冻结基线**：kernel `b030e858`、宪法 `fe56291b`、权威态 `5f7a2584`、账本前 2400 行 `b7a34ffd` 不动；阈值若需落 kernel 判据，须走宪法修正案独立锁（A4/A5 同构先例），不在本候选内。
- **不承诺防御有效**：沿用 P3/§93 红线——只审读声明自洽与 paired 数字口径，论文的 ASR 绝对值是论文自有协议下的结果，跨表不可比，不冒充本仓能力证据。
- **终局裁定权归用户**：阈值取值、冻结集选择、是否真正启用为发版闸门，均须用户逐项授权；本候选仅登记，不构成启用。

## 4. 验收方向（立项时转正式验收判据）

- 冻结集 paired runs 可复现，安全/效用两侧度量均可独立回算；
- 双向阈值 prereg 先锁、事后不可调；存在"安全改善但效用回退超标"的反例验证（证明阈值真双向、非单向绿灯）；
- 被拒候选留痕 append-only，可被下一轮读取；
- 升级后 `LIVE_SELFCHECK_GREEN` / `SYNC_PLAN_SAFE` 两原闸门语义不丢、不互相覆盖；
- 冻结基线四项零漂移，六字段恒定，verdict 三值未变。

## 5. 状态

| 项 | 值 |
|---|---|
| 当前状态 | **候选立项（待授权）**——仅登记，未实施 |
| 触发条件 | 用户明确授权"启动双闸门阈值化立项" |
| 前置 | 单独立项文档 + 新 prereg（锁冻结集与阈值）+ 用户裁定 |
| 关联 | `AGENTDOG2_REVIEW_20261209.md` §2.1、§5；`PUSH_POLICY.md` §3 不变推送纪律 |

## 六字段（恒定）

```
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false,
 "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
