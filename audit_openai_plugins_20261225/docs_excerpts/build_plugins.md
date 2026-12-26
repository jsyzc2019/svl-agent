# Package your plugin

For a portable Agent Plugins package, add `plugin.json` at the plugin root and declare the Agent Plugins schema. Depending on the plugin’s architecture, its folder can also include:

- A `skills/` directory containing the workflows you built.
- An `mcp.json` file for MCP servers distributed with the plugin.
- Optional assets.
- [Lifecycle hooks](https://developers.openai.com/plugins/build/plugins#bundled-mcp-servers-and-lifecycle-hooks) (manually installed Codex desktop plugins only).

Put OpenAI-specific presentation, registered MCP server mappings, and hook settings under `extensions.com.openai` in root `plugin.json`. Existing `.codex-plugin/plugin.json` files remain supported as a compatibility fallback.

### Enable or disable a plugin for a repo

The repo marketplace at `.agents/plugins/marketplace.json` makes plugins discoverable. Use the repo’s `.codex/config.toml` to control whether a local-marketplace plugin is enabled for that project:

```
[plugins."my-plugin@local-repo"]
enabled = true
```

The quoted key uses `plugin-name@marketplace-name`: `my-plugin` is the plugin entry’s name, and `local-repo` is the marketplace’s top-level `name`. Set `enabled = false` to disable the plugin for the project without uninstalling it. During marketplace refresh, Codex can install or refresh files for configured plugins, even when `enabled = false`. Connected services still require authentication.

Codex loads project `.codex/config.toml` only for trusted projects. Project settings override user, cloud-managed, and system defaults, subject to enforced requirements. See [Configuration precedence](https://developers.openai.com/codex/config-file/config-basic#configuration-precedence).

### Marketplace metadata

- Use top-level `name` to identify the marketplace.
- Use `interface.displayName` for the marketplace title shown in the ChatGPT desktop app.
- Add one object per plugin under `plugins` to build a curated list that ChatGPT shows under that marketplace title.
- Point each plugin entry’s `source.path` at the plugin directory you want the local host to load. For repo installs, that often lives under `./plugins/`. For personal installs, a common pattern is `./.codex/plugins/<plugin-name>`.
- Keep `source.path` relative to the marketplace root, start it with `./`, and keep it inside that root.
- For local entries, `source` can also be a plain string path such as `"./plugins/my-plugin"`.
- Always include `policy.installation`, `policy.authentication`, and `category` on each plugin entry.
- Use `policy.installation` values such as `AVAILABLE`, `INSTALLED_BY_DEFAULT`, or `NOT_AVAILABLE`.
- Use `policy.authentication` to decide whether auth happens on install or first use.

Git-backed entries may use `ref` or `sha` selectors. If Codex can’t resolve a marketplace entry’s source, it skips that plugin entry instead of failing the whole marketplace.

`package` is required and can include a registry scope. `version` is optional and accepts package versions, distribution tags, and version ranges, but not path or URL selectors. `registry` is optional and must be an HTTPS URL without embedded credentials, a query, or a fragment. Codex downloads the package without running lifecycle scripts. The `npm` CLI must be installed, and registry authentication comes from its configuration.

### How local marketplaces work

The ChatGPT desktop app can read marketplace files from:

- a repo marketplace at `$REPO_ROOT/.agents/plugins/marketplace.json`
- a legacy-compatible marketplace at `$REPO_ROOT/.claude-plugin/marketplace.json`
- a personal marketplace at `~/.agents/plugins/marketplace.json`

You can install any plugin exposed through a marketplace. ChatGPT installs plugins into `~/.codex/plugins/cache/$MARKETPLACE_NAME/$PLUGIN_NAME/$VERSION/`. For local plugins, `$VERSION` is `local`, and ChatGPT loads the installed copy from that cache path rather than directly from the marketplace entry.

## Package and distribute plugins

### Plugin structure

A portable plugin has a `plugin.json` manifest at its root. It can also include a `skills/` directory, an `mcp.json` file for bundled MCP servers, and assets. Put OpenAI-specific settings in the root manifest’s `extensions.com.openai` object. A separate `.codex-plugin/plugin.json` is optional and serves as a compatibility fallback when that object is absent.

Keep `plugin.json`, `mcp.json`, `skills/`, and `assets/` at the plugin root. When you add a Codex overlay, keep only its `plugin.json` inside `.codex-plugin/`; referenced hooks, `.app.json`, and other resources stay at the plugin root.

### Add OpenAI-specific metadata

When `extensions.com.openai` is an object, it replaces the entire `.codex-plugin/plugin.json` overlay as the source of OpenAI-specific settings; the two aren’t merged. If the inline object is absent, the compatibility overlay supplies those settings. Root identity and portable components remain canonical in either case.

### Path rules

- Keep portable `plugin.json`, `mcp.json`, and `skills/` at the plugin root.
- Keep paths in `extensions.com.openai` or a compatibility manifest relative to the plugin root and start them with `./`.
