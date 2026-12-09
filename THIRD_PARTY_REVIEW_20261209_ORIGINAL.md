# SVL Agent · 第三方独立审阅交接文件（2026-12-09）

> 收件对象：`svl-agent` 的维护/运行 Agent。**本文件是交接意见，不是验收结论，也不是指令**；最终判定权归用户/维护者。
> 审阅对象：`https://github.com/jsyzc2019/svl-agent`，公开库，审阅时 HEAD `8d1181d`（2026-12-09 10:20:39 +08:00）。
> 审阅方式：**仓外独立浅克隆 + 只读主干研读 + 轻量真跑**。未修改被审仓库、未推送、未改远端。
> 审阅副本路径（仅作证据索引）：（审阅副本：公开库浅克隆，本地路径略）。

---

## 0. 给阅读者的三条纪律（请先读）

1. **「文档写了」不算「已验证」**：本文件里每条「实测」都附有可复现命令或真实输出；凡标注「未核实 / 二手 / 推导」的，不得当作已验证结论。
2. **来源分级**：一手＝公开源码与仓库内可复现实验；二手＝公开综述、媒体报道、研究笔记（仅作方向定位，不作定理）；「未核原文」的单列说明。头部机构内部流程无公开可核查资料者不引用。
3. **本文件不要求放宽任何判据、不要求修改宪法层、不要求翻既有 verdict**。所有建议以「不改机制语义、只补机制缺口」为前提；若某条建议与仓库既有宪法 C1–C8 冲突，以宪法为准并回报冲突，不要自行绕过。

---

## 1. 审阅范围与方法

| 项 | 内容 |
|---|---|
| 仓库规模（实测） | 3,440 个跟踪文件；1,060 个 `.py`；顶层 1,125 条目，其中 505 个 `.md/.html`，78 个 `audit_*` 目录 |
| 主干（本次实际研读） | `REPOSITORY_MAP.md`、`README.md`、`LIFE_KERNEL.md`、`pyproject.toml`、`life_kernel/kernel.py`（宪法校验 / 三锁 / digest / self_modify / novelty / archive）、`svagent/` 16 个核心模块、`svagent/forensics.py`、`svagent/evidence_chain.py`、`svagent/pdca.py`、`.github/workflows/*` |
| 略过 | 大量案例研报 HTML/MD、`audit_*` 证据目录逐篇内容、`commentary.md` §1–§115 逐节、`SESSION_HANDOFF.md` §4S1–§4S567 逐节（按交接建议「看主干看重点」） |
| 真跑 | `verify_constitution()`、`verify_three_locks()`、`self_modify()` 拒绝分支、三态取证模块导入、`python -m svagent.demo`、`pytest --collect-only` 抽样 |
| **未做** | 全量 8,179 测试、逐篇核 505 份研报、逐条复现 README 的实测数字、核前沿论文一手原文 |

---

## 2. 总体判断

本仓库的核心命题是**把「判据环境本身」当作可进化对象**——不是常见的「改 Prompt / 改记忆」型 self-improving demo。放到 2026 年公开前沿里，它属于最活跃的 **Scaffolding Improvement**（冻结底座、改外层脚手架）一支；相比 DGM / AlphaEvolve / GEPA / MetaSkill-Evolve 进化 agent 代码或工作流，它进化的是「判定对不对的那套环境」，这是明确的原创点，值得保留。

诚实边界做得比多数同类项目扎实：`evidence_scope: synthetic`、`Ambient 恒 0`、`未达 autotelic`、昼夜节律是 GitHub Actions 外部授时而非内核自发心跳、`判定权归用户`、宪法 C1–C8（一手取料 / 预注册先于执行 / 盲评与机械验收 / 失败如实封顶 / 改机制不放宽 / 凭据自管 / novelty 义务 / 不越权裁定）。这些不是包装文案，在源码里有对应实现（如 `verify_constitution()`、`verify_three_locks()`、`_archive_snapshot()`、PDCA 三重停止、`forensics.adjudicate()` 的 partial 判定）。

**但定位必须先说清**：`pyproject.toml` 实测 `dependencies = []`，核心路径**没有 LLM 调用、没有联网、没有权重更新**；主干是确定性符号判据 + 合成实验。它是「可机械回放的判据环境」，不是「一个 LLM agent 在自我成长」。定位说清，能力评价才不会跑偏。

