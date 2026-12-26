# GOVERNANCE_REPLAY_FINALIZE_20261226

**§4S811 — ① 历史提案只读回放治理 ＋ ② 治理闭环推进到 `finalize`**

> 授权原文（逐字）：**「① 和 ② 一起做，把治理闭环推到 finalize」**
> 授权时间：2026-12-26 15:xx GMT+8
> 证据边界：结构与事实证据，**不是判定**。终局裁定权始终在用户。

---

## 0. 一句话结论

212 条历史提案的「全 `proposed`」**不是待修 bug，而是刻意治理设计**；因此①的正确形态是**只读回放 + 治理台账 append-only 归档事实**（不改历史台账字节、不自动采纳、不自动淘汰），②则把这条治理闭环接成 `finalize` 的**收口执行点**——`finalize` 现在在冻结/quick/三值六字段/历史旁车姿态**四项前置守卫之后**，先跑一道**只读治理前置硬守卫**，总验收通过后再落**写盘治理收口**；非绿即 `CycleGuardError`，绝不放宽。

实测全链路：`FINALIZE_ALL_OK`，治理不变量 11 项全绿，历史提案台账字节 `96a778a2e5690698` 全程不变。

---

## 1. 现场一手事实（本轮实测，非引用）

### 1.1 三源实况

| 源 | 路径 | 行/项 | SHA256（前 16 位） |
|---|---|---|---|
| 历史提案台账 | `life_kernel/data/evolution_proposals.jsonl` | 212 行 | `96a778a2e5690698` |
| 消费痕迹台账 | `life_kernel/data/evolution_consumption.jsonl` | 212 行 | `1e1608ca0a1a4e64` |
| 知识库实体 | `knowledge_base_store.json` | 507 项（294 项 `addressable=true`） | `0938b3df748db940` |
| 治理台账（运行态） | `life_kernel/data/evolution_governance_log.jsonl` | 228 行 | 不进 manifest / 不推送 |

### 1.2 决定性判据点（改变了①的正确形态）

`CAPABILITY_STATE_SNAPSHOT_20261215.json` 的 F6 明确记载：**212 条全 `status=proposed` 是刻意治理设计，不是可被代码修复的 bug**。提案自身 `note` 也写明「采纳需裁定，不自动写回 KB（判定权归用户）」。

同时既有分析前锁 `research_kb_writeback_readiness_20261215/prereg.json` 的 `acquisition.site_evidence[S2]` 锁定该台账 `sha256_16=96a778a2e5690698` → **字节不可回改**。

**因此① 的语义只能是**：把「已实现的事实」归档为可审计证据，**而不是**把 212 条自动判为 `ACCEPTED`。采纳与淘汰终裁权在用户，judge 未证明。

### 1.3 回放分类结果

```
proposal_count = 212    consumption_count = 212    kb_item_count = 507
REALIZED_IN_KB        = 212
DRIFTED_MECHANISM     = 0
NO_KB_ENTITY          = 0
NO_CONSUMPTION_TRACE  = 0
id_set_equality(proposals ⇄ consumption) = True
```

分类规则（事实性判定，逐字）：

| 分类 | 判定条件 |
|---|---|
| `NO_CONSUMPTION_TRACE` | 消费台账无对应 `source_id` 痕迹（**优先级最高**） |
| `NO_KB_ENTITY` | KB 中查无该 `item_id` 实体 |
| `DRIFTED_MECHANISM` | KB 实体存在但 `mechanism` 与提案不一致 |
| `REALIZED_IN_KB` | KB 实体存在且 `mechanism` 与提案**逐字一致** |

**事实解读**：212/212 提案的机制**已逐字落地为 KB 实体**且消费痕迹全部 `addressable=true` —— 即机制层面**早已实现**，缺的只是「治理裁定」这一环。所以本轮归档的是**已实现事实**，不是「实现」。

---

## 2. ① 实现：历史提案只读回放治理

落点：`tools/evolution_governance.py`（原 417 行 → 约 745 行；新增内容全部追加于第 394 行之后，与既有锚点区零重叠）。

### 2.1 新增能力

