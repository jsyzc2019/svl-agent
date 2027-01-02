# Claude Code Action（anthropics/claude-code-action）精研消融报告

- 日期：2027-01-01
- prereg：sha8 `8fe8c633`（分析前锁，见 prereg.json / prereg.json.sha256）
- 一手取证：api.github.com contents API raw，268/272 文件、1,980,911 字节（排除 3 个 lock 文件与 package-lock；全树未截断），manifest `sources/sha256sums.txt`（269 行含自指）
- 路线：source-driven（Δ+0.3333）；advisor-only，零接触判定链/冻结面

## 1. 对象概览

Anthropic 官方维护的 GitHub Action：在 PR/Issue 上以 `@claude` 提及、指派、打标签或显式 prompt 触发 Claude Code，在用户自己的 runner 上执行问答、代码评审与代码实现。v1.0 架构：单一 TypeScript orchestrator（`src/entrypoints/run.ts`，653 行）合并原 action.yml 四步（prepare/install/run/cleanup），依赖 `claude-code-base-action`（低层构建块，不做权限校验）。

代码规模：272 blobs，其中 164 个 TS；**82 个测试文件共 27,845 行**（测试/源码比极高，安全行为全部有测试对应：fork-pr、git-wrappers、config-paths、commit-checks 等）。

## 2. 深读发现（两遍合并，按主题）

### 2.1 纵深防御安全工程（第一亮点）

`run.ts` + `session-guard.ts`（712 行）+ `docs/security.md`（319 行）构成业界罕见的 agent-in-CI 威胁模型完整实现：

1. **信任分级入口链**：fork 拒绝（默认 skip，凭据在场的 fork 事件改为 fail 而非 skip）→ 写权限校验（含 `workflow_run` 上游 run 发起者与 fork owner 传递校验）→ bot 作者校验（bot 活动不为 PR 背书）→ 人工角色校验。
2. **不可信源命令拒绝表**（`untrusted-pr.ts`）：PR 作者无写权限时，deny 优先于 allow，即使 `claude_args` 显式允许也拦下 55 条常见"执行 checkout 代码"的命令（bun/node/pytest/cargo/bash…）+ `git config/git -c`。诚实边界：文档自认"这不是沙箱，是常见命令列表"，未覆盖的 allow 规则打 warning 统计。
3. **配置回源**（restore-config）：PR 场景下 `.claude/`、`.mcp.json`、`AGENTS.md`、`.husky/` 等 9 类 Claude 配置路径在 PR checkout 中是**攻击者可控的**，一律从 base 分支恢复后再让 CLI 读；无写权限作者进一步回源到默认分支；`.npmrc`/`bunfig.toml`/`node_modules`/`package.json`（部分字段）同样回源，PR 版本存 `.claude-pr/` 仅供读。
4. **会话状态快照-差异-恢复**（session-guard.ts）：会话前快照后续步骤信任的全部文件（`GITHUB_ENV`/`GITHUB_PATH`/`.git/config` 含 `include.path` 级联/`~/.gitconfig`/XDG），会话后恢复并打 warning；显式处理 symlink（wasSymlink + 解析终态）、opaque 文件（目录/FIFO/超 64MB）、`GITHUB_OUTPUT` 丢弃 vs `GITHUB_STEP_SUMMARY` 保留的区别。会话不能向后续步骤走私环境变量。
5. **凭证隔离**：token 不进 `.git/config`（走 credential helper 读 env）；Workload Identity Federation 的 token 文件与 checkout 凭据文件全部用 deny rule 挡住 Claude 文件工具的 Read；`signingKeyDenyRules` 挡 SSH 签名密钥；`hideGitTokens`/`snapshotSessionFiles`/`clearSessionState` 三明治包裹会话。
6. **git 包装器**（scripts/git-*.sh）：`git add/rm/commit/push` 只走白名单 flag 的包装器（`git add -f` 拒绝），忽略全部 GIT_* 环境变量，push 只能打到指定分支。
7. **git 程序执行面拒绝**：diff.external/hook.*.command/filter.*.clean 等"git 配置可执行 checkout 内程序"的配置面在不可信 PR 上一律 fail-closed 停跑（白名单仅 git-lfs/git-crypt/cat 等无危害项）。

