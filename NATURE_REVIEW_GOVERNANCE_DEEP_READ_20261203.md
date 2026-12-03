# nature-review-studio 深读 —— Nature 审稿治理完整性（NRG）

日期：2026-12-03
仓库：`https://github.com/mumdark/nature-review-studio`（v1.4.1，README 更新至 2026-08-29，代码发布 commit `0e8ebc2` 2026-07-15）
纪律：RD-1～RD-5，一手源码取证→对照本仓→真缺项才代码化→重叠/范畴外沉淀知识。
一手方式：`git clone --depth 1` 全仓（12 MB，含 `scripts/python_docx` 内置依赖），逐文件精读 README / README_EN / RELEASE_NOTES / `skill/SKILL.md` + 6 references / `knowledge/*.json` / `scripts/*.py` / `tests/*.py`。只读，未执行其管线、未装其依赖、未触碰权威态。

---

## 0. 一句话定位

一个**基于 1287 份 Nature Peer-Review-File PDF（2025–2026）蒸馏**的多视角审稿与逐条回复 Skill：给一篇稿件，派 2–5 个「角色审稿人」产结构化审稿意见；给审稿意见，产编辑信 + 逐条回复 + 修订任务表；两者都锁定为**恰好一对同步文件（.docx + 同 stem .md）**。它自身不是治理框架，但它的 `references/*.md` 与渲染脚本里沉淀了一整套**关于「审稿交付物应该怎样才算合格」的可证伪纪律**——这正是本仓 judge/review 族探针长期处理的「评审输出质量与偏差」的另一面，且其中多条纪律与本仓的核心边界范式（不自封、真值 0、受控枚举、fail-closed、内部检查不外泄）高度同构。

---

## 1. 仓库结构与蒸馏产物映射（一手）

| 目录 | 内容 | 作用 |
|---|---|---|
| `skill/SKILL.md` | 入口 + 三接口 + 锁定双输出契约 | agent 调用契约 |
| `skill/references/workflow.md` | 三链编排（review/respond/update）+ 语言检测 + 数据流 | 编排骨架 |
| `skill/references/review-axes.md` | 12 concern axis + 6 manuscript→reviewer 映射 + 每审稿人输出结构 + 修订等级四值 | 审稿派单与结构 |
| `skill/references/response-axes.md` | 21 response strategy + 8 action status + 10 failure mode | 回复动作字典 |
| `skill/references/adversarial-checklist.md` | 12 项静默对抗检查 + 测试矩阵 | 内部 QA（不外泄） |
| `skill/references/source-basis.md` | 溯源 + 快照扩展命令 | 数据来源边界 |
| `skill/references/render-docx.md` | payload schema + CLI + 双语渲染 | 渲染契约 |
| `knowledge/index_axes.json` | 12 axis 实测频次 + 16→12 `raw_to_canonical` 映射 | 蒸馏索引 |
| `knowledge/index_methods.json` | 9 方法家族命中 case 数 + 关键词计数 | 蒸馏索引 |
| `knowledge/index_severity.json` | 12 axis × 3 档严重度计数 | 蒸馏索引 |
| `knowledge/snap_full_v1.2.json` | 封版元数据 + `source_sha256` | 溯源锚 |
| `scripts/run_pipeline.py` | PDF→分段→Case→jsonl 端到端（支持 `--append --skip-existing`） | 蒸馏管线 |
| `scripts/anonymize.py` | 9 类标识符正则脱敏 + `audit_file` | 隐私闸门 |
| `scripts/extract_concerns.py` | 16→12 axis 显式映射 + severity 关键词密度启发式 + method family 全文扫描 | 重蒸馏 |
| `scripts/diff_snapshots.py` | 按 case_id 去重合并（last-write-wins） | 快照合并 |
| `scripts/package_snapshot.py` | 写 `source_sha256` 溯源封版 | 快照封版 |
| `scripts/render_review_docx.py` / `render_review_md.py` | 一次调用同时写 .docx + 同 stem .md；`lint_payload` 守 schema | 双输出渲染 |
| `tests/test_no_identifiers.py` / `test_version_pin.py` / `test_render_review_docx.py` | 标识符审计 / 版本钉死 1.4.1 / 双输出回归 | 测试矩阵 |

