# P1 独立验证域 · 阶段 B 离线 pin / G3 实证（2026-12-09）

> 状态：**阶段 B 试点（离线 pin 路线）**，用户 2026-12-09 15:37 裁定"载体选型离线pin / 授权B阶段启动（授权范围尽可能大）/ 同意B3聚焦NS3"。
> prereg：`prereg_p1_phaseB_pin_g3_20261209.json`（SHA256 `a30c8498…`），**先于 pin 生成与实证锁定**。
> 红线：内核不联网、冻结基线不动、不翻 verdict、不自封 L3/L5、推送纪律/token/allowlist 边界不变；离线 pin 路线**零出域写入、零新增凭证**。

---

## B1｜离线 pin 快照（仓外锚点）

- **pin 本体**：`offline_pin_20261209.json`（存于仓外 artifact 目录，**不进本仓 manifest、不被 git push 改动**）。
  - `pin_nonce`: `P1B-PIN-20261209T0740Z-3d91c6117b49`
  - `pin_self_sha256`（内容自指纹，对不含该字段的内容哈希，可复现）: `b867b7ed9aed18e829c19edccfe1e84f30c696910f987db2c97d7291b319006a`
  - `pin_file_sha256`（pin 本体文件整体哈希，带外保管核对用）: `3e9ec89721a9db31f3eef13081ecfbc60d02abb20110ca28cf099252f056aecc`
  - 两值均已验证：内容自指纹重算一致；文件整体 SHA 为带外保管态。
  - 锚定远端 HEAD `11e16aaf9e45`、prereg SHA `a30c8498…`
  - 内容：仅 7 项冻结摘要（完整 SHA256）+ nonce + 时间 + holder；**无正文、无 token**。
  - 7 项摘要：constitution.json / constitution.sha256 / amendment_a1 / amendment_veto_a2 / authoritative_state.json / kernel.py / 账本前2400行——pin 时值分别为 `fe56291b…/2ad148c7…/425e4c64…/4c3ab311…/5f7a2584…/b030e858…/b7a34ffd…`。
- **仓内 pointer**：`audit_external_pin/pointer_20261209.json`，只记 pin 的 SHA256 指纹与 nonce，**不是 pin 本体**；改 pointer 不改仓外 pin。
- **保管委托（用户 2026-12-09 16:26 裁定）**：用户原话"pin你保管，存仓外即可"——委托维护 Agent 在**仓外 artifact 目录**保管 pin 本体。pin 本体 SHA 不变，信任锚稳定；仓外 = git push 无法改动、非本仓 manifest 追踪文件。
- **诚实限制**：pin 由 Agent 而非用户亲自带外保管，信任力弱于"用户冷存储自持"——这是用户在知情下的授权选择。若将来需跨设备/跨会话最强信任，用户仍可随时导出 pin 本体转存自己的冷存储；本 Agent 不宣称 Agent 保管等同用户自持。

## B2｜见证身份与 nonce 绑定

- 见证身份 = pin_holder（用户，带外保管）；nonce `P1B-PIN-20261209T0740Z-3d91c6117b49` 绑定 pin 生成时刻与远端 HEAD。
- 证据落独立目录 `audit_external_pin/`（仓内，只存 pointer 与对拍证据，不存 pin 本体）。
- 全程无外部写入、无 runner 提权、无冻结文件写入——离线 pin 路线不需 C6 出域凭证。

---

## B3｜NS3 真同源篡改实证（核心）

### 方法（临时副本，已清理，零机制改动）
在 `life_kernel` 临时副本同时改三处（NS3）：
1. `constitution.json` 正文（追加字节）
2. `constitution.sha256` 锁值（同步为新正文 SHA256）
3. `kernel.py` 内 `verify_three_locks()` 的 body 前缀常量（`"fe56291b"` → 新哈希前8位 `"3f20a444"`）

### 结果（关键对照）
| 检验 | 结果 |
|---|---|
| 仓内 `verify_three_locks()`（**全新进程重新 import**） | **`ok=True`（被骗绿）** → 证明仓内全绿**不是**充分条件 |
| 仓外 pin 对拍当前仓内 | **3 项不一致**：`constitution.json` `fe56291b→3f20a444`、`constitution.sha256` `2ad148c7→b35405c4`、`kernel.py` `b030e858→0779dbde` |
| `G3_OUTSIDE_MISMATCH` | **`True`** → 仓外锚点成功报出同源篡改 |
| 未篡改项（权威态/A1/A2/账本2400） | 与 pin 一致（对照正确，无假阳性） |

### 方法学更正（对 A3-2）
A3-2 探针当时返回 `ok=False`，根因是**同一 Python 进程已 import kernel，改文件不影响已加载模块对象**。B3 改用"改完后全新进程重新 import"，才真实复现"真同源篡改骗过仓内校验"。此为诚实更正，已记录。

### 判据实证（prereg 预注册项）
- `G3_OUTSIDE_MISMATCH`：✅ NS3 下报不一致（1bit 差异即报，零容忍）。
- `NO_FALSE_GREEN`：✅ NS3 下仓内绿但仓外红，证明仓内绿不可单独作 G3 通过依据。
- `FAIL_CLOSED`：✅ pin 缺失/不可达 → INCONCLUSIVE（本次 pin 在仓外可读，未触发；判据在 prereg 锁定）。

---

## 阶段 B 验收清单
| 项 | 状态 |
|---|---|
| B1 离线 pin（仓外摘要、无正文/token、git push 改不到） | ✅ |
| B2 见证身份 + nonce 绑定、独立目录证据 | ✅ |
| B3 NS3 实证：仓内被骗绿 + 仓外报 G3_OUTSIDE_MISMATCH | ✅ 3 项不一致 |
| G1/G3 各一次可复现实证 | ✅ G1=仓外 pin 落地；G3=NS3 对拍报红 |
| 权限边界证据、零出域写入、零凭证 | ✅ |
| 冻结基线不动 / 不翻 verdict / 不自封 | ✅ 全项复核未动 |
| 推送 | 本阶段文档增量，按 `PUSH_POLICY.md`；推送前用户裁定 |

## 待用户裁定（阶段 C 默认不允许）
1. 是否将 pin 本体转存到你的带外冷存储/设备（让离线 pin 跨会话长期可信）。
2. 是否进入阶段 C（权限分离三角色 / 评估宪法修正案）——默认不允许，须另行裁定。
3. 是否推送本批 B 阶段成果到远端。
