# SAFARI_SIGNAL_MASKING_20261226

**§4S812 — 一轮 Safari 外部一手检索 + 候选遮蔽缺陷修复**

> 授权原文（逐字）：**「去Safari吧」**
> 授权时间：2026-12-26 21:44 GMT+8
> 证据边界：结构与一手事实证据，**不是判定**。终局裁定权始终在用户。

---

## 0. 一句话结论

Safari 真跑成功，取回 3 条一手 arXiv Atom（逐字锚点 2/2 全绿）。但实跑**当场暴露一个真实缺陷**：去重只判首条，首条若已留痕 → 整轮判 `SAFARI_DUPLICATE`，列表里**真正的新候选被整体遮蔽**（`2612.41454` WAM Beats VLA、`2612.41447` Language-Centric Causal World Models 未能入库）。

修复后又连带暴露**两个幂等缺口**和一个**锚点假阳性**，共 4 个缺陷全部改实现修掉（不放宽判据、不改去重语义、不动 allowlist/配额）。修复后：三条候选全部入库、跨运行稳态幂等（台账 233 → 233 → 233）、真实场景锚点仍全绿。

---

## 1. 一手现场事实

### 1.1 Safari 实跑（MANUAL，不占夜间配额）

| 项 | 值 |
|---|---|
| 触发 | `MANUAL`（当前 21:44 未入夜，窗口 22:00–06:00；`quota_consumed=false`） |
| URL | `export.arxiv.org/api/query?search_query=cat:cs.AI+OR+cat:cs.SE&start=0&max_results=3&sortBy=submittedDate&sortOrder=descending` |
| allowlist 硬检查 | `EGRESS.FETCH_OK`（host `export.arxiv.org`） |
| HTTP | 200，8551 字节 |
| 原始字节 SHA256 | `0a23d3ac2e85c2c63e660183be5914640d940f8945b662fb0f1d3881f0859189` |
| 分析前锁 SHA256 | `dd4a2b8d9c0883414f20bdb12d4778c1ca7a2f699ef737580fb54d4fc6d42ebb` |
| 逐字锚点 | 3/3 条 `verbatim_hits=2/2`、`verbatim_verified=true` |

### 1.2 三条一手锚点

| arXiv id | 标题 | published | 逐字锚点 |
|---|---|---|---|
| `2612.41455` | WorldShop: Training-Free Scene Editing for Interactive World Models | 2026-12-24T18:59:54Z | 2/2 ✓ |
| `2612.41454` | WAM Beats VLA on Most Tasks in a Controlled Comparison | 2026-12-24T18:59:52Z | 2/2 ✓ |
| `2612.41447` | Strongly Language-Centric Causal World Models | 2026-12-24T18:59:21Z | 2/2 ✓ |

按 id 单独取证的两条新候选，一手 Atom 原始字节 SHA：

- `2612.41454` → `c7df1299ddb2e0066ba64a9ce17dcc33c0b6bbe9b371bf3b865462f69fdfb8b3`
- `2612.41447` → `7676b44d06a81b11b6559606c5caa5badca79995969a514300a093a808769379`

---

## 2. 四个缺陷（全部改实现修掉，不放宽判据）

### D1 候选遮蔽（signal masking）

- **根因**：`tools/heartbeat_evolution.py::safari_once` 原先 `picked = None` + `if picked is None and len(hits) == 2` → **只取首条**逐字通过条目；随后只对这**一条**调 `G.dedup_safari`。
- **后果**：首条 `2612.41455` 已在 §4S809 留痕 → 整轮判 `SAFARI_DUPLICATE` → 列表内真正的新候选 `2612.41454` / `2612.41447` **既未入候选库、也无留痕**。
- **修法**：收集全部逐字通过条目 `verified[]` → 逐条调 `dedup_safari` → `picked` 取**首个未被去重命中**者；全列表判重结果逐条留痕（`candidate_signals`）；全部重复时如实报 `all_candidates_duplicate=True` + `picked_entry=None`，**不硬造新候选**。
- **未改**：去重判据本身（`arxiv_id` / `signal_sha` 双键）、`borrow_stage` 语义、allowlist、配额。

### D2 幂等缺口：ts 用墙钟（与 §4S811 `HISTORICAL_REPLAY` 同构）

