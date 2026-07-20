# Connecting from VS Code (GitHub Copilot)

VS Code supports MCP servers natively for Copilot agent mode (VS Code 1.99+).

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## Option A - Command palette

1. Open the Command Palette (⌘⇧P / Ctrl+Shift+P) → **MCP: Add Server**.
2. Choose **HTTP (HTTP or Server-Sent Events)**.
3. Paste `https://YOUR-SERVER.onrender.com/mcp`, name it `robotics-papers`,
   and pick global or workspace scope.

## Option B - mcp.json

Workspace: `.vscode/mcp.json` (or run **MCP: Open User Configuration** for the
global file):

```json
{
  "servers": {
    "robotics-papers": {
      "type": "http",
      "url": "https://YOUR-SERVER.onrender.com/mcp"
    }
  }
}
```

Note the top-level key is **`servers`** in VS Code (not `mcpServers`).

## Use it

1. Open Copilot Chat and switch to **Agent** mode.
2. Click the **tools** icon - `robotics-papers` tools should be listed; make
   sure they're checked.
3. Ask:

> Use the robotics-papers tools to find papers about imitation learning from
> human video and summarize the common pipeline. Read the best paper first.

Copilot asks for confirmation per tool by default - use the dropdown on the
confirmation button to allow the server for the session/workspace (all tools
are read-only).

## Official docs

- VS Code MCP documentation:
  <https://code.visualstudio.com/docs/copilot/chat/mcp-servers>