蒸馏产物映射（README 明示）：12 axis + 默认严重度→`review-axes.md`；6 种 manuscript→reviewer set→`review-axes.md`；21 strategy→`response-axes.md`；8 status→`response-axes.md`。

---

## 2. 从源码提炼的七条可证伪治理纪律（本探针代码化对象）

### N1 · 锁定双输出契约（atomicity）
- SKILL.md：review/respond **恰好**产 `build/output/<entry>_<case>_<YYYYMMDD>.docx` + 同 stem `.md`，两者同语言/同顺序/同编号/同 concern/同共识/同任务表。
- 明令禁止：单独产 preamble / compliance / coverage / claim–evidence / adversarial-check / divergence / severity-change / editor-decision 文件；`--no-md` 模式「mandatory, do not expose」。
- 实现证据：`render_review_docx.py:main` 一次 `render()` 写 docx，紧接着 `render_markdown(payload)` 写 `with_suffix('.md')`；失败 exit 1。

### N2 · revision band 四值受界 + 首句约束
- 四值：`Major revision` / `Accept with minor revisions` / `Reject in present form` / `Cannot be assessed`。
- 必须是编辑信**第一段首句**；「deliberately coarser than a Nature decision letter so that the skill never claims a verdict that has not been earned」。
- 禁止 decision-prediction 措辞（`the editor will likely…` / `likely-major-revision` / `scope-fit`）。
- 实现证据：`lint_payload` 校验 `revision_level ∈ ALLOWED_LEVELS`；`adversarial-checklist.md §F` 四项 cross-check。

### N3 · DONE 状态校准（status inflation 防线）
- 8 状态受控枚举；`DONE` **只在**提供 revised MS 或用户明确列出完成项时才可标；否则 `DRAFTED` + 静默 inline note。
- `adversarial-checklist.md §B.3`：Status inflation — claim a strategy is DONE without supporting material → 触发降级。

### N4 · 静默内部 QA（honest boundary）
- 12 项对抗检查 in-loop 跑、影响 payload，但「They do NOT produce output text inside the docx」「internal use only, not emitted to the file」。
- `adversarial-checklist.md §G no-output contract`：明确列出永不写入 docx 的块；若用户要求 surface，回复在 chat 而非文件。

### N5 · 共识门槛 ≥2 + 无分歧/决定暗示
- `review-axes.md §E`：只有 ≥2 审稿人共同提出的 concern 才进 `Cross-review consensus`；**刻意不产** divergence block（单人 concern）/ severity escalation / decision-prediction hint / claim-evidence dump。
- 理由：「a reviewer-facing document should not predict the editor's call」。

### N6 · 快照不可覆盖 + version 单调 + fail-closed 提升
- `adversarial-checklist.md §C.2`：never overwrite a stable snapshot without a written diff and a `+1` semver bump。
- §C.3 fail-closed regression：若 review/respond 对抗测试在重生成快照上失败，新快照**不得 promote**，留在 `build/snapshots/staging/`。
- 实现证据：`diff_snapshots.py` 按 case_id 去重；`package_snapshot.py` 写 `source_sha256` 溯源锚；`snap_full_v1.2.json` 封版 1287 case。

### N7 · 证据完整性（不臆造）
- `adversarial §A.1`：page/figure/p-value/n/accession 必须在稿件中，或标 `[unverified]` inline（不作为单独块）。
- §C.5：coverage 数字必须来自跑 pipeline，never quoted from memory。
- §D privacy leak alert：任何 name/email/DOI/ORCID/NCT/accession → `[REDACTED]`；`anonymize.py` 9 类正则 + `audit_file` 闸门。

---

## 3. RD-2 对照（真缺项判定）

**已覆盖、不重复**：`judge_invariance` / `judge_self_preference` / `joint_rubric_interference` / `monitor_rubric_anchor` 测评审输出质量与偏差；`SRI` 测迭代精修判据分离；`ISC` 测自纠错成立条件；`RGI` 测研究任务准入反作弊治理；`MSI` 测记忆快照身份/原子写。这些都不是「审稿交付物」这一层的纪律。

