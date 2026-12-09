# Safari 打靶：append-only + SHA 锁的保证边界（2026-12-09）

## 0. 选题与去重
承接本轮衍构体系 INV-2「只增不改」/ INV-3「Log 不可改写」与本仓 append-only 账本 + prereg SHA 锁的纪律，打靶其隐含前提：**append-only + 密码学承诺是否提供「可独立验证的不可篡改」保证**。
去重：仓内 `tamper` 提及均为文本级篡改检测（D1b 单段删除、canary_fp）与微软一句引述，均不涉及 append-only log 的结构性保证 / split-view 攻击——真增量。

## 1. 一手取证
- **IETF RFC 9162（Certificate Transparency v2.0）** txt + pdf 原始字节落盘（`a0e432ce…` / `f0fafb9e…`）；**RFC 6962**（v1.0）txt（`08fdf31c…`）。
- prereg `a3c26ccd…` 15:09:17Z 先于锚点分析锁定；引擎 **10/10 锚点、SHA 自洽、三注入自咬全抓**，`overall=true`。

## 2. 一手发现（逐字锚点）
**F1 — append-only 机制成立（对命题有利）**
> "The append-only property of each log is achieved using Merkle Trees" (A1)；"Merkle consistency proofs prove the append-only property of the tree" (A2)；leaf/node 域分离给出 "second preimage resistance" (A8)；CT 目标是 "publicly auditable, append-only, untrusted logs" (A10)。

**F2 — split-view 攻击（对我不利，核心）**
> "The log auditing mechanisms described in this document can be circumvented by a misbehaving log that shows different, inconsistent views of itself to different clients. Therefore, it is necessary to treat each log as a trusted third party. While mechanisms are being developed to address these shortcomings ... such mechanisms are outside the scope of this document." (A3/A4/A5)

即单靠 append-only + Merkle，**无法**防「对不同验证者展示不同视图」；规范一手承认必须把 log 当可信第三方。

**F3 — 补救靠 gossip，且未定义**
> append-only 违反由多客户端比较 STH 检测，"This technique, known as 'gossip', is an active area of research and not defined here" (A6)；违反证据是 "an STH with a root hash that does not match the one calculated from a copy of the log" (A7)。

## 3. 裁决 = REFINE
F1 命中但 F2/F3 强命中：机制成立，但「可独立验证的不可篡改」在 split-view 下需可信第三方或未定义的 gossip。命题方向对，范围须收窄：

| 命题原表述 | 收窄后 |
|---|---|
| append-only 账本 = 不可篡改 | append-only 提供**单视图内**只增不改、逐字节可验（与 Merkle consistency 同构，成立） |
| 单份账本 + SHA 锁即可独立验证 | 单份无法防 split-view；跨视图须**多副本对拍** |

**对本仓的有界映射**：本仓现有「冻结基线四份独立 SHA（kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / result `0f3ccb13`）+ 回源 blob 对拍 + append-only 账本」实际上**已部分承担 gossip 角色**——这是现有设计的隐含强项，应显式识别，而非新增机制。收窄表述为：**append-only + 多独立制品交叉对拍 = 单视图只增 + 跨视图可检出分叉**；保证边界在于「每个读账本者是否保有独立副本」。

## 4. 红线与验收
- CT 场景与本仓账本场景不同，映射有界；**不声称本仓存在 split-view 缺陷**（这是设计空间的理论边界）。
- verdict 三值 `GAP_INCONCLUSIVE/false/false`、内核 `b030e858`、宪法 `fe56291b`、权威态 `5f7a2584`、result `0f3ccb13` 全零漂移；E1 候选状态未改。
- 未编译门禁、未翻 verdict、未自封等级、六字段恒定、内核不联网。
