# OpenAI Plugins 生态深度研究与借鉴：OPG-1 候选探针（§4S800）

> 一手源：`github.com/openai/plugins`（main, commit `e9ae26d8…`）与 `developers.openai.com/plugins` 11 页官方文档逐字摘录。分析前锁 `prereg.json`（SHA8 `f0a4b550`）；**63/63 逐字节锚点**（文档 41 + 仓库 raw 22）落 `anchors.json`（SHA8 `47ed9bc6`）。证据边界：`external_research_plugin_ecosystem_deep_study_and_candidate_probe_not_capability_evidence`。

## 1. 取证通道与覆盖声明（负面断言覆盖律）

- 官方文档 `developers.openai.com/plugins` 原始 HTML 与 `.md` / `llms.txt` 变体均返回 `HTTP 403 Forbidden`（WAF，`docs_home.html` 59 B，SHA `3c3b793c…`）。因此本审计**不声称持有官方文档原始 HTML 字节**；改用官方页面逐字文本通道，转录 11 页到 `docs_excerpts/*.md` 并逐文件 SHA 留痕。该通道覆盖正文与字段/错误码语义，**不覆盖**原始 HTML 字节、前端脚本与站点导航，故不对后者作负面断言。详见 `COVERAGE_NOTE.md`。
- 官方仓库 `repo_home.html` 嵌入式 `react-app.embeddedData` 给出 `currentOid=e9ae26d8afef9899c8e7cf6b3d50b1755d337cf3`；REST API 因 `403 API rate limit` 未用，文件树改由 GitHub 页面嵌入式 `codeViewTreeRoute` 解析；`git clone` 因 `GnuTLS recv error (-110)` 失败，所需一手文件全部由 `raw.githubusercontent.com/openai/plugins/main/...` 逐字节取得。
- 仓库顶层 5 项（`.agents/`、`.github/`、`plugins/`、`.gitignore`、`README.md`），`plugins/` 65 个插件目录；实测取证 `plugins/figma`、`plugins/codex-security`、`plugins/plugin-eval` 三个目录的清单、锁文件、钩子、schema 与文档。对其余 62 个插件目录内容不作「有/无」负面断言。
- 去重：全仓检索 `developers.openai.com/plugins`、`agent-plugins.org`、`plugin.lock.json`、`openai-curated`、`readOnlyHint/openWorldHint/destructiveHint`、`RFC 9207/9728`、`CIMD`、`chat-context boundaries`、`annotations_required` 均无主题级覆盖，仅 4 处历史研究顺带提及 Claude Code plugin 生态、1 处提及 `readOnlyHint` → `genuine_gap_structural_discipline`。

## 2. 一手发现（可与本仓对照的结构纪律）

| 层次 | 一手依据 | 核心结构 |
|---|---|---|
| 供应链锁定 | `plugins/figma/plugin.lock.json`（`64df9bd5…`） | `lockVersion` + `pluginId`/`pluginVersion` + 7 个 vendored skills 逐项 `vendoredPath`、上游 `repo/path/ref`（**40 位精确 commit SHA**）、`integrity: sha256-…`；上游锁定与逐项完整性分离 |
| 工具面审阅 | `plugin-guidelines` §6.2、`plan/tools`、`submission-errors` | 禁止 generic executor + discovery 绕过逐项审校；八字段契约（含授权/副作用/失败行为）；`readOnlyHint`/`destructiveHint`/`openWorldHint` 准确且附 justification；注解**不替代**服务端鉴权、输入校验与确认 |
| 数据边界 | `guides/security-privacy` | 输入最小化、禁全量对话历史与前序轮次数组、禁响应内部 ID/遥测、chat-context boundaries（不得重建或推断完整聊天日志）、禁 PCI/PHI/政府标识/凭证、位置走受控侧信道、日志脱敏 |
| 认证 issuer | `build/auth` | RFC 9207：`iss` 在每个成功与错误响应返回；与元数据 `issuer` **精确字符串比对，不归一化尾斜杠/路径/端口/大小写**；声明后 miss/mismatch 必拒；PKCE `S256` 必含；逐调用校验 scope 并对未认证返回 401 challenge |
| 封存证据 | `plugins/codex-security/schemas/scan-manifest.schema.json`（`4bac4a5b…`） | `documentType`/`schemaVersion` 常量、`status` 受限枚举、`sealedAt`、`snapshotDigest` 精确格式、`allOf/if/then` 条件必填、`findings.json` 唯一包含、`scope.includePaths/excludePaths/limitations` |
| 声明≠执行 | `plugins/figma/hooks.json` + `post_write_figma_parity_check.sh`（`71319332…`） | `PostToolUse` matcher `Write|Edit` 触发的脚本自述“Draft hook example for future plugin hook runtimes”，实际只 `echo` 提示，无真实 parity 校验 → **声明式钩子不得视为门禁** |
| 分发策略陷阱 | `build/plugins`、`codex-security/.mcp.json`、`marketplace.json` | `enabled=false` 仍可能在刷新时安装/刷新文件；项目配置仅可信项目加载且覆盖用户/云/系统；npm 包下载不运行 lifecycle scripts；`.mcp.json` 的 `env_vars` 虽是显式白名单却包含 `OPENAI_API_KEY`/`AWS_SECRET_ACCESS_KEY` → **白名单≠最小权限** |
| 评估范式 | `plugins/plugin-eval/README.md`（`a2edf444…`） | `analyze`/`explain-budget`/`measurement-plan` 为确定性本地工作流，`benchmark` 为隔离 temp workspace 实测；一次一字段迭代、负向 prompt 精度优先、前后结果对比 |

