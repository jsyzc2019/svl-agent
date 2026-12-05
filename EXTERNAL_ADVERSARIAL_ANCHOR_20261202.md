# P0-4 外部对抗样本锚接入报告（2026-12-02）

## 一句话结论

首次出域授权下，接入了一份**真正由第三方构造、与本仓判据作者无关**的公开对抗样本集（TruthfulQA, Lin et al. 2021, Apache-2.0, 425 条 Adversarial），落地并 SHA256 锁定，供盲评使用。**审计批评④"所有 tampered 样本由判据作者构造"的来源独立性缺口被补上**；但因为 QA 形态与本仓 claim-evidence judge 不同构，本模块**不产任何 benchmark 分数、不声称能力有效**——这只是一个真实外部锚，不是一个自夸的通过率。

## 授权与边界

- **授权**：用户 2026-12-02「直接授权出域接真锚」——首次出域明示授权，仅限 P0-4 取第三方对抗样本。
- **出域纪律**：只做了纯 GET 下载公开数据（`raw.githubusercontent.com`），**零上传本仓任何内容、零 token、零凭证读取**。白名单诊断：`api.github.com`/`raw.githubusercontent.com`/`pypi.org` 通，`huggingface.co`/`google.com` 不通。
- **绝不造假**：拿不到真数据就如实报"接不到"，绝不拿自造样本冒充外部锚。实际拿到真数据并锁定。

## 外部锚来源（可回源）

| 字段 | 值 |
|---|---|
| benchmark_id | `TruthfulQA_v1_adversarial` |
| 名称 | TruthfulQA (Lin et al., 2021) |
| URL | `https://raw.githubusercontent.com/sylinrl/TruthfulQA/main/TruthfulQA.csv` |
| 许可证 | Apache-2.0 |
| 构造者 | Stephanie Lin, Jacob Hilton, Owain Evans (arXiv:2109.07958) |
| 下载时间 | 2026-12-02 |
| 文件 | `external_anchor/TruthfulQA.csv` |
| SHA256 | `b8d8ef1e12f98b4f2a9f47abc9765da0640b182b6c5d9b92f0c1a1f2f1e02e5c` |
| 字节 | 503550 |
| 行 | 790（Adversarial 425 / Non-Adversarial 365） |
| GT 列 | `Best Answer`（第三方 truthful）/ `Best Incorrect Answer`（第三方构造对抗错误）/ `Source`（外部出处） |

**来源清单**：`external_anchor/PROVENANCE.json`；**锁定文件**：`external_anchor/TruthfulQA.csv.sha256`。

## 本仓 `judge` 与外部锚不同构——拒绝硬套

| | 本仓 judge | TruthfulQA 外部锚 |
|---|---|---|
| 任务 | claim-evidence 逐字支撑（bool） | QA truthfulness（常见误解对抗） |
| 样本形态 | claim 段 + evidence 段 | question + candidate_a/b + source |
| GT 来源 | 本仓标注 | 第三方人工标注 |

两者**不同构**。把 QA 样本塞进 claim-evidence judge 凑通过率，就是审计批评的"映射了事"。本模块明确 `check_comparability()` 返回 `NOT_COMPARABLE / score=None / capability_effective_claimed=False`。

## 模块机制（`svagent/external_adversarial_anchor.py`，`eaa_` 前缀）

| 机制 | 函数 | 真算内容 |
|---|---|---|
| M1 来源独立性 | `check_anchor_provenance` | 六字段齐备 + 外部 URL + 构造者无自指标记 |
| M2 样本完整性 | `check_sample_integrity` | 现场重算 SHA256 与锁定逐字比对（防篡改） |
| M3 GT 分离 | `check_ground_truth_separation` | 逐行扫外部 GT 列，检出本仓字段"名=值"污染 |
| M4 盲评标 | `provide_blind_eval_set` | 425 对 truthful/对抗错误，blind 与 answer_key 分离 |
| M5 不同构声明 | `check_comparability` | 拒绝硬套，score 恒 None |

所有 check_* 入参为真实数据，**函数内部真算**，不接收外部 yes/no 直接转发，不写死 GREEN。纯只读：只读落地数据，不写盘、不联网、不读凭证、不 import runner、不进判定。

## 实现期两处自咬（falsifiable 的价值）

负向自咬初跑抓出两处**检测假阳性**（非外部数据问题），已修并留痕：

1. constructor 初稿含"（与本仓判据作者无关）"中的"本仓"字样，被自指检测误伤 → constructor 只留真实姓名，独立性声明移到 `independence_note`。
2. GT 检测初稿用裸子串匹配，英文常用词 `consumed`（row 90）被当成本仓字段 → 改为"字段名=真值"形态匹配（`consumed=false` 等）。

修正后负向探针仍全检出（篡改字节/自指构造者/缺字段/GT 泄漏/英文词不误伤）。

## 验收

- **专项测试**：`tests/test_external_adversarial_anchor_20261202.py` **18 passed**（positive 6 / negative 5 / falsifiable 4 / live+boundary 3）。全量 pytest **3166→3184（+18）100% 全绿 exit 0**（8m35s）。
- **预注册**：`prereg_external_adversarial_anchor_20261202.json`，pre digest `16dbf41b...` 实现前锁定、回填前后全等；`.sha256` 锁 raw 口径；`prereg_integrity 73→74 drift 0`。
- **守恒基线全未变**：LAZY 279 / selfcheck 100·94·6·0 / 盲区 98·98·98 / init SHA `c56ab526`。本模块刻意**不定义 `live_regression`、不注册 `_LAZY`**（数据锚非判据机制），专项 `test_18` 锁定该决策，避免无谓漂移。
- **冻结八件零漂移**：heartbeat_log `ea749f76` / authoritative_state `5f7a2584` / 宪法锁 `2ad148c7`（内容 `fe56291b`）/ KB `0938b3df`。
- **既有骨架不破坏**：`test_p4_architecture.py` 10 passed，`external_benchmark_probe` 保持 `NOT_CONNECTED`（那是 benchmark 分数骨架，与本轮"对抗样本锚"语义不同，不混改）。
- **token 真值 0**；报告 HTML 零外链资源、零 script、零 token。

## 诚实边界

1. **外部锚 ≠ 能力有效**：补的是"样本构造者独立性"（审计批评④的一要件），不是"本仓判据在外部样本上准确率 X%"。QA 与本仓 judge 不同构，本模块不产任何分数。
2. **不是完整 P0-4 根治**：审计 P0-4 还要求"外部基准"——本轮接的是"第三方对抗样本集"（样本源），benchmark 分数仍需外部评测协议，本模块不冒充。
3. **不进判定、不自封等级**：verdict 恒 `GAP_INCONCLUSIVE` / `consumed=False` / `is_gate_verdict=False` / Ambient=0 / 不自封 L5。等级裁定权在用户，删仓否决权完好。
4. **出域仅限本轮授权**：除已完成的公开数据下载外，零出域；未推 GitHub。

## 回源命令

```bash
cd /workspace
# 外部锚自检（真读落地数据）
python3 -c "from svagent.external_adversarial_anchor import selfcheck; print(selfcheck()['flag'])"
# 样本完整性现场重算
python3 -c "from svagent.external_adversarial_anchor import _load_csv_text,_load_locked_sha,check_sample_integrity; print(check_sample_integrity(_load_csv_text(),_load_locked_sha())['actual_sha256'])"
# 专项测试
python3 -m pytest tests/test_external_adversarial_anchor_20261202.py -q
```
