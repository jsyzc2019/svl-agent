# Claude Code 最佳实践深度研读报告（2026-12-16）

> 文献：Best practices for Claude Code（Anthropic，code.claude.com/docs/en/best-practices）
> 一手源：官方 Markdown 全文 53095B（SHA256 `b8cb7cf4…`，经 Accept:text/markdown 从 `/docs/en/best-practices.md` 下载）+ HTML 全文 506738B（SHA256 `5a12ff2c…`）同源互证。页面顶部自身声明"available as Markdown at /docs/en/best-practices.md"，两源等价。
> 纪律：只借判据诚实语义，不背书任何产品断言（Opus 5.5 / 1M token / 连续 8 次 block 等按 KB-RSI07 折价）；工程经验指南非对照实验；不进 verdict/门禁、不碰冻结面、不自封 L3/L5；终裁权在用户。

---

## 1. 这篇文档的骨架

一句话总纲：**"tell Claude what it can't see, give it a check to run, and enforce the rules that can't have exceptions."** 文档把 session 出问题归为四类：偏离意图/反复重发现（缺信息）、说完成却没完成（缺检查）、做了绝不该做的事或跳过必须步骤（prompt 无法保证）、做对了但成本过高（默认值该调）。前三类对应三节，第四类对应"改默认值"，最后落到"无人值守"与"可以停止做的事"。

## 2. 最可借鉴的机制与诚实边界

### 2.1 确定性 vs 非确定性指令（核心）
每条指令二分：
- **非确定性**：prompt / `CLAUDE.md` / skill，模型读后自己决定——"there's no *guarantee* that it'll follow your instructions"。
- **确定性**：hook / deny rule / managed setting，"the harness *has* to execute this"，每次都执行，不管模型怎么想。

五维对照表覆盖：做什么 / 能碰什么 / 何时算完成 / 花多少 / 谁有最后发言权。核心诚实点：
- **轻重语气不改变性质**："no matter how strongly you word it, whether Claude follows that line on a given turn is still Claude's call"；"If you keep adding emphasis to a CLAUDE.md line and Claude still misses it, that's a sign the line belongs in a hook. The reverse holds too"（偏好写成 hook 应删掉）。"adding IMPORTANT probably won't fix it"。
- **伪强制陷阱**：`prompt` / `agent` hook 是"another model to decide, so it isn't deterministic either"——让另一个模型判断不算真强制；真强制须 `command` / `http` / `mcp_tool` hook，且加 `onFailure: "block"`，使 hook 自身崩溃/超时也拦截（fail-closed），而不是 secret 扫描器挂了就让 commit 未经扫描通过。
- **强制集要小**："Every hook and deny rule will occasionally fire when it shouldn't"；到四十条时多半是本可自行权衡的偏好。

### 2.2 规则边界的诚实披露（同构"负面断言覆盖律"）
文档反复强调防线的覆盖范围与失效条件，是极佳的诚实判据：
- 规则匹配**工具调用而非意图**：`Read` deny 也作用于部分 Bash（`cat .env`），但不作用于"脚本打开文件"；`WebFetch` 域 deny 对同域 `curl` 无效，除非开 sandbox。
- auto 模式是 classifier 判断——"it can be wrong"，可配可关，"never" 规则须进 deny/hook。
- 对话里说的"don't push until I've reviewed"是模型读 transcript，"sentence can get lost when the conversation compacts"。
- Stop hook 有 block limit：连续 8 次无工具调用阻断会被 harness 覆盖结束回合。
- checkpoints 只覆盖文件工具改动，"a file that only a Bash command touched *isn't restored*"，与 git 并行而非取代。
- auto 配置须保留 `"$defaults"`，否则会**替换**而非追加内置规则（丢 force push/生产部署拦截）。

### 2.3 成功声明须证据
"ask Claude for *evidence*: the command it ran and its output, or the screenshot. 'All tests pass' on its own tells you very little"——与 `verification_gate_discipline` 逐字同构，已覆盖不重造。

### 2.4 无人值守五问（gate）
启动无人值守前逐条过：①知道 done 长啥样（goal/spec/failing test）②能自查（test/Stop hook/review）③被允许碰什么（permission/sandbox/worktree）④什么会停下它（`--max-turns`/`--max-budget-usd`/spend limit）⑤结果去哪、谁签字（PR/comment + 人 approve merge/deploy）。缺任一环不得声称可无人值守。

### 2.5 两次失败换上下文
"corrected the same thing twice and it's still wrong, a third correction mostly adds to a conversation that already contains two failed attempts"——应 `/clear` 加一条吸收教训的新 prompt；加 IMPORTANT 无效。注意这与本仓 `diagnose_intervene_probe` 的 diagnose→intervene"两次法则"完全不同构。

### 2.6 其它可借鉴点（本次不单列）
- "review against your spec" 要带 `skip style`："A reviewer that's asked to find problems will always find *something*"，否则过度抽象化。
- 子代理是"fresh eyes"不是"更聪明的答案"："the same model (or a smaller one) on the same task … not a smarter answer"；限制工具的 reviewer（Read/Grep/Glob）由 harness 强制而非 prompt 请求。
- "What you can stop doing" 列出过时的建议（IMPORTANT 大写、用子代理保护上下文、描述架构到 CLAUDE.md、`think hard`、无条件 loop 直到完成）——强调经验会过期。

## 3. 可借鉴判据与 BIA 去重结论

编译了只读探针 `svagent/session_discipline_deterministic_control_gate.py`（SDDC，三维），守卫 17/17：

| 维度 | 判据语义 | BIA 分类 | 处理 |
|---|---|---|---|
| D1 enforcement_layer | 强制须落 harness，另一模型 hook=伪强制，hook 崩/超时 fail-closed，语气不冒充强制（含 D4 规则边界披露语义） | partial（evaluator_independence 判门禁被 judge 覆盖、hook_dispatch fail-open 相反） | 编译 |
| D2 unattended_gates | done/自查/边界/预算止损/人类签字五问合一，缺项不得称无人值守 | partial（goal_verifier_loop 有 verifier/签字但散落，无预算止损维） | 编译 |
| D3 repeated_failure_strategy | 两次纠正失败后换上下文重写，非叠加第三次/加重语气 | genuine_gap（diagnose_intervene 的"两次"是另一法则） | 编译 |
| D4 rule_boundary_disclosure | 覆盖边界/curl 绕过/classifier 可错/checkpoint 不覆盖 Bash/compact 丢边界 | partial（compact-lost 已有同构探针） | 并入 D1 不单列 |
| D5 evidence_not_conclusion_claim | 成功声明须命令+输出证据 | fully_covered（verification_gate_discipline 逐字同构） | 不重造 |

负面断言覆盖律：Grep 覆盖全部 447 个 svagent/*.py + Explore 只读调查 + 10 个最贴近探针逐行核验，详见 `bia.json`。

## 4. 与北极星的关系

WORK_ITEMS 北极星为自学习/自组织/自进化 Agent。本文档同构「自组织」：硬约束须 harness 强制而非模型自决、失败 fail-closed、自主运行前五道闸门；「自进化」：反复失败换策略而非无效叠加。本借鉴只承袭判据语义，不证明任何系统真强制或真可无人值守。