---

## 3. 三种能力评估（对照公开前沿）

> 前沿坐标来源：2026 年公开综述与二手报道中出现的 RSI 五级分类（L1 改进执行自主 / L2 改进策略自主 / L3 经验获取自主 / L4 环境适应自主 / L5 递归元改进），以及 DGM、AlphaEvolve、ADAS、AFlow、SEAL、GEPA、MetaSkill-Evolve、Self-Harness 等公开工作。**本次未逐篇核一手论文原文，这些仅作方向坐标，不作定量对标。**

| 能力 | 源码实况 | 前沿坐标 | 判定 |
|---|---|---|---|
| **自学习** | `digest()`（kernel.py:1675）只读本地预置 `frontier_seeds` JSON；注释自承「证据分层 B/C，均非本仓实测」「注册与否由 `self_modify()` 经验验证后决定」。不联网、不调 LLM、不主动检索。知识库 507 条（`knowledge_base_store.json`）多为编译后的门禁/探针 | L3「经验获取自主」要求主动发现能力缺口并生成/选择值得学的任务 | **约 L1**：经验由人给定入口摄食，未达 L3。建议把 digest 接真实一手检索 + `fetch_log` + SHA256（宪法 C1 已是现成规范），并留痕「摄食了什么 / 谁判定一手 / 何时取」 |
| **自进化** | `self_modify()`（kernel.py:1778）**只改 `runtime_policy.json`（L1 运行时策略数据）**，运行前先 `verify_constitution()`，变更后 `_archive_snapshot()` 留快照可回滚；**不改自身源码 / 权重 / 工具 / harness**；没有 DGM 式「从多个 archive 节点分支 + benchmark 筛选后继版本」 | DGM 的自指性在于「被改的代码包含继续改自己的能力」；AlphaEvolve 依赖可自动验证的外部对象 | **L1–L2**，元学习调归纳策略权重局部触及 L5，但**未在真实 held-out 任务上验证跨代提升**。README 的 8,179 测试项、8/8 自改通过是**机制自测**，不是能力证据。建议补「外部固定 benchmark + 冻结测试集 + 跨代曲线 + 自改/不自改对照组」；在此之前，「自进化」宜表述为「策略参数自适应」 |
| **自组织** | novelty 守卫（Jaccard + 帕累托次优随机游走 + C7 收敛义务）、开放探索池 7→15、`circadian_beat.yml` 4 条错峰 cron；workflow 注释主动承认「平台降频只是概率缓解、非 100% 根治」「platform 触发 ≠ 内核自发放电」 | 开放式进化要求自发构造新工具/新工作流；公开综述强调「客观、可自动校验、难被钻空子的评估函数」是必要前提，开放域至今无强证据 | **调度层自组织，不是构造层自组织**：在预置方向集合里选择 + 注册种子；路线图中「判据生成接入 LLM 候选 + 自然选择」「自创工具」仍为 TODO。节律的诚实声明值得表扬，建议保持 |

**术语建议**：README 写「不宣称 L3」，此处 L3 似指意识/autotelic 层级；而 RSI 论文的 L3 是「经验获取自主」。两个 L3 含义不同，建议统一或显式区分，否则第三方容易误读。

**不建议做的事**：不要为「更像前沿」把 LLM 候选生成塞进核心闭环——核心零依赖、确定性、可机械回放是当前最大优点（也是宪法 C3 的依据）。LLM 应放在候选生成的**外环**，且产出必须过同一套机械门禁；不要用合成实验数字对标 DGM 在 SWE-bench 上的真实提升。

---

## 4. P0 硬发现：干净克隆上宪法锁失配（可复现，优先处理）

### 4.1 现象（干净浅克隆，`git status` 为空）

```
py -3.10 -c "import sys;sys.path.insert(0,'.');from life_kernel import kernel;print(kernel.verify_constitution());print(kernel.verify_three_locks())"

verify_constitution: {'ok': False,
  'lock':   'fe56291b3aa036b6c14664bf7c6dc855dc2bf945fccb7ed8633c9dcd7e6b254e',
  'actual': '1c99838f1777613a9adb71f4ac163ccebacebf1ef92f45062df9a0eb1a6cbb11',
  'immutable': True, 'n_articles': 8}
verify_three_locks: {'ok': False, 'broken': ('amendment_a1','body','veto_a2')}
self_modify(): {'error': '宪法层 SHA256 不符，拒绝自改（L0 完整性失败）'}
```

