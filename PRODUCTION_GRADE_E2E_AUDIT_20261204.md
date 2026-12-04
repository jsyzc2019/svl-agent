# SVL-Agent 全面端到端生产级审计报告

- **审计编号**：SVL-PROD-AUDIT-20261204
- **审计时间**：2026-12-04 09:26（UTC+8）
- **审计对象**：`/workspace` 当前快照，112MB，无 `.git` 元数据
- **审计方式**：六个领域专家并行只读审计 + 主审独立复跑 + 故障注入 + 交叉核验
- **审计边界**：不改权威态、不进判定、不推送 GitHub、不读取或回显凭证、不修改业务代码
- **最终裁定权**：用户

---

## 1. 总结论

**结论：当前快照不具备生产级交付条件。**

本仓作为“自组织判据环境与可验证叙事 Agent”的研究原型，正常路径可运行，惰性导入、机制自检、基础闭环和多数探针表现良好；但生产级审计发现五类阻断性问题：

1. **核心真值隔离与引用级接地可被绕过**，直接冲击“生成内容不能回灌真值”的核心命题。
2. **宪法三锁只验证锁文件前缀，不验证宪法正文**，正文被篡改后仍可执行接管动作。
3. **状态持久化非原子**，崩溃或磁盘半写会破坏旧有效状态。
4. **自进化核心证据链不成立**：保持率/回滚率可造假、状态指纹漏关键状态、冻结评测集被学习污染、真实成本台账未通过 ECA。
5. **发布包不是生产包**：运行依赖空声明、wheel 缺少运行数据与 `life_kernel`、文档承诺的 CI 工作流不存在。

因此，当前 `LIVE_SELFCHECK_GREEN`、探针 `*_SCORED`、能力域高分和“真改已完成”的表述，只能作为**结构自洽或局部实验证据**，不能作为生产放行依据。

---

## 2. 审计基线与目标定位

### 2.1 仓内目标定位

依据 `README.md`、`START_HERE.md`、`MECHANISM_MAP.md`，本仓定位为：

> 把“对不对”交给会越来越完整的外置判据；而这套判据环境本身，可以被 Agent 递归地造出来。

核心承诺包括：

- L0 产物层 → L1 判据层 → L2 元层递归；
- 真值只能来自已确认用户口述，生成内容不能回灌；
- 判据可版本化、回归化、可回滚；
- 取证门禁应自己读证据、验哈希、拒绝缺失；
- 自进化应具备长期保持性量化和成本记账；
- 模拟线标注 `synthetic`，不外推为真实世界能力；
- Ambient 恒 0，用户保留最终裁定权；
- token 真值 0，不泄露凭据。

### 2.2 实际基线

| 指标 | 实测值 | 说明 |
|---|---:|---|
| `svagent/*.py` | 263 | 含 `__init__.py` |
| `*_probe.py` | 125 | 文档仍写 123/124 |
| 测试文件 | 328 | `tests/` 290 + `life_kernel/tests/` 38 |
| `_LAZY` 入口 | 279 | 108 个模块，专家实跑 279/279 可导入 |
| 机制自检 | 100 | 94 PASS + 6 NO_CONTRACT |
| 全量测试 | 6382 项 | 实跑 6381 passed + 1 failed |
| 证据目录 | 78 | 五件套齐全 34 |
| 预注册 | 80/80 | 无漂移 |
| 工作流 | 3 | 无 `ci.yml` |
| Git 元数据 | 无 | 当前为快照，无法审计提交历史 |

---

## 3. 审计方法与真跑范围

六个专家域：

1. 架构与治理；
2. 正确性与测试；
3. 安全与攻防；
4. 性能、可靠性与运行时；
5. 自学习、自进化与自组织；
6. 交付、运维与可维护性。

所有可能写盘的测试均在 `/tmp/svl_*_audit` 副本执行；`/workspace` 未被业务测试改写。关键命令包括：

```bash
python3.11 -m pytest --collect-only -q
python3.11 -m pytest -q
python3.11 -m svagent.demo
python3.11 -m svagent.cli --help
python3.11 -m svagent.cli adjudicate
python3.11 -m svagent.cli chain
python3.11 -c "from svagent.mechanism_selfcheck import run_mechanism_selfcheck; ..."
python3.11 -m pip wheel --no-deps --no-build-isolation ...
```

