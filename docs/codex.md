# Connecting from OpenAI Codex CLI

Codex configures MCP servers in `~/.codex/config.toml` (or via `codex mcp`
commands in recent versions).

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## Option A - CLI command (recent Codex versions)

```bash
codex mcp add robotics-papers --url https://YOUR-SERVER.onrender.com/mcp
codex mcp list   # verify
```

If your version's `codex mcp add` only accepts stdio commands (no `--url` flag),
use Option B or C.

## Option B - config.toml with a streamable-HTTP entry

Add to `~/.codex/config.toml`:

```toml
[mcp_servers.robotics-papers]
url = "https://YOUR-SERVER.onrender.com/mcp"
```

Note: HTTP-transport MCP support in Codex has moved between stable and
experimental flags across releases - if the entry above is rejected, check
`codex --version` against the docs link below, or fall back to Option C, which
works on every version.

## Option C - stdio bridge (works everywhere)

`mcp-remote` bridges any stdio-only MCP client to a remote HTTP server:

```toml
[mcp_servers.robotics-papers]
command = "npx"
args = ["-y", "mcp-remote", "https://YOUR-SERVER.onrender.com/mcp"]
```

(Requires Node.js. If the server uses a bearer token, append
`"--header", "Authorization: Bearer YOUR_TOKEN"` to `args`.)

## Use it

Start `codex` and ask:

> Use the robotics-papers tools to find RSS/CoRL papers about diffusion policies
> for manipulation, then read the strongest one and summarize its method.

## Official docs

- Codex MCP documentation: <https://developers.openai.com/codex/mcp>
  (if the link moves, search "MCP" in the Codex docs)
