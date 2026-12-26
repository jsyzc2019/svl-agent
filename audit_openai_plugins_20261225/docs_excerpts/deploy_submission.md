# Upload and submit your plugin

## 2. Review checks and resolve issues

### Connect and scan your MCP server

#### Domain verification details

For domain verification, host the exact challenge token as plain text at the URL shown in the portal:

```
https://<challenge-base-host>/.well-known/openai-apps-challenge
```

Return only the exact token—not JSON or a list of tokens. The challenge base must be an HTTPS origin on the MCP hostname or an eligible parent domain; paths are ignored. If another plugin uses the same challenge URL, use an allowed parent origin or a distinct hostname rather than replacing its token. Contact support if neither is possible.

## 3. Submit for review

### Complete review information

Plugins with MCP connections need review information so the review team can test the integration. You can include positive and negative test cases, the video walkthrough URL, and release notes in `plugin.json` so they are imported with the ZIP. See the review and publication field reference and complete metadata examples. Plugin Creator, available in the plugin directory, can help prepare this information. Reviewer credentials are entered separately in **Review details**. Prepare:

- **Reviewer credentials, if sign-in is required.** Provide a dedicated test account, login URL, workspace or tenant details, and sign-in instructions. Use sample data, not a real user’s account. The account needs the permissions and data required by your test cases and should work immediately without MFA approval, email or SMS codes, magic links, or private-network access.
- **Five positive test cases.** Include the scenario, user prompt, expected tools, and expected result. Run each case using the test account before submitting.
- **Three negative test cases.** Include a prompt or scenario where the plugin should not act, why it should not complete the request, and the expected refusal, clarification, or safe fallback.
- **A video walkthrough.** Demonstrate the test cases and plugin functionality, and provide an accessible recording URL.
- **Release notes.** Summarize the package version being submitted and what changed.

## Automatically provide submission and review information

You can include listing, review, and publication details in your plugin manifest so they’re filled in when you upload your ZIP. The reference below covers supported fields, how uploads apply them, and examples for each package format.

Plugin ZIP packages containing app references (`apps` / `.app.json`) or lifecycle hooks cannot currently be submitted. Declare MCP server URLs in your MCP configuration and complete setup in the dashboard.

Remove lifecycle hooks before public directory submission. If your plugin depends on lifecycle hooks, distribute it so users can install it manually in Codex desktop.
