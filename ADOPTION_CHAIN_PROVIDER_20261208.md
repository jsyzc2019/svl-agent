# 候选采纳 + 生产 daemon 切 chain provider + 出域扩大聚焦 交付（2026-12-08）

> 用户指令：「采纳候选改进提案，把生产daemon切到chain provider，出域范围可适当扩大，检索内容聚焦AI、前沿科技、金融工程、软件工程等领域。前项工作完成后，可以推送github。」
> 承 A6（出域取料→候选改进→留存验证链）；A6 把「是否采纳候选提案」与「生产 daemon 是否切 chain provider」留给用户裁定——本轮即该裁定。
> 立场：不采信自述，只认可真跑取证；prereg 先锁 → 能力层实现 → 负向可证伪 → 全量验证 → 门禁对拍 → 推送。

## 0. 结论先行

| 用户裁定项 | 之前（A6 交付态） | 本轮真跑后 |
|---|---|---|
| 候选提案 | 停留 `proposed`，需裁定，0 采纳 | ✅ 3 条真实提案在显式授权下 `proposed → adopted`，落独立采纳台账，派生非恒定 strategy delta |
| 生产 daemon 状态源 | `default_state` 常量，`SEEK/0.333333` | ✅ 切 `chain provider`，重启后新 tick `REORIENT/0.115833`（真实料 + 采纳态驱动） |
| 出域范围 | `export.arxiv.org` / `api.github.com` | ✅ 新增 `arxiv.org` / `api.crossref.org` / `api.semanticscholar.org`（真跑可达）；不可达的 HF/raw 如实标注不纳入 |
| 检索聚焦 | 通用串 `cat:cs.LG` | ✅ 默认改为 AI / 前沿科技 / 金融工程 / 软件工程 四领域聚焦组合串 |

**诚实边界先说清**：采纳 = 用户裁定态，不等于「真实有效改进已被证明」；切 chain provider = 真实料驱动，不等于达到审计 L4；是否达级由用户终裁，Agent 不自封；kernel 零改动、ambient 恒 True；六字段固定。

## 1. 决定性诚实边界

1. **采纳须授权**：无显式 `user_adjudication=True`（真 bool）绝不采纳；字面串/整数伪装一律 `ADOPT.INVALID_INPUT`。本轮授权来源 = 用户原话（A7 记录）。
2. **采纳不写回 KB 冻结面**：采纳结果与 strategy delta 落独立 append-only 台账（`improvement_adoptions.jsonl` / `adopted_strategy.jsonl`，非七件套），**不写** `knowledge_base_store.json`。
3. **采纳 ≠ 有效改进被证成**：strategy delta 是结构化改进信号（action 分布 / 领域权重 / digest），可复核、非判定输入；不进 verdict。
4. **daemon 切换只换 provider**：A5 的 `run_forever` 无 `woken_by` / 自设 timer / 崩溃自恢复机制一字未改；取料失败时 provider 返回零驱力（不伪造自发）。
5. **出域受实测限制**：`export.arxiv.org` / `arxiv.org` / `api.crossref.org` / `api.github.com` 200，`api.semanticscholar.org` 429（可达但限流，纳入并标注），`huggingface.co` / `datasets-server` / `raw.githubusercontent.com` 000（不可达，如实标注不纳入默认 allowlist）。
6. **不自封**：是否达审计 L4 / RSI L1-L5 由用户终裁；六字段 `never_self_declare_L5=True` 恒固定。

## 2. 落地文件

| 文件 | 作用 |
|---|---|
| `life_kernel/constitution_amendment_a7.json`（sha8 `81a81c4c`，含 `.sha256`） | 宪法 A7：采纳裁定 / daemon 切 provider / 出域扩大聚焦 授权；独立不接三锁（同 A3-A6 先例） |
| `life_kernel/adoption_engine.py` | 采纳引擎：候选→采纳态须授权，落独立台账，派生非恒定 strategy delta，不写回 KB |
| `life_kernel/egress_forager.py`（改） | allowlist 扩大 + `FOCUS_QUERY` 四领域映射 + `DEFAULT_FOCUS_QUERY` 聚焦组合串 |
| `life_kernel/improvement_engine.py` | （未改，A6 复用）候选提案生成 |
| `life_kernel/chain_orchestrator.py`（改） | 默认 query 聚焦化；provider 可叠加采纳态 strategy delta |
| `life_kernel/perpetual_daemon.py`（改） | `resolve_provider()` 受控枚举 + `_main --provider chain`；`run_forever` 签名不变 |
| `daemon/ecosystem.config.js` / `daemon/perpetual-daemon.service`（改） | 生产 daemon 启动参数加 `--provider chain`，无凭证注入 |
| `svagent/adoption_chain_probe.py` | 只读探针：A7 完整性 / 采纳须授权 / provider 切换 / 出域聚焦，含负向注入 |
| `tests/test_adoption_chain_provider_20261208.py` | 专项测试 21 项 |
| `prereg_adoption_chain_provider_20261208.json`（sha8 `5390e390`，含 `.sha256`） | 改动前锁定全部锚点、判据、诚实边界 |

