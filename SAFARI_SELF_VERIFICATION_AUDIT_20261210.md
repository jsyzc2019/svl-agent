# 自主 Safari 验证报告 · 自验证失败分类学与测试-实现共谋（§4S586）

> 轮次：2026-12-10 第五轮自主 Safari。用户指令「再Safari一轮」，延续 §9c「借鉴项必须机制代码化」长期纪律。
> 裁决：**纸面同构 DEFENDED + 代码化 CODE_INTEGRATED**。终局裁定权在用户。

## 1. 选题与错位

前四轮分别聚焦：效率整改印证（§4S581）、真相源/负向自咬（§4S578）、OOD paired 方法论（§4S582）、paired 双向门控代码化（§4S583）、规范纳入（§4S584/585）。本轮选一个**未触及且高契合本仓核心纪律**的方向：**agent 自验证的可靠性边界**——外部一手实证"通过了自身检查仍可能错、测试与实现会共享同一错误、独立验证才能打破"。

一手源：**arXiv:2611.21176v2**《Scientific Coding with Large Language Models: Evidence from Finite Element Analysis》（Erfan Hamdi, Joel Shor, Emma Lejeune；cs.SE；2026-11-16 v1 / 11-18 v2）。

## 2. 取证纪律（全程守红线）

| 步骤 | 实证 |
|---|---|
| 严格去重 | `2611.21176` 命中 0 文件；已用 arXiv 约 344 篇；FEM-Bench/self-verification-failure 无同构探针 |
| 一手逐字 | WebFetch abs 逐字原文落盘 `primary_anchors.json`（SHA `80eeba59…`），7 条关键短语逐字核对全通过 |
| 取料留痕 | `egress_forager` 只读 GET，`content_sha256=af9a78e9…`，能力层 allowlist 内，未记正文/token |
| prereg 先锁 | `prereg.json` 分析前锁 SHA `5e191904…`，声明三命题 + falsifier + 边界 |
| 代码 artifact 先锁 | 追加式 `prereg_code_supplement.json` 锁 SHA `825374e8…`（两份 artifact），不回改已锁 prereg |

## 3. 三条同构命题（纸面裁决 DEFENDED）

| 命题 | 外部一手逐字锚点 | 本仓在办纪律 |
|---|---|---|
| **P1 自验证失败分类学** | "six categories of self-verification failure" / "inadequate test coverage (73.1%)" / "reliance on generic consistency checks (70.3%)" | `STANDARDS/ERROR.md` 自洽≠有效：把"自身检查通过"当正确是认知错误 |
| **P2 测试-实现共谋** | "in 28.5% of cases the tests share an error with the implementation" / "submit incorrect code after passing their own checks" | 负向自咬 / 自洽≠有效：同源错误使自验证必然漏检 |
| **P3 独立验证 + 回归** | "separate coder and tester agents achieves the highest observed scores" / "regressions also occur" / "independent verification as the main obstacles" | P1 阶段 C 三角色分离 + R3-2/E1 paired 双侧 |

引擎 `engine.py`：P1/P2/P3 锚点数各 ≥2、prereg 与一手 SHA 自洽、三注入自咬全抓，首跑即 **DEFENDED**（写引擎前逐字核对锚点，未返工、未降阈值）。

## 4. 机制代码化（代码化裁决 CODE_INTEGRATED）

按 §9c 把借鉴项从纸面落成**可运行、可证伪**机制：

| artifact | SHA | 内容 |
|---|---|---|
| `svagent/self_verification_audit.py`（SVA） | `b9715732…` | 7 类门控：S1 自验证通过≠正确 / S2 覆盖+一致性不足 / S3 测试-实现共谋 / S4 独立验证打破共谋 / S5 回归 paired / S6 publisher 数字折价 / 六字段固定不自封 |
| `tests/test_self_verification_audit_20261210.py` | `c6bb995f…` | 26 项守卫测试 |

每条门控对接在办纪律：S1/S2/S3→自洽≠有效与负向自咬；S4→P1 三角色分离；S5→R3-2/E1 paired；S6→一手/二手分级与数字折价。

`engine_code.py` 9 项全过：**CODE_INTEGRATED**——artifact SHA 一致（防掉包）、selfcheck 18/18、live GREEN、守卫 26 项过、`_LAZY=279`、加载计数 22、冻结面 5 项零漂移。

## 5. 过程纪实：两次"锚点 miss → 改工具不放水"

1. 引擎 P1 的 E4 路径笔误（判断 `STANDARDS/ERROR.md` 却读 `svagent/ERROR.md`）→ 改引擎自身，不改判据。
2. 守卫测试两处踩坑（§4S585 老坑再现）：①测试文件注释同时含 `spec_from_file_location` + `kernel` 字面串，被全局加载计数探针 glob 判据命中，把 22 抬到 23；②探针 docstring 含"不定义 live_regression"否定语境，测试用裸字面串断言误伤 → 改测试措辞（注释改述 + `def live_regression` 精确断言），不改探针锁存值、不放水。修正后 loading 回 22、selfcheck 回 GREEN。

## 6. 诚实边界与守恒

- **同构映射非逐字照搬**：外部机制只印证方法论收敛方向，不声称本仓能力等同；跨域 FEM 科学计算 ≠ Agent 治理。
- **publisher 数字不采信**：73.1%/70.3%/28.5%/Pass@3 仅背景，探针 S6 明确数字折价、不进判据。
- **代码化 ≠ 落盘采用**（§9c）：SVA 是候选机制明示，不编译进生产门禁、不改判据、不进 verdict、不翻三值；进入实施须单独立项 + prereg + 用户授权。
- **自洽≠有效**：探针自洽不等于真实任务有效。
- **守恒**：冻结面 5 项（kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / result `0f3ccb13` / 账本前 2400 行 `b7a34ffd`）、判定三值、六字段、内核不联网、`_LAZY=279`、loading=22 均未动。
- 账本 append §4S586（前 2400 冻结行未动），manifest 重建，证据攒批待推，本轮不推。

**终裁权在用户。**
