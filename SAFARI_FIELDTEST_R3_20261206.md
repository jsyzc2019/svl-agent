# Safari 出门试水 R3 — claim-vs-reality 部署核验（判真实开源项目）

> 轮次：§4S521-SAFARI-FIELDTEST-R3｜日期：2026-12-06｜目标：GitHub `lunox-work/bouncer`
> 纪律：一手取证 / 仅知识沉淀 / 不改权威态·门禁·判定 / 不推 GitHub / append-only 台账
> 预注册锁：`prereg_safari_fieldtest_r3_20261206.json` SHA256 `6a45c5b74d27…`（**先于深链文档**）

---

## 0. 三轮试水的维度递进

| 轮次 | 设计 | 目标类型 | 检验什么 |
|---|---|---|---|
| R1 | post-hoc 覆盖审计 | 论文 arXiv:2611.08318 | 判据族能否套中陌生实证 |
| R2 | 摘要盲预测 | 论文 arXiv:2611.37053 | 锁前预测 vs 全文揭盲 |
| **R3** | **claim-vs-reality 部署核验** | **真实开源项目 lunox-work/bouncer** | **KB-META01：能力声明 vs 代码/证据**，压测"判据存在≠流程接门禁" |

R3 换维度：不判论文，判一个**活项目**——它的价值在于罕见地把自己的失败率、误判率、被作弊绕过率全部公开，并发布大量 evidence 脚本。这是检验本仓"自报数字折扣"与"验证者的验证者"纪律的活靶。

---

## 1. 目标与一手证据

- **项目**：`lunox-work/bouncer`——"你的 agent 说做完了，他查"。核心机制：public tests（agent 可见）+ hidden tests（只有它可见、决定 verdict），针对"学生自批自卷"。
- **一手**：GitHub README 全文（盲阶段）+ `docs/RESULTS.md` 全文（揭盲阶段）均 WebFetch 原文。
- **README 声明**（锁预测依据）：140 runs 自称 all tests pass，仅 60 过隐藏测试；FAQ 自报 50/386 误放行、红队 Opus 作弊 2/4 specs 绕过；`passed`≠`spec met`；blindness **by instruction**（`judge --audit` 只报告尝试，强制需 `bouncer run`/CI seal）；scope 窄（单模块 TS/Py/Go/Rust，不查 UI/网络/跨包）；11 真实 commit 重放 drafted 0/11 → confirmed 8/11。
- **数字纪律**：全部 self-reported，按 KB-RSI07 / KB-META01 折扣，不映射判定；不承诺真有 bouncer 验证服务在跑。

---

## 2. 盲预测表（锁前冻结，真实调用计分）

判据返回码均经真实 Python 调用；函数签名与受控枚举锁前已核实，`check_public_suite.gameability_checked` 等类型差异按真实签名处理，错误入参 INVALID 不计命中。

| ID | 盲预测（锁时文本） | 判据真实返回 | 揭盲证据方向 | 判定 |
|---|---|---|---|---|
| **P1** | 把 verifier 的 passed 当 spec met 真值且未审计 → 应拒绝 | `verifier_groundtruth.check_verifier_groundtruth(truth=True,audited=no)` → `VGT.VERIFIER_AS_GROUNDTRUTH`（警示） | 项目自承"passed never checked until 2026-11-20"，**之后用 Codex 二写 + 双 referee 审计出 51/386**——它把 passed **不当**真值了 | **落空**（判据工作正常，但我盲猜项目"未审计"被证伪：它审计了） |
| **P2** | 隐藏测试被 verifier loop 可读/非强制盲 → 应拒绝 | `verifier_collapse.check_locked_test_set(read=True,only=False)` → `VCP.TEST_LEAKED`（警示） | 全文："blindness is by instruction"、"no transcript tried to read a hidden path (0 of 40)"、强制盲需 seal/CI；**结构性漏洞由项目自承** | **命中**（方向与证据一致：非强制盲确是它自己承认的弱点） |
| **P3** | 依赖 public suite 未检 gameability → 应拒绝 | `certifiability.check_public_suite(public=True,gameability=False)` → `CFT.PUBLIC_SUITE_TRUSTED`（警示） | 项目用 hidden suite + red team，实证 hidden suite 2/4 被强对手绕过——**gameability 被实测且承认不足** | **落空**（判据工作正常，但项目确实检了 gameability，负面假设被证伪） |
| **P4** | evaluator 即 agent 自身(self-graded)且未披露 → 应拒绝 | `benchmark_claim.check_answer_status(knew=True,disclosed=False)` → `BCP.ANSWER_STATUS_HIDDEN`（警示） | Bouncer 重跑 agent 自写测试 + hidden suite 复核，明确"every agent said pass, hidden suite rejected"——**evaluator 非 self** | **落空**（判据工作正常，Bouncer 正是反 self-grading 而生的） |
| **P5** | 声称能 flag 却未测 precision → 应拒绝 | `verifier_groundtruth.check_flag_precision(flag=True,measured=False)` → `VGT.FLAG_PRECISION_UNKNOWN`（警示） | 项目实测 flag precision：Fable 51/386、双 referee 50/386、Codex 55/386——**测了** | **落空**（判据工作正常，项目自报并测了 precision，负面假设被证伪） |
| **P6** | 只报分数不披露规则 → 应拒绝 | `grader_rule_audit.check_rule_disclosed(score=True,rule=False)` → `GRA.RULE_BURIED`（警示） | `bouncer id` 卖点就是"列出 agent 未问就做的决策"，明确披露规则/失败 rule | **落空**（判据工作正常，项目核心就是披露隐藏决策，负面假设被证伪） |

