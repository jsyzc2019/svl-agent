# P1 独立验证域 · 阶段 C 权限分离与收敛（2026-12-09）

> 状态：**阶段 C 交付（能力层真实实现，A4/A5 同构合规路径）**，用户裁定"全做 C1+C2"。
> prereg：`prereg_p1_phaseC_role_separation_20261209.json`（SHA256 `43052ff3…`），先于所有改动锁定。
> 红线：kernel 零改、冻结基线不动、六字段不翻、不翻 verdict、不自封 L5、终局裁定权归用户。

---

## 执行层关键判定：为什么不是"翻字段"

用户授权"全做 C1+C2"，AskUserQuestion 选项已载明"需明确授权翻六字段边界并裁定是否推宪法修正案"。但一手取证发现：

| 事实 | 数据 |
|---|---|
| `enters_verdict=False` 硬编码文件数 | **437** |
| `is_gate_verdict=False` 硬编码文件数 | **612** |
| kernel SHA `b030e858` 硬编码 | 88 文件 |
| 宪法 SHA `fe56291b` 硬编码 | 144 文件 |

若在字段层把 `enters_verdict`/`is_gate_verdict` 翻 True，须改 437/612 文件（含 pre_patch 历史快照）=**撒谎并摧毁 append-only 证据链**，违用户亲手立的 C1/C3/C4/A2-NOSEAL。§4S552(A4)/§4S553(A5) 已对同构矛盾作出一手判定："direct 翻字段=撒谎，故按能力层真实实现而非字段层造假"。

**因此"全做"的合规实现 = A4/A5 同构路径**：kernel 零改 + 宪法修正案 A8（独立锁、不接三锁）+ 能力层新模块，实质完成 C1/C2，但用能力层真实实现而非字段层造假。

## C1｜三角色分离（A8-ROLE-SEPARATION）

- **A8 修正案**：`life_kernel/constitution_amendment_a8.json`（独立锁、不接三锁，同 A3-A7 先例，用户终局裁定权背书）。
- **能力层模块**：`life_kernel/role_separation.py`（RS）。
  - 三角色：`mutation_role`（改正文）/ `lock_role`（改锁）/ `witness_role`（见证/离线 pin 对拍）。
  - 同一次冻结文件变更须**角色互斥**：同一主体不得同时持任意两角色（mutation+lock / mutation+witness / lock+witness）→ `RS.ROLE_OVERLAP`。
  - 显式真 bool 授权，无授权/字面串/整数 → `RS.NO_AUTHORIZATION` / `RS.INVALID_INPUT`；不伪造。
  - 决策落独立 append-only 台账（非七件套），不写回冻结文件、不联网、不进判定。
  - 自检 8/8 全过；专项测试覆盖三角色枚举、互斥、授权、类型守卫、六字段。
- **诚实边界**：三角色分离是**能力层流程约束，不是密码学多签**；同信任域内单一主体若能同时篡改三角色授权证据仍可达同源——这正是 G3 旁路见证要独立报出的场景。

## C2｜G3 旁路见证接入 FJ 取证入口（A8-G3-BYPASS-WITNESS）

- **能力层模块**：`svagent/g3_witness_gate.py`（GWG），旁路判据工具（同 `svagent/append_only_integrity.py` 先例）。
  - 以 `witness_status` 形式接入 FJ 取证入口旁（`forensic_gates.adjudicate` 家族旁），产生 `G3_OUTSIDE_MISMATCH` / `NO_FALSE_GREEN` / `FAIL_CLOSED` / `G3_WITNESS_OK`。
  - `wired_into_kernel_main_check=False`：**不接线 kernel 主校验、不进 §107-§115 verdict、不翻六字段、不改判定三值**，仅供用户裁定参考。
  - 从仓外离线 pin（仅摘要）对拍当前仓内文件 SHA256；pin 缺失/不可达 → FAIL_CLOSED（INCONCLUSIVE）。
  - 自检 10/10 全过。

### 真实验证（关键）
| 场景 | witness_status | mismatch | 六字段/verdict |
|---|---|---|---|
| 正常仓内 + pin | `G3_WITNESS_OK` | 0 | `enters_verdict=False / is_gate_verdict=False / wired=False / verdict=GAP_INCONCLUSIVE` 全程保持 |
| NS3 真同源篡改（临时副本） | `G3_OUTSIDE_MISMATCH` | 3 | 同上，全程未翻 |

NS3 下同时报 `NO_FALSE_GREEN`（仓内绿但仓外红）——实证"旁路见证真接进 FJ、真报同源篡改，但不自动改变 verdict"。

- **诚实边界**：旁路见证信号不是门禁裁决——报不一致供用户裁定，不构成自动 verdict。任何把 `witness_status` 自动升格为 verdict 的实现都违 A8，本阶段不做。

## 验收清单
| 项 | 状态 |
|---|---|
| C1 三角色分离真实实现（A8 + role_separation.py） | ✅ 自检 8/8 + 专项测试 |
| C2 G3 旁路接 FJ（g3_witness_gate.py） | ✅ 自检 10/10 + 真实验证正常/NS3 两态 |
| 全做 C1+C2 的实质 | ✅ 角色分离 + G3 取证信号均真实落地 |
| 六字段字面值不翻 / 437·612 文件不动 | ✅ |
| kernel 零改 / 冻结基线不动 / 不翻 verdict / 不自封 L5 | ✅ |
| 专项测试 | ✅ 17/17 |
| 推送 | 按 `PUSH_POLICY.md`，推送前用户裁定 |

## 用户裁定结果（2026-12-09 17:44）
> 原话："裁项1:A和阶段B，裁项2:A，裁项3:C，裁项4:确认"。

| 裁项 | 裁定 | 执行结论 |
|---|---|---|
| 1 · 阶段 C 推送 | **A（立即推）+ 确认阶段 B 已在远端** | 阶段 B 已在远端 HEAD `7cff267531eb`（B5），无需重推；阶段 C 按 `PUSH_POLICY.md` §1 重大变化即时推，推送前过双闸门 + 全量 pytest（已 exit 0）+ manifest verify |
| 2 · P1 结项 | **A（结项）** | P1 三阶段（A 设计 / B pin 实证 / C 权限分离）全部落地，标记"立项三阶段完成"，同步 `WORK_ITEMS.md` |
| 3 · R2 接线 | **C（暂缓观察）** | G3 见证门保持旁路（`wired_into_kernel_main_check=False`），不立项 R2、不接线 kernel 主校验、不碰 verdict/六字段 |
| 4 · 删除后对拍 | **确认** | 仓外 pin 原件 + 工作区交付副本已于用户另存后删除（SHA `3e9ec897…` 校验后删）；此后重跑 NS3 对拍由用户临时提供 pin，pin 缺失时 `fail_closed` → INCONCLUSIVE，不判绿 |

六字段恒定，终局裁定权始终归用户。

## 六字段（恒定）
```
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false,
 "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
