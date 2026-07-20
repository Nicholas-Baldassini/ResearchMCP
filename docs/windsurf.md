# Connecting from Windsurf

Windsurf's Cascade agent supports MCP servers, configured through a JSON file or
the plugin UI.

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## Add the server

1. Open Windsurf **Settings → Cascade → MCP** (or click the **Plugins / MCP**
   icon in the Cascade panel) and choose **Add server → Add custom server**.
2. This opens `~/.codeium/windsurf/mcp_config.json`. Add:

```json
{
  "mcpServers": {
    "robotics-papers": {
      "serverUrl": "https://YOUR-SERVER.onrender.com/mcp"
    }
  }
}
```

3. Save and press **Refresh** in the MCP panel.

If the server uses a bearer token, add
`"headers": { "Authorization": "Bearer YOUR_TOKEN" }` to the entry.

## Use it

In Cascade, ask:

> Use the robotics-papers tools to compare recent RSS and CoRL approaches to
> multi-robot coordination. Read the strongest paper before answering.

## Official docs

- Windsurf MCP documentation: <https://docs.windsurf.com/windsurf/cascade/mcp>