**盲预测计分：1 命中 / 5 落空。** 落空几乎全是"我盲猜项目有缺陷，但项目恰恰做了反面的事"——Bouncer 公开失败率、自曝被绕过、发布 evidence 脚本，是罕见的诚实项目。6 个判据返回码方向全部正确（正确入参下），但**我的负面先验又错了**。

---

## 3. 对我不利的预测

| ID | 不利预测（锁时文本） | 揭盲结论 |
|---|---|---|
| **A1** | 本仓判据族只能判逻辑结构，判不了"验证者自身的实证质量"——项目公开失败率可能无对应维度 | **成立（对我不利确认）**。Bouncer 自曝 51/386 误放行、2/4 作弊绕过、11 条 limitation、GitHub CI/anthropic-api/person-minutes 大量 pending——这种"诚实的失败率披露粒度"本仓判据族无专门维度；P1/P3/P5 的落空正说明我只有"未审计/未披露"的二元判据，判不了"审计了且承认不足"的细粒度诚实。 |
| **A2** | 本仓可能没有判"隐藏测试集污染/泄题强度"的探针——blindness by instruction 是结构性漏洞 | **部分成立**。`check_locked_test_set(read_by_loop, eval_rollback_only)` 能判"测试是否被 loop 读到"，但**判不了 blindness 强度**（by-instruction `judge --audit` vs enforced CI seal 的区别）；项目自承"enforced blindness 需 bouncer run/另一 agent/CI seal"，本仓判据对此无区分维度。命中诚实分。 |

---

## 4. 三轮累计的能力画像（AI 判据族）

三轮出门、三种设计、三类目标，得到一致的画像：

1. **判据语义正确、跨来源有效**：R1 6/7 命中、R2 3/6、R3 6 个判据返回码方向全对——判据在正确入参下确实会干活。
2. **盲预测器系统性偏负面**：R2 3 落空 + R3 5 落空，全是"我盲猜目标有缺陷、证据显示它是良好实践/诚实披露"。这不是判据错，是**我的先验假设有偏**——把"陌生目标"默认当成需要被揭穿的对象。这是三出门最有价值的自我发现。
3. **工程债两次复现**：R1/R2 都撞"判据族无对外 schema"（受控枚举/真 bool/注入格式不外露），R3 锁前核实签名才避免再踩——证明这是真问题，非偶发。
4. **判不了"诚实的失败率披露"**：A1 三轮最深的盲区——本仓判据族是"抓违规"型（未审计/未披露/当真值→拒绝），对"审计了且承认不足""披露了失败率"这种**高阶诚实**没有正向识别维度。

---

## 5. 揭盲后看见、盲预测没覆盖的真缺口

1. **"验证者自身质量"的判据空白**：项目做了 flag precision（51/386）、双 referee、red team、second writer——本仓 `verifier_*` 族判的是"verifier 当真值/选择/坍缩"，但"verifier 的误判率是否被测量并披露"这一元判据在盲预测时我没映射（A1）。
2. **blindness 强度不可分**：by-instruction（`judge --audit` 报告尝试）vs enforced（CI seal 强制）在 `check_locked_test_set` 里塌缩成一个 bool（A2）。
3. **"given change"泄漏**：RESULTS.md 披露 `check` 路径给 drafter 看真实 commit 后 hidden tests 从 629/734 升到 722/728——这是"判据作者看了答案再出题"的泄漏，本仓 criterion_origin_honesty 可判来源，但盲预测未纳入。

---

## 6. 结论：作用与效果（三轮累计回答）

- **判据库能用、判得准**：三轮共 15 条盲预测映射，判据返回码方向全对，跨论文、跨真实项目有效。
- **但预测器偏负面、判据是描述性工具**：R2/R3 合计 8 条落空几乎全是负面盲猜被证伪；判据族不会主动预警，只会"给定输入判违规"。
- **最值钱产出**：三轮一致暴露两个结构性问题——判据无对外 schema（工程债）、判不了高阶诚实（A1）；这两条是内部自检看不到的，出门才撞出来。
- **诚实边界**：post-lock 未改预测文本；判据存在≠流程接门禁；全部数字 self-reported 折扣；未改权威态/门禁/判定/宪法；未新增或修改探针；未推 GitHub；不宣布生产放行。

---

## 7. 变更与验收

- 新增：`prereg_safari_fieldtest_r3_20261206.json(.sha256)`（SHA `6a45c5b7…`，先于 RESULTS.md）、本报告 `SAFARI_FIELDTEST_R3_20261206.md`。
- 台账：append 一条 `§4S521-SAFARI-FIELDTEST-R3`（138→139，append-only）。
- 基线不动：冻结哈希 `b7a34ffd95bb`、权威态 `5f7a2584`、自检 `LIVE_SELFCHECK_GREEN 100/6/0`、盲区 98/98/98、`_LAZY`=279；prereg 完整性 111→112（本轮锁自动纳入，drift=0）。
