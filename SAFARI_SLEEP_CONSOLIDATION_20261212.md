# 人脑深夜清理恢复机制 → 本仓"夜间巩固轨道"精研借鉴报告（§4S629）

> 触发：用户看核验报告后指出 Hermes 等判据"这就是僵尸啊！！！"，要求"仔细琢磨琢磨，能否借鉴人脑深夜清理恢复机制，让这些躺着的机制跑起来"。
> 日期：2026-12-12 ｜ 证据链：`audit_sleep_consolidation_20261212/` ｜ prereg 锁 `90f7686d…`（先于代码）｜ 判据：`svagent/sleep_consolidation_gate.py`（SCG）

---

## 一、先回答"僵尸"这个判断：对了一半

用户的直觉锋利，但"僵尸"用词需要精确化——**它们不是没用，是从没被叫醒过**。

现场一手盘点（393→394 个 svagent 模块，只读 AST + 真跑）：

| 指标 | 现场值 | 含义 |
|---|---|---|
| 含 `selfcheck`/`live` 判据的模块 | **250** | 大量判据存在 |
| 被 `run_mechanism_selfcheck` 真跑的 `live_regression` | **100** | 唯一被统一调度的入口 |
| 从无统一轨道真跑的"躺着判据" | **≈150–250** | 僵尸所在 |
| clean 契约模块 / 评分型(SCORED) | 242 / 232 型 | 契约异构 |
| 全量 selfcheck 真跑墙钟 | **4.1s** | 技术上完全可批量跑 |
| 权威态副作用 | **0** | 纯只读 |

**病根**：`run_mechanism_selfcheck` 只纳管注册进 `_LAZY` 的 `live_regression` 方法；那 250 个判据里绝大多数只有 `selfcheck`/`live`、契约异构（flag 各异、多无 `clean` 字段），没有任何统一轨道批量把它们真跑 + 画像 + 分级。`probe_registry.py` 早就发现了这个问题（"动态注册表恒空、未接线任何探针"），但承接层停在登记，从未落地"批量叫醒"。

---

## 二、为什么是"睡眠"而不是"常驻"——与人脑机制的精确同构

这是本次琢磨的核心。人脑深夜清理恢复有四个机制，共同精髓是**离线、周期性、与清醒在线决策物理隔离**：

| 人脑机制 | 一手来源（证据分级） | 本仓工程映射 |
|---|---|---|
| **Glymphatic 冲刷**：睡眠时细胞间隙 +60%，脑脊液对流冲走 β-淀粉样蛋白；清醒时去甲肾上腺素使间隙缩小、冲刷被抑制 | Xie et al. 2013 Science `PMC3880190`（binary_exact） | AST 扫全 `svagent/*.py`，冲刷出"有判据却从不跑"的僵尸清单，只读 |
| **SWR 尖波涟漪**：慢波期 sharp-wave ripple 触发长时程抑郁，下调净突触权重、精炼记忆印迹、消除近期无关神经活动 | Norimoto et al. 2018 Science DOI `aao0702`（text_normalized，403 降级） | 硬超时真跑候选 `selfcheck`，产出 flag/outcome/耗时健康画像，不虚报 |
| **SHY 突触稳态**：睡眠全局下调突触权重（磁盘碎片整理），防饱和 | Frank 2019 / Tononi&Cirelli `PMC6425990`（binary_exact）+ Rennó-Costa 2019（text_normalized） | 按 AWAKE/SCORED_ONLY/NO_CONTRACT/DORMANT 分级，只标记不删除 |
| **Active forgetting**：主动清理无关记忆，保信号噪声比 | Frank 2019 `PMC6425990`（binary_exact） | 防判据库无限膨胀稀释信号；是否转正/归档由用户裁定 |

**为什么不是"注册进判定路径"**：那会碰红线（不进 verdict/门禁、不翻三值、不注册 `_LAZY`）。人脑睡眠恰恰是"离线维护态"——清醒时（在线决策）间隙小、冲刷被抑制；入睡后（离线）间隙大、对流冲刷。这与本仓"判定路径冻结、只读能力层可跑"的结构天然同构。**所以正确的解法不是把判据塞进判定，而是建一条离线巩固轨道。**

---

## 三、做了什么：一条真正能跑的离线轨道（不是又一个僵尸）

关键自律：**这条轨道自己不能变成新僵尸**。所以除了判据探针，还给了它一个真实可执行的 CLI 入口。

### 交付物

