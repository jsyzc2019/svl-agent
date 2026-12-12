# 核验报告：Hermes 学习闭环机制在本仓能否运转用起来（§4S627 复核）

> 用户问："刚才借鉴的这套机制，本仓能运转用起来吗，请核验报告。"（2026-12-12）
> 核验对象：`svagent/hermes_learning_loop_gate.py`（HLC，NousResearch/hermes-agent 借鉴）。
> 本核验全程只读、不联网（除 GitHub 取证另计）、不碰冻结面。**终裁权在用户**。

## 0. 核验方法（负面断言覆盖律）

凡称"无/没有/0/不存在"，先声明工具与覆盖面：

| 断言 | 工具 | 覆盖面 | 结论 |
|---|---|---|---|
| 探针能自跑 | `python3.11 svagent/hermes_learning_loop_gate.py` | 直接执行 main | selfcheck 41/41 + live 3/3 全绿 |
| 测试能过 | `pytest tests/test_hermes_learning_loop_gate_20261212.py` | 57 项守卫测试 | 57 passed |
| 无运行时调用点 | `grep -rn --include='*.py' -E 'hermes_learning_loop_gate\|from svagent.hermes\|import hermes'` 全仓，排除 tests/audit/pycache/自身 | 本仓全部 `.py` 运行时代码 | 0 命中 |
| 无 `_LAZY` 注册 | 读 `svagent/__init__.py` 的 `_LAZY` 全表 | 全表 400+ 条目 | 无 hermes 条目 |
| 无真实数据 adapter | 通读 `hermes_learning_loop_gate.py` 全文 306 行 | `check_g1/g2/g3` 入参 + selfcheck/live 样例源 | 入参仅受控枚举字典，样例内嵌 `_pos_*` 手工构造 |

## 1. 一句话结论

**代码化判据本身可执行、自洽、有测试守护；但它没有接入本仓任何运行时路径，是"判据库候选"而非"在跑的机制"——目前不会自动改善 handoff 权威态过期、技能索引陈旧、记忆无界这类真实问题。**

## 2. 分层核验结果

| 层级 | 能否运转 | 证据 | 说明 |
|---|---|---|---|
| L0 模块可执行 | ✅ 能 | 直接运行 main，JSON 输出 `HLC_SELFCHECK_GREEN` / `HLC_LIVE_GREEN` | 纯函数、零依赖、零副作用 |
| L1 判据自洽 | ✅ 能 | 41 shots 覆盖正例/反例/越界/优先级/六字段；audit 短路取首红 | 只证明守卫逻辑正确，不证明系统在跑（KB-R07） |
| L2 测试守护 | ✅ 能 | 57 项测试全绿 | 防回归能力在场 |
| L3 运行时接入 | ❌ 不能 | 全仓 .py 无 import 调用点、`_LAZY` 无注册、无 `live_regression` | 没有任何 kernel/build/daemon 在调用它 |
| L4 真实数据消费 | ❌ 不能 | `check_g*` 只吃手工枚举字典；selfcheck/live 用内嵌样例 | 没有把本仓真实知识库/技能索引/记忆状态喂进去的 adapter |
| L5 真实机制运转 | ❌ 不能 | 见 §3 | 本仓根本没有一个在运行的"学习闭环宿主"来承载这套机制 |

## 3. 为什么 L3–L5 不能（且按治理红线不应能）

1. **本仓是治理/审计仓库，不是运行中的 agent。** `life_kernel/` 的判定/决策/日历/摄食函数按红线不联网、不 spawn；没有 hermes 那种"会话内 skill↔memory 闭环 + 每轮索引对比"的运行时循环。机制缺宿主。
2. **接入运行时即破红线。** 一旦注册 `_LAZY` / 定义 `live_regression` / 进门禁，就从"候选探针"变成"参与判定的机制"，会碰判定三值六字段、自封 GREEN——违反 §9c 与 AGENTS.md 红线 3。
3. **同类先例一致。** 全仓约 360 个 safari 借鉴探针（`truthfulness_boundary_probe` / `llm_capability_probe` / `invariant_probe` / `claim_rigor_probe` 等）都明确"不进判定、不注册 _LAZY"沉淀为判据库。Hermes 探针形态与它们同构，不是特例缺陷。
4. **真正的"防陈旧"由别人承担。** AGENTS.md §0 的 `tools/status.py` 现场抽取（替代读 handoff 第 43 行过期散文）+ 开局三命令 + `RELEASE_MANIFEST.json` digest `b75f7250e6f1`，才是本仓对抗"权威态过期→记忆变弱"的实际机制。Hermes G2 只是把"陈旧索引应每轮披露"这一判据代码化，供日后评测调用。

## 4. 要真正"用起来"缺什么（建议，不擅自实施）

| 缺口 | 最小补齐方式 | 是否破红线 |
|---|---|---|
| 真实数据 adapter | 把本仓真实状态（知识库索引、manifest 文件集、权威态快照）映射成 `check_g*` 的受控枚举入参 | 否（只读映射） |
| 只读调用方 | 让某个 `build_*_report.py` 或 `tools/status.py --deep` 引用该 adapter，产出"陈旧索引披露"检查项 | 否（只读、不进 verdict） |
| 运行时宿主 | 需要一个在会话内维护 memory/skill 索引差的 agent 循环 | **是**——本仓定位不含此类宿主，不应强行植入 |

结论：前两项可在红线内补齐，把它从"孤立判据"升级为"被只读流程调用的判据"；第三项超出本仓定位，除非用户裁定改变仓库性质，否则不做。

## 5. 自咬与边界

- 本核验的"无调用点"结论基于全仓 `.py` grep，已排除 tests/audit/pycache/自身；若未来有新入口以非 `svagent.hermes` 别名动态 import，需重新核验（负面断言覆盖律）。
- selfcheck 41/41 全绿仅证守卫在场，不证系统真有闭环学习治理在跑（KB-R07 自洽≠有效）。
- 本核验不翻三值六字段、不进 verdict/门禁、不自封 GREEN、终裁权在用户。