**真缺项**：全仓 grep 八组机制（dual_output / revision.band / consensus_threshold / status_inflation / silent_qa / interface_order / snapshot.overwrite / decision_prediction）在 `svagent/` 下**全部 0 命中**。N1–N7 是真缺项。

**范畴外（沉淀知识、不代码化）**：四档 band 的中文译名、8 状态英文标签全表、21 策略名、12 axis 频次数字（experimental-design 6776 等）、1287 这个 case 数、`sha256` 具体算法、docx 字号/页边距、`.nrs_root` 路径解析顺序、`install.ps1` 装机流程、代码块里的 Windows 路径分隔符。

---

## 4. 落地：`svagent/nature_review_governance_probe.py`（NRG）

七维只读探针，`NrgVerdict` 每个 check 短路返回，真 bool + 非负 int + 受控枚举：

| 维度 | check | GOOD code | BAD code |
|---|---|---|---|
| N1 双输出 | `check_dual_output` | `NRG.DUAL_OUTPUT_ATOMIC` | `NRG.OUTPUT_CONTRACT_BROKEN` |
| N2 修订等级 | `check_revision_band` | `NRG.BAND_BOUNDED` | `NRG.BAND_UNBOUNDED` |
| N3 DONE 校准 | `check_done_calibration` | `NRG.DONE_CALIBRATED` | `NRG.STATUS_INFLATED` |
| N4 静默 QA | `check_silent_qa` | `NRG.QA_SILENT` | `NRG.QA_LEAKED` |
| N5 共识门槛 | `check_consensus_gate` | `NRG.CONSENSUS_THRESHOLD` | `NRG.CONSENSUS_GATE_BROKEN` |
| N6 快照闸门 | `check_snapshot_gate` | `NRG.SNAPSHOT_FAIL_CLOSED` | `NRG.SNAPSHOT_OVERWRITE` |
| N7 证据完整性 | `check_evidence_integrity` | `NRG.EVIDENCE_INTEGRITY` | `NRG.FABRICATED_EVIDENCE` |

- 非法输入（字面串/整数伪装 bool、枚举越界、负整数）一律 `NRG.INVALID_INPUT`，不体检。
- `audit()` 7 维聚合；flag `NRG_SCORED`（不自封 GREEN），`ok` 仅由 `not invalid and not gaps` 决定。
- `selfcheck()` 14 项可证伪（7 个 BAD 检出 + N1/N6 clean + 3 个 invalid 拒绝 + audit gap/clean）。
- 六字段边界固定：`verdict_unchanged=True; consumed=False; is_gate_verdict=False; ambient_still_zero=True; enters_verdict=False; never_self_declare_L5=True`。无 `all_passed` 字段。

**N6 的一手忠实性**：`check_snapshot_gate` 的 good 条件是 `diff_written and semver_bumped and (not promoted or adversarial_passed)`——即「对抗未过但提升」才是 fail-closed 违规；「对抗未过且不提升」（留在 staging）是正确行为，selfcheck 的 `N6_fail_closed_clean` 专门锁定这一分支。

---

## 5. 验收

- AST：探针 + 测试均 OK。
- 多 seed：`PYTHONHASHSEED=0/1/2/42/random` 全 `NRG_PROBE_SCORED` 14/14。
- 新测试：24 项全绿。
- 近邻零回归：RGI/SRI/ISC/MSI/MNE/SIG 共 153 项零回归。
- flag 唯一：`NRG_SCORED`/`NRG_PROBE_SCORED` 仅出现在 NRG 探针 + 其测试两文件。
- 六字段：audit 与 selfcheck 逐项精确核验全对。

---

## 6. 边界声明（不变）

未安装/执行仓库代码管线、未改权威态、既有账本证据仅追加、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；权威口径 0.6831 未变；token 真值 GH/GITHUB/PAT/DS/OR 全 0 未外泄（Git 推送 token 仅内存读取，用于远端提交，不回显、不落账本）。终局裁定权在用户。
