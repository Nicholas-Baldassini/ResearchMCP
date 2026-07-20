# Connecting from Gemini CLI

Gemini CLI supports remote MCP servers over streamable HTTP via its
`settings.json` or the `gemini mcp` command.

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## Option A - CLI command

```bash
gemini mcp add --transport http robotics-papers https://YOUR-SERVER.onrender.com/mcp
```

## Option B - settings.json

Edit `~/.gemini/settings.json` (create it if missing) and add:

```json
{
  "mcpServers": {
    "robotics-papers": {
      "httpUrl": "https://YOUR-SERVER.onrender.com/mcp"
    }
  }
}
```

Notes:

- The key is **`httpUrl`** (streamable HTTP). The `url` key is for legacy
  SSE servers and won't work here.
- If the server uses a bearer token, add:
  `"headers": { "Authorization": "Bearer YOUR_TOKEN" }`
- To skip per-call confirmation prompts (all tools are read-only), add:
  `"trust": true`

## Verify and use

Inside a `gemini` session, run `/mcp` to list connected servers and their tools.
Then ask:

> Use the robotics-papers tools to survey what recent CoRL papers say about
> vision-language-action models. Read the most cited approach's paper.

## Gemini web/app note

The consumer Gemini app (gemini.google.com) does **not** currently support
custom MCP connectors - use Gemini CLI (or Google Antigravity, see
[antigravity.md](antigravity.md)) to access this server with Gemini models.

## Official docs

- Gemini CLI MCP documentation:
  <https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md>