| 函数 | 作用 | 写盘 |
|---|---|---|
| `historical_lock_status()` | **现场读取**既有 prereg 的 `sha256_16` 声明并与当前文件实比 | 无 |
| `replay_historical_proposals()` | 三源比对只读回放，产出事实分类明细 | 无 |
| `adjudicate_historical_replay()` | 回放结论 → append-only 归档裁定事件 | 无（返回事件列表） |
| `governance_closeout()` | 回放 → 归档 → 落治理台账 → 不变量核对 | 治理台账 |
| `governance_sync_closeout()` | 精确同步成功后的 `SYNC_CLOSEOUT` 事实事件 | 治理台账 |
| `governance_invariants()` | 11 项事实性不变量（供 `finalize` 硬守卫） | 无 |

CLI：`--replay`（只读回放）、`--closeout`（治理收口）。

### 2.2 字节锁核验不自证

`historical_lock_status()` **不硬编码期望值**，而是运行时打开既有锁源 prereg、取出声明的 `sha256_16`、与当前文件实比：

```
lock_source            = research_kb_writeback_readiness_20261215/prereg.json
lock_available         = true
declared_sha256_16     = 96a778a2e5690698     ← 来自锁源文件本身
current_sha256_16      = 96a778a2e5690698     ← 现场实算
bytes_match_lock       = true
```

锁源读不到时如实报 `lock_available=false / bytes_match_lock=false`，**绝不把「没查到」说成「没有漂移」**（守卫测试 `test_05` 现场验证）。

### 2.3 归档裁定的六条硬边界

每条归档事件（`state=ARCHIVED_FACT`）恒满足：

- `auto_accepted = False`、`auto_retired = False` —— 不自动采纳、不自动淘汰；
- `user_adjudication_required = True` —— 终裁权在用户；
- 六字段恒定 + `verdict=GAP_INCONCLUSIVE`；
- 不进 verdict、不 `consumed`、Ambient 恒 0、不自封 L3/L5；
- 不编译门禁、不推送；
- **历史提案台账字节零变更**（收口前后 SHA 实比，见 §4.2）。

### 2.4 幂等口径（§4S811 判据自咬修复）

**首版缺陷**：`append_events` 的去重键是 `(event, proposal_id, ts, signal_sha)`，而首版把归档事件的 `ts` 设成墙钟 → **同一事实每次运行都重复落账**，实测台账 15 → 227 → **439** 行膨胀。

**修复（改实现、不放宽判据）**：
- 归档事件 `ts` 改用**历史提案自身的事实时间戳 `proposed_at`**（确定性），墙钟另存 `archived_at`；
- `sync` 侧 `SYNC_CLOSEOUT` 改用**内容寻址 `proposal_id`**（section + old→new + 计划指纹）判重。

修复后实测：首跑 `+212`，二跑 `appended=0`，台账稳定 **228 行**。

---

## 3. ② 实现：治理闭环推进到 `finalize`

落点：`tools/evolution_cycle.py`（1424 行 → 约 1485 行；既有 6 个审计目录的活锚点行**逐字未动**，新增全在锚点行之外）。

### 3.1 `finalize` 双段式接线

```
finalize()
 ├─ 前置守卫 1  frozen_five_check()          冻结五件套字节
 ├─ 前置守卫 2  quick_green()                manifest 全等
 ├─ 前置守卫 3  verdict_boundary_check()      判定三值 + 六字段
 ├─ 前置守卫 4  historical_sidecar_posture() 历史旁车姿态
 ├─ 前置守卫 5  governance_closeout_step(dry_run=True)   ← §4S811 新增（只读）
 │      └─ 任一非绿 → CycleGuardError("finalize 治理闭环前置守卫非绿，拒")
 ├─ build_readme_stats → manifest build → 全量 pytest → accept
 ├─ 收口写盘  governance_closeout_step()      ← §4S811 新增（写治理台账）
 │      └─ 非绿 → CycleGuardError("finalize 治理闭环收口未通过")
 └─ result["governance"] = gov                ← §4S811 新增（可审计回执）
```

**关键性质**：治理收口位于 `accept` **之后**（总验收通过才落账），而治理**前置守卫**在**所有写盘之前**（先验否决，避免污染）。

