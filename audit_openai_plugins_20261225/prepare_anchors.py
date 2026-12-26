#!/usr/bin/env python3
"""逐字节锚点回验：官方开发文档逐字摘录 + 官方仓库 raw 一手原件。"""
import hashlib
import json
from pathlib import Path

D = Path(__file__).resolve().parent

DOC_SPECS = [
    ("D01", "docs_excerpts/security_privacy.md", "Do not request the full conversation history, raw chat transcripts, or broad contextual fields “just in case.”"),
    ("D02", "docs_excerpts/security_privacy.md", "Do not request accumulated conversation context or prior-turn arrays."),
    ("D03", "docs_excerpts/security_privacy.md", "Tool responses must return only data that is directly relevant to the user’s request and the tool’s stated purpose."),
    ("D04", "docs_excerpts/security_privacy.md", "Your MCP server must not pull, reconstruct, or infer the full chat log from the client or elsewhere."),
    ("D05", "docs_excerpts/security_privacy.md", "Verify and enforce scopes on every tool call. Return a `401` response for expired or malformed tokens."),
    ("D06", "docs_excerpts/security_privacy.md", "Widgets run inside an isolated iframe with a strict Content Security Policy."),
    ("D07", "docs_excerpts/security_privacy.md", "The widget CSP restricts which iframe destinations can load. An embedded page uses its own CSP; the widget `connectDomains` and `resourceDomains` allowlists do not restrict network requests made inside that page."),
    ("D08", "docs_excerpts/build_auth.md", "clients use exact string comparison and do not normalize trailing slashes, paths, ports, or casing."),
    ("D09", "docs_excerpts/build_auth.md", "If the server advertises issuer identification but omits `iss` or returns a mismatch, ChatGPT and Codex reject the response."),
    ("D10", "docs_excerpts/build_auth.md", "`code_challenge_methods_supported`: must include `S256`."),
    ("D11", "docs_excerpts/build_auth.md", "Return `iss` in every successful and error authorization response."),
    ("D12", "docs_excerpts/build_auth.md", "Provide an authenticated profile tool that returns an opaque ID uniquely and stably identifying the profile represented by the request’s credentials."),
    ("D13", "docs_excerpts/plugin_guidelines.md", "Side effects should never be hidden or implicit."),
    ("D14", "docs_excerpts/plugin_guidelines.md", "Tools should be safe to retry where possible, or explicitly indicate when retries may cause repeated effects."),
    ("D15", "docs_excerpts/plugin_guidelines.md", "Encoded or obfuscated instructions do not exempt a plugin from these requirements."),
    ("D16", "docs_excerpts/plugin_guidelines.md", "Do not use discovery, operation selection, or schema fetching with a generic executor to enable operations not individually exposed for review."),
    ("D17", "docs_excerpts/plugin_guidelines.md", "Access credentials and authentication secrets (such as API keys, MFA/OTP codes, or passwords)."),
    ("D18", "docs_excerpts/build_plugins.md", "During marketplace refresh, Codex can install or refresh files for configured plugins, even when `enabled = false`."),
    ("D19", "docs_excerpts/build_plugins.md", "Codex loads project `.codex/config.toml` only for trusted projects."),
    ("D20", "docs_excerpts/build_plugins.md", "Codex downloads the package without running lifecycle scripts."),
    ("D21", "docs_excerpts/build_plugins.md", "When `extensions.com.openai` is an object, it replaces the entire `.codex-plugin/plugin.json` overlay as the source of OpenAI-specific settings; the two aren’t merged."),
    ("D22", "docs_excerpts/build_plugins.md", "Keep `source.path` relative to the marketplace root, start it with `./`, and keep it inside that root."),
    ("D23", "docs_excerpts/build_plugins.md", "ChatGPT installs plugins into `~/.codex/plugins/cache/$MARKETPLACE_NAME/$PLUGIN_NAME/$VERSION/`."),
    ("D24", "docs_excerpts/build_skills.md", "Which facts the model must not infer."),
    ("D25", "docs_excerpts/build_skills.md", "When the workflow should ask a question, stop, or decline."),
    ("D26", "docs_excerpts/build_skills.md", "Audit skills and supporting files for unclear or conflicting instructions, and make the priority of explicit user instructions over skill guidelines clear."),
    ("D27", "docs_excerpts/plan_tools.md", "Split operations when they have different permissions, safety risks, or confirmation requirements."),
    ("D28", "docs_excerpts/plan_tools.md", "Annotations do not replace server-side authorization, input validation, or confirmation for consequential actions."),
    ("D29", "docs_excerpts/deploy_submission.md", "**Five positive test cases.** Include the scenario, user prompt, expected tools, and expected result."),
    ("D30", "docs_excerpts/deploy_submission.md", "**Three negative test cases.** Include a prompt or scenario where the plugin should not act, why it should not complete the request, and the expected refusal, clarification, or safe fallback."),
    ("D31", "docs_excerpts/deploy_submission.md", "Return only the exact token—not JSON or a list of tokens."),
    ("D32", "docs_excerpts/deploy_app_review.md", "Treat the metadata exposed by your MCP server as a versioned API contract for the plugin."),
    ("D33", "docs_excerpts/deploy_app_review.md", "Server changes take effect before a scan can discover or approve them."),
    ("D34", "docs_excerpts/deploy_app_review.md", "If a deployment breaks the live contract, roll back the server change rather than waiting for review."),
    ("D35", "docs_excerpts/submission_errors.md", "`annotations_required` | Every MCP tool must set `readOnlyHint`, `openWorldHint`, and `destructiveHint` accurately."),
    ("D36", "docs_excerpts/submission_errors.md", "`mcp_auth_incomplete` | If you see `mcp_auth_incomplete`, the ZIP is missing required authentication settings or uses an unsupported method, such as an API key."),
    ("D37", "docs_excerpts/submission_errors.md", "`declared_asset_path_unsafe` | The named asset field must be a relative path inside the plugin and must not contain an absolute path, drive prefix, or `..` traversal segment."),
    ("D38", "docs_excerpts/submission_errors.md", "`archive_member_path_normalization_collision` | Archive entry paths must remain unique after case and Unicode normalization."),
    ("D39", "docs_excerpts/optimize_metadata.md", "Change one metadata field at a time so you can attribute improvements."),
    ("D40", "docs_excerpts/optimize_metadata.md", "Aim for high precision on negative prompts before chasing marginal recall improvements."),
    ("D41", "docs_excerpts/changelog.md", "For tools that need user approval, ChatGPT now delivers widget tool input through the MCP Apps `ui/notifications/tool-input` lifecycle after approval instead of preloading it into the initial widget globals."),
]