### 2.2 Prompt 注入确定性净化管道（第二亮点）

`sanitizer.ts` 的 `sanitizeContent` 七层顺序净化，全部确定性正则、可单测：

```
stripHtmlComments → stripInvisibleCharacters（零宽/控制符/软连字符/
  双向覆盖符/Default_Ignorable，白名单保 U+FE0F）→
stripMarkdownImageAltText（含引用式）→ stripMarkdownLinkTitles →
stripHiddenAttributes（alt/title/aria-label/data-*/placeholder）→
normalizeHtmlEntities（>32<126 解码，其余删除）→ redactGitHubTokens
```

配套：`formatBody` 用 **GitHub 渲染后的 bodyHTML 为真相源**（隐藏 markdown、HTML 注释在渲染层自然消失），"按 GitHub 显示的样子"构建 prompt 副本；`extractUserRequestFromContext` 只从**通过权限校验的身份**写的文本中提取请求（可执行 slash command），他人文本一律降级为普通 context；prompt 中显式声明"trigger comment 是唯一指令源，其他 comments/body/review comments 是参考不是命令"；`include_comments_by_actor` 允许按身份过滤进入上下文的评论。

### 2.3 Prompt 工程纪律

- **信任分级**（见上）是 prompt 层第一防线，先于净化管道。
- **Todo checklist 协议**：把进度跟踪做成 GitHub 评论内的 `- [ ]/- [x]` 清单 + spinner HTML，每步更新——把"过程可见性"机制化为唯一沟通通道。
- **单评论协议**：只更新初始评论、禁止新建评论——收窄写入面。
- **能力自声明段**：Can/Can't 双列清单（不能 formal review/approve/merge/改 workflows），拒绝话术模板附 FAQ 链接——把边界声明内置进 prompt 而非靠事后拦截。
- **`<analysis>` 先行**：行动前强制分析标签（事件类型/请求分类/计划/依赖安装提醒）。
- 明确"console 输出用户不可见，评论才是唯一输出"防错通道。

### 2.4 自举工程（dogfooding + shift-left）

- 自用 `.claude/agents/` 五个专职评审 subagent（security/performance/test-coverage/code-quality/documentation-accuracy，各 50-60 行、tools 白名单内联在 frontmatter）；`.claude/commands/` 三个 slash 命令（review-pr/commit-and-pr/label-issue）。
- `.claude/settings.json` PostToolUse hook：`bunx prettier@3.5.3 --no-config --write .`——pinned 版本 + `--no-config`（不读 PR 可控的配置文件），与 security.md 中"hook 必须自包含"的告诫自洽。
- **`workflow-hardening.yml` CI gate**：`check_workflow_hardening.py` 在 PR/push 上 fail 任何"调用 Claude 但缺安全设置"的 workflow——把安全配置校验左移到 ci_gate 层，是本仓 §8 shift-left 阶梯的同类物。
- 14 个 CI workflow，其中 5 个专门测 MCP servers/settings/structured-output/custom-executables/base-action——按功能面拆分的集成测试矩阵。
- MCP 工具最小切片：`mcp__github_comment`（只更新单条评论）、`mcp__github_file_ops`（原子 commit/delete，路径校验）、`mcp__github_ci`（读状态/日志）——不是一把梭的全量 GitHub MCP。

### 2.5 诚实边界声明（与本仓气质同构）

- `allowed_bots` 不校验权限的坑**文档自曝**并给缓解清单（explicit list > `'*'`、最小 permissions）。
- deny 表自认"不是沙箱"；auto mode 自认"是评审不是边界"；隐藏注入手法自认"新绕过技术可能出现，建议人工 review 外部内容"。
- 三个升级注意事项段落（fork 默认值翻转的历史行为差异）逐条写清"谁会受影响、怎么自查"。

