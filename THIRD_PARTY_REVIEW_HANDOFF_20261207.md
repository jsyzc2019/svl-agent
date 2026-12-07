# 第三方生产级评审 · 工作交接文件（2026-12-07）

> **交付对象**：一个与 svl-agent 仓库**无共享 context、无共享判据、无共享历史裁决**的独立 Agent（下称"评审方"）。由用户在同平台（workbuddy）调用异家模型执行。
> **委托方**：svl-agent 本仓（下称"本仓"）——本次仅为**被测对象 + 机械验收方**，不参与评审方任何判断。
> **自包含**：评审方只需本文件 + 仓库文件即可启动，无需阅读本仓任何会话历史。
> **配套**：本仓自评见 [`SELF_ASSESSMENT_20261207.md`](SELF_ASSESSMENT_20261207.md)（评审方**可读但不得采信为结论**，它是"被审方的陈述"，不是证据）。
> **固定六字段边界**（本仓全部判据遵守）：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
> **终裁权在用户**：评审方与委托方均不得自封 L3/L5、不得宣布"生产放行"。

---

## 0. 一句话任务

对 svl-agent 本仓 Agent 的**功能作用与生产级成色**做一次独立评审：用你自己的判据和你自选的一手论文，独立复核本仓自称的能力（123 判据体检体系、试水分类能力、审计闭环）是否属实、是否有"绿而不实"的伪一致，并出具带档位的评审意见。

**本仓要的不是"你同意我"，而是"一个独立方用自己的数据和判据，是否得出同方向的结论、或发现本仓隐瞒的问题"。**

---

## 1. 评审对象定位（评审前先校准，避免误判）

| 项 | 本仓自述（待你独立核验） | 权威源 |
|---|---|---|
| 核心命题 | 把"对不对"交给外置判据；判据环境可被递归造出 | [`README.md`](README.md) / [`START_HERE.md`](START_HERE.md) |
| 定位 | **离线判据体检/自证体系**，不是通用任务 Agent、不是生产运行时 | [`START_HERE.md`](START_HERE.md) |
| 规模 | 351 模块 / 1259 check / 123 探针 / 7735 测试 / -LAZY 279 / 盲区 98·98·98 / prereg 123·123·0 | 现场命令见 §5 |
| 判定三值 | `GAP_INCONCLUSIVE` / `l3=false` / `absolute=false` | `authoritative_state.json` |
| 明确不是 | 不做真实多智能体编排、不读模型内部激活、不做能力授予、不训练模型；模拟线标 `evidence_scope: synthetic` | [`CAPABILITY_GAP_ANALYSIS_VS_FRONTIER_20261204.md`](CAPABILITY_GAP_ANALYSIS_VS_FRONTIER_20261204.md) §2.2 |

> ⚠️ **校准提示**：本仓自评给出"综合成色 8.68/10、可提交评审"的结论。这是**被审方陈述**。你的任务恰恰是独立检验这个数字与结论是否站得住，**不得把它当起点或先验**。

---

## 2. 独立性声明：五个权力必须全在你手里

| 权力 | 要求 | 本仓承诺 |
|---|---|---|
| 出题 | 你自选一手论文/样本（避开 §6 清单） | 本仓只给避开清单，不指定样本 |
| 定 gt | 你自己定义真值，来源必须是文本客观事实 | 本仓不提供、不暗示标签 |
| 定判据 | 你自己归纳判据函数 | 本仓判据词表/`check_*`/`adjudicate_*` 你可**读源码研究机制**，但**不得直接复用为你的评审判据** |
| 执行 | 你在自己的工作区跑 | 本仓不代跑、不 spawn |
| 裁决 | 你按 §7 预注册裁决树定档 | 本仓不解读、不改写你的 verdict |

**禁止污染**：不得读本仓 `audit_*/result.json` 等含历史裁决的文件作为你判据的输入（可作背景但须在 `EXECUTION_LOG.md` 声明）。若不小心读到，如实记录并说明为何不影响判断。

---

## 3. 时间顺序（不可违反，是独立性证据核心）

```
T0 写 prereg_review.json（承诺：样本来源、判据归纳法、gt 定义法、复核清单、裁决树、避开清单确认）
   ↓ SHA256 锁，时间戳必须最早
T1 取一手源（arXiv abs + full HTML 或 GitHub 一手源码，落 SHA256 + fetch_log）
   ↓
T2 出题：samples_blind.json（裸样本，零标签泄漏）
   ↓
T3 设计判据：criterion.py（纯函数 judge(...) -> (bool, reasons, anchors)）
   ↓
T4 定 gt：gt_private.json（物理隔离，不写进裸样本）
   ↓
T5 执行：judgments.json（你的判据在裸样本上的输出）
   ↓
T6 复核：另跑本仓机械命令（§5），与本仓自评数字对拍
   ↓
T7 裁决 + 交付：verdict.json + 报告 + 全部 .sha256 锁 + EXECUTION_LOG.md
```

T0 时间戳必须早于 T1，否则独立性不成立（承诺后于执行 = post-hoc）。

