# P0-2 编造输入修复报告 — 去掉 brain_e2e 第 7 步的伪造 GREEN

> 2026-12-02，账本 §4S269。用户"先修 P0-2"=明示授权修复审计坐实的编造输入病灶。围墙内零出域；只改 `svagent/brain_e2e.py` 第 6/7 步 + 新增知情字段，不动 kernel/七件套/判定语义/历史预注册 JSON/冻结字节。
>
> companion 网页版见 [P0_2_FABRICATED_INPUT_FIX_20261202.html](P0_2_FABRICATED_INPUT_FIX_20261202.html)。

---

## 一、病灶（审计原话 + 现场坐实）

审计 INDEPENDENT_AUDIT 4.1 综合者亲自复现：`brain_e2e.py` 第 7 步 `verify_fix_effect` 喂编造 `{"applied": True, "target": "e2e"}`，实返 `accepted=False/verified=False`，但 `step()` 只看"不抛异常"就标 `ok=True`，把这个优雅拒绝混进 14/14 全绿。§4S268 体检中 ESA 全库扫描独立命中同一行 `SMOKE_FABRICATED_INPUT`。

**病灶结构**：编造输入（无 `accepted` 字段）→ 内核走 `NO_GENE_ACQUIRED` 优雅拒绝 → `step()` 当"不抛异常"计入绿 → 评审者看到 14/14 GREEN，误以为修复效果已验证。

## 二、为什么这样修（合法性边界）

历史预注册 `prereg_audit_remediation` 的 A1 已记载此病灶，当时取保守方案"保留输入 + 标注 unverified"，且其 invariants 钉死：**14 步清单不变 / flag 二值 GREEN-GAP 不变 / 零污染不变 / verdict 不进判定不变 / 只增字段不改判定结论**。因此合法修复空间是"去掉编造输入本身，但不碰 flag 承诺"。

`verify_fix_effect` 内核真实语义（`kernel.py:2394`）：验证 `self_modify` 的修复是否真生效（HGT 三层：表达/敲除因果/适合度），入参必须是真实 `apply_result`（含 `accepted`/`candidate_seed_ids`/`validation`）。e2e 隔离路径 `chosen=SEEK`、无真实自改发生，所以"修复效果"本就无法验证，内核应如实返回 `NO_GENE_ACQUIRED`——这正是不编造输入后的诚实结论。

## 三、改动（严格最小）

| 项 | 改前 | 改后 |
|---|---|---|
| 第 6 步 | `step("execute_agenda", ...)` 丢弃返回值 | `execute_result = step(...)` 保存真实返回体 |
| 第 7 步 | `K.verify_fix_effect({"applied":True,...}, {...})` 编造输入 | `K.verify_fix_effect(execute_result)` 喂真实返回体 |
| 知情字段 | 无 | 新增 `verify_fix_effect_evidence`（source/verdict/verified/accepted/honest） |
| `step()` ok 语义 | 只看不抛异常 | **不变**（保 A1 flag 承诺） |
| `_classify_effect` | 四态分类 | **不变** |

**实测结论**：`verify_fix_effect_evidence = {verdict: NO_GENE_ACQUIRED, verified: False, accepted: False}`——内核真实说"未接受，无从谈功能验证，不伪造 VERIFIED"。effect 实测为 `rejected`（内核先判 `accepted=False`，比 `unverified` 更精确：连外源基因都未获得），仍在 `non_substantive_steps`、不改 flag 二值。

## 四、可证伪闭环（专项 12 项全过）

| 四件套 | 结果 |
|---|---|
| 可证伪 | 修复前源码 → `SMOKE_FABRICATED_INPUT`；修复后源码 → `PATTERN_ABSENT`（结论随源码变化，非恒定） |
| 负向 | 三种编造输入变体全被 ESA 检出 |
| 正向 | 真实 `execute_result` 喂入不误报 |
| live | 真跑 flag GREEN / 14 步 / 七件套不变；负向注入 sense → GAP；零污染；边界三值 |

专项 `tests/test_p0_2_fabricated_input_fix_20261202.py` 12 passed。预注册 `digest_of_pre_fields=3d159bcf` 回填前后全等；`.sha256` 锁 raw 口径通过，`prereg_integrity 73/73 drift 0`（72→73 因新增一锁）。全量 pytest **3154→3166 collected（+12），100% 全绿 exit 0（8m39s）**；守恒基线未变（LAZY 279 / selfcheck 100·94·6·0 / 盲区 98 三等 / init SHA `c56ab526`）；冻结八件零漂移（heartbeat_log `ea749f76` / authoritative_state `5f7a2584` / 宪法锁 `2ad148c7`）；KB `0938b3df` 零污染；token 真值 0 命中。

## 五、一处预测偏差（如实留痕，非放宽）

预注册 V3 预测 `effect=unverified`，实测 `effect=rejected`。原因：内核对无 `accepted` 的真实返回体先判 `accepted=False`，`_classify_effect` 优先返回 `rejected`——比 `unverified` 更精确。两者都在 `non_substantive` 集合、都不改 flag 二值，A1 不变式守住。已写入 post 的 `prediction_note`，不掩盖、不放宽。

## 六、诚实边界

- 本修复**去掉编造输入**，但端到端绿仍只证 14 步机制链可运行 + 零污染（A1 flag 承诺），**不等于能力有效**（KB-RSI07 折价）；第 7 步如实标注"无真实自改可验证"。
- 不动 `step()` ok 语义、不动 flag 二值、不动 kernel 判据——这是守 A1 预注册承诺的**刻意选择**；若要让 unverified/rejected 步骤真正拉低 GREEN，属改判定语义，需另行裁定。
- 预注册 SHA：`prereg_brain_e2e_20261130.json` 仍 `b40f1042`（历史 JSON 未改）；本轮新预注册独立建锁。
- 判定三值 `GAP_INCONCLUSIVE`/`consumed=False`/`is_gate_verdict=False` 不变，Ambient=0，不自封 L5；删仓否决权完好；三条红线 + 三禁区守住；**零出域**（未推 GitHub）。终局裁定权在用户。

---

深入请读 [SESSION_HANDOFF.md](SESSION_HANDOFF.md) · [COLOR_CHECK_20261202.md](COLOR_CHECK_20261202.md) · [EVIDENCE_STRENGTH_AUDIT_20261202.md](EVIDENCE_STRENGTH_AUDIT_20261202.md)。
