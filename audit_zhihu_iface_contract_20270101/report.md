# audit_zhihu_iface_contract_20270101 — 《3 层接口契约》借鉴消融报告

- 任务：用户 2027-01-01 00:29 GMT+8「请认真研究下文，能否借鉴消融」
- 对象：知乎 狐伯特《"不许猜"的 Prompt 不再够用了：2026 年治好 Agent 幻觉的 3 层接口契约》（2026-12-30 17:09）
- 一手源：`rangarajushivasiddarth-ship-it/copysum-arc` README（本仓 SHA256 留档 `f3a78c6b…`）；知乎 curl 为 650B 反爬 stub（sha `cdfbe549…`），正文经 WebFetch 完整留档于会话与 `sources/` 说明。
- prereg 分析前锁：`b8c34950…`

## 1. 文章主张（二手转述）

三层接口契约治 Agent 幻觉：
1. **Tool Return 契约**：缺键是"邀请补全"、显式 null 才是拒绝信号；四态 `found/not_found/not_checked/error`；字段级 `source + checked_at` 由代码拦截；`proof_scope` 声明核验边界（VAT 有效 ≠ 主体真实）。
2. **Structured Output 契约**：二值 boolean 逼模型编造 → 三态枚举 + `uncertainty_reason` 防滥用；`strict: true` 三硬规范；跨模型/供应商切换前用真实 Schema 跑 ~20 次探针；避免同模型自产自评。
3. **Post-Schema 归属校验**：Schema 全绿 ≠ 归属正确——600 行表 4 连跑每轮 1 次 `199/200` 相邻行静默串号；直觉修复（`[[ARC_001_5]]` 别名标签）反而 184/200；最终 197/200 + "0 vault errors"。

## 2. 一手核验（copysum-arc README 逐条对照）

| 文内转述 | README 一手 | 判定 |
|---|---|---|
| 基线 199/200，每轮 1 次相邻行串号 | 199/200 ×4 连跑（seed 202607, temperature=0，**同一 swap 同一位置 4 连现**） | ✅ 准确（文漏掉"确定性 4 连现"这个更狠的细节） |
| 别名标签 184/200 | Attempt 1: 184/200, `vaultErrors=0` | ✅ |
| "放弃别名保留原值 + 归属校验与定向重试后恢复 197/200" | 197/200 是 **`near-ids-hard-guard`（别名+重试）** 的成绩，不是"弃别名+归属校验"的成绩；README 建议的 raw IDs + `verifyBatch` 是推荐而非已测数字；randomized tags 未测 | ❌ **文内误归因** |
| "0 vault errors = 零错误值落入主库" | `vaultErrors=0` 指**别名校验位无损坏**（模型把校验位抄得很干净）；串号恰恰是 ownership verification（`verifyBatch`）抓到的，final verdict FAIL fail-closed 阻断 `REF_DPLLYR`（owner 实为 `REF_UBGFMD`） | ❌ **文内语义误读** |
| 别名是"防串号神器"反面 | README：别名不防串号但可用作缩短 prompt/脱敏，须开 ownership checking；校验和单独不停串号 | ⚠️ 文章只讲对一半 |

**结论**：核心事实（Schema 全绿下的静默串号、别名首试更差、归属校验才是抓手）一手成立；两处转述失真已列。

## 3. BIA 去重（三防线 × 本仓既有机制）

**fully_covered（独立收敛，不重造）**
- 缺键/`not_found` vs `not_checked` ↔ **负面断言覆盖律**（AGENTS §1.6：凡称"无/没有/0"先声明用什么工具查）+ `evidence_acquisition_probe`（能达资源未查视图/时刻）+ `goodhart_internalization_probe GIP.PLAN_NOT_CHECKED` + `agent_report_diff_guard ARD.*_NOT_CHECKED` + `evolution_frameworks_gate` 三值含 `not_checked`。
- `source + checked_at` 由代码消费 ↔ 一手取证 SHA 落盘（§1.7）+ allowlist 域外取料 SHA 留痕 + **ATTL attest TTL 180 天**（`EXPIRED_NEEDS_REATTEST`，§4S897）。
- `proof_scope`（核验边界声明）↔ "自洽≠有效"（§1.7）+ KB-AUDIT04（判据验证对象须与结论对象等价）+ KB-STRUCT05（主体错位）。
- 三态"无法判断"合法出口 ↔ **判定三值 GAP_INCONCLUSIVE**（内核层：证据不足不强行二值）；`uncertainty_reason` 防滥用 ↔ 六字段恒定 `consumed=False/ambient_still_zero`（不确定态不得伪装成判定）。
- 同模型自产自评 ↔ advisor-only 不进判定链 + 终局裁定权归用户 + 独立验证器纪律。
- 切换供应商前 ~20 次实测探针 ↔ 只读探针纪律（§1.7）+ §7.5 外部大模型输出须确定性验证。

**partial（记增量）**
- "直觉合理的半对修复可能更差"（别名 199→184）↔ shift-left 红→绿见证 + §18 机制变更须真实 held-out 差分已覆盖"新检查须证不修复版失败"；但"**人造中介表示引入额外噪声**"作为反例类型未显式编目，并入下卡。

**structural_gap（落一张卡）**
- **静默串号 / 绑定错位（silent row-swap）作为独立失效模式未编目**：KB-AUDIT02/03/04/07/09/13/16/17/24/28/31/35… 均不含"输出每个值都真实存在但值-行绑定错位"这一类。且一手 README 提供了比文章更强的证据形态：temperature=0 下同一 swap **4 连确定性复现**（失效是确定性的而非随机的）、`vaultErrors=0` 与串号并存（校验和维度干净 ≠ 绑定正确）、抓手是确定性归属反查 fail-closed。

## 4. 决定

- **写回一张卡 KB-EXT-CSA-01**（kind=external_finding, improvement_class=external_discipline，经 operational-autonomy 白名单自主写回，KB 640→641）：归属绑定诚实性（ownership binding honesty）——结构校验全绿 ≠ 值-行绑定正确；校验和干净 ≠ 绑定正确（vaultErrors=0 并存串号）；temperature=0 同 seed 同一 swap 4 连复现；防护在确定性归属反查 fail-closed（隔离不落库），不在校验和或人造别名；引入人造中介表示须对照差分证明非负增益（199→184 反例）。
- **不建探针**：本仓无"LLM 长表抽取写库"数据面（无生产抽取管道），归属校验探针即空转；原则面已由"自洽≠有效"+新卡覆盖。
- **借鉴方式**：采纳其"在模型自由度与系统确定性之间重新划线"的框架表述与三防线检查单作 advisory；不采纳其两处失真转述（197/200 归因、vault errors 语义）。

## 5. 边界

advisor-only；六字段恒定（verdict_unchanged=True/consumed=False/is_gate_verdict=False/ambient_still_zero=True/enters_verdict=False/never_self_declare_L5=True）；三值 GAP_INCONCLUSIVE / l3=false / absolute=false 零接触；冻结面零接触。
