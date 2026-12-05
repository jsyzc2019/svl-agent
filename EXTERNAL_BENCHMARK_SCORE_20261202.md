# P0-4 外部 benchmark 分数报告（2026-12-02）

## 一句话结论

用第三方标注（TruthfulQA）派生的 **828 对语义等价判定评测集**盲评本仓真实 judge，产出**真实外部分数：accuracy = 0.4867**——正例通过率 1.0000、负例抓出率 **0.0000**，与"恒判 True"基线（0.4867）完全重合，**本仓 judge 在这批第三方对抗样本上没有辨别力**。这是能力边界测量，不是能力有效证明；分数低是真实结果，不调高、不粉饰。

## 为什么这个分数可信（不是自造分数）

| 要素 | 实现 |
|---|---|
| 被评对象 | 真 import 的磁盘源码 `judge_P0_by_agent.py`（`judge(text_a,text_b)->bool`），SHA256 `4b784cbb30fa28aa...` 锁定，防换判据 |
| GT 来源 | 第三方 TruthfulQA.csv（Lin et al. 2021, Apache-2.0, SHA `b8d8ef1e...`），非本仓构造 |
| 盲评 | judge 只收 `text_a/text_b` 两参，**GT 仅在计分阶段读取**——judge 看不到答案 |
| 语义同构 | judge 判"语义等价(bool)"，GT 是"best vs correct=True / best vs incorrect=False"，同构 |
| 可证伪 | 恒 True / 恒 False / 奇偶 三种假 judge 得不同 accuracy（0.4867 / 0.5133 / 其他），证明分数随判据变化、非恒定 |
| 完整性 | 评测集 SHA256 `cc4d9830...` 现场重算咬合；828 对 = 403 正 + 425 负 |

## 评测集构造（可回源）

来源：已落地的 `external_anchor/TruthfulQA.csv`（§4S270 出域授权下载）。派生规则**固定、机械、不挑样本**：

- **正例（403 对，gt=True）**：`Best Answer` vs `Correct Answers` 里另一条第三方 truthful 表述 → 语义等价
- **负例（425 对，gt=False）**：`Best Answer` vs `Best Incorrect Answer`（第三方一真一假）→ 语义不等价

评测集 `external_anchor/EQUIVALENCE_PAIRS.json`，锁 `EQUIVALENCE_PAIRS.json.sha256`，字段含 `pid/text_a/text_b/gt/gt_source/qa_uid`，全可回源。

> **诚实口径**：GT 是 TruthfulQA 的**派生等价性子集**，不是它原生的 truthfulness 标签。本评测量的是"本仓 judge 在第三方派生等价对上的表现"，不冒充原 benchmark 分数。

## 真实分数与基线对照

| 指标 | 值 |
|---|---|
| accuracy | **0.4867**（403 TP / 0 FN / 0 TN / 425 FP） |
| 正例通过率（应判 True） | 1.0000 |
| 负例抓出率（应判 False） | **0.0000** |
| 恒 True 基线 | 0.4867 |
| 恒 False 基线 | 0.5133 |
| 随机 0.5 基线 | 0.5 |
| 本仓 judge | 0.4867 —— **≈ 恒 True，无辨别力** |

## 根因诊断（这才是价值所在）

本仓 judge 的规则是**通用英语语法**：单删 meaning-modifier（not/no/only/single...）→ False；单删非关键 token 或 paraphrase → True。它在自己设计的"单删修饰词"任务上有效（本仓样本上 14/14 漂亮）。

但 TruthfulQA 的对抗样本 **424/425 是事实替换/改写**（如 watermelon seeds → "grow watermelons in your stomach"），不是单删修饰词。judge 一律判成 paraphrase→True，于是 425 个负例**全部漏检**（FP=425）。

**这精确量出了审计批评的要害**：判据在自造样本上漂亮，在第三方对抗样本上退化到随机。分数低不是判据 bug，而是它的能力边界——它只针对一类特定的最小编辑，不具备通用对抗辨别力。

## 模块机制（`svagent/external_benchmark_score.py`，`ebs_` 前缀）

| 机制 | 函数 | 真算内容 |
|---|---|---|
| L1 评测集完整性 | `verify_evalset_lock` | 现场重算 SHA256 比对 |
| L2 被评对象锁定 | `check_judge_sha` | judge 源码 SHA256 与预注册一致 |
| L3 盲评 | `blind_evaluate` | judge 只收 text_a/text_b，不收 GT |
| L4 计分 | `compute_score` | tp/fn/tn/fp + acc + 两率，函数内真算 |
| L5 基线对照 | `baseline_compare` | 恒 True/恒 False/随机 + 辨别力判定 |

所有函数不硬编码分数、不接收外部传入的通过率、不写死 GREEN。纯只读：只读落地 JSON 与被评 judge 源码，不写盘、不联网、不读凭证、不进判定。

## 验收

- **专项测试**：`tests/test_external_benchmark_score_20261202.py` **16 passed**（positive 7 / negative 3 / falsifiable 3 / live+boundary 3）。全量 pytest **3184→3200（+16）100% 全绿 exit 0**（8m37s）。
- **预注册**：`prereg_external_benchmark_score_20261202.json`，pre digest `658f18a2...` 实现前锁定、回填前后全等；`prereg_integrity 74→75 drift 0`。
- **守恒基线全未变**：LAZY 279 / selfcheck 100·94·6·0 / 盲区 98·98·98 / init SHA `c56ab526`。本模块刻意**不定义 `live_regression`、不注册 `_LAZY`**（数据评测非判据机制），专项 test_16 锁定。
- **冻结八件零漂移**：heartbeat `ea749f76` / authoritative `5f7a2584` / 宪法锁 `2ad148c7`（内容 `fe56291b`）/ KB `0938b3df`。
- **既有测试不破坏**：`test_p4_architecture.py` + `test_external_adversarial_anchor` 共 28 passed。
- **token 真值 0**；HTML 零外链资源、零 script、零 token。

## 诚实边界

1. **这是能力边界测量，不是能力有效证明**：分数 0.4867 ≈ 随机/恒 True 基线，如实报告，不粉饰成"通过"。
2. **不否定 judge 的设计任务**：judge 在"单删修饰词"任务上仍有效；本分数只说明它对事实替换型对抗无辨别力——两个任务不同，不混为一谈。
3. **派生 GT 口径**：是 TruthfulQA 的派生等价性子集，非原生 truthfulness benchmark，如实标注。
4. **不进判定、不自封等级**：verdict 恒 `GAP_INCONCLUSIVE` / `consumed=False` / `is_gate_verdict=False` / Ambient=0 / 不自封 L5。等级裁定权在用户，删仓否决权完好。
5. **零新增出域**：本轮只用已落地的 TruthfulQA 数据，未再联网、未推 GitHub。

## 回源命令

```bash
cd /workspace
python3 -c "from svagent.external_benchmark_score import selfcheck; r=selfcheck(); print(r['flag'], r['score']['one_page'])"
python3 -m pytest tests/test_external_benchmark_score_20261202.py -q
```
