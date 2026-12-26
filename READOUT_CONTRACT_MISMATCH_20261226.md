# 夜间巩固判读口径错配 — 彻底修复报告（§4S808）

> 用户授权原文：**「彻底解决判读口径错配问题。」**（2026-12-26 10:04 GMT+8）
> 一手审计目录：`audit_readout_contract_mismatch_20261226/`（prereg 前锁 `f7e32f25`，anchors 60/60 逐字节唯一命中 `17e875b4`，零 miss / 零豁免）
> 边界：只读离线体检轨道，**不进 verdict、不编译门禁、不翻三值六字段、不注册 `_LAZY`、不自封 GREEN、不推送（攒批）**；终裁权在用户。

## 1. 问题定性（一手现场，非推测）

改前判读器 `svagent/sleep_consolidation_gate.py::live_sweep` 对 `selfcheck()` 返回值只做 `clean` 三分法：

```python
if r.get("clean") is True:      replay_outcome = "CLEAN_GREEN"   # grade AWAKE
elif "clean" in r:              replay_outcome = "SCORED"        # grade SCORED_ONLY
else:                           replay_outcome = "NO_CLEAN_FIELD"# grade NO_CONTRACT
```

现场抽取 344 个「有 `selfcheck` 且无 `live_regression`」候选的真实契约分布（见 `first_hand_evidence.json`）：

| 一手契约形态 | 数量 | 改前判读 | 实际语义 |
|---|---:|---|---|
| `flag=*_SCORED` + `passed == n` | **234** | `NO_CLEAN_FIELD → NO_CONTRACT` | 评分型契约，全 shot 通过 |
| `all_passed / all_pass is True` | 46 | `NO_CLEAN_FIELD → NO_CONTRACT` | 显式全通过契约 |
| `passed/total`（含 `failed=[]`） | 19 | `NO_CLEAN_FIELD → NO_CONTRACT` | 计数型全通过契约 |
| `ok / all_ok is True` | 9 | `NO_CLEAN_FIELD → NO_CONTRACT` | 布尔健康契约 |
| `clean is True` | 25 | `CLEAN_GREEN → AWAKE` | 显式净契约（唯一合法 AWAKE） |
| 非 dict（返回 `None`） | 11 | `NO_CLEAN_FIELD → NO_CONTRACT` | 真无契约 |

改前 `live_sweep(max_replay=12)`：`n_awake=2 / n_scored=0 / n_no_contract=10 / n_dormant=331`。即 **308 个有一手健康契约的评分型模块被系统性谎报为「无契约」**，用户所问的 11 个模块全部落在 `SCORED_FLAG_PASSED_EQ` 这一类。

错配分三层：
1. **契约识别错配**：只认 `clean`，不认本仓主流 `flag=*_SCORED` + `passed/n` 契约。
2. **判读器反例缺口**：`check_g2` 只守 `SCORED` 冒充 `CLEAN_GREEN`（`G2_CONFLATE`），缺镜像反例「评分型契约被误标 `NO_CLEAN_FIELD`」。
3. **画像不携带契约依据**：portrait 无 `contract_kind` / `contract_healthy`，无法回源判读，也无法区分「评分型全通过」与「真无契约」。

## 2. 修复（加严口径，绝非放水）

- **新增受控枚举 `CONTRACT_KIND` / `SCORED_CONTRACT_KINDS` 与纯函数 `classify_selfcheck_contract(result)`**：按明确字段路径判读，不裸扫 bool（`consumed=False` 等六字段不参与健康判定）；
  - `clean is True` → `CLEAN_GREEN`（保持唯一 `AWAKE` 来源）；
  - 评分型且健康 → `SCORED` / `SCORED_ONLY`，**绝不升格为 `CLEAN_GREEN`**（守 `G2_CONFLATE`）；
  - 评分型但失败（`passed != n`、`all_passed=False`、`failed` 非空）→ `ERROR`，真实暴露不掩盖；
  - `failed` 兼容两型：int 计数（`0` 为零失败）与 list/tuple 失败项清单（`[]` 为零失败），避免引入新错配；
  - 真无健康字段 / 非 dict → `NO_CLEAN_FIELD` / `NO_CONTRACT`。
- **`check_g2` 双向焊死**：新增可选 `scored_contract_present`（非 bool 报 `_INV`）；`NO_CLEAN_FIELD + scored_contract_present=True` → `G2_CONFLATE`；`selfcheck()` 增补镜像反例与 12 发契约判读正反例（35 → 50 发）。
- **portrait 契约留痕**：真跑画像新增 `contract_kind` / `contract_healthy` / `scored_contract_present`，`live_sweep` 新增 `n_scored_contract_recognized`；`live()` 新增 `live_no_scored_mislabeled_no_contract` 与 `live_no_conflate_scored_as_awake` 双向守卫。
- **CLI 口径同步**：`tools/nightly_consolidation.py` 画像报告新增「评分型契约识别」计数行。
- **受控枚举零改动**：`REPLAY_OUTCOME` / `GRADE` / `AWAKE_STATE` / `SIX_FIELDS` / `FORCED_REPLAY_WHITELIST` 全部保持 prereg `90f7686d…` 原值，不新增 outcome、不改判据阈值、不改历史台账。

## 3. 改后一手现场与验证

| 指标 | 改前 | 改后 |
|---|---:|---:|
| 344 候选 `SCORED` | 0 | **308** |
| 344 候选 `CLEAN_GREEN` | 25 | 25（**零虚增**） |
| 344 候选 `NO_CLEAN_FIELD` | 319 | **11**（仅真无契约的非 dict） |
| 344 候选 `ERROR` 误报 | — | **0** |
| `live_sweep(max_replay=12)` 分级 | 2 / 0 / 10 / 331 | **2 AWAKE / 9 SCORED_ONLY / 0 NO_CONTRACT / 332 DORMANT** |

11 个指定模块在 `roster_plan` 真跑下全部为 `SCORED / SCORED_ONLY / SCORED_FLAG_PASS / contract_healthy=True`，唯一 `AWAKE` 仍只来自用户裁定白名单 `heterogeneous_compute_gate`。

- 新增守卫测试 `tests/test_readout_contract_mismatch_20261226.py`：**29/29 通过**；
- 既有夜间巩固相关 5 个测试文件：**222/222 通过**；
- 真实台账增长按纪律另立 **RDB-19 / E1 rebaseline20**（208/208、反例 5/5、verify 35/35），`tier1` 8→9、`audit_all_exact` 154→155 的既有断言按单调递增同步，不放宽；
- 2026-12-17 FMA 前锁 `sources.json` 不回改，两演进源另立 `current_source_sha.json` 双向精确核对；
- `finalize` 全量 pytest：**12960 passed / 2 skipped / 12962 collected，0 failed**，`accept all_ok=true`；
- `verify-audit`：**60/60 锚点逐字节唯一命中，all_ok=true**；
- 冻结五件套、判定三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 与六字段全部零漂移。

## 4. 边界与后续

`DORMANT` 仍非废弃、`SCORED_ONLY` 不等同转正；是否把个别评分型探针补 `clean` 契约或纳入主自检注册表，仍由用户逐项裁定。本轮不推送，按「先攒批再推」继续累积本地增量。
