# Finance Last Exam（MiniMax-AI，FLE v1.0）精研消融报告

**审计目录**：`audit_finance_last_exam_20270101/`
**prereg（分析前锁）**：sha8 `c1045db7` · **一手取证**：27 文件 1,390,242 B，清单 sha8 见 `sources/sha256sums.txt`
**路由**：source-driven（Δ+0.3333）· **写回**：KB 644→646（KB-EXT-FLE-01/02，白名单授权）

## 1. 取证方式（如实）

- GitHub 直连 clone 在本环境不稳定，沿用既有 allowlist 通道 `api.github.com` contents API（PAT 仅内存，不打印不入仓），27 文本/材料文件全部取证成功（156 秒）。
- **排除声明**：`public_tasks/` 数据室大文件（CSV/PDF/XLSX 约 1.1GB——任务输入数据非方法论研究对象，其结构经文件树与 README 完整掌握）与 docs 字体/图片；技术报告 PDF 全文抽取（3,644 行）。

## 2. 仓库画像

Finance Last Exam（2026-12-01 建仓，MIT，financelastexam.ai）：**28 个从业者手写长程金融任务 × 5 纵向 × 7 市场**（PE&基本面/IBD/资管&风控/战略咨询&CDD/保险&精算），每任务配对 Short MD brief / Detailed playbook 两版指令，离线数据室最大 587 文件（故意植入版本冲突/供应商不一致/截止边界），1,346 条原子二元检查（1·3·5 权重）+ 89 条硬红门。开源 5 场景 × 2 变体 = 10 个 Harbor 1.4 任务（含茅台估值 zh-CN、新秀丽调研 zh-CN 等）。8 个前沿模型实跑：门禁后最高 Claude Opus 5.5 仅 38.3/100。

## 3. 关键洞见（一手命中）

1. **配对 brief 第二轴**（§6.1）：同 rubric 下 Short→Detailed 提分 +12.2~23.8pp 普遍存在——证明前沿模型缺的是**无提示专业判断力**，不是执行力；机械 vs 判断检查剪刀差 +10.5pp。**对本仓尖锐含义**：gain_curve 两臂差分若 corpus 臂实质是更详细 playbook，Δ>0 可能是「指令跟随增益」而非「机制判断力增益」——效度威胁，须在报告用语中区分两轴。
2. **硬红门评分学**（§5.3/§7）：dealbreaker gate（weight=0 负性项）→ 该评审 0 分（per_judge），门禁后再降 19.8~24.8pp，「表面部分分 vs 桌面可用」被强制拉开；本仓含义：LLM 评审计分应有红线层与加权层分开报告。
3. **跨族评审团自偏好定量化**（§7.2）：n=84 格实测各族自偏好 +1.00~+2.02pp，三族均衡消解至 ≤0.41pp，盲评从业者 gold 包 97–100 分零 gate 误杀——「评审独立」须定量测量而非声明。
4. **反注入/fail-closed 判卷工程**（judge_driver.py + public_tasks/README）：UNTRUSTED 定界符消毒、SHA-256 篡改检测、无评审 fail-closed reward=0、REQUIRE_JUDGE=1 无评审非零退出——与本仓 darwin 盲评机械件（KB-EXT-DAR01）同构，增量在 fail-closed 出 0 分不出半截分。
5. **过度迭代陷阱**（§6.4）：10× 算力散布下更长轨迹救不了判断缺失（Opus 5.5 多花 5.8× 输出 token 仅 +4.7 分）——轨迹长度/算力开销单独不作增益证据。
6. **数据室污染审计**（§6.2）：源优先级倒置、重复未清（247 条重复档案 69.6% 未清）、汇率混算——与本仓一手取证/负面断言覆盖律同构（佐证不打卡）。

## 4. BIA 去重三分

| 分档 | 计数 | 明细 |
|---|---|---|
| fully_covered（不重复造卡） | 4 | LLM 评审独立性（KB-AUDIT41/KB-STRUCT07）、反注入机械件（KB-EXT-DAR01）、fail-closed 判定态（KB-META176）、服务栈方差（KB-EXT-CCBP-01） |
| partial（补增量） | 1 | 自偏好定量消解 + 硬门评分学 → 并入 KB-EXT-FLE-02 |
| structural_gap（新建卡） | 1 | 配对 brief 第二轴/增益效度威胁 → KB-EXT-FLE-01 |

## 5. 写回

- KB-EXT-FLE-01（external_finding）：配对 brief 第二轴与增益效度威胁——含对本仓 gain_curve 报告用语的三条 action。
- KB-EXT-FLE-02（external_discipline）：硬红门评分学 + 跨族评审团定量消解 + fail-closed 判卷四条 action。
- 授权：operational-autonomy 白名单（§4S901）+ TRUST_ROOT_ACK 显式携带；首跑被 SKIP_AUTONOMY_WHITELIST 拦（卡型字段不符），修正 kind 后通过——白名单守卫正常工作，如实记录。

## 6. 判定边界

三值 GAP_INCONCLUSIVE / l3=false / absolute=false 零接触；六字段恒定；冻结面零接触；advisor-only 不进判定链；终局裁定权归用户。