故障注入覆盖：宪法正文篡改、证据清单漏项、路径穿越、符号链接、TOCTOU、半写崩溃、伪超时、同 nonce 并发、回滚残留、冻结集污染、成本缺失、状态指纹漂移、重复执行与陈旧心跳。

### 3.1 关键运行结果

| 检查 | 结果 |
|---|---|
| AST 解析 | 356/356 通过 |
| 惰性导入 | 279/279 成功，未发现导入副作用 |
| 机制自检 | `LIVE_SELFCHECK_GREEN`，100 = 94 PASS + 6 NO_CONTRACT |
| 全量测试 | `1 failed, 6381 passed, 13 subtests passed in 764.12s` |
| 干净虚拟环境收集 | 6 个收集错误，缺 `requests/numpy/scipy/sklearn` 等 |
| wheel 内容 | 269 项；`financials.json`、`knowledge_base_store.json`、`life_kernel/` 均 0 项 |
| 凭据扫描 | 3012 文件字面扫描 0 命中 |
| 历史 JSONL | 23 份哈希全部不变 |
| 链接检查 | 五份核心文档 45 个相对链接均存在；全快照存在大量第三方镜像/抓取原文无本地目标 |

---

## 4. Critical 发现

### C-01 核心真值隔离与引用级接地可被绕过

**文件**：`svagent/core.py:26-32,93-115,124-126`、`svagent/verifiers.py:57-79`

**问题**：

- `is_user_said()` 只排除 `topic/agent/system`，`source="assistant"` 仍可在 `role="user"` 下被接受。
- `concrete_grounded()` 用全局 `grounded_text()` 检查细节，而不是按当前句子的 `claim_ids` 做引用级核对，导致跨 claim 借用细节。

**复现实测**：

```text
grounding_blocks: []
assistant_source_accepted: True
```

构造样本中，用户原话为“我有肺病，也爱做饭”，两个 claim 分别锚定“做饭”和“肺病”；草稿“我妈妈有肺病”只引用 `cook`，仍无 block。

**预期**：assistant 来源必须拒绝；当前句子只能使用其引用 claim 的证据。

**影响**：直接冲击“生成内容不能回灌真值”和“anchor 核对”的核心承诺。

---

### C-02 宪法三锁只验锁文件前缀，正文篡改仍可执行

**文件**：`life_kernel/kernel.py:159-179,5977-5984`

**问题**：`verify_three_locks()` 只检查三个 `.sha256` 锁文件是否以历史前缀开头，不重新计算并比对宪法正文。

**复现实测**：

```text
verify_three_locks: true
verify_constitution: false
```

修改 `constitution.json` 正文、保留锁文件后，三锁仍返回 `ok=True`；`execute_takeover()` 只调用三锁，因此仍可继续执行。

**预期**：任一宪法正文或修正案哈希失配必须结构化停机。

**影响**：L0“不可变宪法层”不是实际安全边界。

---

### C-03 状态持久化非原子，崩溃半写破坏旧有效状态

**文件**：`svagent/autopoiesis.py:159-169`、`svagent/pdca.py:391-396`、`svagent/evolution_closure.py:40-47`、`life_kernel/kernel.py:1810-1812`

**问题**：直接 `write_text()` 覆盖唯一状态文件；JSONL 追加也未保证崩溃后首行完整。

**复现实测**：

```text
after_crash_bytes: b'{"version":'
reload: JSONDecodeError
```

**预期**：崩溃后旧文件或新文件至少有一份完整可读；应采用临时文件 + fsync + 原子 replace，并对 JSONL 使用可恢复记录格式。

**影响**：唯一持久化环境可能不可恢复，生产数据丢失风险高。

---

### C-04 自进化核心证据链不成立

**文件**：`svagent/autopoiesis.py:195-230`、`svagent/self_evolving.py:130-156,342-391`、`svagent/retention_quantification_probe.py:67-70,135-145`、`svagent/evolution_cost_accounting_probe.py:112-114,139`

**问题一：保持率/回滚率可造假。**

