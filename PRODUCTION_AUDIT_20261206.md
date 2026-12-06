# 端到端全量交付前生产级审计报告（2026-12-06）

> 用户指令：「请你在真跑实证的基础上，基于本仓 Agent 的定位目标，对本仓进行端到端的全量交付前生产级审计。」
> 审计方式：**全部现场真跑**（非记忆、非自报）。审计范围：权威态/判定态/宪法锁/门禁自检/盲区/注册表/prereg 完整性/manifest/全量测试/近期 57 个探针的生产级风险/交付完整性/远端漂移/推送闸门/自封与放行声明。
> 审计立场：本仓定位是「证据即免疫系统、不自封、终裁权归用户」的开放生命体 Agent，故审计重点是**找出"绿而不实"的伪一致与口径裂缝**，而非复述绿灯。

---

## 0. 结论摘要

| 维度 | 判定 | 关键实测 |
|---|---|---|
| 全量测试 | ✅ **PASS** | 7172 项 100% 通过（14m18s 真跑） |
| 宪法锁 | ✅ **PASS** | `fe56291b…` 字节一致 |
| 判定三值 | ✅ **PASS** | `GAP_INCONCLUSIVE` / l3=false / absolute=false |
| 门禁自检 | ✅ **PASS** | `LIVE_SELFCHECK_GREEN`，100 用例 / 6 no_contract / 边界违规 0 |
| 盲区 | ✅ **PASS** | 98/98/98 |
| prereg 完整性 | ✅ **PASS** | 103/103/0，`PREREG_INTEGRITY_OK` |
| manifest | ✅ **PASS** | `b5e292ab` / 3205 文件 verify OK |
| token 泄漏 | ✅ **PASS** | 3214 文件扫描 0 命中 |
| 探针生产级风险 | ✅ **PASS** | 57 模块 AST 复核 0 危险调用；57/57 selfcheck+live 真绿；0 伪绿模式 |
| 自封 L5/生产放行 | ✅ **PASS** | 6 处命中全为误报（文档/负向参数） |
| **权威态一致性** | 🔴 **P0 缺陷** | `check()` 报 CONSISTENT 但 round/tests 严重失真 |
| **manifest 口径** | 🟠 **P1 缺陷** | 含 20 条 runner 台账，与推送排除策略冲突 |
| **远端漂移** | 🟡 **P2 风险** | 本地 3205 / 远端 3163，§4S507–513 未推 |

**总裁定：交付前审计发现 1 个 P0、1 个 P1、1 个 P2。P0 属"伪一致"——校验器官自己给出了错误的安全感，必须在任何交付/推送声明前修复或显式披露。**

---

## 1. 🔴 P0：权威态 `check()` 报 CONSISTENT 但核心数字严重失真

### 现场证据

```
$ python3 -c "import life_kernel.authoritative_state as A; print(A.check())"
{"ok": true, "verdict": "CONSISTENT", "sha256_ok": true,
 "drifts": [], "handoff_drifts": [], "fields_checked": 11}
```

但同一时刻实测：

| 字段 | authoritative_state.json | 现场实测 | 差距 |
|---|---|---|---|
| `round` | `§4ij` | 账本最新 **§4S513** | 滞后 5 个 §4S 轮次 |
| `tests_passed` | **1773** | pytest collected **7172** | 差 **5399** |

### 根因（读源码确认，非推测）

`life_kernel/authoritative_state.py:63-131 extract_live_state()`：

```python
# 6) 过渡字段：round / tests_passed 仍从散文超长行正则抽（fragile）
line_no, line = _read_handoff_authority_line()   # 只找第 43 行"权威现状"行
mr = re.search(r"round=(§4[a-z0-9]+)", line)      # 该行自 §4ij 后未更新
mt = re.search(r"全量测试\s*\*\*(\d+)\*\*", line)  # 该行写的是 1773
```

`check()`（:171-207）比对的是 **JSON 快照 vs `extract_live_state()` 重新抽取**——**两者同源同错**。权威行本身自 §4ij 起就没人更新，于是"快照=live 抽取"恒成立，`drifts=[]`，输出 `CONSISTENT`。**这是一个自证式校验：它验证的是"我和我自己一致"，不是"我和现实一致"。**

文档自己承认了这一点（`authoritative_state.json` 的 `migration.note`："round/tests 仍依赖 handoff 散文正则…本轮不假装已彻底消除锚点"），`fragile_fields: ["round","tests_passed"]` 也如实标注。**但 `check()` 的 `verdict: "CONSISTENT"` 与 `ok: true` 没有把 fragile 降级为 WARN**——调用方读 `ok=true` 会误判为可信。