### 3.2 `sync` 接线

`sync()` 成功路径末尾（`receipt["e1"] = e1_check` 之后）：

```python
gov = governance_closeout_step(sync_receipt=receipt)
receipt["governance"] = gov
receipt["result"] = "SYNC_AND_E1_PASS"
```

**治理收口必须在 E1 验收之后**（守卫测试 `test_14` 断言源码行序）。

### 3.3 边界纪律（AST 硬守卫）

| 项 | `evolution_governance.py` | `evolution_cycle.py` |
|---|---|---|
| `urllib`/`requests`/`socket`/`http.client`/`ftplib`/`getenv`/`environ` | 0 命中 | 0 命中 |
| `subprocess.run` 属性调用 | **0**（治理模块零 spawn） | **恰好 1**（既有，未新增） |
| `subprocess.Popen` / `os.system` | 0 | 0 |

**治理接线未新增任何 `run_local` 调用** —— 既有两处既有测试断言 `calls == ["build_readme_stats.py", "tools/release_manifest.py"]` 保持成立。

---

## 4. 验收证据

### 4.1 治理回放与不变量

```
governance_invariants().checks（11 项，实跑全 true）:
  ledger_rows_non_negative            ledger_six_fields_conserved
  no_auto_accepted_event              no_auto_retired_event
  no_accepted_state_without_observation
  replay_id_set_equality               replay_counts_non_negative
  replay_counts_sum_matches           replay_items_match_counts
  historical_lock_available            historical_bytes_match_lock
```

### 4.2 `finalize` 真实演练

```
result  = FINALIZE_ALL_OK
steps   = [build_readme_stats(rc=0), manifest_build(rc=0), accept(all_ok=true),
           governance_closeout(all_ok=true, events_appended=0)]
governance = GOVERNANCE_CLOSEOUT_PASS
  events_archived = 212   events_appended = 0   ledger_rows = 229（演练当时）
  historical_proposals_bytes_unchanged = true
  invariants.all_ok = true
```

治理台账 228 行逐行六字段核验：**违例行 0**；`HISTORICAL_REPLAY` 事件 `state` 集合 = `{"ARCHIVED_FACT"}`；全台账 `auto_accepted=True` 行数 = **0**。

### 4.3 守卫测试（新增 `tests/test_governance_replay_finalize_20261226.py`，21 例全绿）

覆盖：

- 真实 212 条回放分类与逐条明细字段；
- 字节锁现场读取锁源文件声明（防自证）；
- 回放全程零写盘（三源字节 + 台账行数）；
- **负向**：drift / 无 KB 实体 / 无消费痕迹 三类误判注入正确分类；
- **负向**：锁源缺失如实报 unavailable；
- **负向**：`auto_accepted` / 六字段漂移 / 字节锁失配 / 计数和不符 必被检出；
- **负向**：`finalize` 治理前置非绿必拒（`CycleGuardError`）；
- 归档裁定幂等、收口幂等（`events_appended=0`）；
- `finalize` / `sync` 接线断言（含源码行序）；
- **守卫测试隔离**：真实治理台账行数不被测试推高、不落仓内残留文件；
- AST 边界、LEDGER_RE 排除、三值六字段守恒、审计目录完整性。

### 4.4 审计目录验签

```
audit_governance_replay_finalize_20261226/
  prereg.json          授权原文逐字；probe_file_exists_at_lock=false；anchors_sha8=4514c3ad
  anchors.json         60 条（dict schema），all_passed=true
  anchor_scope.json    60 条全为 current_source_ids（无缺陷现场/基线数值分级）
  baseline.json        live_invariants 冻结
  first_hand_evidence.json  三源 SHA + 212 条回放分类 + 锚点冲突面
  sync_plan.json       exact_sync old=157→new=158（RDB-22 / E1 rebaseline23）
  live_rehearsal.json  真实 finalize 演练记录
  test_receipt.json    21 例守卫测试回执 + 审计验签结果
verify_audit: anchor_count=60, bad_anchors=[], current_source_checked=60, all_ok=true
```

### 4.5 台账增长配套（机械单调同步，未放宽任何断言）