保持率只比较判据数量是否不降，不比较初始能力集合；回滚到 0 条判据仍可报告：

```text
version: 2
predicates: 0
metric_rollback_rate: 0.0
predicate_retention: 1.0
```

**问题二：状态指纹漏关键状态。**

`_state_fingerprint()` 只覆盖 version、判据 name/kind/version、meta；不覆盖 params/scopes/regression/metrics。篡改 tokens/scopes 并清空回归集，指纹不变。

**问题三：RET 探针自身漏检。**

`check_state_hashchain()` 不比较 `after_fp`；`fingerprint()` 对 set 使用无序 `repr`，跨 `PYTHONHASHSEED` 实测得到五个不同 SHA256。

**问题四：冻结评测集被学习污染。**

`self_evolving.run_recursion()` 的冻结攻击与后续训练攻击来自同一 detail bank；实测冻结集 10 个攻击词全部进入训练词表，训练集攻击成功率下降，但 4 个全新攻击仍 4/4 漏网。

**问题五：真实成本台账未通过 ECA。**

闭环默认连跑两次产生 424 条 `unrecorded`，第三次带成本后共 636 条；直接映射真实台账得到 `ECA.INVALID_INPUT`。只有人工筛选出 212 条 `recorded` 后才得到 `ECA_SCORED`。

**影响**：当前 GREEN/SCORED 不能支撑“长期保持性”“回滚完整”“成本记账已补上”的核心结论。

---

### C-05 发布包不是生产包

**文件**：`pyproject.toml:19-22,30-31`、`.github/workflows/`、`REPOSITORY_MAP.md:32`

**问题一：运行依赖空声明。**

`dependencies=[]`，dev 仅 pytest；干净环境收集测试出现 6 个错误，`finance_audit`、`estimation` 等 demo 因缺 `requests/numpy` 失败。

**问题二：wheel 缺运行数据。**

wheel 仅含 `svagent`，缺少 `financials.json`、`knowledge_base_store.json`、`life_kernel/` 和证据目录。独立安装后 `chain` 可返回 `total=0` 且 rc=0，形成“空跑成功”。

**问题三：CI 缺失。**

`REPOSITORY_MAP.md` 声称三版本 CI 矩阵 + 12 smoke，实际只有 3 个 workflow，无 `ci.yml`。

**影响**：无法复现安装、无法保证发布完整性、无法阻止回归进入主分支。

---

## 5. High 发现

### H-01 证据链可漏项、可路径穿越，且无锁证据/TOCTOU 可灌判

**文件**：`svagent/evidence_chain.py:81-99`、`svagent/forensic_gates.py:153-160`、`svagent/forensics.py:83-85`

- `manifest.sha256` 可只列部分文件，`manifest.json` 被篡改仍 `intact=True`。
- manifest 路径允许 `../outside.txt`。
- 无锁证据源仍可主导门禁并返回 `action=ok`。
- 验哈希与读取之间可替换证据，门禁仍 `ok`，且 trace 记录替换后的哈希。

**预期**：强制五件套覆盖、根目录 containment、拒绝无锁证据、验读同一字节串。

### H-02 同步路径穿越与符号链接未拦截

**文件**：`tools/sync_via_api.py:125-133`

`--files` 接受 `../sync_outside.txt` 和符号链接；实测越界读取成功，守卫仍返回 `SYNC_PLAN_SAFE`。

### H-03 外部重算工作流忽略引擎非零退出

**文件**：`.github/workflows/external_recompute.yml:46-48,66-72`

引擎退出 7 后仍读取旧 `result.json`，把 `STALE_FORGED` 写入外部裁决。

### H-04 外部生成代码先 import 后 AST 准入

**文件**：`audit_admission_ast_audit/call_vendor.py:44-52,147-148`、`engine.py:58-69`

外部文本进入模型后，生成代码先被 import，再做 AST 准入；样本运行可任意执行。利用依赖模型输出，但风险路径真实存在。

### H-05 append-only 仅 32 位前缀锚点，且未接主校验

**文件**：`svagent/append_only_integrity.py:34-50,73`

实测 64,314 次即可找到不同历史前缀碰撞，仍返回 `APPEND_ONLY_CLEAN`；模块自身明确 `wired_into_kernel_main_check=False`。