### 为什么是 P0（对本仓定位）

本仓核心信条是"证据即免疫系统、命中不自证"。而权威态校验是**对外声明"我处于什么状态"的唯一机器可读出口**。它当前对两个最关键的数字（轮次、测试量）给出绿灯，而实际偏差 5399 / 5 轮——**免疫系统在这两个字段上失灵且不自知**。任何"交付前状态良好"的声明若引用此 CONSISTENT，都是伪证。

### 修复方向（待用户裁定，本轮不擅自改判定/门禁）

1. `check()` 须对 `fragile_fields` 返回降级态（如 `CONSISTENT_WITH_FRAGILE`）而非裸 `CONSISTENT`，并把 `ok` 置为"仅结构一致、不代表现实一致"。
2. `tests_passed` 应改从 pytest 真实收集数取（可缓存 CI 结果文件），`round` 改从 safari_log 末条 + 轮次注册表取——即 JSON 里 `migration.pending` 已列的两项。
3. 过渡期至少在 `check()` 输出里带上实测值与权威行值的差值，让偏差可见。

---

## 2. 🟠 P1：manifest 覆盖 runner 运行态台账，与推送策略冲突

### 现场证据

```
manifest file_count = 3205
其中 life_kernel/data/*.jsonl 条目 = 20 条
  life_kernel/data/base_beat_log.jsonl      mtime=2026-12-02
  life_kernel/data/circadian_log.jsonl      mtime=2026-12-02
  life_kernel/data/agenda_log.jsonl         mtime=2026-12-02
  ...（autorlbench_selfcheck / entrainment_audit / evolution_proposals 等）
```

而推送闸门 `tools/sync_via_api.py:29` 明确排除：

```python
LEDGER_RE = re.compile(r"^life_kernel/data/[^/]+\.jsonl$")  # runner 台账不推
```

### 影响

- manifest 的 `canonical_digest` 是"发布态"指纹，但 20 条运行态台账计入其中 → **任何一次 beat/circadian 运行都会让本地 manifest digest 抖动**，而这些文件永不推送。
- 结果：本轮就出现"manifest 重建后 digest 变化"与"实际交付内容变化"无法区分的情况。§4S506 曾因 manifest 反身漂移二次推送才收敛，正是这类问题的前兆。
- 口径不一致本身违反本仓"判据单一真源"纪律：发布指纹与推送范围应同源。

### 修复方向（待裁定）

把 `LEDGER_RE` 同款排除规则并入 `tools/release_manifest.py` 的 `excluded_dirs/excluded_names`（当前只排除 `.git/.pytest_cache/__pycache__/build` 与 4 个固定名），使 manifest 与推送范围一致；或反之明确声明"manifest 覆盖全工作区、推送是子集"，并在 verify 输出里标注差集。

---

## 3. 🟡 P2：本地/远端双向漂移，§4S507–513 未推

### 现场证据（只读 GitHub API，token 仅内存）

```
远端 HEAD        : 7c8241151d7d  (2026-12-06T03:37:15Z)
远端 commit msg  : "Base beat §4ba run … external woken_by + real takeover execution"
远端 manifest    : ba0045620a02 / 3163 文件
本地 manifest    : b5e292aba5e5 / 3205 文件  (+42)
远端根目录       : prereg_rdqa_source_grounding_20261206.json -> ABSENT
                   RDQA_DEEP_READ_20261206.md               -> ABSENT
```

### 判定

- 远端 HEAD 由**自动化 base beat** 推进（非人工提交），本地由 §4S507–513 人工轮次推进 → **双向分叉**，非单纯"本地领先"。
- 本地新增 42 文件未推；远端 beat 产物本地也没有。
- **这不构成缺陷**（推送本就留用户裁定），但交付前必须显式披露：若此刻执行推送，是**双向合并**而非单向覆盖，`sync_via_api.py` 的 base_tree 增量策略必须复核（§4S506 教训：本地快照≠远端子树，**绝不可 force push**）。
- 推送双闸门当前状态：`LIVE_SELFCHECK_GREEN=True` ✅；`SYNC_PLAN_SAFE` 需在实际推送计划上重算（本轮未生成推送计划，故未验）。

---

## 4. ✅ 通过项的实测明细

### 4.1 全量测试（真跑）

```
$ python3.11 -m pytest -q
7172 项 … 100%（14m18s，0 failed / 0 error）
```

### 4.2 门禁/注册/盲区/prereg

