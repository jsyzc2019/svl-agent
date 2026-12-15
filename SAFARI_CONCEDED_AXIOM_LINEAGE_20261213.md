# Safari 借鉴报告：elan 声明式工具链固定 + formal-papers 受控信任让步谱系（2026-12-13）

> 用户请求：`研究 https://github.com/leanprover/elan` 与 `https://github.com/google-deepmind/formal-papers`。
> 按本仓工程规范推进：一手取证 → prereg 先锁 → BIA 严格去重 → 真空缺机制代码化 → 守卫自咬 → 报告。
> 一手证据目录 `audit_lean_elan_formalpapers_20261213/`（sources SHA `b1283598bb32` / prereg SHA `c1236521158c`，锁后零改）。

## 1. 两库定位（一手 GitHub Contents API + raw.githubusercontent）

| 项 | elan | formal-papers |
|---|---|---|
| 描述 | The Lean version manager | Open collection of machine-checked math/CS formalizations in Lean 4 |
| Stars / 语言 / 许可 | 750 / Rust / Apache-2.0 | 1602 / Lean / Apache-2.0 |
| 默认分支 / 最后 push | master / 2026-12-10 | main / 2026-12-11 |
| topics | — | autoformalization, formal-verification, lean4, mathematics, mathlib |
| 一手取证文件 | `elan_readme.md`、`elan_cargo_toml` | `fp_readme.md`、`fp_agents.md`、`fp_contributing.md`、`fp_formalization_yaml_spec` |

`elan_architecture.md` 路径返回 `404: Not Found`，**如实标注排除**（`sources.json` 中 `status=404_not_found, excluded=true`），未伪造一手。

## 2. 机制拆解

### 2.1 elan：声明式版本固定 + 代理透明选择

- 项目内 `lean-toolchain` 文件声明工具链（`nightly-2023-06-27`）；`lean`/`lake` 代理按目录覆盖 → `ELAN_TOOLCHAIN` → `+toolchain` 参数 → 本地链接 → 默认的优先级自动选择并按需下载。
- 版本固定 = **声明性意图 + 代理层解析**，调用方不硬编码具体二进制；`elan show` 展示 installed/active + 覆盖来源。
- Beam/MCP 代理：注册代理绝对路径一次，工具链由客户端启动目录与环境决定；运行中的 server 保持其工具链，切换下次启动生效。

**去重结论**：声明式版本固定 + 优先级解析 + 覆盖溯源，与本仓**冻结基线字节锁 + manifest digest + 权威态现场抽取**结构同构（都是"声明锚点 + 解析层 + 溯源"）。按 §9h 判 fully_covered，**不重造**。

### 2.2 formal-papers：受控信任让步（megatheorem）+ 机器可审计公理谱系

一手 README 逐字：

> "a tagged declaration backed by a private Lean axiom (`@[megatheorem]`, with transitive PaperLib dependents tagged `@[megatheorem_corollary]`). A released paper's `formalization.yaml` records the union of axiom dependencies across the paper in `status.axioms`… When a megatheorem is later proved, its axiom is discharged and downstream theorems automatically drop the dependency."

> "any misformulation in a megatheorem statement is not caught by proof checking and could affect downstream results that depend on it."

一手 AGENTS.md 逐字（`lake exe axioms` 判定）：仅允许标准公理 `propext`/`Classical.choice`/`Quot.sound` + 私有 `<thm>.megatheoremAx`（须 kernel 匹配 `@[megatheorem]`），**拒绝** `sorryAx`、`Lean.ofReduceBool`、`Lean.trustCompiler`、裸/未配对 `axiom`、重复声明名、缺 `@[megatheorem_corollary]` 的传递依赖。megatheorem 须 deep-cited peer-reviewed、atomic（<8 conjuncts），禁公理化目标论文自身结果/open conjecture/arXiv-only preprint；开放猜想须显式 `Prop` 假设。

核心洞察：这是**为了让 25k 篇论文可机器检查而主动引入未证明私有公理（信任让步），但用 tag + 闭包标记 + 并集记账 + discharge 回收 + 误构披露把让步关进可审计笼子**。同时官方明确 "Expect Mistakes"——proof 无 sorry 经 kernel 检查，但定义/陈述仍可能误述，不替数学文献背书。

## 3. BIA 严格去重（§9d 召回 + §9h 逐维比对）

| 本仓已有探针 | 覆盖什么 | 与本缺口关系 |
|---|---|---|
| `proof_boundary_honesty` | 证明执行≠事实、信任根、形式化边界、未覆盖披露 | 判"是否披露边界"，不判让步引入→传播→回收 |
| `proof_claim_comparator` | 声明命题 == 实现命题逐字等价 | 判等价，不判让步生命周期 |
| `proof_execution_integrity_probe` | exhaustive/bounded/sampled 等级 + holds 先失败 | 判证明等级，不判信任让步 |
| `assumption_lineage_gate` | 有效域收窄/旧律保留 | 判假设域，不判公理化让步的传递闭包 |
| HADWIGER comparator | 公理白名单 propext/Quot.sound/Classical.choice | 判允许公理，不判私有让步公理配对与 discharge |
| `verifier_evidence_certificate_gate` | 证书优于标量/verdict-blind DAG | 判证据结构，不判让步记账 |