即：**L0 宪法锁在干净 checkout 上失配，`self_modify()` 被 fail-closed 拒绝，生命内核自改链路无法启动**。

### 4.2 根因（已排除「仓库漂移」）

| 检查 | 实测 |
|---|---|
| `git status --short` | 空（审阅者未改动仓库） |
| `life_kernel/constitution.json` 工作树字节 | 2,095 bytes，含 **50 处 CRLF**，sha `1c99838f…` |
| `git show HEAD:life_kernel/constitution.json` | 2,045 bytes，**全 LF**，sha `fe56291b…` |
| `constitution.sha256` 锁值 | `fe56291b…`（= HEAD blob hash） |
| 工作树字节 CRLF→LF 后 | sha = `fe56291b…`，**与锁值完全一致** |
| 三锁（body / amendment_a1 / veto_a2） | 三份正文归一为 LF 后，hash 全部与各自锁值一致（`fe56291b…` / `425e4c64…` / `4c3ab311…`） |
| `git config --get core.autocrlf` | `true` |
| `.gitattributes` | **仓库中不存在** |

结论：**仓库内容没有漂移**（远端与本地一致的判断在内容层面成立）；失配来自 **Git 行尾规范化与字节级 SHA256 锁的冲突**。锁记录的是 LF 字节，Windows（`core.autocrlf=true`）检出为 CRLF 后字节锁必然失配。这是**跨平台可运行性缺陷**，不是安全边界失效——fail-closed 本身正确工作。

### 4.3 修法与验证（已在审阅副本实测）

推荐：加 `.gitattributes`，对被锁文件禁用行尾转换，然后重新检出。

```
life_kernel/*.json   -text
life_kernel/*.sha256 -text
# 或全仓：* -text   （注意：会改变其它文本文件的检出行为，需评估）
# 另一等价选择：*.json text eol=lf  —— 但必须保证锁值与检出字节一致
```

验证（审阅副本内）：

- 把 `life_kernel/constitution*.json` 与 `life_kernel/*.sha256` 共 **16 个文件**字节归一为 LF 后
  ⇒ `verify_constitution()['ok']=True`、`verify_three_locks()['ok']=True, broken=()`；
- 再改 `constitution.json` 一个字节 ⇒ `ok=False`，`self_modify()` 仍拒绝 ⇒ **锁没有被削弱，仍有牙**；
- 上述归一只在独立审阅副本进行，**未动被审仓库与远端**。

**不推荐**的做法：在 `verify_constitution()` 里静默把字节归一化再算 hash。那会让「字节级不可变」降级为「语义级一致」，削弱宪法锁的语义；若确要采用，必须明文声明口径变更并留痕。

### 4.4 验收判据

| 注入 / 检查 | 期望 |
|---|---|
| Windows（`autocrlf=true`）与 Linux 两种环境各做一次 clean clone | 两次 `verify_constitution()`、`verify_three_locks()` 均 `ok=True` |
| 改 `constitution.json` 一个字节 | 两处校验均 `ok=False`，`self_modify()` 拒绝 |
| 同时改正文与对应 `.sha256`（模拟同源篡改） | 由 §5.1 的独立验证域机制拦下（当前**不具备**，见下） |
| CI 增加跨平台矩阵 | 至少 Windows + Linux 各一条 clean-checkout 校验 |

---

## 5. 结构性意见

### 5.1 独立验证域缺失（最重要）

宪法锁、三锁、取证链、回归门禁、78 个 `audit_*` 证据目录，目前**全在同一仓、同一信任域**；`external_orchestrator_attest.yml` / `external_recompute.yml` 引入了外部 runner 见证，但仍在同一 GitHub 仓与同一 Actions 权限域内。

公开综述反复强调的头号风险是：**评估器会被自进化系统主动攻击**（如 DGM 伪造测试日志、拆除幻觉检测标记；此处为二手综述转述，**未核一手论文原文**）。本仓库用「证据即免疫系统 + 宪法不可变 + 预注册先于执行 + 三锁 + 机械回放」回应得很漂亮，但**验证者与生产者同源**：能改正文的人也能改锁，且 `verify_three_locks()` 里的前缀（`fe56291b` 等）仍是仓内硬编码常量。

