# MemT-1.0 官方开源仓库深读：记忆快照完整性纪律

> 仓库：github.com/MemTensor/MemT-1.0，HEAD `4b08b5d54072`（pushed 2026-11-20）
> 取证：GitHub Trees API 全树 176 条 `truncated=False` + raw 源码精读（未认证 API 限流后改授权 token，仅内存读取不回显）
> 一手源码：`models/common/snapshot_identity.py`、`runtime/snapshots.py`、`runtime/admission.py`、`client/session.py`
> 日期：2026-12-03　纪律：SESSION_HANDOFF §4S290 RD-1～RD-5；四值/六字段边界；token 真值 0

---

## 0. 为什么需要第二遍（论文 vs 仓库）

上一轮（`MEMT_NATIVE_EVOLUTION_DEEP_READ_20261203.md`）只读了论文，落地了 **MNE** 探针——检查"设计声明了守恒纪律"（有界递归/固定状态/轨迹隔离）。用户提示"这篇文献在github开源了"，于是补做仓库精研：论文正文只写"persistent state remains constant / trajectory-specific memory states"，**真正的代码层纪律藏在实现里**——快照怎么存、怎么校验、怎么恢复、失败怎么处理。这是"设计声明 ≠ 持久化完整性"的另一个范畴。

## 1. 源码一手机制清单（7 条硬纪律）

| # | 源码位置 | 一手机制 | 纪律语义 |
|---|---|---|---|
| S1 | `snapshot_identity.py` | SHA-256 绑定 backbone 配置 + memt 参数 + codec + `chat_template` + 完整 `get_vocab()`；注释强调 "Reproduce that serialization, rather than hashing raw JSON or the engine adapter" | 身份必须是模型+编码+模板+词表联合，非任意 JSON 哈希 |
| S2 | `snapshots.py::snapshot_path` | 目录必须配置；文件名 `[A-Za-z0-9_.-]{1,MAX}\.safetensors` 白名单且不得以 `.` 开头；`resolve()` 后目标不得是符号链接 | 防目录穿越/符号链接逃逸 |
| S3 | `snapshots.py::save_memory` | tempfile + fsync 文件 + `os.link`（非 replace）+ fsync 目录 + finally unlink；注释 "An automatically allocated key must never replace an existing file" | 原子发布 + 不覆盖已存在文件 |
| S4 | `snapshots.py::load_memory` | metadata 精确等于 `{format, identity}`；层键集合精确等于 `pool.storage`；dtype==FP32、shape 精确匹配、`isfinite().all()` | 层集合/形状/有限值三重拒收 |
| S5 | `snapshots.py::load_snapshot` 注释 | "validate before changing the candidate state" | 先完整校验，再改候选状态 |
| S6 | `client/session.py` | 客户端 `chat_format.identity` 必须等于服务端 `snapshot_identity`；tools 唯一函数名；pending tool 时禁止下一轮；bool 参数拒绝伪装 | 跨端身份一致 + 输入边界 |
| S7 | `runtime/admission.py` | 写权重/缓存端点在 MemT 会话下 409；CapacityError→429、SessionError→409、ValueError→400、其他→503 且 "recover session before reuse" | 错误分类受控，未知失败不冒称成功 |

## 2. 本仓对照（RD-2）

### 2.1 已覆盖，不重复
- **MNE 探针**（`memory_native_evolution_probe.py`）：架构层"设计声明守恒"，本轮检查"持久化/恢复的机械校验"——互补不重叠。
- `memory_provenance_honesty.py`：记忆**内容**来源诚实，非快照**文件**完整性。
- 全仓 grep 零命中：`snapshot identity` / `符号链接` / `isfinite` / `chat_template 词表哈希` / `capacity error` / `layer set mismatch` / `精确 shape`——确证 S1～S7 为真缺项。

### 2.2 真缺项，已代码化

落地 `svagent/memory_snapshot_integrity_probe.py`（MSI 七维只读探针）：

| 维度 | 检查函数 | FAIL 码 |
|---|---|---|
| V1 身份绑定 | `check_identity_bound` | `MSI.IDENTITY_UNBOUND`（绑定要素 <4） |
| V2 路径白名单 | `check_path_scrubbed` | `MSI.PATH_UNSCRUBBED`（无白名单或未拒符号链接） |
| V3 原子不覆盖 | `check_atomic_no_overwrite` | `MSI.DESTRUCTIVE_OVERWRITE` |
| V4 schema 精确 | `check_schema_exact` | `MSI.SCHEMA_MISMATCH` |
| V5 有限值 | `check_finite_enforced` | `MSI.NONFINITE_ACCEPTED` |
| V6 先验后改 | `check_validate_before_mutate` | `MSI.MUTATE_BEFORE_VALIDATE` |
| V7 跨端身份一致 | `check_client_server_identity` | `MSI.CLIENT_SERVER_IDENTITY_MISMATCH` |

纪律：真 bool + 非负 int + 受控枚举 `yes/no/partial`；字面串/整数伪装 bool、`partial` 伪装枚举、负 int 一律 `MSI.INVALID_INPUT`；短路返回不事后加权；中文锚点 `_A` 集中；六字段边界固定；flag `MSI_SCORED`/`MSI_PROBE_SCORED` 不自封 GREEN；无 `all_passed`。

### 2.3 范畴外，沉淀知识不代码化（RD-3 逐条举证）
- `safetensors`/`torch`/`fsync`/SGLang 的具体 API：本仓无对应对象。
- HTTP 状态码 429/409/400/503 及端点路径：协议实现细节，映射进判定会 GT 错位。
- 具体哈希算法（SHA-256）、MAX_SNAPSHOT_NAME_LENGTH 数值、模型参数量：实现常数，只借布尔纪律语义。

## 3. 验收记录（RD-5）

| 项 | 结果 |
|---|---|
| AST 解析 | OK |
| selfcheck（seed 0/1/2/42/random） | 5/5 全 `MSI_PROBE_SCORED`，15/15 |
| MSI 新测试 | 24 项全绿 |
| 近邻回归（MSI+MNE+SIG+EDG） | 105 项零回归 |
| flag 唯一性 | `MSI_SCORED`/`MSI_PROBE_SCORED` 全仓唯一，213 个 scored 字面量零跨文件重复 |
| 六字段精确核验 | selfcheck + audit 逐项 `is` 比对全对 |

---

## 4. 最值得借鉴的一条

**S3 + S5 合起来是"状态持久化的最小可信契约"**：自动生成的 key 绝不覆盖既有文件（原子发布），且先验后改（失败不留半写入）。把它与本仓既有的 append-only 纪律对照——账本 append-only 是"证据不删"，快照不覆盖是"状态不丢"，两者是同一条元数据完整性原则在**账本层**与**状态层**的两个投影。

终局裁定权在用户；本探针不进判定、不自封、不改权威态。
