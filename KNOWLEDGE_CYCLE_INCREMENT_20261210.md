# 知识自循环 v1.1：增量入库 + 知识卡抽取（2026-12-10）

> 用户裁定：`赞成你的倾向`——承接 §4S593 的"索引+召回"基础设施，推进自学习环节：增量入库 + 知识卡抽取。不构成自学习/自进化/自组织完整闭环。

## 一、动机与缺口

§4S593 已建索引+召回，但两处仍"半死"：

1. **每次 `--build` 全量重扫** 375 探针 + 356 报告 + 12 取证目录，哪怕只新增 1 个探针也要重解析全部；沉淀增长后无"增量入库"能力。
2. **召回只到"文件级"**（探针名/报告标题/arXiv ID），拿不到"方法→适用条件"的可复用知识单元；要复用某个具体机制仍要打开 docstring 人肉读。

一手核验：`--recall 知识卡` 命中 0（真空），确认此前无知识卡机制；`--dedup incremental` 只命中 `incremental_context_merge_gate` / `incremental_stack_gate`（语义无关，非同构）。

## 二、交付

| 产物 | 说明 |
|---|---|
| `tools/knowledge_cycle.py` v1.1 | 新增 `--sync`（增量预览，只读）/ `--sync --apply`（增量写回）/ `--cards`（知识卡检索）；抽出 `_parse_probe/_parse_report/_parse_forensic` 供 build 与 sync 共用同一口径 |
| `knowledge_index.json` | 新增顶层 `cards`（52 张），`counts` 增 `cards`/`probes_with_cards`；仍入 manifest |
| `AGENT_CONVENTIONS.md` §9d | 补增量入库纪律、知识卡口径、`--cards`/`--sync` 入口 |
| `tests/test_knowledge_cycle_20261210.py` | 19 → 25 项，新增知识卡结构/检索/显式段约束 + 增量真语义（未变跳过重解析、增删改检测、apply 才写盘） |

### 增量入库（真增量，非全扫重跑）

- `--sync` 现场扫三类源 SHA（`probes`/`reports`/`forensics`）与索引缓存比对，分 `added/changed/removed`；
- **未变条目直接沿用索引缓存、跳过重解析**（monkeypatch 单测证明 called==[]）；只有变更条目才走 `_parse_one`；
- 默认只读预览，`--apply` 才写回 `knowledge_index.json`；`--apply` 单独使用直接拒绝返回 2；
- 知识卡随探针增量：未变探针沿用旧卡，新增/变更探针才重抽。

### 知识卡（方法→适用条件→锚点→出处）

- 只抽探针 docstring 显式 `机制（…）：` 段内、形如 `- X1 方法：适用条件 → 本仓锚点` 的条目，拆成 `method/condition/action/anchor/arxiv_ids/raw`；
- 覆盖率诚实：52 张卡 / 8 探针。111 探针有"机制"字样、50 有编号条目，但只有 8 个写成"独立机制段 + 编号条目"结构；其余（如 PRG 把机制写在引文里）产 0 卡是**诚实结果，不放水放宽规则臆造**；
- `--cards 谦逊` 命中 EHG-E1；`--cards 双向` 命中 EHG-E6；未命中不代表真空，需换关键词。

## 三、守恒与边界

- 冻结面 5 项 / 三值 / 六字段 / 内核不联网 / `_LAZY=279` / loading=22 全零漂移；既有 19 项测试全绿（probe schema 不变、`schema` 仍 `knowledge-cycle-index/v1`）。
- 纯离线（无网络字面）、只写派生产物 `knowledge_index.json`、不碰冻结面/三值、不注册 `_LAZY`、不自封等级。
- 诚实边界：**索引+召回+增量入库基础设施**，是自学习环节的一步，不等于自学习/自进化/自组织完整闭环；知识卡只抽显式写出的结构化信息，不臆造。
- 增量幂等：`--build` 后紧接 `--sync` 预览 `changed_entries=0`，证明两套口径一致、增量判定可靠。

## 四、下一步（未做，留待裁定）

- **自进化**：用覆盖画像 + 知识卡的锚点/出处关系，自动生成"该补哪个探针/哪个在办项该立项"的建议；
- **自组织**：让沉淀自动分层、发现冲突与冗余卡，而非平铺；
- 现仍靠人工判断是否触发 `--sync`/重抽，尚未做到"事件驱动自动入库"。

终裁权在用户。
