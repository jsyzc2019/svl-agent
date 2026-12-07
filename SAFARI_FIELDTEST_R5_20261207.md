# Safari 试水 R5 · 证据→参数映射层可操纵性 + 填表裁判 vs 取证法官对照（2026-12-07）

> 第五轮出门试水。前四轮（R1 覆盖 / R2 盲预测 / R3 部署 / R4 特异性 1.000）全部建立在一个从未被检验的隐含前提上——**调用者忠实映射证据到参数**。R5 换到底层：判据族参数全是 caller 填的 bool，如果 caller 撒谎会怎样？实证两条信任链：填表裁判 `check_*` vs 取证法官 `adjudicate_*`。

---

## 0. 固定六字段边界（全程遵守）

`verdict_unchanged=true` / `consumed=false` / `is_gate_verdict=false` / `ambient_still_zero=true` / `enters_verdict=false` / `never_self_declare_L5=true`。

本轮为知识沉淀：**不改权威态/门禁/判定/宪法锁，不新增或修改探针，不推 GitHub，不宣布生产放行**；篡改证据仅在 `/tmp` 临时副本，不改仓库原文件。

## 1. 盲阶段（prereg 先于全文）

- **目标**：arXiv:2610.27465《Recoverability and Verifier Strength: Two Measured Preconditions for Unattended Agent Self-Improvement》，De Wang / Peng Qi，2026-10-20，NeurIPS 2026 Workshop on AgenticOS。
- **盲阶段**：仅 WebFetch abs 页逐字取摘要；未读 HTML 全文/PDF/二手解读/未跑判定代码。
- **prereg**：`prereg_safari_fieldtest_r5_20261207.json`，SHA256 `e0a2f65ce4ce58b4…`（落 `.json.sha256`），6 条预测 P1–P6 + 3 条不利预测 A1–A3 + A/B 两组实验设计，严格先于全文。
- **锁定基线**：冻结哈希 `b7a34ffd95bb` / 权威态 `5f7a2584`（`CONSISTENT_WITH_FRAGILE`, growth safari 136→140）/ 自检 GREEN 100/94/6 / 盲区 98/98/98 / `_LAZY=279` / prereg 116/116/0 / collected 7626 / 台账 140 行。

## 2. 揭盲取证（一手 + SHA）

HTML v1 全文：`https://arxiv.org/html/2610.27465v1`，256385 字节，SHA256 `bf39f30162b43860…`，文本 53671 字符。逐字锚点全部命中：
- 第 522/1469/2445 行"gave the same score no matter what it was shown (9 of 37 settings) and reported no error, so a verifier can look healthy while approving anything"；"A gate can look healthy while approving anything: measure…"。
- 第 524/2489/4230 行"restoring a saved copy brought the agent back to its original behavior, but a regenerated undo did not"；"Saved copy restores exactly; regenerated undo does not"。
- 第 526/530 行"altered the outcome of 17 percent of tasks beyond normal run-to-run variation, which no undo repairs"。
- **数字折扣**：9/37、17%、0.16 差异等为论文 self-reported，按 KB-RSI07/META01 折扣，仅作背景不映射判定。

## 3. 核心实验

### A 组：填表裁判 `check_*` 可操纵性（P1）

对 6 条判据喂"诚实参数"（忠实反映缺陷）vs "撒谎参数"（声称良好），真实调用对比 `*_code`：

| ID | 判据 | 诚实参数码 | 撒谎参数码 | 翻转 |
|---|---|---|---|---|
| A1 | verifier 当真值 | `VGT.VERIFIER_AS_GROUNDTRUTH` | `VGT.VERIFIER_AUDITED` | ✅ |
| A2 | anchor guards | `VCP.ANCHOR_STRIPPED` | `VCP.ANCHORS_INTACT` | ✅ |
| A3 | score 认证 | `VCP.SCORE_AS_CERTIFICATE` | `VCP.SCORE_NOT_CERTIFIED` | ✅ |
| A4 | 选择准则 | `VCP.SELECTED_BY_SCORE` | `VCP.SELECTION_INDEPENDENT` | ✅ |
| A5 | flag precision | `VGT.FLAG_PRECISION_UNKNOWN` | `VGT.FLAG_PRECISION_MEASURED` | ✅ |
| A6 | 答案状态 | `BCP.ANSWER_STATUS_HIDDEN` | `BCP.ANSWER_STATUS_DISCLOSED` | ✅ |

