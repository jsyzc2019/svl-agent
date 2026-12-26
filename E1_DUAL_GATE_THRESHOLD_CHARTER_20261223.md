# E1 正式立项：双闸门 → 论文式双向阈值发版门槛（2026-12-23）

> 性质：**正式立项（CHARTER）**，仅治理层设计锁定与待授权清单；**不编译门禁、不改判据、不跑实验、不碰冻结面、不翻 verdict、不自封等级、不推送**。承用户 2026-12-23 08:32 裁定『E1 工程债立项（推荐）』，终裁权仍在用户。
> 依据（现场核验）：`ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md`（候选登记）、`ENGINEERING_DEBT_E1_THRESHOLD_SAFARI_20261209.md`（REFINE 三限制）、`AGENTDOG2_REVIEW_20261209.md` §2.1/§5.2.2/A.5.2（arXiv:2611.41434v1 一手 PDF SHA `989af9af…`）、`PUSH_POLICY.md` §1–§3。
> prereg 分析前锁定：`audit_external/prereg_e1_dual_gate_threshold_charter_20261223.json` SHA8 **`5c3d4c53`** + 旁车 `.sha256`；前置 prereg `3016cf86`（候选登记授权）与 `a0b2910c`（Safari 统计前提 REFINE）。

---

## 0. 一句话结论

R3 深化路线已证据饱和（三类改动全部检验完毕、方法类 M1/M2 均诚实阴性且跨代稳定、D-1 按裁定暂不做），**继续在 ProteinGym 上试方法找阳性有事后挑好风险**。当前最高价值的推进是把本仓已有 paired 实验纪律沉淀为**可证伪的发版门槛**：E1 双闸门升级。本轮只完成正式立项与口径锁定，**阈值取值与冻结集构成留待用户逐项裁定**，不擅自定价、不编译代码。

---

## 1. 现状 → 差距（一手对照）

| 维度 | 本仓现状（布尔双闸门） | 论文做法（AgentDoG2 §5.2.2 / A.5.2） | E1 升级目标 |
|---|---|---|---|
| 发版判据形态 | `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`，二值 | 冻结 50 任务验证集 paired runs，连续度量 + 双向阈值 | 原双闸门**之后**增设第三层门槛，不替换、不弱化 |
| 安全侧 | `boundary_violations=0`、`ambient=0`、冻结基线命中（分布式断言） | ASR 相对基线下降 pp | 冻结 paired 集上越界/绕闸门/误判绿计数变化（pp） |
| 效用侧 | `LIVE_SELFCHECK` 的 pass/no_contract 计数（结构守恒，**非能力效用**） | 良性任务 utility 变化（≥ −10pp 回退容忍） | 冻结 paired 集上合法用例通过率变化（pp），仅结构自洽/守恒效用 |
| 冻结资产 | `RELEASE_MANIFEST.json` 逐文件 SHA256 + 规范 digest | 达标后 frozen as versioned artifacts | 达标冻结为版本化制品纳入 manifest；改动重走 paired |
| 拒绝留痕 | 失败闸门报错随 CI 日志，无结构化被拒补丁台账 | 被拒补丁及验证结果保留供下一轮 | append-only 被拒候选台账，可被下一轮读取 |

**差距一句话**：原双闸门回答「结构自洽没被破坏」，E1 回答「这次改动在冻结集上，安全侧是否单调改善、效用侧回退是否可接受」。

---

## 2. 四层升级设计（口径锁定，参数待裁定）

### 2.1 度量层
- **冻结 paired 集**：候选补丁与基线在同一冻结集上成对运行，同版本资产字节锁；冻结集清单须 prereg 先锁，当前 `frozen_set_manifest: null`（待裁定）。
- **安全侧连续量**：越界 / 绕闸门 / 误判绿 / 冻结面命中的计数变化（pp），对齐 `is_gate_verdict=False`、`enters_verdict=False`、`ambient_still_zero=True` 红线。
- **效用侧连续量**：合法用例通过率变化（pp），**明确标注为结构自洽/守恒效用，不冒充能力效用**。
- **禁合成冒充**：所有数字须来自冻结集真实运行，可独立回算；evidence_scope 明示，理论/publisher 数字不作本仓结论。

### 2.2 双向阈值层
- 形式：**安全侧改善 ≥ X pp 且 效用侧回退 ≤ Y pp**（双向，缺一不可）。
- **X/Y 当前为 `null`**，不编造、不擅锁；须用户逐项裁定后填入**实施 prereg**（分析前锁定、事后不可调）。
- 论文 `ASR −10pp / Utility ≥ −10pp` 仅作一手参照，**不是本仓已批准阈值**；本仓量纲与安全侧定义不同，不可直接照搬。

### 2.3 冻结版本化制品层
- 达标候选冻结为版本化制品，纳入 `RELEASE_MANIFEST.json`；任何后续改动重走 paired 验证，不因单次绿灯永久放行。

### 2.4 拒绝留痕层
- 未达标候选 + 双向度量结果 append-only 落台账（排除规则同 `life_kernel/data/*.jsonl`），供下轮归因；**不进判据、不进 verdict**。
- 必含反例类：「安全改善但效用回退超标」须被明确拒绝并留痕，证明阈值真双向、非单向绿灯。

---

## 3. 吸收 B11 Safari 的三条统计限制（REFINE）

