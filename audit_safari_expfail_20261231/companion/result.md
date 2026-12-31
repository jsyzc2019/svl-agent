# Companion Repo 取料：dududuck00/agent-memory-boundaries

> 承接同目录 Safari 主轮（prereg 8864df87）；companion prereg 分析前锁 sha8 `36ccd85c`（25 锚点全命中，per-file count==1，负面断言带工具覆盖面申报）。
> 一手字节：9 文件（README/三卡集/cards.py/双 prompts/repo_meta/git_tree）SHA 留痕于 prereg probe_files_at_lock；repo stars=1、pushed=2026-12-25、127 树条目树完整（truncated=false）。

## P1 四卡逐行 diff：论文定界声明的字节级实证（CONFIRMED）

| 面板 | scoped−frozen | overbroad−frozen | delete−frozen |
|---|---|---|---|
| Tax | **恰 1 块**：$13,850→$15,450（仅漂移子句） | **2 子句**：$13,850→$15,450 **连带改写未漂移的 $27,700→$29,300** | 恰 1 子句整行删除 |
| Airline | **恰 1 块**：70lb→「US 内 55lb、其他航线保留 70lb」（定界改写） | **1 块**：「all routes 55lb」摧毁国际航线 70lb 区分（同子句内连带崩塌） | 恰 1 子句整行删除 |

scoped = 只动漂移子句、其余逐字节相同；overbroad = 连带改写未漂移子句/摧毁子句内边界——与论文 RQ1「complete scoped updates / unscoped collateral collapse」完全对拍。**逐字释放的四卡是「定界更新 vs 无界修订」的一手外部实证**，直接补强 KB-EXF-01/03。

## P2 论文↔repo 数字一致性（CONFIRMED）

README 一手声明 N=120（C1=48/C2=36/C3=36）与论文 Table 2 分母一致；Tax 2,366 / Airline 2,406 primary episodes、CLBench N=58、Δτ Risk/Clinical 面板与论文一致；无矛盾发现。

## P3 释放完整性清单（负面断言带工具覆盖面）

- **在位**：逐字记忆卡（4 干预×2 面板 + RQ4 raw/narrative/scoped 三表示对照成品）、冻结任务清单（frozen manifests/manuals/tasks）、评估 harness（episode/campaign/analysis/solver）、双 prompt 模板
- **未发现**：trigger / precondition / signature / coverage / attributed / boundary_discovery 关键词在 9 个已取文件全文与 127 个树文件名中 **0 命中**（工具覆盖面已申报：全文 grep 限已取文件 + 树文件名全量；未取全部 127 blob 全文，故结论限定为「文件名级与关键源文件全文级未发现」，不硬造「不存在」）
- **登记**：论文五组件中「clause-bound triggers / boundary discovery 运行时」未见释放工件；actor prompt 为朴素 memory_text 注入（108 字节），无漂移触发逻辑——与本仓 §4S887 识别的「漂移触发自动复检 GAP」互为印证：**连一手论文方也未以可复用代码形态释放该机制**

verdict: COMANION_CONFIRMED_WITH_RELEASE_GAP
