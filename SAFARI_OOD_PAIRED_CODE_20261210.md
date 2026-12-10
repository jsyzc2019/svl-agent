# Safari 第三轮 · 借鉴项机制代码化（2026-12-10）

> 用户指令："继续来一轮safari，记得借鉴项不能仅落纸头要机制代码化。"
> 与前两轮（abs 纸面映射）的分水岭：本轮把上一轮借鉴的 RSI-PDEbench 方法论**编译为可运行代码**，而非只写同构映射表。
> 纪律：出域概括授权（allowlist 只读 GET + SHA 留痕）；prereg 先锁；一手/二手分级；自洽≠有效；不编译门禁、不碰冻结面、不翻 verdict、不进 verdict；内核层不联网；终裁权在用户。

## 1. 新增取证（全文 HTML，abs→全文深化）

取 RSI-PDEbench（arXiv:2611.14949v2）**全文 HTML**（336661 字节，SHA `fe6d74ae…`，egress 留痕）拿到 abs 没有的可编译机制细节：

> "requires **at least one gained pass, no lost pass, no newly broken execution or constraint/resource failure, and at most a 25% error increase** for cases passing in both programs" —— 非对称双向门控。

> "Accepted (P, π, M) carry into the next round ... **a rejection returns its L2 errors and reasons**" —— 接受/拒绝都留痕回执。

> "**Establishing improvement of the controller itself would require equal-budget paired continuations** from the same starting solver and memory." —— 论文自承控制器改进未证（诚实边界）。

严格去重：全文是同论文 abs（§4S582 已用）的深化，如实标注；`capability_release_gate`（评估/发布分离）、`bidirectional_calibration_guard`（文本统计双向带）、`trajectory_paired_discrimination_probe`（轨迹判别力）均非此门控，全仓 grep gained-pass/no-lost 零命中 → 真空。

## 2. 代码化产物（从纸面到机制）

| artifact | SHA256 前缀 | 作用 |
|---|---|---|
| `svagent/paired_release_gate.py` | `f648ffef…` | PRG 探针：7 类门控（净增≥1 / 零丢失 / 零新增破坏 / 双侧误差增幅≤25% / 拒绝留回执 / 阈值 prereg 先锁 / 控制器不自封） |
| `tests/test_paired_release_gate_20261210.py` | `262c1b19…` | 21 项守卫测试 |

- 补充 prereg `6355a41e…` **先锁两份 artifact SHA**，防事后掉包；独立文件追加，不回改 §4S582 已锁 prereg。
- 探针纯只读：受控枚举 + 真 bool/数值（字面串/bool 伪装一律 `PRG.INVALID_INPUT`）；六字段固定；flag `PRG_SCORED` 不自封 GREEN；`selfcheck` 20/20、`live_shots` GREEN；**不注册 `_LAZY`、不定义 `live_regression`**（`_LAZY` 恒 279）。

## 3. 同构映射（外部一手 → 本仓代码，非逐字引用）

| RSI-PDEbench 一手规则 | PRG 代码 | 对接在办项 |
|---|---|---|
| at least one gained pass | `check_net_gain` G1 | R3-2 paired 双侧 |
| no lost pass | `check_no_lost_pass` G2 | E1 效用回退侧 |
| no newly broken execution | `check_no_new_break` G3 | E1 安全侧守恒 |
| at most 25% error increase | `check_regression_cap` G4 | E1 双向阈值 Y pp |
| rejection returns L2 errors and reasons | `check_reject_reason` G5 | E1 拒绝留痕层 |
| 阈值 prereg 先锁（本仓纪律 + 论文"无任意加权阈值"） | `check_threshold_prereg` G6a | E1 prereg 先锁 |
| equal-budget paired continuations 才证控制器改进 | `check_controller_honesty` G6b | 本仓不自封 L3/L5 |

## 4. 两次"锚点 miss → 改工具不放水"（如实记录）

1. **探针 selfcheck bool 断言写错**：`lost=1.0`（合法 float）被误当伪装测，应测 `lost=True`。改断言 + 补 `float_num_ok` 正例，未放水。
2. **测试三处不准**：`newly_broken=1.5` 是合法数值（改用 `True`）；对轻量 `check_*` 误查六字段（六字段只在 audit/selfcheck/live）；账本 hash 用 `split` 而非 `readline`（改复用 status.py 口径）。均改测试不放水。
3. **代码化引擎字符串匹配过严**：匹配 "21 passed" 但该 pytest 配置无汇总行 → 改正则接受 `21 点+100%`，未改判据。

## 5. 验证裁决

`engine_code.py`：8 项检查全过 → **CODE_INTEGRATED**；`engine.py`（§4S582 三命题）仍 DEFENDED。
- 代码 artifact SHA 与补充 prereg 一致、selfcheck 20/20、live GREEN、守卫 21 passed、`_LAZY=279`、六字段固定、冻结面 5 项零漂移。

## 6. 诚实边界

- 探针是**候选机制明示**，不编译进生产门禁、不改判据、不进 verdict、不翻三值；进入 E1/R3-2 实施须单独立项 + prereg + 用户授权。
- 探针 selfcheck/live 全绿 ≠ 真实任务有效（自洽≠有效）；25% cap 是 RSI 默认值，本仓阈值取值未授权、未启用。
- 全文数字（106.5–181.9% / 46.9% / 25%）仅背景不采信为本仓结论；跨域（PDE→Agent 治理）只印证方法论方向。
- 末次全量 pytest 确认零回归见账本 §4S583。终局裁定权在用户。
