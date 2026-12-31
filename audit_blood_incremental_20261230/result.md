# Blood 增量影响面机制精研与消融（audit_blood_incremental_20261230）

> prereg 分析前锁：sha8 `ad4f71f2`；Tier-1 锚点 25 条（契约：原始字节精确子串且 count==1，见 `anchors_report.json`）；一手字节 6 份（dev 分支，SHA 见 prereg `probe_files_at_lock`）。advisor-only，不进判定链，不碰冻结面。

## 1. 对象实况（一手元数据）

- 仓库：anomalyco/blood，**26,461 星**，C 实现自举编译器，MIT，dev 分支，2026-12-30 当日仍在推送（251MB）。
- 定位：通用编程语言（编译到原生 + WASM），pre-alpha 0.0.28，官方明示「1.0 前不保证向后兼容」「所有权检查器有 known gaps」。
- 用户关注点对应其核心卖点：**Incremental checks**。

## 2. 机制重建（全部锚定一手字节）

### 2.1 两层加速：verdict 复用 + 可达性跳测

| 层 | 机制 | 一手锚点（摘要） |
|---|---|---|
| 检查层 | store 缓存每次检查的 verdict，磁盘编辑自动同步，`blood check` 复用先前结果 | 「`blood check` reuses earlier results」；「In Blood's own 3.6 million lines, checking a one-line change to a compiler function took about 0.2 seconds」 |
| 测试层 | 编译器静态知道**哪些测试能触达哪些定义**，未受影响测试直接跳过 | 「`blood test` skips tests whose results can't have changed」；「`blood test --list std.bytes.next_line` — the tests that reach a definition」 |

store 落在 `~/.cache/blood/v1/ws/<key>/f<format>/`（holds one checkout's store: results and compiled code），CI 里缓存 `BLOOD_CACHE_DIR` 恢复。

### 2.2 影响面判定的三条确定性通路

1. **按定义查测试**：`blood test --list <定义>` 列出触达该定义的测试——改动一个函数，立刻知道要跑哪几个测试。
2. **按目标查 1-hop callers**：非测试目标默认跑「同级 `*_tests.blood` + 1-hop callers」，无命中则自动放宽；放宽超过 500 个须显式 `--all-reaching`——影响面自动扩散但有人工闸门防过宽。
3. **反向查询**：`blood show NAME --callers`（谁在用它）、`blood map --deps`、`blood lint --dead`（列出无任何触达的定义）。

### 2.3 「跳过是可信的」依赖两个语言级前提（本消融关键）

- **显式服务声明**：`fn page_size() -> u64 needs { std.sys.Fs }`——函数声明自己用哪些外部服务，测试用 `provide { std.sys.MemFs }` 注入内存替身。
- **编译期服务解析**：「The compiler resolves service calls at compile time.」——调用图在编译期完全封闭，才有 sound skip（"can't have changed" 是逻辑保证，不是启发式）。

### 2.4 工作流分层（内环/外环纪律）

- 内环：edit → 跑覆盖改动的最小测试 → `check`/`lint` 只对改动路径。
- 外环（finish gate）：`blood check` + `blood lint` + `blood build`——**全量门禁仍在，只是不全量跑在每次编辑后**。
- 配套表：「改了单个函数体 → check FILE + test FILE；改了类型或所有权规则 → 最小示例 check + 该区域测试」——把影响面→动作的映射写成显式纪律。

## 3. 消融判定（对照本仓）

| 假设 | 判定 | 依据 |
|---|---|---|
| H1 跳过基于静态可达性 | **确认** | 锚点直证：--list 按 reach a definition、1-hop callers、checks reached code |
| H2 verdict 复用 0.2s | **确认（官方断言，未独立实测）** | README 自报数字；本次未安装运行（pre-alpha），如实记 OBSERVATIONAL |
| H3 可信跳过依赖语言级封闭调用图 | **确认（关键）** | needs/provide + 编译期服务解析是 Python 动态语言做不到的；coverage 级近似（testmon）是 best-effort，存在漏测 |
| H4 服务注入×可达性 = 快且可信内环 | **确认** | MemFs/Clock.Test/Stdio.Capture 等确定性替身，测试无外部依赖才可被 sound 跳过 |

**终判：GRADED_INDEPENDENT_INCREMENT** —— 机制为真且与本仓已有实践独立；可借鉴性分级：**机制思想可借鉴、门禁级直接移植不可行**（本仓 Python 动态语义无 sound skip 前提）。

## 4. 对本仓的可落地增量（advisor-only 提案，零自动采纳）

1. **KBL-B01 内环/外环分层**：日常内环用「改动文件的 import 闭包 + pytest -k」跑最小集；全量 pytest（13488 收集，约 16 分钟）保持为交付前 finish gate，不降格。对应 Blood 的 inner loop vs finish gate 分层，不必引入 sound skip 承诺。
2. **KBL-B02 失败追踪三件套**：pytest `--lf`（rerun last failures）/ `--durations`（slowest）对应 Blood `--failed`/`--slowest`/`--last`；`bt1_` replay token 与本仓红→绿见证的最小复现思想同构，可固化进 SHIFT_LEFT_PLAYBOOK。
3. **KBL-B03 边界警示**：Python 生态若引入 pytest-testmon 等 coverage tracing 选测，只能作内环加速提示，**不得**作为"未跑即安全"的门禁判据——与 Blood 的差距正是 H3：动态语言无封闭调用图。
4. **与本仓自进化主线互证**：上一轮 FocalRL 消融（GRADED_INDEPENDENT_INCREMENT）从评估侧指出 focal credit；Blood 从工程侧指出反馈延迟瓶颈（全量 16 分钟 vs 内环亚秒级）。两者共同支撑 WORK_ITEMS 北极星：缩短自进化迭代回路。

## 5. 诚实边界

- 未安装/运行 Blood 本体：0.2s 等性能数字全部为官方文档自报，未独立复测。
- 一手证据仅 dev 分支 6 个文件字节；编译器源码（compiler/）内部实现未逐行审读。
- pre-alpha：所有权检查器有官方声明的 known gaps；机制描述以 0.0.28 快照为准，可能变动。