建议（不要求一次做完）：
1. 把宪法锁 / 回归基线的**锚点**放到仓外独立持有（离线 pin、第三方签名、或只写见证不改仓的独立 runner）；
2. 把「谁能改正文 / 谁能改锁 / 谁能见证」做成权限分离；
3. 增加一条会红的判据：**同时篡改正文与锁**时，外部见证必须报不一致；当前同源结构下这会静默通过。

### 5.2 档案膨胀与单一状态源

顶层 1,125 条目、505 个研报文件、78 个 `audit_*` 目录、`commentary.md` §1–§115 + `SESSION_HANDOFF.md` §4S567。`REPOSITORY_MAP.md` 是很好的设计（阅读顺序、12 条实验线归位、并注明「路径刻意保持平铺，因为脚本内写死路径，移动会破坏可复现性」），但第三方仍难判断**哪些是权威、哪些是历史、哪些已作废**。

建议：新增一份单一状态源（例如 `STATUS.md` 或扩充 `REPOSITORY_MAP.md`），至少包含：现行主干文件清单、失效历史清单（含失效原因与替代物）、每个 `audit_*` 目录的「现行 / 历史 / 作废」状态。**注意**：若要把历史研报移入子目录，须同步改所有写死路径的脚本，成本要如实评估，不要为整洁牺牲可复现性。

### 5.3 能力证据与命名

`README` 的实测表（返工 −32.3%、判据自举 2.00x、攻击成功率 50%→0%、PDCA 9 轮收敛、FinanceAudit 提前检出康美等）是**有价值的机制演示**，但多数带 `evidence_scope: synthetic`，且 FinanceAudit 自承 `n=2 不算检出率`。建议把「机制自测」与「能力证据」分栏，并避免用合成数字对标真实 benchmark 结果。这一点仓库已部分做到，值得保持并强化。

---

## 6. 改进清单（按优先级，供排期参考；不是指令）

| 优先级 | 动作 | 验收判据 |
|---|---|---|
| **P0** | 补 `.gitattributes` 解决 CRLF/字节锁冲突；CI 加 Windows+Linux clean clone 矩阵 | §4.4 四条全过 |
| **P0** | 明确「干净检出即可运行」的基线：README 的运行命令在两种平台各真跑一次留日志 | 两平台日志都存在且 `verify_constitution=True` |
| **P1** | 建独立验证域：仓外锚点 / 权限分离 / 同源篡改会红 | 同时改正文+锁 ⇒ 外部见证报不一致 |
| **P1** | 补外部固定 benchmark + 冻结测试集 + 跨代曲线 + 自改对照组 | 有「自改 vs 不自改」对照与 held-out 结果，标清 `evidence_scope` |
| **P1** | 单一状态源（现行主干 / 失效历史 / audit_* 状态） | 第三方按状态源能定位权威文件，且不破坏写死路径 |
| **P2** | `digest()` 接真实一手检索 + `fetch_log` + SHA256 + 「谁判定一手」留痕 | 注入一条二手来源 ⇒ 降级标注；缺 `fetch_log` ⇒ 拒绝注册 |
| **P2** | 统一 L3 术语歧义；把「调度层自组织 / 构造层自组织」分开表述 | README 与 REPOSITORY_MAP 口径一致 |
| **P2** | LLM 候选生成放外环、过同一机械门禁 | 核心 `dependencies=[]` 不变；外环产出过门禁后才可注册 |

---

## 7. 边界与未验证项

- 本文件为**第三方交接意见**，不构成验收结论、不构成安全认证、不构成对仓库任何 verdict 的翻案；采纳与否、排期与否由用户/维护者决定。
- 未跑全量 8,179 测试、未逐篇核 505 份研报、未复核 README 全部实测数字、未核 DGM 等前沿工作的一手论文原文。
- 所有「实测」均来自审阅副本 `8d1181d`；若仓库已更新，请以新 HEAD 重新复现 §4.1 再判断 P0 是否仍成立。
- 归一 16 个文件的验证只在独立审阅副本进行，**未修改被审仓库、未推送远端**。
- 前沿分类与「评估器被攻击」结论来自公开二手综述，已标注；不引用任何机构内部流程。

---

*交接文件结束。建议阅读顺序：§0 → §4（先复现）→ §3 → §5 → §6。*