### H-06 自检 timeout 仅事后统计，不能中断卡死入口

**文件**：`svagent/mechanism_selfcheck.py:169-185`

0.25 秒函数设置 0.05 秒 timeout，仍完整执行后才标记 `TIMEOUT`。生产卡死无法被该参数中断。

### H-07 回滚非事务，PDCA 多提案只回滚首个

**文件**：`svagent/pdca.py:332-344`、`svagent/self_evolving.py:269-312`

- PDCA 安装多个提案后以首个作为评估/回滚代表，决策 rollback 仍残留其他提案。
- `self_evolving` 提交失败后 lexicon/regression 污染仍保留。

实测无效 `useless` 与有效判据一起被采纳，version 0→2。

### H-08 同步守卫用集合比较，丢失顺序与重复行

**文件**：`svagent/heartbeat_observable_crosscheck.py:469-508`

远端 `a\na\nb`、推送 `a\nb` 仍判 `SYNC_PLAN_SAFE`；嵌套台账路径不在远端基线时也可只累加 `REMOTE_MISSING` 后放行。

### H-09 治理门禁可被绕过

| 文件 | 实测 |
|---|---|
| `svagent/human_gated_coordination.py:89-119` | `observe + explicit + accept`、`listed=yes/addressed=no` 均返回 `ok` |
| `svagent/deliberation_engine.py:216,854` | `VF-01` 翻转被判 `ENGINEERING_AUTO`，默认推进且不升级用户 |
| `svagent/boundary_attestation.py:119-149` | 基线从账本自身计算，篡改首行仍 `DELETE_VETO_PREMIS_ATTESTED` |

### H-10 能力域评估器可被恒真空壳伪满分

**文件**：`tools/verify_capability_domains.py:177-195`

只统计比较文本，不验证真假例或执行结果。构造含 4 个恒真 `{}["code"]=="A"` 的假探针，实测：

```text
V1=2, V2=2, V3=2, V4=2, V5=2, total=10
```

### H-11 RET 状态指纹跨种子不稳定且不比较 after_fp

**文件**：`svagent/retention_quantification_probe.py:67-70,135-145`

同一多元素 set 在 seed 0/1/2/42/random 下得到五个不同指纹；`after_fp` 改变不影响 R5 判定。

### H-12 心跳空/陈旧判健康，且无可执行恢复与告警

**文件**：`svagent/heartbeat_liveness_lease_probe.py:94-115`、`life_kernel/kernel.py:7362-7418`、`svagent/external_monitor_probe.py:73-80`

空序列或单个 2020 年时间戳仍 `CLEAN/ok=true`；恢复逻辑只检测漂移，无 restore/rollback 入口；外部监控明确未接线。

### H-13 全量回归并非全绿

**文件**：`tests/test_compounding_archive_view_20261201.py:215`

冻结哈希期望 `dc37d311`，实际 `0c350220`。同文件 `test_03` 已豁免该文件的受控演进，但 `test_21` 未同步，导致全量 suite 固定 1 failed。

---

## 6. Medium 发现

| 编号 | 文件 | 问题 |
|---|---|---|
| M-01 | `svagent/evolution_cost_accounting_probe.py:112-114,139` | `[{}]`、重复 None ID 可判 COMPLETE；`event_id=[]` 抛 TypeError；等价时区时间戳误判回退 |
| M-02 | `svagent/autopoiesis.py:401,419` | 类共享 `_latest_records` 导致实例串扰；重复日志使回归集与指标持续增长 |
| M-03 | `svagent/evolution.py:127-167`、`autopoiesis.py:99-106` | O(N²logN)；每次检查重编译全部判据，长日志/大词表会放大 |
| M-04 | `README.md`、`START_HERE.md`、`MECHANISM_MAP.md`、`REPOSITORY_MAP.md` | 至少 18 处数字漂移：模块 59/124/137→262、测试 1380/1773/2770/3154→6382、门禁 38/36→899 等 |
| M-05 | `svagent/autopoiesis.py:526-528`、`pdca.py:497-504`、`finance_audit.py:238` | 硬编码 `/workspace`，非该目录安装会写宿主或失败 |
| M-06 | `svagent/cli.py:31` | `--out` 非原子写且跟随符号链接，实测覆盖目标文件并 rc=0 |
| M-07 | `.github/workflows/*` | 动作未锁 SHA、全局写权限、周更未锁 `pip install requests` 且持写令牌 |
| M-08 | `tests/test_retention_quantification_probe_20261204.py`、`test_evolution_cost_accounting_probe_20261204.py` | 缺 after_fp、缺失/None/非哈希 ID、跨时区反向用例 |
| M-09 | 仓库根 | 无 `.git`，无法审计变更历史、标签、签名和发布来源 |
| M-10 | `svagent/pdca.py:367` | `max_cycles or ...` 使显式 `max_cycles=0` 仍运行 |
| M-11 | `svagent/improvement_memory.py:41-43` | 迁移判断忽略 dataset 与轮次，A/r1 可 retain 到 B/r99 |
| M-12 | `tests/test_verify_capability_domains_20261204.py:104-109` | 用同一排序规则生成再断言排序，未真正验证评估器排名行为 |

