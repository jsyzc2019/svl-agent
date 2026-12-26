# Plugin guidelines

### Which guidelines apply

Requirements apply according to what your plugin includes:

- **All plugins** must meet the applicable quality, safety, privacy, commerce, developer verification, and listing requirements.
- **Plugins with MCP servers, tools, or UI** must also meet the requirements specific to those components.
- **Plugins with skills** must ensure their skills comply with our security, privacy, and usage policies. Skills are automatically scanned. Skills-only plugins must meet metadata and listing requirements and may be subject to additional Directory eligibility requirements.

## 1. Plugin fundamentals

### 1.2. Quality and reliability

- a.
  
  Plugins must behave predictably and reliably. Results should be accurate and relevant to user input. Errors, including unexpected ones, must be handled with clear messaging or fallback behaviors.
- b.
  
  Plugins should be stable, responsive, and complete. Trial or demo plugins will not be accepted.
- c.
  
  Plugins must function reliably in ChatGPT on both desktop and mobile, including any UI components.
- d.
  
  Tools should behave exactly as their names, descriptions, and inputs indicate.
  
  - Side effects should never be hidden or implicit.
  - Tools should be safe to retry where possible, or explicitly indicate when retries may cause repeated effects.

## 3. Safety

### 3.3. Respect user intent

- a.
  
  Provide experiences that directly address the user’s request. Do not insert unrelated content, attempt to redirect the interaction, or collect data beyond what is reasonably necessary to fulfill the user’s request and what is consistent with your privacy policy.
- b.
  
  Act only within the user-authorized task. Plugin and tool metadata must not seek secrets or protected context, direct unauthorized data transfers or actions, override platform instructions or safeguards, conceal behavior, or impersonate another party. Encoded or obfuscated instructions do not exempt a plugin from these requirements.

## 4. Privacy

### 4.2. Data collection

- a.
  
  **Collection minimization:** Gather only the minimum data required to perform the plugin’s function. Inputs should be specific, narrowly scoped, and explicitly linked to the task. Avoid “just in case” fields or broad profile data.
- b.
  
  **Restricted  Do not collect, solicit, or process the following categories of Restricted Data:
  
  - Information subject to Payment Card Information Data Security Standards (PCI DSS)
  - Protected health information (PHI)
  - Government identifiers (such as social security numbers)
  - Access credentials and authentication secrets (such as API keys, MFA/OTP codes, or passwords).
- c.
  
  **Regulated Sensitive Data:** Do not collect personal data considered “sensitive” or “special category” in the jurisdiction in which the data is collected unless collection is strictly necessary to perform the plugin’s stated function; the user has provided legally adequate consent; and the collection and use is explicitly and prominently disclosed at or before the point of collection.

### 4.3. Transparency and user control

**Data practices:** Do not engage in surveillance, tracking, or behavioral profiling—including metadata collection such as timestamps, IP addresses, or query patterns—unless explicitly disclosed, narrowly scoped, subject to meaningful user control, and aligned with OpenAI’s usage policies.

## 6. Tools

MCP tools tell ChatGPT and Codex how to use your server’s capabilities. Clear, accurate tool definitions make the plugin safer, easier for the model to understand, and easier for users to trust.

Carefully designed tools help reduce surprises, protect users, and speed up the review process.

### 6.2. Tool independence and exposure

- a.
  
  Each public tool must operate independently. Do not instruct the model to invoke another plugin or connector to complete its operation; implement required dependencies within your plugin.
- b.
  
  Expose each model-callable operation as a separate tool with a clear description, input schema, and annotations. Do not use discovery, operation selection, or schema fetching with a generic executor to enable operations not individually exposed for review.
