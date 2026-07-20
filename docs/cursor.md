# Connecting from Cursor

Cursor supports remote MCP servers over streamable HTTP.

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## Option A - Settings UI

1. **Cursor Settings** (⌘⇧J / Ctrl+Shift+J) → **MCP** (under "Features" in some
   versions).
2. Click **Add new MCP server** / **New MCP Server**.
3. This opens `mcp.json` - add the entry from Option B.

## Option B - mcp.json

Global (`~/.cursor/mcp.json`) or per-project (`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "robotics-papers": {
      "url": "https://YOUR-SERVER.onrender.com/mcp"
    }
  }
}
```

If the server uses a bearer token:

```json
{
  "mcpServers": {
    "robotics-papers": {
      "url": "https://YOUR-SERVER.onrender.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_TOKEN" }
    }
  }
}
```

## Verify and use

The MCP settings page should show `robotics-papers` with a green dot and 5
tools. In Agent/Composer chat, ask:

> Use the robotics-papers tools to find papers on learned world models for
> robot control and read the most relevant one.

Tool calls prompt for approval by default; enable auto-run for this server in
the MCP settings (all tools are read-only) if you want them to run silently.

## Official docs

- Cursor MCP documentation: <https://docs.cursor.com/context/model-context-protocol>