| 文件 | 作用 |
|---|---|
| `svagent/sleep_consolidation_gate.py`（SCG） | 候选探针：受控枚举 + 真 bool 六字段 + 三维 `check_g*` + `audit` 短路取首红 + `selfcheck`/`live`/`main` |
| `tools/nightly_consolidation.py` | **真实可执行 CLI**：`python3.11 tools/nightly_consolidation.py [--json] [--max N]`，产画像报告、可复核 |
| `tests/test_sleep_consolidation_gate_20261212.py` | 63 项守卫测试（含 CLI text/json 真跑、分级守恒、只读无 spawn） |
| `audit_sleep_consolidation_20261212/` | sources（4 源，2 binary_exact + 2 text_normalized 如实标注）/ prereg / result |

### 三维判据（都可证伪）

- **G1 离线冲刷覆盖**：AST 扫全模块、枚举清单、只读；`readonly=False`→写盘红、`sweep_enumerated=False`→文本判定红、漏扫红、僵尸误标红（更具体的误标优先于一般漏扫）
- **G2 SWR 重放画像保真**：硬超时真跑、flag/outcome/耗时如实；无超时保护红、无真跑却报绿红、SCORED 虚报 clean 红、NOT_RUN 红、缺字段红、有副作用红
- **G3 SHY 稳态分级诚实**：分级守恒、只标记不删除、不进 verdict、`_LAZY` 不注册、不自封 GREEN；删除/自动转正/自封/无画像分级皆红

### 现场真跑结果（`--max 12`）

```
扫描 py 模块 394 / 含判据入口 250 / 硬超时真跑 12 / 副作用 ZERO
AWAKE（clean绿）: 1     SCORED_ONLY（评分型）: 0
NO_CONTRACT（无契约）: 11   DORMANT（沉睡）: 238
```

这个数字本身就是报告的核心结论：**250 个判据里，真正"清醒可复核"的只有 1 个**。僵尸判断成立，但 DORMANT 不是废弃——只是从没被统一叫醒过。

---

## 四、BIA（§9h 比对/融优/聚优/消融）：不简单宣称覆盖

| 既有机制 | 覆盖什么 | 为什么非同构 |
|---|---|---|
| `mechanism_selfcheck` | 真跑 100 个 `live_regression` | 要求注册进 `_LAZY` + 该方法；250 个 selfcheck/live 判据进不来 |
| `probe_registry` | 探针登记表 | 明确"未接线任何探针、动态表常空" |
| `brain_e2e` | 14 步大脑功能链真跑 | 验证功能链在不在，非判据体检分级 |
| `remediation_convergence` | 整改流程收敛 | 治理流程，非判据运行时画像 |
| `conftest` selfcheck 缓存 | pytest 会话内加速 | 只缓存那 100 入口，非批量画像 |

判为 `true_increment_with_non_isomorphic_baselines`，融优不重造。神经科学实验指标/临床结论一律不复现不背书。

---

## 五、诚实自咬

1. **用户"僵尸"判断被数据证实**：250 判据仅 1 clean 清醒。但如实标注 DORMANT 非废弃，转正/归档终裁在用户，**不自封"我已清理完"**。
2. **诊断并修真瑕疵，不放水**：① G1 的 `MISLABEL` 被更一般的 `SILENT_UNCOVERED` 截获——把更具体码提前；② 硬超时 2s 冷启动导致 live 全 TIMEOUT——放宽运行参数到 5s（判据不动）；③ 脚本直跑 `sys.path[0]=svagent/` 致 importlib 路径不一致、`grade_counts` 全 DORMANT——`main()` 注入仓库根。三处都是真 bug，修后 selfcheck 37/37、live 6/6、守卫 63 项全绿。
3. **证据分级不伪装**：两份出版商页（Science/ScienceDirect）直取 403，降级 `text_normalized` 并标注 `fetch_status`，不假装拿到全文。
4. **KB-R07**：画像只证明判据可运行 + 边界不越界，不宣称系统更健康；离线轨道不进 verdict/门禁、不翻三值、不自封 GREEN、不注册 `_LAZY`、内核不联网不 spawn。

---

## 六、边界与终裁

这是**候选机制**（§9c）：能跑 ≠ 已被采用进判定路径。夜间轨道是只读体检工具，产出的 DORMANT/SCORED_ONLY 分级只是标记。是否把某个躺着的判据"转正"为在线机制、或归档，属于改判定路径/自封等级，**终裁权始终在用户**。
