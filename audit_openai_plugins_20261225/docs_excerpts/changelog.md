# Plugin UI changelog

## November 2026

- 2026-11-30
  ### Prepare for generated widget origins
  #### Fixes & improvements
  - ChatGPT is moving remote MCP apps to widget origins derived from the exact configured MCP server URL. After migration, `_meta.ui.domain` and `_meta["openai/widgetDomain"]` will no longer select the sandbox subdomain. Keep these fields for Open in app and link handling.
  - Before **December 15**, add your generated origin to dependent API allowlists, embedded-page policies, and third-party settings. Read it from `data-mcp-app-origin-generated` on the widget’s host wrapper. Follow the [migration guide](https://developers.openai.com/plugins/guides/widget-origin-migration) to prepare for empty browser storage and verify your app after the new origin becomes active.

## August 2026

- 2026-08-21
  ### Stable OAuth callbacks and CIMD client IDs
  #### Fixes & improvements
  - ChatGPT apps can use the stable OAuth callback `https://chatgpt.com/connector_platform_oauth_redirect` when their protected resource and OAuth metadata identify the same authorization server and that server supports [RFC 9207 issuer identification](https://www.rfc-editor.org/rfc/rfc9207.html).
  - Apps using Client ID Metadata Documents (CIMD) can also use `https://chatgpt.com/oauth/client.json` as a stable client ID. Servers without issuer support retain their existing callback behavior. [Learn more](https://developers.openai.com/plugins/build/auth#protect-callbacks-with-issuer-identification).

## July 2026

- 2026-07-21
  ### Legacy tool visibility metadata deprecated
  #### Fixes & improvements
  - Deprecated `_meta["openai/visibility"]` because its `private` value hides a tool from the model without specifying app visibility, which can make the intended audience unclear. Use `_meta.ui.visibility` to choose whether a tool is available to the model, the app, or both.

## June 2026

- 2026-06-12
  ### App permission controls in ChatGPT
  #### Fixes & improvements
  - ChatGPT users can now choose when connected apps ask for permission: always, before making changes, or only before important changes. Personal accounts can set global and per-app preferences, while Business and Enterprise admins control workspace and per-app defaults.

## May 2026

- 2026-05-27
  ### MCP Apps tool lifecycle updates
  #### Fixes & improvements
  - `window.openai.toolResponseMetadata` now preserves the canonical MCP tool result envelope, including hidden `_meta`, when ChatGPT launches widgets.
  - For tools that need user approval, ChatGPT now delivers widget tool input through the MCP Apps `ui/notifications/tool-input` lifecycle after approval instead of preloading it into the initial widget globals.