```
LIVE_SELFCHECK_GREEN : True
selfcheck            : 100 用例 / 6 no_contract / boundary_violations=0
blindspot            : 98 defined / 98 registered / 98 covered
_LAZY registry       : 279
prereg_integrity     : 103/103/0  PREREG_INTEGRITY_OK
```

### 4.3 探针生产级风险（57 个近期模块）

| 检查 | 方法 | 结果 |
|---|---|---|
| 危险导入/调用 | AST 遍历（subprocess/socket/requests/urllib/eval/exec/compile/__import__/open/multiprocessing/threading） | **0 命中** |
| 字符串粗扫复核 | 3 处 `requests`/`eval(` 命中逐一人工核对 | **全为误报**（docstring 英文单词、函数名 `check_no_skill_at_eval`） |
| 六字段边界 | AST 提取 `_boundary_fields` 返回字典比对 | **57/57 全等** |
| flag 自封 | 正则扫 `VERDICT`/`L5`/`_GATE_PASS` | **0** |
| live_regression | 纪律要求用 `live_shots` | **0 违规** |
| selfcheck/live_shots 存在性 | AST | **57/57 齐备** |
| selfcheck+live 真跑 | 批量 import + 调用 | **57/57 GREEN** |
| 伪绿模式 | 检测 det 全 True 常量 / n==0 / `ok=any()` / flag 硬编码 | **0** |
| 真短路 | 检测 `blocked_at` + steps 循环 + 干净态 ok=True | 52 短路式全过；5 聚合式见下 |
| 聚合式探针检出能力 | 翻转全部 bool 参数注入 | 5 模块**均能触发** `ok=False`/`gaps` 非空（`claim_wording_ladder` 1/18 触发经核实为**条件触发型参数**设计正确，非漏检） |

聚合式 5 模块（`bidirectional_calibration_guard`/`brain_hands_decoupling`/`claim_wording_ladder`/`credential_boundary_integrity`/`verbatim_overlap_guard`）返回 `gaps`+`checks` 而非 `blocked_at`，属**设计差异非缺陷**——已实测其违规检出有效。

### 4.4 token 与自封声明

- token 扫描（`ghp_`/`github_pat_`/`sk-`/`sk-or-v1-`/`AKIA`/`Bearer`/私钥块）覆盖 3214 文件：**0 命中**。
- 自封 L5 / 生产放行 / 门禁判定改写扫描：6 处命中**逐一人工核对全为误报**（六字段文档行、AST 自检注释、探针"禁止自封"负向参数 `probe_announces_production`）。
- 判定态：`verdict=GAP_INCONCLUSIVE`、`l3_claimed=false`、`absolute_claimed=false` — **未自封、未宣布生产放行**。

### 4.5 四文档/manifest/账本三方数字一致

```
tests_collected=7172  ledger_section=513  prereg=103/103/0
blindspot=98/98/98    selfcheck=100/6     registry=279
boundary_violations=0
四文档 --write 字节幂等（两次 sha256 全等）
manifest verify OK：b5e292ab / 3205 / missing=[] added=[] changed=[]
冻结哈希 first2400 = b7a34ffd95bb（未动）
```

---

## 5. 交付前清单（按优先级）

| # | 级别 | 项 | 状态 |
|---|---|---|---|
| 1 | 🔴 P0 | `authoritative_state.check()` 对 fragile 字段给裸 CONSISTENT，掩盖 round 滞后 5 轮 / tests 差 5399 | **未修复 · 须先修或显式披露** |
| 2 | 🟠 P1 | manifest 含 20 条 runner 台账，与 `LEDGER_RE` 推送排除冲突，digest 会随运行态抖动 | 未修复 |
| 3 | 🟡 P2 | 本地 3205 / 远端 3163 双向漂移；§4S507–513 未推；远端 beat 产物本地缺 | 已知 · 推送留裁定 |
| 4 | ✅ | 全量 7172 测试、宪法锁、判定三值、门禁自检、盲区、prereg、manifest、token、探针风险、自封声明 | 全部 PASS |

---

## 6. 诚实边界

- 本报告所有数字**均为本轮现场真跑实测**，非引用历史记录；全量 pytest 真跑 14m18s。
- P0 根因经**读源码确认**（`authoritative_state.py:63-131` + `:171-207`），非推测。
- 远端核验为**只读 GitHub API**，token 仅内存读取、不打印、不落盘、不入仓。
- **本轮未修改任何权威口径 / 门禁 / 判定 / 探针 / 文档**——审计只报告不擅自整改，整改方案留用户裁定。
- 未自封 L3/L5，未宣布生产放行；P0 未修复前**不应**对外声明"交付前状态良好"。
- 固定六字段：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