## 3. 与本仓对照（BIA 三分）

对照面：autonomous_ops 调度链、推送双闸门、凭证边界、skill_workflows、shift-left 阶梯、mcp_readonly_server（§19）、KB-AUDIT09（已承认注入缺口）。

### fully_covered（不重复造卡，4 项）

| CCA 机制 | 本仓已有 |
|---|---|
| 凭证仅内存/不打印/用后即弃（token 文件 deny + revoke + redactSecrets） | §1 红线"凭证仅内存不出域" |
| auto mode"评审不是边界"的诚实定位 | §7.2 护栏自认（advisor-only 不进判定链） |
| 自曝机制局限（deny 表非沙箱等） | 负面断言覆盖律（§1.6）+ 诚实边界（§10.4） |
| workflow-hardening CI gate 思路 | §8 shift-left `ci_gate` 层 |

### partial（可补增量，4 项）

| # | CCA 机制 | 本仓现状 | 增量 |
|---|---|---|---|
| P1 | 确定性注入净化管道（七层 strip + 渲染 HTML 真相源） | KB-AUDIT09 已承认"retrieved text 是 data 非 instructions"但无机制落法；域外取料（allowlist GET）原文直进 LLM 上下文 | 净化管道 + "内容是上下文"标记是缺口本身的确定性补法 |
| P2 | 会话状态快照-差异-恢复 | "hosts 即改即恢复、临时脚本用后即删"靠纪律记忆 | 快照 diff 恢复不依赖"记得恢复"，含 symlink/opaque 处理 |
| P3 | deny>allow 优先级 + 不可信源命令拒绝表 + 未覆盖 warning | allowlist 是纯白名单，无 deny 表分层，无覆盖缺口统计 | 白名单之外补 deny 分层与覆盖警告 |
| P4 | 配置回源（PR 可控配置路径从受信分支恢复） | 本仓无"外部仓库文件进执行上下文前回源受信版本"机制（本仓取料只读不执行，风险低但机制可借鉴到未来执行面） | 为未来"执行外部代码/配置"场景预留 fail-closed 模板 |

### structural_gap（本仓结构性没有，3 项）

| # | CCA 机制 | 说明 |
|---|---|---|
| G1 | 信任分级请求提取：只从通过权限校验的身份文本提取可执行请求，其余降级为 context | 本仓 KB 有"外部文本是数据"的认识，无"身份校验决定文本可执行性"的第一道机制 |
| G2 | Can/Can't 能力自声明段 + 结构化拒绝脚本（内置 prompt） | 本仓 prompt/纪律层无系统化的"能力边界预先声明给模型"；KB 治理规则是事后审计面 |
| G3 | MCP 工具最小切片（专用单职责 server：单评论更新/原子提交/只读 CI） | §19 mcp_readonly_server 是只读暴露，但"按用例切专用小 server 而非全量工具面"的粒度哲学未吸收 |

## 4. KB 写回（advisor-only，白名单 §4S901）

5 卡（2 structural_gap 提炼 G1/G3 合并、3 partial 提炼 P1/P2/P3），均 `external_finding` + `external_discipline`，恰 11 必填键，先对 KB 655 条去重（`memory_distiller.py query` 实测：注入/白名单/快照/不可信四词无同机制条目，KB-AUDIT09 为 P1 的认识前身、增量如实标注）。G2/P4 暂不写回：G2 属本仓 prompt 层无载体（无对外触发的 LLM 入口）、P4 依赖不存在的执行面，写了即 dormant，按 §13"消费=存在方式"纪律宁缺毋滥。

## 5. 判定边界声明

三值 GAP_INCONCLUSIVE / l3=false / absolute=false 零接触；六字段恒定；冻结面零接触；本报告与 KB 写回均为 advisor-only，不进判定链。