- **事实**：首版修复把事件 `ts` 设为墙钟，而 `append_events` 去重键是 `(event, proposal_id, ts, signal_sha)` → 同一候选跨运行重复落账。
- **修法**：`dedup_safari` 新增 `fact_ts` 参数 —— `ts` 取候选自身 `published`（事实确定性），墙钟另存 `observed_at`。不传 `fact_ts` 时退回墙钟（向后兼容）。

### D3 无界增长：signal_sha 含批次字节

- **事实**：`signal_sha` 原含整份 Atom 的 `source_sha256`。arXiv 每夜有新论文 → 整份字节变 → sig 变 → 同一 `arxiv_id` 每夜产生**新**事件 → 台账无界增长（实测第二跑 231→233）。
- **修法**：`signal_sha` 改为**候选级**（`arxiv_id + url`）；批次字节另存 `batch_signal_sha` 作取料证据，信息不丢。

### D4 锚点假阳性（取料判据过松）

- **事实**：原判定用「子串是否出现在整份 raw 里」。守卫测试的 fixture `<id>other</id>` 明明不是 arXiv URL，却因子串 `other` 出现在 raw 中被**误判为逐字命中**。
- **修法**（**收紧**，非放宽）：id 须为完整 arXiv abs URL 形态（`^https?://arxiv\.org/abs/\d{4}\.\d{4,5}(v\d+)?$`）且原文逐字出现在 `<id>` 标签内；title 须逐字出现在 `<title>` 标签内。
- **验证**：真实场景三条锚点修复后仍全绿（`id_shape_ok=true`、`hits=2/2`）。

---

## 3. 修复后验收

### 3.1 候选库（治理台账 `life_kernel/data/evolution_governance_log.jsonl`）

```
SAFARI_SIGNAL    2612.41455   (§4S809 历史留痕，保留)
SAFARI_DUPLICATE 2612.41455   (修复后新增：首批即命中已留痕)
SAFARI_SIGNAL    2612.41454   ← 本轮修复后才入库
SAFARI_SIGNAL    2612.41447   ← 本轮修复后才入库
SAFARI_DUPLICATE 2612.41454
SAFARI_DUPLICATE 2612.41447
```

台账 **233 行**，六字段逐行守恒、违例 0 行、`auto_accepted=True` 行数 0。

### 3.2 幂等（稳态）

| 跑次 | 台账行数 | 说明 |
|---|---|---|
| 基线 | 228 | 修复前清理到基线 |
| 跑 1 | 231 | 2 条新候选首次入库（+2 SIGNAL） |
| 跑 2 | 233 | SIGNAL→DUPLICATE 一次性转换（+2，有界） |
| 跑 3 | 233 | **完全稳定** |
| 跑 4 | 233 | **完全稳定** |

### 3.3 语义正确性

修复后真实跑：`all_candidates_duplicate=true`、`picked_entry=null` —— 因为三条候选此时都已入库。如实报「整轮重复」而不是硬造新候选，这是**正确语义**（不是缺陷）。

### 3.4 守卫测试（新增 `tests/test_safari_signal_masking_20261226.py`，9 例全绿）

覆盖：候选遮蔽修复（picked 取首个未命中者）、全列表逐条留痕、负向（全部重复不硬造）、负向（锚点不达标仍报 `NO_VERBATIM_ANCHOR`）、负向（短 id 假阳性被收紧拦截）、`signal_sha` 候选级、跨运行稳态幂等、事实时间戳口径、allowlist/配额/六字段/不自动编译边界、审计目录前锁与授权原文。

既有测试零回归：`tests/test_heartbeat_evolution_push_20261226.py` + `tests/test_evolution_governance_20261226.py` + 本轮 9 例 = **32 passed**。

台账增长配套走既定 `plan` → `sync`（RDB-23 / E1 rebaseline24，`audit_all_exact` 158→159、`tier1_managed_dirs` 12→13、tier2 保持 146），`sync` 返回 **`SYNC_AND_E1_PASS`**。

> **值得记的一笔**：本轮 `sync` 返回体里出现了 `sync_closeout` 段（`SYNC_CLOSEOUT` +1）——这是 §4S811 刚接线的治理闭环**首次在真实链路上自动落账**，不是测试桩。接线不是纸上的。

### 3.5 全量 pytest 验收

