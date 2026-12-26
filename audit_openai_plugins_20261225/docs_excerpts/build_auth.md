# Authentication

## Custom auth with OAuth 2.1

### MCP authorization spec requirements

#### Protect callbacks with issuer identification

OpenAI hosts use RFC 9207 issuer identification to protect OAuth callbacks against authorization server mix-up attacks. To let ChatGPT and Codex use a stable redirect URI when creating an eligible OAuth client:

- Set `authorization_response_iss_parameter_supported: true` in your authorization server metadata.
- Use the same issuer identifier in the metadata `issuer` field and the protected resource metadata `authorization_servers` list.
- Return `iss` in every successful and error authorization response. Its value must exactly match the metadata `issuer`; clients use exact string comparison and do not normalize trailing slashes, paths, ports, or casing.

ChatGPT and Codex record the selected metadata `issuer` before redirecting the user and check the returned `iss` before exchanging the authorization code. If the server advertises issuer identification but omits `iss` or returns a mismatch, ChatGPT and Codex reject the response. These requirements follow the MCP authorization response validation rules.

#### Publish OAuth metadata from your authorization server

- Fields that must be correct:
  - `issuer`: the canonical authorization server identifier. Use this exact value in the protected resource metadata `authorization_servers` list.
  - `authorization_response_iss_parameter_supported`: set this to `true` only when your authorization server returns an `iss` parameter in every authorization response, including error responses.
  - `authorization_endpoint`, `token_endpoint`: the URLs ChatGPT needs to run the OAuth authorization-code + PKCE flow end to end.
  - `client_id_metadata_document_supported`: set to `true` when you want ChatGPT to use CIMD for client registration. ChatGPT prioritizes CIMD when it is available, but the plugin builder can choose DCR when both CIMD and DCR are available.
  - `token_endpoint_auth_methods_supported`: include the token endpoint authentication methods your authorization server accepts. This applies to CIMD, DCR, and predefined OAuth clients. For CIMD, ChatGPT supports `none` for public-client token exchange and `private_key_jwt` for signed client assertion token exchange. Other OAuth clients commonly use `none`, `client_secret_post`, or `client_secret_basic`.
  - `registration_endpoint`: include this when you support dynamic client registration (DCR), which lets ChatGPT create and reuse a dedicated `client_id` for the MCP server connection.
  - `code_challenge_methods_supported`: must include `S256`. MCP servers are unsupported when their authorization server metadata omits this field or does not advertise `S256`, as required by the MCP authorization specification.

#### Host protected resource metadata on your MCP server

- You need an HTTPS endpoint such as `GET https://your-mcp.example.com/.well-known/oauth-protected-resource` (or advertise the same URL in a `WWW-Authenticate` header on `401 Unauthorized` responses) so ChatGPT knows where to fetch your metadata.
- That endpoint returns a JSON document describing the resource server and its available authorization servers:

```
{
  "resource": "https://your-mcp.example.com",
  "authorization_servers": ["https://auth.yourcompany.com"],
  "scopes_supported": ["files:read", "files:write"],
  "resource_documentation": "https://yourcompany.com/docs/mcp"
}
```

- Key fields you must populate:
  - `resource`: the canonical HTTPS identifier for your MCP server. ChatGPT sends this exact value as the `resource` query parameter during OAuth.
  - `authorization_servers`: one or more issuer base URLs that point to your identity provider. ChatGPT will try each to find OAuth metadata.
  - `scopes_supported`: optional list that helps ChatGPT explain the permissions it is going to ask the user for.
  - Optional extras from RFC 9728 such as `resource_documentation`, `resource_policy_uri`, or `resource_tos_uri` make it easier for clients and admins to understand your setup.

When you block a request because it is unauthenticated, return a challenge like:

```
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer resource_metadata="https://your-mcp.example.com/.well-known/oauth-protected-resource",
                         scope="files:read"
```

That single header lets ChatGPT discover the metadata URL even if it has not seen it before.

### Support multiple accounts

#### Improve account identification

To help OpenAI recognize connected profiles and show useful labels:

- Provide an authenticated profile tool that returns an opaque ID uniquely and stably identifying the profile represented by the request’s credentials. This lets OpenAI recognize the same profile across reconnections and distinguish it from other profiles. A field named `id` is useful for this only if its value meets those guarantees.
- Designate the profile tool in MCP metadata so OpenAI can discover which tool to call for authenticated profile information.

When profile information is needed, OpenAI discovers the designated tool at runtime, calls it with the connection’s credentials, and validates the response before using the profile data. Without a profile tool, users can still connect accounts, but account labels, recognition, or duplicate detection may be less reliable. If you declare a profile tool, return a valid identity; an invalid response can prevent account connection.
