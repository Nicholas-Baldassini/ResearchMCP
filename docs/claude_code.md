# Connecting from Claude Code (terminal)

Claude Code has first-class MCP support - this is the smoothest client to use
with the robotics-papers server.

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## Add the server

```bash
claude mcp add --transport http robotics-papers https://YOUR-SERVER.onrender.com/mcp
```

Scope options (where the registration lives):

| Flag | Effect |
|---|---|
| *(none)* | Available only in the folder you ran the command from |
| `--scope user` | Available in every Claude Code session, any folder |
| `--scope project` | Written to `.mcp.json` in the repo, shared with collaborators |

If the server requires a token (the maintainer will tell you), add:

```bash
claude mcp add --transport http robotics-papers https://YOUR-SERVER.onrender.com/mcp \
  --header "Authorization: Bearer YOUR_TOKEN"
```

## Verify

Start a session and run `/mcp` - you should see `robotics-papers` listed as
connected with 5 tools (`search_papers`, `find_papers`, `read_paper`,
`list_categories`, `list_papers`).

## Use it

Just ask research questions and mention the corpus, e.g.:

> Using the robotics-papers tools, compare how recent RSS papers handle
> sim-to-real transfer for legged locomotion. Read the two most relevant
> papers before answering.

## Skip the per-call permission prompts (optional)

All tools are read-only, so it's safe to allow them permanently. Either pick
**"Always allow"** the first time you're prompted, or add this to
`.claude/settings.json` (project) or `~/.claude/settings.json` (everywhere):

```json
{ "permissions": { "allow": ["mcp__robotics-papers"] } }
```

## Try it without registering (one-off session)

```bash
echo '{"mcpServers":{"robotics-papers":{"type":"http","url":"https://YOUR-SERVER.onrender.com/mcp"}}}' > /tmp/mcp.json
claude --mcp-config /tmp/mcp.json
```

Nothing is saved; the server exists only for that session.

## Remove

```bash
claude mcp remove robotics-papers
```

## Official docs

- Claude Code MCP documentation: <https://code.claude.com/docs/en/mcp>