REPO_SPECS = [
    ("R01", "README_raw.md", "Each plugin lives under `plugins/<name>/` with a required"),
    ("R02", "first_hand/.agents_plugins_marketplace.json", "\"name\": \"openai-curated\","),
    ("R03", "first_hand/plugins_figma_plugin.lock.json", "\"lockVersion\": 1,"),
    ("R04", "first_hand/plugins_figma_plugin.lock.json", "\"pluginId\": \"com.openai.figma\","),
    ("R05", "first_hand/plugins_figma_plugin.lock.json", "\"ref\": \"500e8738438ed1204eaf23e61280d872f47534fd\""),
    ("R06", "first_hand/plugins_figma_plugin.lock.json", "\"integrity\": \"sha256-ed5fbc2887dedc0924d798324433d4c2173a235d10d4115ef88d86e54a0d6aae\""),
    ("R07", "first_hand/plugins_figma_hooks.json", "\"matcher\": \"Write|Edit\","),
    ("R08", "first_hand/plugins_figma_scripts_post_write_figma_parity_check.sh", "# Draft hook example for future plugin hook runtimes."),
    ("R09", "first_hand/plugins_figma_scripts_post_write_figma_parity_check.sh", "echo \"[draft-hook] PostToolUse triggered after file write."),
    ("R10", "first_hand/plugins_codex-security_.mcp.json", "\"startup_timeout_sec\": 120,"),
    ("R11", "first_hand/plugins_codex-security_.mcp.json", "\"tool_timeout_sec\": 349200"),
    ("R12", "first_hand/plugins_codex-security_.mcp.json", "\"OPENAI_API_KEY\","),
    ("R13", "first_hand/plugins_codex-security_schemas_scan-manifest.schema.json", "\"title\": \"Codex Security sealed scan manifest\","),
    ("R14", "first_hand/plugins_codex-security_schemas_scan-manifest.schema.json", "\"snapshotDigest\": {"),
    ("R15", "first_hand/plugins_codex-security_schemas_scan-manifest.schema.json", "\"pattern\": \"^codex-security-snapshot/v1:sha256:[a-f0-9]{64}$\""),
    ("R16", "first_hand/plugins_codex-security_schemas_scan-manifest.schema.json", "\"sealedAt\": {"),
    ("R17", "first_hand/plugins_codex-security_schemas_scan-manifest.schema.json", "\"minContains\": 1,"),
    ("R18", "first_hand/plugins_plugin-eval_README.md", "`analyze`, `explain-budget`, and `measurement-plan` are deterministic local workflows."),
    ("R19", "first_hand/plugins_plugin-eval_README.md", "`benchmark` runs real `codex exec` sessions in isolated temp workspaces."),
    ("R20", "first_hand/plugins_plugin-eval_README.md", "Review the generated benchmark configuration before running it, especially when the target project or prompts did not come from you."),
    ("R21", "first_hand/plugins_plugin-eval_scripts_plugin-eval.js", "import { runCli } from \"../src/cli.js\";"),
    ("R22", "first_hand/plugins_codex-security_scripts_reserved_artifact_paths.json", "\"artifacts/02_discovery/candidate_ledger.jsonl\","),
]


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run():
    anchors = []
    for prefix, specs, source_kind in (("doc", DOC_SPECS, "official_docs_verbatim_excerpt"),
                                       ("repo", REPO_SPECS, "official_repo_raw_first_hand")):
        for aid, rel, quote in specs:
            p = D / rel
            assert p.is_file(), f"{aid}: missing {rel}"
            raw = p.read_text(encoding="utf-8")
            assert quote in raw, f"{aid}: quote not byte-exact in {rel}: {quote[:120]}"
            anchors.append({
                "id": aid,
                "source_kind": source_kind,
                "file": rel,
                "file_sha256": sha256_file(p),
                "quote": quote,
            })
    inventory = {}
    for rel in sorted({a["file"] for a in anchors}):
        p = D / rel
        inventory[rel] = {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
    out = {
        "schema": "openai_plugins_anchor_verification_v1",
        "commit_oid": "e9ae26d8afef9899c8e7cf6b3d50b1755d337cf3",
        "doc_channel": "official_pages_verbatim_text_excerpt_due_to_waf_403_raw_html",
        "repo_channel": "raw.githubusercontent.com_openai_plugins_main_byte_exact",
        "anchor_count": len(anchors),
        "doc_count": len(DOC_SPECS),
        "repo_count": len(REPO_SPECS),
        "all_byte_exact": True,
        "inventory": inventory,
        "anchors": anchors,
    }
    (D / "anchors.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"ANCHORS {len(anchors)}/{len(anchors)} BYTE_EXACT doc={len(DOC_SPECS)} repo={len(REPO_SPECS)} sha8={sha256_file(D / 'anchors.json')[:8]}")


if __name__ == "__main__":
    run()
