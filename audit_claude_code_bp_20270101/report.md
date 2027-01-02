# 精研消融报告：shanraisshan/claude-code-best-practice（2027-01-01）

- prereg：`prereg.json` sha8 `924c0eac`（分析前锁）；路由 source-driven（Δ+0.3333）
- 一手取证：api.github.com contents API 100 文件 951,659 B（github.com 直连 clone 被连接重置、tarball 两轮超时，均如实记录改道）；清单 `sources/sha256sums.txt` sha8 `273b56fb`
- 排除项声明：`changelog/*`（2.9MB 历史流水，低研究价值）、`tips/`/`presentation/`/`!/`/`video-studio/` 二进制媒体（≈82MB）未取证；本报告结论不涉及被排除面的断言

## 仓库画像

Claude Code 最佳实践参考仓（v2.1.358 时代，2027-01-01 仍在更新）：best-practice 文档 8 篇 + reports 洞见报告 18 篇 + `.claude/` 自治示范（113 文件：agents/commands/skills/hooks/settings）+ RPI 工作流（research→plan→implement，GO/NO-GO 门 + constitutional-validator agent）+ 编排范式（Command→Agent→Skill，agent skill 预载 vs Skill 工具直调两种模式）。

## 关键洞见（一手命中）

1. **harness 十维界线**（reports/why-harness-is-important）：advisory prompt 与 harness 强制的分界——deny 规则模型不可忽略、hooks 可 block 工具调用、上下文隔离 N×、懒加载、模型路由、并行、持久化、模块化提示、技能预载、权限预分类。与 §8「一句话只是请求，失败的检查才是约束」同构，提供更细工程分型。
2. **冻结权重≠冻结行为**（reports/llm-day-to-day-degradation）：推理栈九层独立可变（系统提示/post-training/采样/投机解码/MoE 路由/硬件路由/量化/编译器/会话上下文），±8-14% 方差 + 已证实 infra bugs（≤16% 请求），官方声明无故意降质。对跨日 LLM 差分的噪声建模有直接含义。
3. **API 级工具经济学**（reports/claude-advanced-tool-use，GA 2026-02-18）：PTC 多工具脚本化编排省 ~37% token、Tool Search 省 ~85% 上下文——工具密集型 agent 的上下文预算工具。
4. **官方「休眠诊断」镜像**：bundled `skill-doctor`（v2.1.261）报告未用 skill 及其 context 成本、`eval-builder` 用历史 bug 测 `/code-review`——与本仓 dormant 判据/月度根治/held-out 差分同构（独立佐证，按 KB-STRUCT02 标谱系，不新打卡）。
5. **monorepo 记忆加载语义**：CLAUDE.md 祖先急加载/后代懒加载/兄弟永不；skills 按固定位置+嵌套目录发现。上下文经济学模式。
6. **配置权威层级**：managed > CLI > local > project > global；`disableAllHooks` 不可解除 managed 层强制（v2.1.49 修复）——「用户/管理层不可被下层覆盖」的同构表达。
7. hooks.py 实体是声音通知系统（30 事件目录有价值，脚本本体低价值，如实降权）。

## BIA 去重三分（对 KB 642）

| 三分 | 对象 | 处置 |
|---|---|---|
| structural_gap | 冻结权重≠冻结行为九层栈 → 评估差分噪声纪律 | **写回 KB-EXT-CCBP-01**（external_finding/external_discipline） |
| partial（增量） | advisory vs enforced 十维分型（在 §8 同构原理上补操作分型） | **写回 KB-EXT-CCBP-02**（含谱系标注） |
| fully_covered | MCP 极简（15→4）、CLAUDE.md<200 行、RPI GO/NO-GO+宪法校验 agent、配置层级、skill-doctor/eval-builder 镜像 | 不重复造卡；记为佐证 |

## 写回与复核

- ingest：642→644（白名单授权 operational-autonomy-2026-12-31-S4S901，trust-root-ack 显式携带）；三处计数基线同步 644（test_p3_readiness / test_knowledge_base / test_kb_class_backfill）
- 判定边界：三值 GAP_INCONCLUSIVE / l3=false / absolute=false 未触碰；六字段恒定；冻结面零接触；advisor-only 不进判定链
