# 夜间巩固轨道转正（OCP）报告 · 2026-12-12

## 0. 用户裁定与范围确认

用户看上轮核验报告后指出"这就是僵尸啊"，要求借鉴人脑深夜清理机制让躺着的判据跑起来；本轮进一步裁定 **"我认为应当转正"**。经确认，转正目标层 = **轨道常态运行**（红线内让轨道真正周期性跑起来，不进判定路径）。

> 关键区分：**轨道常态运行 ≠ 判据进判定**。前者是"周期性被真实触发做只读体检"，后者要翻三值/进门禁，是红线。本次只做前者。

## 1. 病根回顾（§4S629 现场一手）

| 指标 | 现场值 |
|---|---|
| 含 `selfcheck`/`live` 判据模块 | 250 |
| 被统一 runner 真跑的 `live_regression` | 100 |
| 从无轨道批量真跑的躺着判据 | ≈150 |
| 全量 selfcheck 真跑墙钟 / 副作用 | 4.1s / 0 |

上轮交付了 `nightly_consolidation.py` CLI + SCG 探针，但仍是"手动 CLI 候选"——用户希望它**真正常态跑起来**，而非又一个躺着的工具。

## 2. 转正做了什么（三条动作，全在红线内）

| 动作 | 实现 | 红线核验 |
|---|---|---|
| **P1 常态接线** | `status.py --consolidate` 只读旁路（在 args.deep 前 return、AST 确认无 `do_quick()` 调用）；`nightly_consolidation.py --persist` 真跑+落盘 | 旁路不落盘、不改 do_quick 退出码语义；status.py 仍无写盘/联网/spawn 字面 |
| **P2 保真不改** | 只改"何时/由谁触发"，不改 SCG 体检本体：硬超时真跑、flag/outcome/耗时如实、四档守恒、verdict 恒 GAP_INCONCLUSIVE | 台账每条内嵌六字段 sidecar；现场 1/0/7/243 与 1/0/11/239 均守恒 |
| **P3 不升格** | OCP 探针刻意无 `live_regression`、不注册 `_LAZY`；AST 自检无联网/spawn；三值未动；DORMANT 只标记不删除 | 个案转正/归档终裁权在用户 |

### 台账落盘的关键设计

台账落 `life_kernel/data/consolidation_log.jsonl`——与 `sync_via_api.py` / `release_manifest.py` 的 `LEDGER_RE` **同源排除**：

- 运行轨道**不破坏** QUICK、manifest、推送（实测 OCP 落盘后 manifest 的 added/changed 列表**不含**台账文件）
- append-only（实测行数 1→2 递增，不覆盖历史）
- 每条自带六字段 sidecar + verdict，供 OCP 探针现场核验

## 三、真跑证据

| 项 | 结果 |
|---|---|
| OCP selfcheck / live | 43/43、10/10 全绿 |
| 守卫测试 | 57 项全绿（含注释自命中修正：旁路检测改 AST 调用节点） |
| CLI persist | AWAKE/SCORED/NO_CONTRACT/DORMANT = 1/0/7/243（max8），append 生效 |
| status --consolidate | 1/0/11/239，零落盘，verdict GAP_INCONCLUSIVE |
| LEDGER_RE 排除 | manifest added/changed 不含台账；`--quick` 落盘前后仅因本轮新代码 RED（重建后回绿） |

## 四、诚实自咬

1. **首轮 live 自命中**：用源码字面串检测"本探针无 live_regression/无联网"，检测字面串命中自己 → 改 AST 解析（复用上轮 docstring 自命中教训），不放水。
2. **守卫 test_27 自命中**：用文本查旁路分支无 `do_quick`，被注释"不调用 do_quick"字面命中 → 改 AST 查 Call 节点，不放水。
3. **QUICK 一度 RED**：新增/改动 4 文件未重建 manifest；台账本身未入 added/changed（印证排除生效），重建后回绿。

## 五、边界与终裁

- §9c 候选≠落盘采用：**轨道常态运行 ≠ 判据进判定**；只指周期性被真实触发做只读体检
- KB-R07 自洽≠有效：全绿只证边界不越界，不宣称系统更健康
- 不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不注册 `_LAZY`、内核不联网不 spawn
- DORMANT 非废弃；某判据个案转正/归档，**终裁权在用户**
- 周期调度（每日定时任务）如需启用，须用户明确确认后配置；本次不擅自设定时器
