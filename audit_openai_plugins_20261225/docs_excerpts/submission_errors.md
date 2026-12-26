# Submission error reference

## MCP and review errors

| Name | Requirement |
|---|---|
| `annotations_required` | Every MCP tool must set `readOnlyHint`, `openWorldHint`, and `destructiveHint` accurately. |
| `justification_required` | Every MCP tool annotation must include a justification for its read-only, open-world, or destructive behavior. |
| `scan_required` | MCP tools must have a successful, current scan of the production MCP server. |
| `domain_verification_required` | The exact verification token must be hosted at the generated `/.well-known/openai-apps-challenge` URL on the MCP host or an allowed parent host, and **Verify Domain** must pass. |
| `frame_domain_explanation_required` | Every external frame domain reported by the MCP tool scan must have an explanation of why the UI needs it and what content it provides. |

## ZIP structure and limit errors

| Name | Requirement |
|---|---|
| `archive_member_path_has_backslash` | Archive entry path must use `/`, not backslashes. |
| `archive_member_path_absolute` | Archive entry path must be relative to the archive root. |
| `archive_member_path_has_empty_segment` | Archive entry path must not contain empty segments. |
| `archive_member_path_has_parent_segment` | Archive entry path must not contain `..` segments. |
| `archive_member_path_too_deep` | Archive entry path must contain at most 20 segments, including the filename. |
| `archive_member_path_normalization_collision` | Archive entry paths must remain unique after case and Unicode normalization. |
| `archive_member_type_unsupported` | Archive entries must be regular files or directories. |
| `archive_member_path_duplicate` | Archive entry path must be unique. |
| `archive_member_path_type_conflict` | A file path cannot also be a directory or contain another archive entry. |
| `archive_member_unreadable` | Every archive entry must be readable, must not be encrypted, and must use supported compression. |

## Plugin root errors

| Name | Requirement |
|---|---|
| `plugin_root_ambiguous` | ZIP must contain exactly one plugin root, either at the archive root or in one top-level directory. |
| `plugin_root_has_siblings` | A ZIP with a top-level plugin directory must not contain sibling files. |

### Incomplete MCP authentication

| Name | Requirement |
|---|---|
| `mcp_auth_incomplete` | If you see `mcp_auth_incomplete`, the ZIP is missing required authentication settings or uses an unsupported method, such as an API key. Edit the remote server’s `extensions["com.openai"].auth` object in `mcp.json` (Agent Plugins) or `.mcp.json` (Codex). |

## Skill errors

| Name | Requirement |
|---|---|
| `skill_manifest_missing` | Skill must contain a `SKILL.md` file. |
| `skill_directory_hidden` | Skill directory names must not begin with `.`. |
| `skill_manifest_nested` | Each skill directory must be an immediate child of `skills/`. |
| `skill_manifest_not_regular_file` | `SKILL.md` must be a regular file. |
| `skill_frontmatter_missing` | `SKILL.md` must start with YAML front matter between `---` lines. |
| `skill_identity_duplicate` | Each skill `name` must be unique within the plugin. |

## Asset path errors

| Name | Requirement |
|---|---|
| `declared_asset_path_has_control_character` | The named asset field must not contain characters U+0000–U+001F or U+007F. |
| `branding_asset_path_missing_root_prefix` | The named asset field must start with `./`. |
| `declared_asset_path_unsafe` | The named asset field must be a relative path inside the plugin and must not contain an absolute path, drive prefix, or `..` traversal segment. |
| `declared_asset_path_outside_package` | The named asset field must reference a file inside the plugin. |
| `declared_asset_file_missing` | The named asset field references a file that does not exist. |
| `declared_asset_not_regular_file` | The named asset field must reference a file, not a directory or special file. |

## Package warnings

| Name | Requirement |
|---|---|
| `undeclared_app_manifest_ignored` | A root `.app.json` is imported only when the plugin-manifest `apps` field is set to `./.app.json`. |
| `undeclared_mcp_manifest_ignored` | A root `.mcp.json` is imported only when the plugin-manifest `mcpServers` field is set to `./.mcp.json`. |
| `skill_file_ignored` | Files directly under `skills/` aren’t imported as skills; each skill must be in a directory containing `SKILL.md`. |
| `skill_symlink_ignored` | Symbolic links directly under `skills/` aren’t imported as skills; each skill must be a real directory containing `SKILL.md`. |
