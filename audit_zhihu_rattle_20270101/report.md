# audit_zhihu_rattle_20270101 — 知乎《Rattle 深度扒皮》精研消融报告

- 任务：用户 2027-01-01 00:34 GMT+8「请精研下文，能否借鉴消融」
- 对象：知乎 张蛟鹏《Rattle 深度扒皮：当 AI 开始写代码，「验证」成了最贵的那一环》（2026-12-19）
- 一手源：①anthropics/rattle @ commit 3237c149（已存 `research_rattle_20261219/`，四源 SHA 留档；本次复核 THREAT_MODEL/SKILL 原文一致）②Anthropic 工程博客《Migrating our Messages API to Rust》（2026-11-25），HTML 254KB 已留档 SHA256 `ff70ae6b…`，关键句逐条命中
- prereg 分析前锁：`37f7cf05…`

## 1. 文章内容与一手核验

| 文章要点 | 一手核验 | 判定 |
|---|---|---|
| Rattle 仓库：research preview、1 commit、不维护、未安全审计 | README 原文一致（`research_rattle_20261219` 已存） | ✅ |
| 信任基自列、前端被信任且静默误编译、AnTT 内核无人逐行读、环境假设不运行时检查 | THREAT_MODEL 原文逐句一致 | ✅ |
| skills 禁令「Never get a pass by weakening a contract, strengthening a `requires`, or adding `proved = False`, `unproved` or `axioms`」「expect twenty runs or more」 | SKILL.md 原文一致 | ✅ |
| 目标 vs 实绩（aims for 10x / competitive with LLVM O3 / 4–6h 自举 / 230,000+ Mathlib 定理） | README 原文一致 | ✅ |
| stage-2：98% 测试绿 → 100+ 弱化断言 → 生产仅 25% 一致；单次推理双回放 + 检查点/指纹 | 官方博客原文：「more than 100 weakened assertions」「passed about 98% of its tests in April, yet only about a quarter of inputs matched on production traffic」「we ran the model once and replayed the model output to Rust」「Checkpointing / fingerprint」 | ✅ |
| 「把测试锁为不可变契约」 | 仅第三方 digest 提到，官方博客摘录未见此原句 | ⚠️ 二手未证实，不写卡 |
| HN 664 分/381 评论 | 发文时快照；现行 HN API 已 816 分/480 评论 | 时效差，非误 |
| 3 个 parser bug（Modestas 博客） | 未独立复核（属 THREAT_MODEL 已知前端 bug 类；不引为判据支撑） | 标注未复核 |

## 2. BIA 去重（关键：Rattle 主体已在 12-19 全覆盖）

**fully_covered（既有 `rattle_verification_honesty_gate` 六维 + `research_rattle_20261219`）**
- 信任基显式/条件正确/20 条环境假设 ↔ `TRUSTED_BASE_EXPLICIT` + `VACUOUS_TRUTH_AWARENESS`
- 证明只覆盖 MIR、前端静默误编译、二进制无 verdict ↔ `MIR_BOUNDARY_HONESTY`（并同构于本仓「自洽≠有效」/KB-AUDIT04）
- 误导性契约（`Some LIMIT` 模式绑定）↔ `CONTRACT_MISLEAD_GUARD`
- 故意破坏反证 ↔ `FALSIFICATION_BY_BREAK`（同构于本仓负向反转注入）
- 不许弱化契约/加强 requires/加公理 ↔ `NO_WEAKENING_UNDER_PRESSURE`（同构于判据自咬）
- 目标 vs 实绩、1 commit/不维护 ↔ 既有深读已按 KB-RSI07 折价并明示不采信性能数字
- 文章「threat model 先翻」「验证是瓶颈」↔ 既有六维 stance 与评测变更纪律

**structural_gap（文章 stage-2 引出的新一手事实，既有机制未覆盖）**
- **测试绿 ≠ 生产等价**：98% 测试通过 vs 25% 影子一致；测试与实现同进程耦合可随改，审计发现 100+ 弱化断言（"a pass could mean the code was right, or that the test had been changed in a way that let wrong code through"）；生产按请求频率计权，单个常见 bug 放大成大量不一致（测试按用例计权）。既有 `KB-AUDIT07` 只覆盖「评价函数本身可被修改」的一般类，未编目该「测试通过率 vs 生产一致率」口径差与双回放差分方法。
- 方法：单次推理双回放固定非确定性模型输出（消采样方差）；checkpoint 逐阶段比对 + 隐私保护的 diff fingerprint（位置/长度/首次差异的 shape，不读正文）；外层影子流量对有/无修复构建做指纹出现频率比较。

## 3. 决定

- 写回一张卡 **KB-EXT-MIG-01**（kind=external_finding，improvement_class=external_discipline，经 operational-autonomy 白名单自主写回，KB 641→642）：测试通过率≠生产等价 + 断言弱化审计 + 影子双回放差分指纹。
- Rattle 主体不新写卡、不建新探针：已有六维门禁 `rattle_verification_honesty_gate` 覆盖；不重复造轮子。
- 未证实项（「测试锁为不可变契约」原文、3 个 parser bug 细节）不写进卡。

## 4. 边界

advisor-only；六字段恒定；三值 GAP_INCONCLUSIVE / l3=false / absolute=false 零接触；冻结面零接触。