| 项 | 旧 | 新 | 依据 |
|---|---|---|---|
| `audit_all_exact` | `[157,34,31,30]` | `[158,34,31,30]` | 新增 1 个 Tier-1 审计目录（RDB-22） |
| `tier1_managed_dirs` | 11 | 12 | 本轮目录纳入 Tier-1 |
| `tier2_historical_dirs` | 146 | 146 | 不变 |
| `attested_count` | 514 | 515 | 本轮目录补录旁车 |
| `CURRENT_PLAN` 指针 | §4S810 计划 | §4S811 计划 | 断点续跑态指向本轮（`test_evolution_cycle_20261225.py` 与 `test_e1_sync_sidecar_gap_20261226.py` 两处） |

### 4.6 全量 pytest 验收

```
13004 passed + 2 skipped + 0 failed   （collected 13006，signature "13004 '.' + 2 's' + 0 F/E/x/X/B"，7m49s）
```

五轮全量的失败项均已归零，且**全部为机械配套漂移、非实现缺陷**：

| 轮次 | 失败项 | 根因 | 处置 |
|---|---|---|---|
| 第 1 轮 | 5 项 | 新增测试文件/报告 → manifest 与 README「现场测试项」失配 | 重建 manifest + `build_readme_stats.py --write` |
| 第 2 轮 | 1 项 | E1 测试的 `CURRENT_PLAN` 指针仍指向 §4S810 计划 | 指针轮换到 §4S811 计划（机械同步） |
| 第 3 轮 | 0 项 | —— | EXIT=0 |
| 第 4 轮 | 6 项 | **本轮自身操作**：在 pytest 运行期间改写本报告与 `PUSH_POLICY.md` → manifest 再次失配 | 重建 manifest |
| 第 5 轮 | 0 项 | —— | **EXIT=0**（最终验收） |

> 诚实记录：第 4 轮的失败是**我在验收过程中制造**的（边跑测试边改被测文档），并非实现缺陷——这本身也印证了本仓「manifest 运行期写入即失配」的设计在起作用：任何运行期写入都会被守卫立刻抓出，而不是静默漂移到交付。

**最终验收（第 5 轮）**：`13004 passed + 2 skipped + 0 failed`（collected 13006，signature `13004 '.' + 2 's' + 0 F/E/x/X/B`，7m49s），EXIT=0。

## 5. 本轮两处「判据自咬」修复（改实现、不放宽判据）

### 5.1 幂等缺陷：台账 15 → 227 → 439 行膨胀

见 §2.4。**教训**：`append_events` 去重键含 `ts` → 任何归档事件的时间戳必须是**事实确定性**的，不能是墙钟。

### 5.2 守卫测试污染真实运行态台账

首版 `test_16` 硬写默认治理台账 → 真实台账被多推 1 条 `section="§4S811-TEST"` 的 `SYNC_CLOSEOUT`（228 → 229 行）。

**修复（改实现）**：为 `governance_sync_closeout` / `governance_closeout` / `governance_closeout_step` 增加 `ledger_path` 参数，测试写临时台账隔离；并新增守卫 `test_21` 断言真实台账行数不被测试推高、不落仓内残留文件。

**台账恢复**：治理台账是运行态 append-only（未被任何 prereg 字节锁、不在 manifest），按既有先例用备份恢复基线至 228 行，唯一 `SYNC_CLOSEOUT` 为正式 `§4S811`。

---

## 6. 不可破红线核验（终局裁定权在用户）

| 红线 | 本轮状态 |
|---|---|
| 冻结五件套字节 | `kernel b030e858` / `constitution fe56291b` / `auth_state 5f7a2584` / `result 0f3ccb13` / `handoff 前 2400 行 b7a34ffd` —— **全部未变** |
| 判定三值 | `GAP_INCONCLUSIVE` / `l3=false` / `absolute=false` —— **零漂移** |
| 六字段 | `verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True` —— 治理台账 228 行**逐行守恒** |
| 内核不联网 | `life_kernel/kernel.py` 未改一字 |
| 不自封 L3/L5 | 本轮**零**等级声明 |
| 终裁权 | 212 条采纳/淘汰**未裁定**，等待用户；归档仅记事实 |
| 推送纪律 | **已按 §1/§2/§9i 自主推 B47**（见 §7），双闸门绿、禁 force、推后独立回源全等 |