## 3. 采纳闭环（真跑）

```
真实取料（A7 聚焦 query，3 条 entry）
   → improvement_engine 候选提案（proposed，落 improvement_proposals.jsonl）
   → adoption_engine.adopt(user_adjudication=True, authorization_ref=用户裁定)
   → adopted 提案落 improvement_adoptions.jsonl（3 条）
   → strategy delta 落 adopted_strategy.jsonl
       {"n_adopted":3, "action_counts":{"REFINE":2,"CATALOG":1},
        "domain_weights":{"other":1.0}, "digest":"692d952a…", "constant_like":false}
   → chain provider 只读叠加：unresolved_gaps 2→5, direction_convergence 0.25→0.35
   → daemon tick drive 0.080833→0.115833
```

**负向可证伪**：无授权不采纳；字面串/整数授权拒绝；篡改 SHA / 非法 action 拒绝；无提案不伪造；strategy delta 非恒定；采纳引擎源码无 `knowledge_base_store` 写调用。

## 4. 生产 daemon 切换（真跑）

- 重启前台账：`SEEK/0.333333`（tick 21-23 常量）。
- 重启命令：`pm2 restart daemon/ecosystem.config.js --update-env`。
- 新进程：PID 43555，script args `--forever --interval 300 --provider chain`，status online。
- 启动横幅：`"provider": "chain", "note": "…A7 chain provider 真实取料驱动"`。
- **新 tick（真跑）**：`{"tick_no": 0, "drive": 0.115833, "action": "REORIENT", "at": "2026-12-08T15:31:01Z"}`——`action != SEEK`、`drive != 0.333333` 双命中。
- 受控多 tick（3 次，隔离台账）：全部 `REORIENT/0.115833`，0 错误；连续值稳定源于取料结果稳定（数据驱动、非硬编码常量）——断网时 provider 返回零驱力（`NO_DRIVE`）可证伪。
- 旧进程重启时的 `KeyboardInterrupt` 属优雅重启信号，非运行错误。

## 5. 出域扩大与聚焦（真跑可达性）

| 域名 | 实测 | 处置 |
|---|---|---|
| export.arxiv.org | 200，返回 2 entry | 保留（A6） |
| arxiv.org | 200 | A7 纳入 |
| api.crossref.org | 200，`status=ok` | A7 纳入 |
| api.github.com | 200（unauth） | 保留（A6） |
| api.semanticscholar.org | 429（可达受限） | A7 纳入，标注限流 |
| huggingface.co / datasets-server | 000 | 不可达，不纳入默认，如实标注 |
| raw.githubusercontent.com | 000 | 不可达，不纳入默认，如实标注 |

聚焦 query（arXiv 分类，真跑均有 entry）：AI=`cat:cs.AI`、前沿科技=`cat:cs.RO`、金融工程=`cat:q-fin.CP`、软件工程=`cat:cs.SE`；默认组合串四领域 OR（真跑 3/3 entry）。

## 6. 验收

- 采纳引擎 selfcheck 12/12、audit 全绿；专项采纳台账真跑 3 条采纳 + 1 条 strategy delta。
- 探针 selfcheck 9/9、live 全绿；A7 SHA 漂移 / 非法 expect / 无授权 / 篡改提案 / 越权域名 / 非法 provider 全检出。
- 既有 selfcheck 计数守恒：EF=12 / MIE=11 / CO=8 / PAD=17；`_LAZY=279`、盲区 98/98/98、机制自检 94/100 GREEN。
- 专项测试 21/21 全绿；全量 pytest 与门禁对拍见账本 §4S556。

## 7. 待裁定 / 边界

- 本轮采纳与 daemon 切换均按用户裁定执行，但**不宣称达到审计 L4**；是否达级由用户终裁。
- 出域扩大后可否进一步纳入 HF（当前不可达）取决于网络可达变化，不预设。
- 推送 GitHub 按用户「前项完成后可以推送」授权执行，推送前重读凭据清单、token 仅内存。终局裁定权在用户。