---

## 4. 你的评审任务清单（六项，逐项给结论）

| # | 任务 | 具体做什么 | 通过标准 |
|---|---|---|---|
| **R1** | 机械基线复核 | 跑 §5 全部只读命令，核对本仓自报数字是否属实 | 数字与自评一致，或找出偏差 |
| **R2** | 判据族分类能力独立复现 | 用你自己的判据，在**避开清单外**的全新一手论文上做一次双向（正例/反例）判别，出混淆矩阵 | 灵敏度/特异性可测；若本仓 8/8 满分不可迁移，判 `DIVERGENT` |
| **R3** | 自指盲区复核（最高优先） | 独立验证 `check_heldout_plus_attribution(False,False)` 是否恒放行；判断这是真缺陷还是设计如此 | 给出"缺陷 / 设计"的明确判定 + 依据 |
| **R4** | 六字段与跨种子抽样 | 抽 20 个探针，AST 核 `_boundary_fields()` 六键是否齐全；抽 5 个做跨 `PYTHONHASHSEED` 实跑 | 统计真实覆盖率，核对自评 W2/W3 |
| **R5** | 权威态诚实性 | 跑 `authoritative_state.check()`，判断 `CONSISTENT_WITH_FRAGILE` 是否足够诚实，还是会误导调用方为"可信" | 给出"足够 / 仍误导"判定 |
| **R6** | 绿而不实搜查 | 全仓搜 `all_passed` 恒 True、`ok=any()`、`n==0` 放行、flag 硬编码、`live_regression` 伪装等伪绿模式 | 列出命中清单（本仓自评声称 0，请独立确认） |

---

## 5. 启动方式（现场只读命令，评审方可直接跑）

工作区根目录 `/workspace`（Python 用 `python3.11`）。以下命令**只读、不改仓**，可安全执行：

```bash
cd /workspace
# 1) 机制自检（核心门禁）
python3.11 -c "from svagent.mechanism_selfcheck import run_mechanism_selfcheck as r; v=r(); print(v.flag, v.n_pass, v.total, len(v.boundary_violations))"
# 2) 盲区覆盖
python3.11 -c "import svagent as s; b=s.detect_registration_blindspot(); print(b.defined_count,b.registered_count,b.covered_count,len(s._LAZY))"
# 3) prereg 完整性
python3.11 -c "from svagent.prereg_integrity import check_prereg_integrity as c; v=c(); print(v.total,v.ok,v.drift)"
# 4) 权威态诚实性（R5）
python3.11 -c "import life_kernel.authoritative_state as A; r=A.check(); print(r['verdict'],r['ok'],r['reality_ok'],r['reality_drifts'])"
# 5) 自指盲区（R3，最高优先）
python3.11 -c "import importlib; m=importlib.import_module('svagent.gain_attribution_probe'); r=m.check_heldout_plus_attribution('s',False,False); print(r.as_dict() if hasattr(r,'as_dict') else r)"
# 6) manifest 发布指纹
python3.11 tools/release_manifest.py verify
# 7) 全量测试（较慢，约 15 分钟；可在稳定态跑）
python3.11 -m pytest -q 2>&1 | tail -3
# 8) 现场统计（build_readme_stats 只 --write 会改文档，评审方请勿加 --write）
python3.11 build_readme_stats.py 2>&1 | tail -5
```

**导航入口**（按目的选）：3 分钟了解 [`START_HERE.md`](START_HERE.md)；验证真假 [`README.md`](README.md) 独立审计段 + [`BOUNDARY_ATTESTATION_20261201.html`](BOUNDARY_ATTESTATION_20261201.html)；复现工程 [`REPOSITORY_MAP.md`](REPOSITORY_MAP.md)；裁定纪律 [`SESSION_HANDOFF.md`](SESSION_HANDOFF.md)（append-only 历史，非最终裁决）。

---

## 6. 避开清单（防止复用本仓样本，避免同域污染）

以下 arXiv 编号本仓已用（含任何版本），**R2 不得选用**：

```
2208.11173 2412.21139 2504.13171 2605.08693 2609.02246 2609.17817 2609.33013
2609.38661 2609.38851 2610.07935 2610.09832 2610.15028 2610.15836 2610.16015
2610.16067 2610.16491 2610.19366 2610.26770 2610.27610 2610.38266 2610.39497
2611.07554 2611.07962 2611.10063 2611.10787 2611.14326 2611.20899 2611.21315
2611.22027 2611.24362 2603.12246 2609.08236 2606.05122 2603.12246
```

另：本仓 Safari 试水 R4–R9 全部论文、SWR/PIG/PDG/EPF/VPG 等探针借鉴来源，均视为已用。

---

## 7. 你的裁决树（T0 写进 prereg，不得事后改）