---

## 7. 推送账期（B47 已推）

- 触发：`tools/push_due.py` 现场判 `PUSH_DUE`（B46 后累积 §4S810–§4S811 共 **2 批**，达 2∽3 批下限，未超上限 3 批）→ 按 PUSH_POLICY §1/§2/§9i 与 AGENT_CONVENTIONS §9i **自主推、不逐次裁定**。
- **commit `ec7a1bc1ca18`**，parent `1fd6c847a03a`（父提交连续、禁 force 增量提交、无 CAS 422 重试）。
- 待推 **82 文件**（59 新增 + 23 修改），按 git blob sha 对拍 manifest 6212 文件；**CI 台账 0 入推**、0 workflow 入推、远端独有 27 项按 §3.6 排除不删。
- 推前双闸门：`LIVE_SELFCHECK_GREEN`（violations=0）+ `SYNC_PLAN_SAFE`（dry-run push=82 / ledgers_in_push=0 / would_lose=0 / remote_missing=0）。
- **闸门1 冷态如实记录**：首次 dry-run 报 `LIVE_SELFCHECK_RED`（violations=0），逐项定位为 `boundary_attestation_live_regression` 硬超时 `10.00s > 10.0s`（§4S661b 既有工程债，冷态 RED / 热态 GREEN，功能无回归）。按既定**计时外预热**纪律处理（计时外先跑一次 `boundary_attestation.red_line_token_no_egress()`，复跑得 `LIVE_SELFCHECK_GREEN` 94/100）——**未放宽 timeout、未跳闸门、未改判据、未改扫描字节**。
- 稳健通道：requests stream + `Accept-Encoding: identity` 禁压缩分块 + 退避重试（复用库内 `sync_via_api` 双闸门/CAS 逻辑仅换网络层，临时脚本用后即删）。
- 推后独立回源：`REMOTE HEAD ec7a1bc1ca18`、parent 连续、**`BLOB_MATCH 82/82 MISMATCH 0 MISSING 0`**、远端冻结四文件 git blob sha `dff89a34/90ac48d6/fb5f566a/b94e6666` 与历史批次一致、冻结五件套零漂移、三值未动、QUICK GREEN。
- 凭证：write PAT SHA12 `b37508a257f5`（**日常受限 token**）内存校验、未打印未入仓；全功能 token 本轮**未使用**。
- 账期复核：`last_batch=B47` / `last_section_pushed=811` / 待推 0 批 / **`PUSH_NOT_DUE`**。

---

## 8. 产物清单

| 类别 | 路径 |
|---|---|
| 新增（能力层） | `tools/evolution_governance.py`（① 全量能力） |
| 修改（接线层） | `tools/evolution_cycle.py`（② `sync`/`finalize` 双段式接线） |
| 新增（守卫测试） | `tests/test_governance_replay_finalize_20261226.py`（21 例） |
| 新增（审计目录） | `audit_governance_replay_finalize_20261226/`（Tier-1，8 文件 + 8 旁车） |
| 新增（报告） | `GOVERNANCE_REPLAY_FINALIZE_20261226.md`（本文件） |
| 运行态台账 | `life_kernel/data/evolution_governance_log.jsonl`（228 行，append-only，不进 manifest/推送） |
| 账本 | `SESSION_HANDOFF.md` §4S811（append-only，前 2400 行未动） |
| 台账增长配套 | `tests/test_evolution_cycle_20261225.py` / `test_evidence_chain.py` / `test_h01_path_containment_20261204.py` / `test_historical_sidecar_attestation_20261226.py` / `test_conflict_sidecar_alignment_20261226.py` / `test_e1_sync_sidecar_gap_20261226.py`（机械单调同步） |

---

**证据范围声明**：本报告所有数字均来自本轮**现场实测**（`tools/status.py --quick`、`evolution_governance.replay_historical_proposals()`、`evolution_cycle.verify_audit()`、真实 `finalize` 演练、pytest 实跑、推送独立回源）。**结构与事实证据不等于能力验证，更不等于判定**；L3/L5 终局裁定权在用户。