---

## 7. 未发现的问题与设计选择

以下不应误报为缺陷：

- 未发现凭据字面泄漏；全仓 3012 文件扫描 0 命中。
- 23 份历史 JSONL 在审计中字节不变，append-only 历史本身未被测试污染。
- 惰性导入 279/279 可导入，未发现导入副作用。
- 正常路径、小规模数据下未发现无界递归；PDCA 常规预算有效。
- 模拟线标注 `synthetic`、Ambient=0、用户最终裁定权属于明确设计选择。
- 异步委派、会话连续性等模块多为声明式门禁，不是运行时编排；这是定位选择，但不应宣传为已具备生产运行时能力。
- 无 `.git` 是当前快照交付形态问题，不等于代码仓库历史上不存在版本控制。

---

## 8. 整改优先级

### P0：生产放行前必须完成

1. 修复真值来源隔离与 claim 级引用接地。
2. 三锁改为完整 SHA256 对拍，正文/修正案任一处篡改即停机。
3. 所有状态写盘改为临时文件 + fsync + 原子 replace；JSONL 增加可恢复记录。
4. 重建自进化指标：能力集合身份比较、完整状态指纹、真正独立冻结集、事件 ID、成本来源追踪。
5. 证据链强制五件套覆盖、根目录 containment、拒绝无锁证据、验读同源。
6. 补齐运行依赖、wheel 数据、CI 矩阵和发布门禁。

### P1：高风险机制修复

1. 同步路径 containment 与符号链接拒绝。
2. 工作流检查子进程退出码，非零不得读取旧 result。
3. 外部生成代码先沙箱/准入，再 import。
4. append-only 使用完整哈希或密码学锚，并接入主校验。
5. 自检实现真实超时中断。
6. PDCA/self_evolving 事务化提交与完整回滚。
7. 同步守卫改为保序字节比较。
8. 修复 observe/authorization/deliberation/boundary attestation 绕过。
9. 评估器增加动态反例执行，禁止仅靠比较文本得分。
10. 心跳增加新鲜度、空序列拒绝、恢复入口和外部告警。

### P2：工程债与文档治理

1. 修复固定失败测试并补反向用例。
2. 更新全部文档数字，改为自动生成。
3. 移除 `/workspace` 硬编码。
4. 优化热点与判据编译缓存。
5. 锁定 workflow 动作 SHA、收敛权限、锁定依赖。
6. 恢复 Git 元数据或提供可验证发布 manifest。

---

## 9. 最终判定

| 维度 | 判定 |
|---|---|
| 正常路径可运行性 | 通过 |
| 核心真值边界 | 不通过 |
| 宪法与治理边界 | 不通过 |
| 数据持久化与崩溃恢复 | 不通过 |
| 自进化证据真实性 | 不通过 |
| 证据链完整性 | 不通过 |
| 发布与依赖完整性 | 不通过 |
| 安全与运维 | 不通过 |
| 文档与可追溯性 | 部分通过 |

**生产级审计结论：REQUEST CHANGES / 禁止生产放行。**

本报告只审计当前快照，不修改权威态，不宣布 L3/L5，不替代用户裁定。
