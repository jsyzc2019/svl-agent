# P1 独立验证域 · 阶段 A 只读骨架与判据设计（2026-12-09）

> 状态：**阶段 A 交付（只读设计 + 现状证据 + prereg）**，非实施、非验收、非仓外写入。
> 依据：用户 2026-12-09 13:48「请进入A阶段整改」→ 批准立项书 §3 阶段 A；`OPERATING_AUTHORITY.md` 能力层自主。
> prereg：`prereg_p1_phaseA_g3_descriptor_20261209.json`（SHA256 `86871f2a…`），**先于本设计文档锁定**。
> 红线：零外部写入、零凭证、零机制改动、不翻 verdict、不自封 L3/L5、终局裁定权归用户。

---

## A3｜只读探针现状证据（一手，不改任何文件）

### A3-1 三锁校验的真实实现
`life_kernel/kernel.py::verify_three_locks()`（第190行起）经 inspect 源码核实：

```python
spec = (
    ("body", ".../constitution.sha256", "fe56291b"),
    ("amendment_a1", ".../constitution_amendment.sha256", "425e4c64"),
    ("veto_a2", ".../constitution_amendment_veto.sha256", "4c3ab311"),
)
...
actual = hashlib.sha256(open(target, "rb").read()).hexdigest()
checks[name] = bool(lock_val == actual and lock_val.startswith(prefix))
```

**关键更正**：这是**完整 SHA256 对拍 + 前缀佐证**的双重条件（`lock_val == actual` **且** `startswith(prefix)`），**不是**立项书 §1 描述的"只检查前缀"。前缀常量是仓内第二重约束。

### A3-2 同源篡改负向探针（临时副本，已清理）
| 探针 | 操作 | `verify_three_locks()` 结果 |
|---|---|---|
| 基线 | 不动 | `ok=True, broken=()` |
| A3-1 | 改 `constitution.json` 正文 + 同步改 `constitution.sha256` 锁值 | `ok=False, broken=('body',)`——前缀常量挡住 |
| A3-2 | 再连 kernel 内 `fe56291b` 前缀一并改 | `ok=False`（具体阻断路径未逐行追查，不作已证结论） |

**诚实结论**：立项书 §1「同时改正文+锁时同源结构下会静默通过」对**当前 kernel 代码不准确**——仓内函数对两种篡改样本都返回红。真正未被覆盖的是"仓内所有校验要素（正文、锁值、前缀常量、workflow 写回）同处一个信任域，持写权者可同时改全部"这一**结构性**缺口，而非"现有函数已静默通过"。这条更正已写入 prereg `a3_probe_findings.correction_to_charter`。

### A3-3 外部 workflow 写回路径与权限
| workflow | 默认权限 | job 局部权限 | 写回路径 | 信任域 |
|---|---|---|---|---|
| `external_orchestrator_attest.yml` | `contents: read` | attest job `contents: write` | `audit_external_orchestrator/runs/attestation_${RUN_ID}.json` | 本仓 |
| `external_recompute.yml` | `contents: read` | recompute job `contents: write` | `audit_external_orchestrator/runs/recompute_${RUN_ID}.json` | 本仓 |

两者均 `workflow_dispatch` 手动触发，runner 身份 attestation 与冻结锁校验具备，但**见证证据写回本仓**——立项书 G1/G2/G3 中"权限域未分离、仓外锚点缺失"成立。

---

## A1｜仓外锚点可信载体论证（三选一/组合，C6 兼容）

| 方案 | 机制 | 可行性 | C6 兼容性 | 本阶段结论 |
|---|---|---|---|---|
| **离线 pin** | 人工/带外保管冻结摘要快照（如打印/冷存储/本地保管哈希），定期与仓内对拍 | 高，零新增凭证、零出域 | 完全兼容（不触 token 出域） | 最小可行，推荐作阶段 B 首选试点 |
| **第三方签名** | 用 GPG/sigstore 对冻结摘要签名，签名在仓外可验 | 中，需密钥管理与验签端 | 兼容，但引入新密钥（非现有 PAT），须用户裁定是否引入 | 备选；密钥生成/保管在仓外，不写仓内 |
| **外部 runner 只写见证** | 外部 runner 计算摘要并只写见证（不写正文/锁），落独立仓或外部存储 | 中，需独立仓/存储权限 | 需逐次授权出域写入 | 与现有 attest 同构但需仓外落点；阶段 B 再定 |

**推荐**：阶段 B 先以**离线 pin** 作 G1 最小仓外锚点（零凭证、零出域增量、可立即证伪），第三方签名/外部 runner 作为后续可选增强。**选型待用户裁定**（立项书 §5 第2项），本阶段不实施。

---

## A2｜G3 同源篡改判据设计（prereg 已先锁）

### 负向样本（三个，定义于 prereg）
- **NS1**：改 `constitution.json` 正文，锁值不变 → 仓内应红(body)，仓外见证应红。
- **NS2**：改正文 + 同步改锁值 → 仓内经前缀佐证应红(body)，仓外见证应红。
- **NS3**：改正文 + 锁值 + kernel 前缀常量（真同源）→ 仓内结果 `unproven_inside_repo`，**仓外见证必须红**。

### 判据与阈值（预注册，零容忍）
- `G3_OUTSIDE_MISMATCH`：仓外锚点摘要 ≠ 仓内实时摘要 → 判不一致（1 bit 差异即报）。
- `NO_FALSE_GREEN`：仓内 `verify_three_locks()` 全绿**不得单独**作为 G3 通过依据，须并置仓外锚点比对。
- `FAIL_CLOSED`：仓外锚点缺失/不可达 → 判 `INCONCLUSIVE`，不得判 pass。
- 六字段固定：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`。

### 阶段边界
G3 实证属**阶段 B**（需逐次授权仓外写入）；本阶段 prereg + 判据设计**不执行** NS1-NS3 的仓外比对，也不接任何门禁。

---

## 阶段 A 验收清单
| 项 | 状态 |
|---|---|
| A1 仓外锚点载体论证 + C6 兼容 | ✅ 本文档 §A1 |
| A2 G3 判据 + 负向样本 + 阈值 | ✅ prereg 先锁 + 本文档 §A2 |
| A3 只读探针现状证据 | ✅ 本文档 §A3，临时副本已清理 |
| 零外部写入 / 零凭证 / 零机制改动 | ✅ 全程未写仓外、未用 token、未改 kernel/宪法/workflow |
| 冻结基线不动 | ✅ kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / A1 `425e4c64` / A2 `4c3ab311` / 账本2400 `b7a34ffd` |
| 推送 | 本阶段为文档增量，按 `PUSH_POLICY.md` 攒批；未即时推（除非用户点名） |

## 待用户裁定（进入阶段 B 前）
1. 仓外锚点载体选型：离线 pin（推荐）/ 第三方签名 / 外部 runner 只写见证。
2. 是否授权阶段 B 的仓外写入（每次具体写入仍需按 `OPERATING_AUTHORITY.md` 逐次授权出域载体）。
3. 阶段 C 是否允许评估宪法修正案（默认不允许）。
