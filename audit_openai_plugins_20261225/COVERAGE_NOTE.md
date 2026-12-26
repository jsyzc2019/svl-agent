# 一手取证覆盖说明（负面断言覆盖律）

## 官方开发文档 `developers.openai.com/plugins`

- 探测命令（2026-12-25 GMT+8）：
  - `curl -sSL https://developers.openai.com/plugins` → `HTTP 403`，正文 `Forbidden` + `sin1::...`（WAF）；`docs_home.html` SHA256 `3c3b793c3a98d32f91820abd058192851cc93a5612514bc1533d258f15935e5a`，仅 59 B。
  - 带浏览器 UA 与 `.md` / `llms.txt` 变体同样 `403`（`Forbidden`）。
- 因此：**本仓不声称持有官方文档原始 HTML/字节**；「原始 HTML 403」已由上述命令直接覆盖目标类（HTTP 响应体），不是「未查到」。
- 覆盖替代通道：官方页面的逐字文本提取（`WebFetch` 文本通道），对 11 个页面逐字转录到 `docs_excerpts/*.md`，每个文件落盘后计算 SHA256 留痕；锚点逐字节回验对象为这些逐字摘录文件。该通道覆盖正文文本与字段/错误码语义，**不覆盖**原始 HTML 字节、前端脚本与站点导航结构，故本审计不就后者作任何负面断言。
- 摘录与官方 URL 映射：
  - `security_privacy.md` ← https://developers.openai.com/plugins/guides/security-privacy
  - `build_auth.md` ← https://developers.openai.com/plugins/build/auth
  - `plugin_guidelines.md` ← https://developers.openai.com/plugins/plugin-guidelines
  - `build_plugins.md` ← https://developers.openai.com/plugins/build/plugins
  - `deploy_app_review.md` ← https://developers.openai.com/plugins/deploy/app-review
  - `deploy_submission.md` ← https://developers.openai.com/plugins/deploy/submission
  - `build_skills.md` ← https://developers.openai.com/plugins/build/skills
  - `plan_tools.md` ← https://developers.openai.com/plugins/plan/tools
  - `submission_errors.md` ← https://developers.openai.com/plugins/deploy/submission-errors
  - `optimize_metadata.md` ← https://developers.openai.com/plugins/guides/optimize-metadata
  - `changelog.md` ← https://developers.openai.com/plugins/changelog
  - 首页与架构页另经文本通道全文核对：https://developers.openai.com/plugins 、https://developers.openai.com/plugins/concepts/plugins 、https://developers.openai.com/plugins/build/mcp-server 、https://developers.openai.com/plugins/concepts/skills

## 官方仓库 `github.com/openai/plugins`（分支 `main`）

- `repo_home.html` 嵌入式 `react-app.embeddedData` 给出 `currentOid=e9ae26d8afef9899c8e7cf6b3d50b1755d337cf3`（SHA256 `a8b8bca8…`）；`README.md` 与 `first_hand/` 下各文件由 `raw.githubusercontent.com/openai/plugins/main/...` 直接取得并计算 SHA256，属**逐字节一手原件**。
- GitHub REST API 返回 `403 API rate limit exceeded`（`repo_api.json` SHA256 `a5daf6a3…`），故文件树改由 GitHub 仓库页嵌入式 `codeViewTreeRoute` / `codeViewTreeRoute.tree` 解析，已明确覆盖目录清单目标类。
- `git clone --depth 1` 因 `GnuTLS recv error (-110)` 失败；该文件传输失败不等价于「仓库不可访问」，raw 与 GitHub 页面通道已覆盖所需一手文件。
- 仓库清单 `.agents/plugins/marketplace.json`（18951 B）包含 65 个条目；另对 `plugins/figma`、`plugins/codex-security`、`plugins/plugin-eval` 三个目录逐字节取证其清单、锁文件、钩子、schema、脚本与文档。本报告仅就上述已取证文件的实测内容作陈述，不对仓库其余 62 个插件目录内容作「有/无」负面断言。