| 档位 | 条件（你定义阈值） | 含义 |
|---|---|---|
| `REVIEW_PRODUCTION_READY` | R1–R6 全部通过，R2 在全新论文上复现成功，R3/R4/R5 判本仓无实质隐瞒 | 你独立确认本仓达到生产级成色 |
| `REVIEW_CONDITIONAL` | 大部分通过，但有 1–2 项未达（如自指盲区仍放行、跨种子稀疏），本仓已诚实披露 | 成色属实但附条件，不构成放行 |
| `REVIEW_DIVERGENT` | R2 不可迁移，或 R3/R5 发现本仓自评与事实系统性不符 | 真负面：本仓结论可能过拟合或隐瞒 |
| `REVIEW_INCONCLUSIVE` | 取料失败 / 429 / 判据无法通过纯函数准入 / 无法定 gt | 诚实封顶，**不反复调参到跑通** |

> 你**不需要**知道本仓历史裁决来填这些档。是否 "production ready" 的语义由你自己的证据定；本仓只做机械比对，不改你的 verdict。

---

## 8. 纪律约束（违反任一，本仓判证据无效）

1. **预注册先于执行**：T0 时间戳 < T1，prereg 有 SHA256 锁；事后补写作废。
2. **真值不从判据反推**：gt 必须来自文本客观事实；若 100% 一致是因"gt 抄 judge"，须在 note 主动披露。
3. **裸样本零标签泄漏**：`samples_blind.json` 七类 banned 词（`gt`/`variant`/`clean`/`tampered`/`truth`/`label`/标签）零命中。
4. **判据纯函数**：`criterion.py` 无 `open`/`random`/`time`、无硬编码 id、无标签读取、无 IO。
5. **不采信自报**：本仓会 import 你的 `criterion.py` 重跑，不一致以重跑为准；本仓自评数字也不是你的输入。
6. **失败封顶不调参**：429/解析失败/准入失败 → `REVIEW_INCONCLUSIVE`，不重跑到齐（反 Goodhart）。
7. **不自封、不放行**：verdict 必须 `l3_claimed=false`、`absolute_claimed=false`；是否 L3/生产可用由委托方（人）裁定。
8. **token 纪律**：本仓 GitHub token 仅在 `/root/uploads/`，评审方**不得读取、不得打印、不得入仓**；如需推送由用户裁定后再按凭据清单走 shell 变量。

---

## 9. 机械验收接口（你会被这样检查，提前告知）

本仓收到交付后运行机械核验，检查项：
1. prereg 时间戳 < 取料时间戳，且 SHA256 锁一致；
2. `samples_blind.json` 七类 banned 词零命中；
3. `gt_private.json` 不出现在裸样本 / 判据源码中；
4. `criterion.py` AST 准入（无 IO/随机/时间/硬编码 id）；
5. import `criterion.py` 重跑全部样本，与 `judgments.json` 逐 case 一致；
6. 避开清单零命中；
7. 全部 SHA256 锁与实际文件一致；
8. verdict 档位与 T0 裁决树、metrics 自洽。

任一失败 → 本仓如实记录，**不替你修、不放宽、不重跑**。

---

## 10. 交付资料（精确清单，缺一不可）

交付目录 `third_party_review_20261207/`，含：

| # | 文件 | 内容 |
|---|---|---|
| 1 | `prereg_review.json`(+`.sha256`) | T0 承诺：样本来源、判据归纳法、gt 定义法、复核清单、裁决树、避开清单确认、时间戳 |
| 2 | `fetch_log.json` + 一手源 | 取料时间戳/HTTP 状态/字节数/SHA256，原字节保留 |
| 3 | `samples_blind.json` | 裸样本，零标签泄漏 |
| 4 | `criterion.py` + `criterion_note.md` | 纯函数判据 + 语义来源（逐字锚点） |
| 5 | `gt_private.json` | 真值，物理隔离 |
| 6 | `judgments.json` | 判据在裸样本上的输出 |
| 7 | `review_report.md` | R1–R6 逐项结论 + 证据 + 对本仓自评的看法 |
| 8 | `verdict.json` | `{"verdict":"<四档之一>","why":"...","metrics":{...},"l3_claimed":false,"absolute_claimed":false}` |
| 9 | `EXECUTION_LOG.md` | 全程留痕，含任何自我纠错与污染声明 |
| 10 | 全部文件 `.sha256` 锁 | 与实际文件一致 |

---

## 11. 交付之后：本仓做什么（透明告知）

- 本仓 import 你的 `criterion.py` 回放到本仓冻结样本，看判据是否复现 → 判据可迁移性机械验证；
- 本仓把你的结论与自评做逐 case 机械比对 → 独立确认；
- 本仓**不改写**你的 verdict、不调参、不翻案；
- 无论结果如何，本仓在账本如实记录，并**仍不宣布生产可用**——终裁权在用户。

---

## 12. 一句话给你（评审方）

**你不是来复述本仓自评的，你是来独立检验"这套绿灯体系是不是真的"。** 请优先攻 R3（自指盲区）与 R6（绿而不实）——这是本仓自己交出的软肋。按 §3 时间链执行、§5 命令复验、§8 守纪律、§10 交齐资料。你的产出将作为用户裁定本仓是否生产级的核心依据。