```
13013 passed + 2 skipped + 0 failed   （collected 13015，signature "13013 '.' + 2 's' + 0 F/E/x/X/B"，8m13s）
```

五轮全量的失败项均已归零，**全部为机械配套漂移、非实现缺陷**：

| 轮次 | 失败项 | 根因 | 处置 |
|---|---|---|---|
| 第 1 轮 | 6 项 | 新增审计目录/测试文件 → manifest 与 README 失配；`audit_all_exact` 158→159、`tier1` 12→13 未同步 | 走既定 `plan`→`sync`（RDB-23 / E1 rebaseline24）+ 机械单调同步断言 |
| 第 2 轮 | 4 项 | `CURRENT_PLAN` 指针仍指向 §4S811 计划；`audit_all_exact` 断言未同步 | 指针轮换到 §4S812 计划 + 断言同步至 159 |
| 第 3 轮 | 6 项 | **本轮自身操作**：在 pytest 运行期间落盘 `finalize_receipt.json` → manifest 失配 | 重建 manifest |
| 第 4 轮 | 6 项 | **本轮自身操作**：在 pytest 运行期间编辑本报告 §3.4 → manifest 失配 | 重建 manifest |
| 第 5 轮 | 0 项 | —— | **EXIT=0**（最终验收） |

> 诚实记录：第 3、4 轮的失败是**我在验收过程中制造**的（边跑测试边写被测文件），不是实现缺陷。这恰好印证本仓「manifest 运行期写入即失配」的设计在起作用：任何运行期写入都被守卫立刻抓出，而不是静默漂移到交付。

### 3.6 审计目录验签

```
audit_safari_signal_masking_fix_20261226/
  prereg.json      授权原文「去Safari吧」逐字；probe_file_exists_at_lock=false；anchors_sha8=b30aa3d3
  anchors.json     60 条（dict schema），all_passed=true
  anchor_scope.json 60 条全为 current_source_ids
  baseline.json / first_hand_evidence.json / test_receipt.json  各带 .sha256 旁车
verify_audit: anchor_count=60, bad_anchors=[], current_source_checked=60, all_ok=true
```

---

## 4. 不可破红线核验

| 红线 | 本轮状态 |
|---|---|
| 冻结五件套 | `b030e858` / `fe56291b` / `5f7a2584` / `0f3ccb13` / handoff 前 2400 行 `b7a34ffd` —— 未变 |
| 判定三值 | `GAP_INCONCLUSIVE` / `l3=false` / `absolute=false` —— 零漂移 |
| 六字段 | 治理台账 233 行逐行守恒，违例 0 |
| 内核不联网 | `life_kernel/kernel.py` 未改一字；本轮联网仅在能力层 allowlist 内只读 GET |
| allowlist | `export.arxiv.org` 在 `ALLOWLIST` 内，`check_host` = `EGRESS.FETCH_OK` |
| 配额 | MANUAL 演练 `quota_consumed=false`，未动夜间配额 |
| 不自封 L3/L5 | 零等级声明；`auto_compiled=false`；不进 verdict |
| 终裁权 | 三条新候选**仅入库为 SIGNAL**，未立项、未编译、未写回判据/KB |
| 推送纪律 | `PUSH_NOT_DUE`（待推 1 批，未达 2 批下限）→ 攒批不推 |

---

## 5. 诚实边界

- 本轮是**外部新刺激留痕（A 级取料）**，不是能力证据，更不是判定。
- 三条候选的 `borrow_stage` 均为 `SIGNAL` —— 是否立项/机制代码化**由主会话按 §9c 裁定**，本轮不自动写回生产判据。
- 修复的四个缺陷都在**能力层**（`tools/heartbeat_evolution.py`、`tools/evolution_governance.py`），未触碰内核、冻结面、门禁。
- 治理台账为本轮运行态台账（未被任何 prereg 字节锁、不在 manifest/推送面），修复前的墙钟 ts 行按既有先例用备份恢复基线至 228 行，§4S809 历史留痕逐字保留。

---

**证据范围声明**：本报告所有数字来自本轮**现场实测**（`tools/heartbeat_evolution.py --run --action SAFARI --json`、`evolution_governance.dedup_safari`、`evolution_cycle.verify_audit()`、pytest 实跑）。**结构与一手事实证据不等于能力验证，更不等于判定**；L3/L5 终局裁定权在用户。
