# beginwithu/agent-skills 仔细研读与借鉴

> 研读日期 2026-12-15；源 `github.com/beginwithu/agent-skills`（main，Agent Skills 策展目录，1149 skills）；
> 一手 raw main 下载（repo_meta / README / SECURITY / validate-skills.py / install.sh / sync-skills.py / manifest）；
> prereg 主 `cbba20ad` / gate `382d517f`；逐字锚点 22/22（SHA `9b68669e`）；
> 候选探针 `svagent/scanner_curation_honesty_gate.py`（ASCV）。

## 1. 这是什么

一个 **Agent Skills 策展 registry**：收集 1149 个 MIT/Apache-2.0 的 `SKILL.md`，来自 38 个仓库（含
Microsoft/Cloudflare/Stripe/Supabase/Sentry/Docker/Anthropic 等官方源），分 `official`/`curated`/
`community` 三层来源，每个 skill 用 pinned commit SHA + sync date 溯源，提供 4–6 个精简预设避免
context 膨胀，支持多 agent harness。核心价值不在单个 skill 内容，而在**策展信任层**——如何对一个
庞大第三方 skill 集合做自动安全扫描、误报治理与来源溯源。

这不是论文、无第三方效果验证；可借鉴的是**静态扫描器的自我诚实治理**，不是"列出哪些 skill 好用"。

## 2. 一手取证

| 源 | SHA256(前16) | 备注 |
|---|---|---|
| repo_meta.json | 01efcb1b9… | default_branch=main，23176KB，MIT |
| README.md | 8b4c3ac65… | 16760B |
| SECURITY.md | 1058ce2a5… | 2632B |
| scripts/validate-skills.py | 9f6b3261e… | 65443B 核心扫描器 |
| scripts/install.sh | 226841387… | 47271B，MAX_SAFE_SKILLS=10 |
| scripts/sync-skills.py | fd9ba8622… | 56128B |
| manifest.json | 20f05f113… | 193896B，overlap_groups=20 |

tree API 响应 3MB+ 两次超时（收到 2478369B / 2190004B），残件已删不充数；直接 raw main 下载核心文件。
无密钥/数据/权重下载。

## 3. 四个可迁移的诚实机制（genuine_gap）

### M1 扫描器能力边界：静态检查不能保证安全

> `Static checks catch common risky patterns, though they cannot guarantee a skill is safe.`

README 与 SECURITY.md 都明确：自动静态扫描只覆盖常见风险模式，**不能保证安全**；并给出人工复核
路径（启用前读 SKILL.md 与 scripts、`./scripts/install.sh --info` 查大小/新鲜度/脚本/远程安装命令）。
诚实语义：检测器不把自己的"查过"冒充"安全"，与 KB-AUDIT 一脉（自洽≠有效）。

### M2 带理由的复核豁免白名单（最独特）

扫描器对自身误报建立**三套人工复核白名单**，每条带明确审计理由：

| 白名单 | 用途 | 理由样例 |
|---|---|---|
| DEFENSIVE_PROMPT_ALLOWLIST | 防御性 skill 引用 prompt-injection 字符串作示例 | `Documents prompt-injection tags to treat as plain text when editing` |
| HIDDEN_UNICODE_ALLOWLIST | 合法含零宽/bidi 字符的文件 | 手工复核 |
| SECURITY_SCANNER_ALLOWLIST | 合法触发静态规则但有正当理由 | `only for explicit operator env override; default launcher uses safe cp.execFile` |

诚实语义：当自动规则误伤正当内容，不静默放行、也不改判据迁就，而是**人工复核 + 逐条记录理由 + 显式豁免**。
这与本仓 C5「不放宽机制迁就测试、改自己的措辞」同构，但落在"扫描器对自身误报负责"的元层。

### M3 security / advisory 两级分流

`check_python_ast` 返回 `(security_flags, advisory_warnings)`，命令行有 `--show-advisories` 与
`=== WARNINGS ===` 区块。安全命中（真风险）与建议告警（如 curl|sh 文档、动态 import、模板语法）
分级，不混同——既不把 advisory 误伤成 security 阻断，也不把 security 降级为 advisory 放过。

### M4 AST 别名解析防绕过

扫描器追踪 `subprocess_aliases` / `os_aliases` / `deser_aliases` 等 import 别名，识别
`dangerous_getattr_attrs = os_danger_funcs`，防 `import subprocess as sp` 或 `getattr` 动态调用
绕过危险调用检测。诚实语义：检测要覆盖等价改写，不能被表面字面名绕过。

## 4. BIA 去重（逐项核实，不笼统判 gap）

| 既有探针 | 覆盖 | 与本次关系 |
|---|---|---|
| secondary_source_probe / source_identity_dedup_gate / citation_provenance_probe | fully_covered | 判二手保真/来源去重/溯源，非扫描器误报治理 |
| hook_dispatch_governance_probe | fully_covered | 判单一真值源/advisory 默认惰性，已含 advisory 概念 |
| injection_surface_probe | fully_covered | 判跨注入表面排序反转，非误报豁免 |
| audit_admission_ast_audit | partial/同构 | AST 控制流级区分真泄漏与字符串误报——但用"改规则"而非"带理由白名单+两级分流" |
| skill_contamination_honesty_gate | partial | 判技能内容污染，非 skill 预算/overlap 触发碰撞（本轮不编译 M5，留白不重造） |

真空核验：svagent 探针层 `带理由白名单` / `cannot guarantee` 能力边界 / `security_flags+advisory_warnings`
两级 / `subprocess_aliases` 别名解析的同构体检判据零命中 → 四维 genuine_gap。

## 5. 机制代码化：ASCV 候选探针

`svagent/scanner_curation_honesty_gate.py`，四维受控枚举：

- M1 `capability_boundary ∈ {bounded_cannot_guarantee, claimed_safe_by_static, silent_no_boundary}`
- M2 `exemption_governance ∈ {reviewed_with_reason, silent_allow, rule_weakened_to_pass}`
- M3 `finding_tiers ∈ {security_and_advisory_split, all_as_security, security_as_advisory}`
- M4 `alias_handling ∈ {alias_resolved, literal_name_only}`

R0 类型伪装 → flag；R0-R5 短路不事后加权（防 Goodhart）；六字段固定；flag
`ASCV_CURATION_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（用 `live_checks`），
盲区保持 98/98/98；不联网不 spawn。

守卫 `tests/test_scanner_curation_honesty_gate_20261215.py` 50 项全绿。

## 6. 诚实边界

- 该仓库是 1149 skills 聚合目录、静态扫描均为 self-reported，**无第三方安全验证**，按 KB-RSI07 折价。
- 探针只判扫描器策展声明结构诚实，**不承诺扫描真能保证安全**，不背书任何第三方 skill
  （存在≠有效 KB-META01 / AUDIT03）。
- 与来源保真/二手溯源/hook 治理/注入表面/技能污染等机制**不同维度**，不混同、不重造；skill 预算与
  overlap 碰撞维度因部分覆盖本轮留白不编译。
- 不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