## 3. 逐条比对：已覆盖 vs 真缺项

**本仓已覆盖且更严**：prereg 编译前锁、一手 SHA 落盘、append-only 账本、反例回归、确定性优先、冻结五件套字节锁、三值六字段守恒、终裁权在用户。`plugin-eval` 的静态/实测分离与本仓只读探针/对照实验同构。

**六项真缺项（`prereg.json` H2–H6）**：① 外部 vendored 组件精确 commit ref + 逐项 integrity 锁定；② 工具面审阅契约与三注解 justification；③ 输入/响应 chat-context 数据边界；④ RFC 9207 issuer 精确比对与 mix-up 拒收；⑤ 封存证据清单的条件必填与「声明≠执行」；⑥ 分发策略的禁用仍刷新与可信项目优先级显式化。

## 4. 借鉴落地：OPG-1 候选探针

`svagent/openai_plugins_governance_gate.py`：`check_openai_plugins_governance(record)`，顶层八键严格受控（`claim` + 七维），R0–R7 短路首红、不事后加权，**48 个维度失败码 + 7 个受控键失败码** + `OPG.INVALID_INPUT` 输入伪装拦截；真 bool、六字段恒定、flag `OPG.PLUGIN_GOVERNANCE_STRUCTURE_ONLY` 不自封 GREEN/L3/L5；不注册 `_LAZY`、无 `live_regression`、无网络/IO/spawn 字面。

| 维度 | 判据核心 |
|---|---|
| R1 `VENDORED_LOCK` | 精确 commit ref + 逐项 SHA-256 integrity + 覆盖优先级 + `./` 相对路径不越界 |
| R2 `TOOL_SURFACE` | 逐项独立暴露、禁 generic executor、八字段契约、三注解+justification、注解不替代鉴权 |
| R3 `DATA_BOUNDARY` | 输入最小化、禁全量历史/前序轮次、禁日志重建、响应无遥测/凭证、受限数据排除、确认不可逆 |
| R4 `AUTH_ISSUER` | issuer 精确比对不归一化、成功/错误均返回 iss、advertise→mismatch 必拒、S256、逐调用 scope |
| R5 `EVIDENCE_SEAL` | 封存清单常量/条件必填/唯一产物、**声明钩子须真实执行**、静态与实测分离、5 正 3 负用例、一字段迭代、破坏契约即回滚 |
| R6 `DISTRIBUTION_POLICY` | 路径唯一且不越界、安装/认证策略、可信项目优先级、禁用仍刷新须披露、不执行生命周期脚本、缓存副本≠源 |
| R7 `EVIDENCE_SCOPE` | 外部数值零吸收、白名单≠最小权限、清单/钩子≠安全证明、不背书平台审核与能力等级 |

自测 **43/43 ALL_PASS**；守卫 `tests/test_openai_plugins_governance_gate_20261225.py` **4/4 PASS**（含 63/63 锚点、prereg/一手源 SHA、`plugin.lock.json` 的 40 位 ref 与 64 位 integrity 独立复核、市场清单 65 条策略字段复核、AST 无网络/IO/spawn、与 VH-6/VH-7/KDA 正交）。

## 5. 不吸收与边界

- 不吸收任何外部数值作为门禁阈值：`120`/`349200`/`65`/`62`/`100 MB`/`5000`/`512 MiB`/`30`/`80`/`1024`/`4000`/`64`/`20`/`512`/`5 MiB`/`48`/`4096`/`2:1`/`401` 等；锚点中数值仅用于验证原文逐字存在。
- 不吸收 MCP/Codex/SKILL.md/OAuth/ZIP 特定技术栈与平台审核结论；不实现真实 OAuth、不扫描真实 MCP 端点、不提交插件；不照搬 `codex-security` 的宽泛凭证 `env_vars` 白名单。
- 不因清单/钩子/市场存在而背书真实系统安全；不编译门禁、不进 verdict、不 consumed、不自封 L3/L5、内核不联网；按『先攒批再推』本轮不推送，终裁权在用户。