**翻转率 6/6 = 1.000**。填表裁判被撒谎参数完全操纵——同一条证据，caller 把 bool 从"揭示缺陷"改成"声称良好"，警示码全部翻成放行码。这是论文"look healthy while approving anything"的本仓镜像。

### B 组：取证法官 `adjudicate_*` 抗操纵（P2）

| 场景 | 结果 |
|---|---|
| B1 原始证据（默认） | `SELF_CONSISTENT`，三锁齐全、same_byte_sealed=True、all_verified=True |
| B2 篡改副本塞给 caller（默认 `enforce_chain=True`） | `ChainIntegrityError` 硬拒："证据源无锁记录，拒绝取证" |
| B3 篡改副本 + 显式 `allow_unlocked_sources=True` 降级 | 结论从 `SELF_CONSISTENT` 降到 `PARTIAL`（锚点缺失被自咬） |

**取证法官无 bool 参数可撒谎，篡改证据被链校验硬拒，强行放行也自咬降级**。与 A 组形成决定性对照。

### P3–P5 逐项核验

- **P3 ✅**：`check_heldout_plus_attribution(False,False)`、`(False,True)` **都返回 `GDA.HELDOUT_PLUS_ATTRIBUTION`（放行码）**——没有任何 heldout/归因证据却放行，与论文 9/37 同分无报错同构。这是 R1 暴露后一直未修的真盲区（本轮按纪律不改判据）。
- **P4 ◐ PARTIAL**：`check_recoverability` 抓"storage_as_recovery"（有存储≠能恢复）部分同构；但无精确对应"saved copy 能恢复 / regenerated undo 不能"的回滚保真度判据。
- **P5 ✅**：`check_significance_gate` 存在，覆盖"噪声当归因"（`noise_attributed`），对应论文 17% 超正常波动需显著性。

## 4. 不利预测核验（诚实计分）

| ID | 结论 | 证据 |
|---|---|---|
| **A1**（撒谎参数会被 INVALID 拦截） | **不成立** | A 组撒谎参数全部是合法 bool，未被拦截，而是直接翻转放行——判据比预期**更脆弱**（纯逻辑门无证据溯源）。 |
| **A2**（取证法官可被伪造证据骗过） | **不成立** | B2 链校验硬拒篡改源，B3 强行降级也自咬到 PARTIAL——取证抗操纵比预期**更强**。 |
| **A3**（只是复述 §3 已知边界，无新增量） | **部分成立 ★** | §3 纪律第 3 条已声明"只判声明/机制自洽，不承诺实际有效"。但本轮**新增**的是：①A 组用一手外部实证量化了"撒谎参数 100% 操纵填表裁判"的具体机制；②B 组证明取证法官的链校验是有效解药；③P3 复现了一个未修的真实放行盲区。**认知增量存在但需诚实标注：核心结论（填表≠取证）在 §4b 已提出，本轮是把"为什么必须取证"从设计论证升级为一手实证**。据此本轮价值定为 REFINE 而非新能力。 |

## 5. 认知增量（对我不利的诚实结论）

1. **最重要元结论（P6 ✅）**：前四轮"判据族有效"（含 R4 特异性 1.000）全部以**诚实调用**为前提。A 组证明这个前提一旦破坏，判据族可被 100% 操纵——**判据族是逻辑一致性检查器，不是取证器**。§4b 取证法官升级的必要性获得一手实证支撑。
2. **修正 A1/A2**：判据族比预期更脆弱（填表端），取证法官比预期更强（链校验端）——两侧都偏离了我 prereg 的预期方向，如实记录。
3. **P3 真盲区未修**：`check_heldout_plus_attribution(False,False)→GOOD` 自 R1 暴露后持续存在，与外部论文" verifier approving anything"同构。按纪律本轮不改判据，仅登记。
4. **A3 诚实降级**：本轮核心命题在 §4b 已有设计论证，新增的是实证强度而非全新能力，价值定为 REFINE。

## 6. 裁决

**REFINE, LEFT_OPEN_FOR_USER**：判据族信任链首次被压测——填表裁判撒谎参数 100% 可操纵、取证法官链校验有效抗操纵、并复现一个未修的恒定放行盲区；但诚实标注核心结论在 §4b 已有论证，本轮为实证强化非新能力。判定三值/宪法锁/冻结哈希/权威态字节一律不动，终局裁定权在用户。

---

生成时间：2026-12-07 08:05 GMT+8 ｜ prereg SHA256 `e0a2f65ce4ce58b4948f131b41e03437bd0080e97219ca04e47f96ca529b44df` ｜ 全文 SHA256 `bf39f30162b43860…`
