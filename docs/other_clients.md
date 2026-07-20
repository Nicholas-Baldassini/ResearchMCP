# Connecting from any other MCP client

This server speaks standard **MCP over Streamable HTTP** - any MCP-capable
client can use it. There is nothing provider-specific about it.

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## The two facts you need

| | |
|---|---|
| Endpoint | `https://YOUR-SERVER.onrender.com/mcp` |
| Transport | Streamable HTTP (stateless; no session pinning required) |
| Auth | None - unless the maintainer enabled a token, then send header `Authorization: Bearer YOUR_TOKEN` |
| Tools | `search_papers`, `find_papers`, `read_paper`, `list_categories`, `list_papers` - all marked read-only (`readOnlyHint`) |

Most clients have a "custom MCP server" or `mcpServers` config accepting a URL -
paste the endpoint and you're done.

## Client only supports stdio? Use the bridge

Older or minimal clients that can only launch local MCP processes
(`command` + `args`) can reach this server through
[`mcp-remote`](https://www.npmjs.com/package/mcp-remote) (requires Node.js):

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

With a token: append `"--header", "Authorization: Bearer YOUR_TOKEN"` to `args`.

## Testing / debugging without an LLM

[MCP Inspector](https://github.com/modelcontextprotocol/inspector) gives you an
interactive UI to poke every tool directly:

```bash
npx @modelcontextprotocol/inspector
# choose "Streamable HTTP", paste the endpoint URL, click Connect
```

## Building your own integration

The endpoint follows the standard MCP spec - see
<https://modelcontextprotocol.io> for SDKs in every major language. A minimal
raw-HTTP `tools/call` looks like:

```bash
curl -X POST https://YOUR-SERVER.onrender.com/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call",
       "params":{"name":"search_papers","arguments":{"query":"legged locomotion","top_k":3}}}'
```
