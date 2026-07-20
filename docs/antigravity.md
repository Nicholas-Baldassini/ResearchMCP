# Connecting from Google Antigravity

Antigravity (Google's agent-first IDE) supports MCP servers for its agents.

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## Add the server

1. Open the **Agent** side panel.
2. Click the **⋯ / settings** menu in the agent panel and choose the **MCP
   servers** (tools) section - depending on version this is labeled
   *"Manage MCP servers"* or lives under **Settings → MCP**.
3. Choose **Add / edit configuration**, which opens the MCP config JSON
   (`mcp_config.json`). Add:

```json
{
  "mcpServers": {
    "robotics-papers": {
      "serverUrl": "https://YOUR-SERVER.onrender.com/mcp"
    }
  }
}
```

4. Save and hit **Refresh** in the MCP panel - `robotics-papers` should appear
   with 5 tools.

If the server uses a bearer token, add:
`"headers": { "Authorization": "Bearer YOUR_TOKEN" }` inside the server entry.

## Use it

Ask the agent:

> Use the robotics-papers tools to find and read recent humanoid locomotion
> papers, then summarize the open problems they identify.

## Notes

- Antigravity moves fast and menu names shift between releases - if the steps
  above don't match your build, search "MCP" in the in-app command palette or
  the official docs below.
- If your build only accepts stdio (`command`/`args`) server entries, use the
  universal bridge instead:

```json
{
  "mcpServers": {
    "robotics-papers": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://YOUR-SERVER.onrender.com/mcp"]
    }
  }
}
```

## Official docs

- Antigravity documentation: <https://antigravity.google/docs>
  (search "MCP" - direct deep links change frequently)