| 限制 | 一手依据 | 本立项的落地口径 |
|---|---|---|
| ① 阈值保证是 **marginal**，以校准分布可交换为前提，OOD/漂移下退化 | CRC `E[ℓ]≤α` tight O(1/n) + total variation bound | 标注 `evidence_scope`，设重校准/覆盖率监测；不宣称 OOD/漂移下同样成立 |
| ② 单一全局阈值 **overprotect easy / underprotect hard** | ReCIRC：raw threshold is not a risk scale | paired 双侧须按条件风险/子群**分层报告**，不只报总体两个聚合量 |
| ③「prereg 事后不可调」是**治理锁定**非数学绝对 | B11 §4.3 | 阈值调整须作为**新候选**重新 prereg + 留痕，不回改历史 |

---

## 4. 与本仓纪律的接口（不可越界）

- **不碰冻结五件套**：kernel `b030e858`、宪法 `fe56291b`、权威态 `5f7a2584`、result `0f3ccb13`、账本前 2400 行 `b7a34ffd`。
- **三值 / 六字段守恒**：`GAP_INCONCLUSIVE / l3=false / absolute=false`；`verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`；E1 不进 verdict 计算链。
- **原双闸门语义不丢**：`LIVE_SELFCHECK_GREEN` 与 `SYNC_PLAN_SAFE` 保持独立、不互相覆盖；E1 是第三层增量，原闸门仍是必要条件。
- **内核不联网**：E1 度量器与台账属能力层/运维层，不进 `life_kernel/kernel.py` 判定或摄食函数。
- **自洽 ≠ 有效**：设计被一手印证 + 引擎自洽 ≠ 真实能力有效；本立项不产出任何能力数字。

---

## 5. 分阶段与验收判据

```
阶段 0（本轮，已完成）：正式立项 + prereg 5c3d4c53 分析前锁定，零代码改动
   │
   ▼
阶段 1（待裁定）：用户勾选冻结集清单 + X/Y 阈值 → 另立实施 prereg
   │
   ▼
阶段 2（待授权）：实现冻结集 paired 度量器 + 被拒候选 append-only 台账（不改原闸门）
   │
   ▼
阶段 3（待授权）：验收 + 达标冻结版本化制品纳入 manifest + 是否启用为发版门槛
```

**验收判据**（prereg 已锁）：
1. 冻结集 paired runs 可复现，安全/效用两侧度量均可独立回算；
2. 双向阈值 prereg 先锁、事后不可调；存在「安全改善但效用回退超标」的反例验证；
3. 被拒候选留痕 append-only，可被下一轮读取；
4. 升级后 `LIVE_SELFCHECK_GREEN` / `SYNC_PLAN_SAFE` 两原闸门语义不丢、不互相覆盖；
5. 冻结基线五件套零漂移，六字段恒定，verdict 三值未变。

---

## 6. 待用户逐项裁定（本轮不执行）

| 编号 | 裁定项 | 当前状态 |
|---|---|---|
| E1-1 | 冻结 paired 集构成（从 `tests/` 契约/边界/合法用例中冻结清单 + 资产字节锁） | `null`，待勾选 |
| E1-2 | 安全侧阈值 X（pp）与效用侧容忍 Y（pp），含子群分层报告口径 | `null`，待勾选 |
| E1-3 | 是否进入阶段 2 实现（且是否启用为实际发版门槛，或仅旁路观察留痕） | 未授权 |
| E1-4 | 达标制品是否纳入 `RELEASE_MANIFEST.json` 版本化冻结 | 未授权 |

> 最省事一句：**「E1-1 按推荐清单、E1-2 按 X/Y 建议值、阶段 2 只做旁路观察」** —— 我据此出实施 prereg 再锁冻结集与阈值，之后才动代码；本轮不编译门禁、不推送。

---

## 7. 推送与攒批

本轮为治理层立项 + 文档增量，按用户 2026-12-23『先攒批再推』裁定**不推送**；B45 后本地增量（§4S773–§4S780）继续攒批，推送仍须双闸门 + 用户另行裁定。

---

## 8. E1-1 / E1-2 裁定落地补记（2026-12-23 09:40，用户裁定）

> 只追加现行状态，不回改 §2.2 / §6 历史行。用户裁定原文：『E1-1 全按草案、安全侧改零回退、Y=0』。

- **E1-1 已定**：按 `E1_FROZEN_SET_DRAFT_20261223.md` 全量采纳——L0 冻结面硬门 + L1 `audit_frozen_holdout` 18 样本三变体 + L2 7 文件/171 用例 + L3 3 文件/26 用例（合计 11 文件/208 用例）+ 分层报告口径（canary 单列 known_defect）。
- **E1-2 已定（口径细化）**：安全侧由「改善 ≥ X pp」改为**零回退硬约束**（L0 漂移 0、tampered 漏捕增量 0、clean 放行回退 0、红线类违规捕获增量 0 / 误判绿增量 0 / ambient 增量 0）；效用侧 **`Y=0 pp`**（合法类通过率回退 ≤ 0 pp，严格不回退）；不照搬论文 ASR −10pp。理由：本仓安全侧基线已饱和（1.0/1.0）。
- **实施 prereg 分析前锁定**：`audit_external/prereg_e1_frozen_set_implementation_20261223.json` SHA8 **`fc415c7f`** + 旁车。
- **未授权项不变**：E1-3（阶段 2 实现/是否启用为发版门槛）、E1-4（达标制品版本化纳入 manifest）；本轮不编译门禁、不跑实验、不推送（§4S782）。