**真缺口（vacuum）**：没有一个判"机器检查系统主动引入未证明公理时，让步的**引入—传播—并集记账—证明后回收—误构披露全生命周期**是否完整诚实"。这是一阶真增量，非纸面映射。

## 4. 机制代码化：`conceded_axiom_lineage_gate.py`（CAL）

按 §9c 编译为可运行、可证伪的候选探针。五维判据（受控枚举 ∈ {pass,fail,partial}，真 bool 三态只认 True/False）：

| 维 | 判据 | 反例码 |
|---|---|---|
| D1 declaration_paired | 每个让步有 tag + 私有公理背书 + peer-reviewed 来源；kernel 匹配 + atomic<8 | `D1_UNPAIRED` / `D1_FORBIDDEN_SOURCE` |
| D2 transitive_closure_tagged | 所有传递下游依赖带 corollary tag，不得遗漏 | `D2_UNTAGGED_DEPENDENT` |
| D3 union_accounting_complete | 顶层声明 axiom 并集 == 真实传递闭包，机器盖章 | `D3_UNDERREPORTED` / `D3_OVERREPORTED` |
| D4 discharge_propagates | 让步证明后下游自动降级，无残留依赖 | `D4_DISCHARGE_RESIDUE` |
| D5 misformulation_risk_disclosed | 让步陈述误构不被 proof-check 捕获，须显式披露 | `D5_RISK_UNDISCLOSED` |

纯函数执行器 `simulate_concession_lifecycle(concessions, edges, declared_union, discharged)`：沿依赖边反向邻接算每个节点的让步公理祖先 → 真实传递闭包 + 真实并集 → underreport/overreport → discharge 后残留。判据只比对声明与真实，不承诺数学正确。`audit()` 首红序 `SIX→D1→D2→D3→D4→D5`，不事后加权（防 Goodhart）。

## 5. 自咬与验收

- **selfcheck 28/28 全绿**，含 D1 裸 axiom/未配对/3 禁来源/kernel 匹配/atomic、D2 缺 tag/int 三态、D3 少报/多报/未盖章、D4 残留/无自动降级、D5 未披露、audit 优先级（D1 压 D5）、执行器自证。
- **live 7/7 全绿**，first_red=NONE，每个场景首红来自真实缺陷注入。
- **全量 pytest**：10271 passed + 2 skipped + 13 subtests，零失败（7m43s）。首轮因在 pytest 运行期写入 knowledge_index/manifest 触发 5 项竞态失败，所有写入稳定后重跑全绿，非代码缺陷。
- **守卫测试 65 项全过**：五维正反例、执行器（传递闭包/并集/残留/不改入参/malformed）、端到端、sources+prereg SHA 锁、15 个一手逐字锚点双份全命中、冻结面/六字段/无 live_regression(AST)/无网络 spawn。

**诚实自咬**（锚点 miss 改工具，不放水）：初版 5 项失败——2 项 SHA 期望写成 8 字符（真实前 12 字符）、3 项锚点因 markdown 反引号（`` `status.axioms` ``/`` `axiom` ``/`` `@[megatheorem_corollary]` ``）导致无反引号子串不连续；均按一手真实形态修正，判据/枚举/反例全程未改。

## 6. 边界与裁定

- 候选探针代码化 ≠ 落盘采用（§9c）：只读纯函数，不注册 `_LAZY`、不定义 `live_regression`、不进 verdict、不自封 GREEN、不联网不 spawn、不写外部。
- 论文/项目全部数字（stars、25k 论文、axioms 统计）**未映射本仓判定、不作能力证据**；本仓只读探针 ≠ Lean4 机器检查系统、不同 substrate 不混称（KB-RSI07/STRUCT02）；selfcheck 全绿只证守卫在场 ≠ 真有让步谱系治理在跑（KB-R07）。
- formal-papers 官方自承 "Expect Mistakes"，本探针**不替其形式化正确性背书**。
- 证据目录 `result.json` 顶层 verdict 与 §4S640–644 借鉴审计轮口径一致为 `GAP_INCONCLUSIVE`（计入 gap 计数，如实结构增长）；六字段恒定 `verdict_unchanged/consumed=False/is_gate_verdict=False/ambient_still_zero/enters_verdict=False/never_self_declare_L5`；冻结面零漂移；权威态三值 `GAP_INCONCLUSIVE/false/false` 未动。
- 诚实自咬：初版 result.json 顶层误写 `CODE_INTEGRATED_CANDIDATE`（该值仅用于 §4S609 补格式缺陷特例），经现场实测计数发现未 +1 后，比对前五轮真实形态纠正为 `GAP_INCONCLUSIVE`，非放水、非改规则。
- **是否推送 GitHub 依 §9i 由约定决定**（攒批/重大即时，不必逐次裁定）；本轮不即时推。终裁权始终在用户。
